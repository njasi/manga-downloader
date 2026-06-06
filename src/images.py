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


def remove_alpha(input_path: Path, output_path: Path):
    with Image.open(input_path) as img:
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[3] if img.mode == "RGBA" else None)
            bg.save(output_path, quality=95)
        else:
            img.convert("RGB").save(output_path, quality=95)
    return output_path


def normalize_to_median_width(images: list[Path]) -> list[Path]:
    widths = []
    for p in images:
        with Image.open(p) as img:
            widths.append(img.width)
    if not widths:
        return images

    median_width = int(statistics.median(widths))
    normalized = []
    for p in images:
        with Image.open(p) as img:
            w, h = img.size
            if w > median_width:
                new_h = int(h * (median_width / w))
                resized = img.resize((median_width, new_h), Image.LANCZOS)
                out = p.with_suffix(".median.jpg")
                resized.save(out, quality=95)
                normalized.append(out)
            else:
                rgb = img.convert("RGB")
                out = p.with_suffix(".median.jpg")
                rgb.save(out, quality=95)
                normalized.append(out)
    return normalized
