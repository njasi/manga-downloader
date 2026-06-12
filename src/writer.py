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

from pypdf import PdfWriter


def make_pdf(images: list[Path], pdf_path: Path, extra_pages: list[str]):
    if not images:
        return
    norm_imgs = normalize_to_median_width(images)
    with open(pdf_path, "wb") as f:
        f.write(img2pdf.convert([str(p) for p in sorted(norm_imgs) if p.exists()]))

    merger = PdfWriter()

    merger.append(pdf_path)

    for extra_pdf in extra_pages:
        if extra_pdf is not None:
            merger.append(extra_pdf)

    with open(pdf_path, "wb") as output:
        merger.write(output)

    merger.close()
