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

from images import normalize_to_median_width



def make_pdf(images: list[Path], pdf_path: Path):
    if not images:
        return
    norm_imgs = normalize_to_median_width(images)
    with open(pdf_path, "wb") as f:
        f.write(img2pdf.convert([str(p) for p in sorted(norm_imgs) if p.exists()]))
