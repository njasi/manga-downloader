from urllib.parse import urljoin, urlparse

VALID_EXTS = (".jpg", ".jpeg", ".png", ".webp")


class SiteConfig:
    def __init__(self):
        self.ignore_patterns = ["profile_images"]
        self.ignore_classes = [""]
        self.base_url = ""
        pass

    def get_chapters(start, end):
        """
        Get a list of chapter links given start and end numbers
        """

    def get_comments(self, page):
        """
        Parse the comments from the page
        """
        return ""

    async def get_images(self, page):

        img_elements = await page.query_selector_all("img")
        output = []

        for img in img_elements:
            seen = set()
            img_src = await img.get_attribute("src")
            img_class = await img.get_attribute("class")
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
                output.add(abs_url)
            seen.add(abs_url)

        raw_urls = [await img.get_attribute("src") for img in img_elements]
        # img_urls = filter_and_normalize(raw_urls, chapter_url)
