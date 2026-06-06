import argparse
import asyncio
import json
import os
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import img2pdf
from PIL import Image
from playwright.async_api import async_playwright, TimeoutError as PWTimeout
import statistics


from downloader import download_chapter
from writer import make_pdf


async def process_queue(browser, queue, out_base, max_retries, metadata):
    failed_next = []
    while queue:
        chap, retries = queue.pop(0)
        padded = f"{chap:04d}"
        chapter_url = args.base_url.format(chapter=chap)

        chap_dir = out_base / f"chapter_{padded}"
        chap_dir.mkdir(exist_ok=True)

        images = await download_chapter(browser, chapter_url, chap_dir)
        if images:
            pdf_file = out_base / f"chapter_{padded}.pdf"
            make_pdf(images, pdf_file)
            metadata["downloaded_chapters"].append(padded)
        else:
            if retries < max_retries:
                failed_next.append((chap, retries + 1))
            else:
                metadata["failed_chapters"].append(padded)
        metadata["chapter_attempts"].append({
            "chapter": padded,
            "url": chapter_url,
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
        "run_started": datetime.utcnow().isoformat() + "Z",
        "run_finished": None,
        "duration_seconds": None,
        "base_url_pattern": args.base_url,
        "downloaded_chapters": [],
        "failed_chapters": [],
        "chapter_attempts": []
    }

    chapters = [(chap, 0) for chap in range(args.start, args.end + 1)]

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)

        retry_queue = await process_queue(browser, chapters, out_base, args.retries, metadata)

        while retry_queue:
            retry_queue = await process_queue(browser, retry_queue, out_base, args.retries, metadata)

        await browser.close()

    # record finish time
    end_time = time.time()
    metadata["run_finished"] = datetime.utcnow().isoformat() + "Z"
    metadata["duration_seconds"] = end_time - start_time

    # save export.json
    with open(out_base / "export.json", "w") as jf:
        json.dump(metadata, jf, indent=2)

    print(f"\n📊 Metadata exported to {out_base / 'export.json'}")


if __name__ == "__main__":
    asyncio.run(main())

