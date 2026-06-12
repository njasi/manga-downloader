from siteconfig.SiteConfig import SiteConfig


class CoffeeMangaConfig(SiteConfig):
    def __init__(self):
        """
        TODO set the base url and selectors 
        """
        super().__init__()
        self.base_url = "https://coffeemanga.net"
        self.ignore_patterns = []
        # self.ignore_classes
        self.images_wrapper = ".reading-content"
        self.comments_wrapper = ".manga-discussion" # & .wrapper
        self.fetch_method = "direct-request" # direct-request | page-eval

    async def get_chapters(self, start, end, browser, manga_url=""):
        """
        Generate the chapter url list from a format url

        Example link:
        https://coffeemanga.net/manga/clever-cleaning-life-of-the-returned-genius-hunter/chapter-1/
        """
        return [(manga_url.format(chapter=i), i, 0, []) for i in range(start, end + 1)]

    async def get_images(self, page, alternates = []):
        # example:
        # https://coffeemanga.net/wp-content/uploads/WP-manga/data/manga_6967eb970fe8c/chapter-1/002.jpg
        return await super().get_images(page, alternates=alternates)