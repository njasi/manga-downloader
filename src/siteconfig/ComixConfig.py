import asyncio
from collections import defaultdict
from urllib.parse import urljoin, urlparse
from playwright.async_api import async_playwright, Browser, Page

from siteconfig.SiteConfig import SiteConfig

import logging
logger = logging.getLogger(__name__)

class ComixConfig(SiteConfig):
    def __init__(self):
        super().__init__()
        self.base_url = "https://comix.to"
        self.images_wrapper = ".rpage-main__inner"
        self.comments_wrapper = ".cm-items"

    async def get_chapters(self, start, end, browser: Browser = None, manga_url=""):
        """
        Get a list of chapter links given start and end numbers

        - comix.to allows multiple providers so we need to choose which to use for a chapter
        - likely best to stay with one provider throughout if possible
        """

        if browser is None:
            logger.error("this site needs a browser instance passed to parse chapter links")
            exit()

        page = await browser.new_page()
        await page.goto(manga_url, wait_until="networkidle")
        await asyncio.sleep(10)

        with open("./debug/chapters.html", "w+") as file:
            file.write(await page.content())

        print(manga_url)

        chapters_overall = await self._collect_chapters(page)

        chapters_by_provider = defaultdict(list)
        print("Overall chapters:\t", chapters_overall)
        for chapter in chapters_overall:
            chapters_by_provider[chapter["provider"]].append(chapter)

        provider_stats = {}

        for provider, chapters in chapters_by_provider.items():
            print(provider, chapter)
            provider_stats[provider] = {
                "count": len(chapters),
                "likes": sum(ch["likes"] for ch in chapters),
            }


        primary_provider = max(
            provider_stats.items(),
            key=lambda x: (
                x[1]["count"],  # coverage
                x[1]["likes"],  # popularity
            ),
        )[0]

        chapters_by_number = defaultdict(list)

        for chapter in chapters_overall:
            chapters_by_number[chapter["chapter_num"]].append(chapter)

        selected = []

        for chapter_num in sorted(chapters_by_number):
            options = chapters_by_number[chapter_num]

            preferred = next(
                (ch for ch in options if ch["provider"] == primary_provider),
                None,
            )

            if preferred is None:
                preferred = max(
                    options,
                    key=lambda ch: ch["likes"],
                )

            options_sorted = sorted(options, key=lambda x: x["likes"])
            alternates = [opt["url"] for opt in options_sorted if not opt["url"] == preferred["url"]]

            selected.append(
                (
                    preferred["url"],
                    preferred["chapter_num"],
                    0,
                    alternates
                )
            )

        return [sel for sel in selected if sel[1] >= start and sel[1] <= end]

    async def _collect_chapters(self, page: Page):
        chapter_items = []
        while True:
            items = await page.locator(".mchap-item").all()
            await page.screenshot(path="./debug/comix_chapters_test.png")
                
            print("mchap:", items)
            for item in items:
                likes = item.locator(".mchap-row__likes")
                chapter = item.locator(".mchap-row__ch")
                link = item.locator(".mchap-row__primary")
                provider = item.locator(".mchap-row__group")

                url = (
                    await link.get_attribute("href") if await link.count() > 0 else None
                )
                likes_text = (
                    await likes.text_content() if await likes.count() > 0 else "0"
                )
                provider_text = (
                    await provider.text_content()
                    if await provider.count() > 0
                    else "Unknown"
                )
                chapter_text = (
                    await chapter.text_content() if await chapter.count() > 0 else ""
                )

                chapter_num = None
                try:
                    chapter_num = int(chapter_text.replace("Ch.", "").strip())
                except:
                    pass

                chapter_items += [
                    {
                        "chapter_num": chapter_num,
                        "chapter_text": chapter_text,
                        "url": urljoin(self.base_url, url),
                        "likes": int(likes_text or 0),
                        "provider": provider_text,
                    }
                ]

            next_page = page.locator(".mchap-foot").get_by_role(
                "button", name="Next page"
            )
            count = await next_page.count()

            # could not find the button
            if count == 0:
                break

            # TODO click the third button of this class
            await next_page.click(force=True)
            await asyncio.sleep(2)
        return chapter_items

    async def get_images(self, page, alternates=[]):
        """
        slowly scroll across whole page to load images
        then call the inherited version to get all the images
        """

        versions = []
        alt_idx = 0
        while True:
            pages, images = await self._get_images(page)
            if pages <= len(images):
                return images 
            versions += [(len(images)/pages, pages, images)]
            
            if alt_idx >= len(alternates):
                break

            await page.goto(alternates[alt_idx])
            alt_idx+=1

        # note we are sorting by the amount of panels instead of page_count/image count
        # more pages = smaller images = less loading issues idk
        versions = [v+(i,) for i,v in enumerate(versions)]
        highest_page_ratio = sorted(versions, key=lambda x: x[1] * x[0], reverse=True)[0]
        highest_ratio = sorted(versions, key=lambda x: x[0], reverse=True)[0]
        
        logger.debug(f"Highest Ratio: {highest_ratio[0]}")
        if highest_page_ratio[3] == highest_ratio[3]:
            return highest_ratio[2]

        return highest_ratio[2] + [] + highest_page_ratio[2]

    async def _get_images(self, page):
        await page.wait_for_load_state("domcontentloaded")
        await page.locator("body").wait_for(state="visible")
        await page.wait_for_timeout(1000)

        reader_controls_backdrop = page.locator(".rpage-hint__backdrop")
        if await reader_controls_backdrop.count() > 0:
            await reader_controls_backdrop.evaluate("el=>el.click()")

        await page.screenshot(path="./debug/comix_test.png")
        await page.evaluate('document.getElementsByClassName("rpage-bottombar__settings")[2].click()')
        await page.evaluate("document.getElementsByClassName('rpage-settings__tab')[1].click()")
        await page.evaluate('document.getElementsByClassName("rpage-opt")[1].click()')
        await page.evaluate('document.getElementsByClassName("rpage-settings__close")[0].click()')
    
        await page.wait_for_timeout(1000)

        images = await super().get_images(page)

        page_count = await page.locator(".rpage-page").count()

        return (page_count, images)