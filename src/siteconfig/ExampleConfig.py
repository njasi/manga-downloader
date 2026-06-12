from siteconfig.SiteConfig import SiteConfig

# TODO add the config to the __init__.py


class ExampleConfig(SiteConfig):
    def __init__(self):
        """
        TODO set the base url and selectors 
        """
        super().__init__()
        self.base_url = "https://example.com/"
        self.ignore_patterns = []
        # self.ignore_classes
        self.images_wrapper = "#viewer"
        self.comments_wrapper = None

    async def get_chapters(self, start, end, browser, manga_url=""):
        """
        TODO generate the chapter url list
        """

    async def get_images(self, page):
        """
        TODO if anything needs to be done before scraping
        images like clicking a button
        """
        
        return super.get_images(page)

