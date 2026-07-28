import asyncio
import os
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

from playwright.async_api import async_playwright, TimeoutError as PWTimeout

from images import remove_alpha
from stats.StatsEntry import StatsEntry

import logging

logger = logging.getLogger(__name__)

CONCURRENT_DOWNLOADS = 6


async def fetch_image_bytes(page, img_url, navigate=False, fetch_method=None):
    if img_url is None:
        return None

    try:
        img_url = img_url.strip()
        img_url = img_url.replace("//zjcdn", "https://zjcdn")
        logger.debug(f"fetching ({fetch_method}) {img_url}")

        if fetch_method is None or fetch_method == "page_eval":
            logger.debug("test")
            if navigate:
                await page.goto(img_url, wait_until="networkidle", timeout=15000)
            await page.screenshot(path="./debug/test_fetch_direct.png")
            data = await page.evaluate(
                """async (url) => {
                    const r = await fetch(url);
                    const buf = await r.arrayBuffer();
                    return Array.from(new Uint8Array(buf));
                }""",
                img_url,
            )
            return bytes(data)
        elif fetch_method == "direct-request":
            return requests.get(img_url).content
    except PWTimeout:
        logger.error(f"Failed to fetch {img_url}: Playwright timeout...")
        return None
    except Exception as e:
        logger.error(f"Failed to fetch {img_url}: {e}")
        return None


async def download_chapter(browser, chapter_url, chap_dir, site_config, alternates=[], logfile = None):
    ctxt = await browser.new_context(viewport={"width": 968 * 2, "height": 1920 * 2})
    page = await ctxt.new_page()

    site_config.stats += [
        StatsEntry(type=StatsEntry.TYPE_HEADING1, content="Scraping Stats"),
        StatsEntry(type=StatsEntry.TYPE_HEADING2, content="Source URLs"),
        StatsEntry(
            type=StatsEntry.TYPE_TABLE,
            content=[
                ["", "URL"],
                ["Base URL", StatsEntry.generate_link(site_config.base_url)],
                ["Chapter URL", StatsEntry.generate_link(chapter_url)],
            ]
            + [[f"Alternate[{i}]", StatsEntry.generate_link(url)] for i, url in enumerate(alternates)],
        ),
    ]

    try:
        retries = 0
        while retries < 4:
            try:
                await page.goto(chapter_url, wait_until="networkidle")
                break
            except Exception as e:
                retries += 1
                logger.error(
                    "Error loading chapter page (downloader), sleeping and trying again:\n{}".format(
                        e
                    )
                )
                await asyncio.sleep(60)

    except Exception as e:
        await ctxt.close()
        logger.error("Error downloading chapter {}:\n{}".format(chapter_url, e))
        stats_pdf = await site_config.get_stats(browser, chap_dir, logfile = logfile)

        return [], [stats_pdf]

    # find all the images
    img_urls = await site_config.get_images(page, alternates)

    if not img_urls:
        await ctxt.close()
        logger.error("no images found for chapter {}".format(chapter_url))
        stats_pdf = await site_config.get_stats(browser, chap_dir, logfile = logfile)

        return [], [stats_pdf]

    sem = asyncio.Semaphore(CONCURRENT_DOWNLOADS)
    saved = []

    async def fetch_task(idx, url):
        async with sem:
            p2 = await ctxt.new_page()
            try:
                data = await fetch_image_bytes(
                    p2, url, fetch_method=site_config.fetch_method
                )
                if not data:
                    logger.warning(f"No bytes returned for image {url}")

                ext = os.path.splitext(urlparse(url).path)[1] or ".jpg"
                raw_path = chap_dir / f"{idx:03d}_raw{ext}"
                with open(raw_path, "wb") as f:
                    f.write(data)

                jpg_path = chap_dir / f"{idx:03d}.jpg"
                remove_alpha(raw_path, jpg_path)
                saved.append(jpg_path)
            finally:
                await p2.close()

    await asyncio.gather(
        *(fetch_task(i, u) for i, u in enumerate(img_urls)), return_exceptions=True
    )

    sort_list = sorted(saved)

    # Generate extra content pages
    extra_pages = []


    pdf_page = await browser.new_page()
    comments_pdf = await site_config.get_comments(page, pdf_page, chap_dir)
    stats_pdf = await site_config.get_stats(browser, chap_dir, logfile=logfile)

    if comments_pdf is not None:
        extra_pages += [comments_pdf]

    if stats_pdf is not None:
        extra_pages += [stats_pdf]

    # clean up
    await ctxt.close()

    return sort_list, extra_pages
