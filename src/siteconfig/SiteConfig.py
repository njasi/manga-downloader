from urllib.parse import urljoin, urlparse
import asyncio

VALID_EXTS = (".jpg", ".jpeg", ".png", ".webp")

import logging

logger = logging.getLogger(__name__)

from stats.StatsEntry import StatsEntry


class SiteConfig:
    def __init__(self):
        self.ignore_patterns = ["profile_images"]
        self.ignore_classes = []
        self.base_url = ""
        self.comments_wrapper = None
        self.images_wrapper = None
        self.stats: list[StatsEntry] = []

    async def get_chapters(self, start, end, browser=None, manga_url=""):
        """
        Get a list of chapter links given start and end numbers
        """
        return []

    async def get_stats(self, browser, chap_dir, logfile=None):
        """
        Make page for stats info
        """

        with open(logfile, "r") as file:
            logfile_content = file.read()
            self.stats += [
                StatsEntry(type=StatsEntry.TYPE_HEADING2, content="Logging"),
                StatsEntry(type=StatsEntry.TYPE_CODE, content=logfile_content),
            ]

        html_content = ""
        for item in self.stats:
            html_content += item.to_html()
        with open("./src/stats/StatsTemplate.html", "r") as file:
            template_file = file.read()
        html = template_file.format(content=html_content)

        # use playwright to do the dirty work lol
        page = await browser.new_page()

        await page.set_content(
            html,
            wait_until="networkidle",
        )

        export_path = chap_dir / "stats.pdf"
        await page.pdf(
            path=export_path,
            print_background=True,
        )

        await page.close()

        return export_path

    async def get_comments(self, page, pdf_page, chap_dir, goto=True):
        """
        Export only the comments section while preserving site styling.
        """

        if self.comments_wrapper is None:
            return None

        retries = 0
        if goto:
            while retries < 4:
                try:
                    await pdf_page.goto(page.url, wait_until="networkidle")
                    break
                except Exception as e:
                    retries += 1
                    logger.error(
                        "Error loading comments page, sleeping and trying again:\n{}".format(
                            e
                        )
                    )
                    await asyncio.sleep(60)

        print("testing???")

        try:
            await pdf_page.evaluate(
                """
                (selector) => {
                    const target = document.querySelector(selector);

                    if (!target) {
                        throw new Error("Target element not found");
                    }

                    const styles = Array.from(
                        document.body.querySelectorAll("style")
                    ).map(el => el.cloneNode(true));

                    document.body.replaceChildren();

                    for (const style of styles) {
                        document.body.appendChild(style);
                    }

                    document.body.appendChild(target.cloneNode(true));
                }
                """,
                self.comments_wrapper,
            )
        except Exception as e:
            logger.debug(pdf_page.locator(self.comments_wrapper))
            logger.debug(await pdf_page.locator(self.comments_wrapper).count())
            pass

        comments_wrapper_count = await pdf_page.locator(self.comments_wrapper).count()

        export_path = chap_dir / "comments.pdf"

        print("taking screenshot")
        await pdf_page.screenshot(path="./debug/export_pdf_slow.png")
        print("exporting comments pdf to ", export_path)
        await pdf_page.pdf(
            path=export_path,
            print_background=True,
        )
        print("exported")

        await pdf_page.close()

        self.stats += [
            StatsEntry(type=StatsEntry.TYPE_HEADING2, content="Comments Stats"),
            StatsEntry(
                type=StatsEntry.TYPE_TABLE,
                content=[
                    ["Stat", "Detail"],
                    ["Retry Count", retries],
                    ["Comment Selector", self.comments_wrapper],
                    ["Found Comments Wrapper", comments_wrapper_count >= 1],
                ],
            ),
        ]

        return export_path

    async def get_images(self, page, alternates=[]):
        # image_area = page
        # if self.images_wrapper is not None:
        #     image_area = page.locator(self.images_wrapper)
        # # self.images_wrapper is a css selector

        # # img_elements = await image_area.locator("img").all()
        # img_elements = await page.query_selector_all("img")

        output = []
        image_area = page.locator(self.images_wrapper) if self.images_wrapper else page

        with open("./debug/page-content-get-images.html", "w+") as file:
            content = await page.content()
            file.write(content)

        img_elements = await image_area.locator("img").all()

        await page.screenshot(path="./debug/images_gathering.png")

        for img in img_elements:
            seen = set()
            img_src = await img.get_attribute("src")
            img_data_src = await img.get_attribute("data-src")
            img_class = await img.get_attribute("class")

            # NOTE: some sites use data-src for lazy loading images
            if img_src is None:
                img_src = img_data_src

            abs_url = urljoin(self.base_url, img_src)
            path = urlparse(abs_url).path.lower()

            if (
                any(path.endswith(ext) for ext in VALID_EXTS)
                and abs_url not in seen
                and not any(
                    pat.lower() in abs_url.lower() for pat in self.ignore_patterns
                )
                and not any(
                    cl.lower() in img_class.lower() for cl in self.ignore_classes
                )
            ):
                # note this would be faster if we filtered first technically
                # but space is small enough where it doesnt matter
                output.append(abs_url)
                seen.add(abs_url)

        self.stats += [
            StatsEntry(type=StatsEntry.TYPE_HEADING2, content="Images Stats"),
            StatsEntry(
                type=StatsEntry.TYPE_TABLE,
                content=[
                    ["Stat", "Detail"],
                    ["Image Wrapper Selector", self.images_wrapper],
                    ["Detected Images", len(img_elements)],
                    ["Accepted Images", len(output)],
                    ["Ignore Classes", ", ".join(self.ignore_classes)],
                    ["Ignore Patterns", ", ".join(self.ignore_patterns)],
                ]
                + [[f"Image[{i}]", url] for i, url in enumerate(output)],
            ),
        ]

        return output

    def clear_stats(self):
        self.stats = []
