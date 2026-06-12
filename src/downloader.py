import argparse
import asyncio
import json
import os
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

import img2pdf
from PIL import Image
from playwright.async_api import async_playwright, TimeoutError as PWTimeout
import statistics

from images import remove_alpha

import logging
logger = logging.getLogger(__name__)

CONCURRENT_DOWNLOADS = 6


async def fetch_image_bytes(page, img_url, navigate=True, fetch_method=None):
    if img_url is None:
        return None

    try:
        img_url = img_url.strip()
        img_url = img_url.replace("//zjcdn", "https://zjcdn")
        logger.debug(f"fetching ({fetch_method}) {img_url}")

        if fetch_method is None or fetch_method == "page_eval":
            if(navigate):
                await page.goto(img_url, wait_until="networkidle", timeout=15000)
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
        return None
    except Exception as e:
        logger.error(f"Failed to fetch {img_url}: {e}")
        return None


async def download_chapter(browser, chapter_url, chap_dir, site_config, alternates = []):
    ctxt = await browser.new_context(
       viewport={ 'width': 968, 'height': 1920 }
    )
    page = await ctxt.new_page()

    network_images = {}
    try:
        retries = 0
        while retries < 4:
            try:
                await page.goto(chapter_url, wait_until="networkidle")
                retries = 4
            except Exception as e:
                retries += 1
                logger.error("Error loading chapter page (downloader), sleeping and trying again:\n{}".format(e))
                await asyncio.sleep(60)
        
    except Exception as e:
        await ctxt.close()
        logger.error("Error downloading chapter {}:\n{}".format(chapter_url, e))
        return [], None

    img_urls = await site_config.get_images(page, alternates)
    comments_pdf = await site_config.get_comments(page, browser)

    if not img_urls:
        await ctxt.close()
        logger.error("no images found for chapter {}".format(chapter_url))
        return [], None
    
    # comments = await capture_comments(page, chap_dir)

    sem = asyncio.Semaphore(CONCURRENT_DOWNLOADS)
    saved = []

    async def fetch_task(idx, url):
        async with sem:
            p2 = await ctxt.new_page()
            try:
                data = await fetch_image_bytes(p2, url, fetch_method=site_config.fetch_method)
                if not data:
                    return
                ext = os.path.splitext(urlparse(url).path)[1] or ".jpg"
                raw_path = chap_dir / f"{idx:03d}_raw{ext}"
                with open(raw_path, "wb") as f:
                    f.write(data)

                jpg_path = chap_dir / f"{idx:03d}.jpg"
                remove_alpha(raw_path, jpg_path)
                saved.append(jpg_path)
            finally:
                await p2.close()

    await asyncio.gather(*(fetch_task(i, u) for i, u in enumerate(img_urls)), return_exceptions=True)
    await ctxt.close()
    sort_list = sorted(saved)

    return sort_list, comments_pdf

async def capture_comments(page, chap_dir, chat_selector=".divide-y.divide-zinc-800/50"):
    output_path = chap_dir / "chat.jpg"

    await page.evaluate("""
        (selector)=>{
            const el = document.querySelector(selector)
            if (el){
                el.style.maxHeight = 'unset';
                el.style.overflow = 'unset';
            }
        }""", chat_selector)

    await page.locator(chat_selector).scroll_into_view_if_needed()
    
    page.screenshot(
        path=output_path,
        full_page = True
    )

    return output_path