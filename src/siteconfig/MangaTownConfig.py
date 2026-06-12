from siteconfig.SiteConfig import SiteConfig


class MangaTownConfig(SiteConfig):
    def __init__(self):
        super().__init__()
        self.base_url = "https://www.mangatown.com/"
        self.ignore_patterns = ["profile_images"]
        # self.ignore_classes
        self.images_wrapper = None
        self.comments_wrapper = None

    async def get_chapters(self, start, end, _, manga_url=""):
        """
        EXAMPLE manga_url: https://www.mangatown.com/manga/the_chick_class_hunter_is_filial/c075/
        """
        return [
            (manga_url.format(chapter=MangaTownConfig._make_chap_num(i)), i, 0, [])
            for i in range(start, end + 1)
        ]

    @staticmethod
    def _make_chap_num(num):
        return "c{:03d}".format(num)
