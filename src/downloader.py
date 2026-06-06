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

from images import remove_alpha

# valid image extensions
VALID_EXTS = (".jpg", ".jpeg", ".png", ".webp")
CONCURRENT_DOWNLOADS = 6

IGNORE_PATTERNS = [
    "profile_images",
]


def should_ignore(url: str) -> bool:
    return any(pat.lower() in url.lower() for pat in IGNORE_PATTERNS)


def filter_and_normalize(urls, base_url):
    out, seen = [], set()
    for u in urls:
        if not u:
            continue
        abs_url = urljoin(base_url, u)
        if should_ignore(abs_url):
            continue
        path = urlparse(abs_url).path.lower()
        if any(path.endswith(ext) for ext in VALID_EXTS) and abs_url not in seen:
            seen.add(abs_url)
            out.append(abs_url)
    return out


async def fetch_image_bytes(page, img_url):
    try:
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
    except PWTimeout:
        return None
    except Exception:
        return None



async def download_chapter(browser, chapter_url, chap_dir, img_wrapper_selector=None):
    ctxt = await browser.new_context()
    page = await ctxt.new_page()
    try:
        await page.goto(chapter_url, wait_until="networkidle")
        await asyncio.sleep(2)
    except Exception:
        await ctxt.close()
        return []

    # img_elements = await page.query_selector_all("img")
    # raw_urls = [await img.get_attribute("src") for img in img_elements]
    # img_urls = filter_and_normalize(raw_urls, chapter_url)

    
    if not img_urls:
        await ctxt.close()
        return []
    
    comments = await capture_comments(page, chap_dir)

    sem = asyncio.Semaphore(CONCURRENT_DOWNLOADS)
    saved = []

    async def fetch_task(idx, url):
        async with sem:
            p2 = await ctxt.new_page()
            try:
                data = await fetch_image_bytes(p2, url)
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
    sort_list += [comments]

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