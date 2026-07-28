import argparse
import asyncio
import json
import os
import time
import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import shutil
import img2pdf
from PIL import Image
from playwright.async_api import async_playwright, TimeoutError as PWTimeout
import statistics


from siteconfig import SiteConfig, select_config
from downloader import download_chapter
from writer import make_pdf


from logger_helper import add_temp_file_handler, remove_temp_file_handler

import logging
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.DEBUG, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logging.getLogger("urllib3").setLevel(logging.ERROR)
logging.getLogger("img2pdf").setLevel(logging.ERROR)
logging.getLogger("asyncio").setLevel(logging.ERROR)
logging.getLogger("PIL.Image").setLevel(logging.ERROR)


async def process_queue(browser, queue, out_base, max_retries, metadata, site_config: SiteConfig):
    failed_next = []
    while queue:

        item = queue.pop(0)
        chap_url, chap_num, retries, alternates = item

        padded = f"{chap_num:04d}"

        chap_dir = out_base / f"chapter_{padded}"
        chap_dir.mkdir(exist_ok=True)

        logfile = chap_dir / "logging.log"
        handler = add_temp_file_handler(logfile)

        images, extra_pages = await download_chapter(browser, chap_url, chap_dir, site_config, alternates, logfile=logfile)

        if images:
            pdf_file = out_base / f"chapter_{padded}.pdf"
            make_pdf(images, pdf_file, extra_pages)
            metadata["downloaded_chapters"].append(padded)
        else:
            if retries < max_retries:
                failed_next.append((chap_url, chap_num, retries + 1, alternates))
            else:
                metadata["failed_chapters"].append(padded)

        # clean up chapter dir & temp logger at end
        shutil.rmtree(chap_dir)
        remove_temp_file_handler(handler)
        site_config.clear_stats()
        metadata["chapter_attempts"].append({
            "chap_url": chap_url,
            "chap_num": padded,
            "url": chap_url,
            "attempt": retries
        })


    return failed_next


async def main():
    global args

    parser = argparse.ArgumentParser()
    parser.add_argument("base_url", help="URL pattern with {chapter}")
    parser.add_argument("--start", "-s", type=int, required=True)
    parser.add_argument("--end", "-e", type=int, required=True)
    parser.add_argument("--out", "-o", default="manga_export")
    parser.add_argument("--retries", "-r", type=int, default=3)
    args = parser.parse_args()

    out_base = Path(args.out)
    out_base.mkdir(exist_ok=True)

    # setup metadata
    start_time = time.time()
    metadata = {
        "run_started": str(datetime.datetime.now(datetime.UTC)),
        "run_finished": None,
        "duration_seconds": None,
        "base_url_pattern": args.base_url,
        "downloaded_chapters": [],
        "failed_chapters": [],
        "chapter_attempts": []
    }

    site_config = select_config(args.base_url)


    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)

        chapters = await site_config.get_chapters(args.start, args.end, browser, manga_url = args.base_url)
        retry_queue = await process_queue(browser, chapters, out_base, args.retries, metadata, site_config)

        while retry_queue:
            retry_queue = await process_queue(browser, retry_queue, out_base, args.retries, metadata, site_config)

        await browser.close()

    # record finish time
    end_time = time.time()
    metadata["run_finished"] = str(datetime.datetime.now(datetime.UTC))
    metadata["duration_seconds"] = end_time - start_time

    # save export.json
    with open(out_base / "export.json", "w") as jf:
        json.dump(metadata, jf, indent=2)

    logger.info(f"📊 Metadata exported to {out_base / 'export.json'}")


if __name__ == "__main__":
    asyncio.run(main())

