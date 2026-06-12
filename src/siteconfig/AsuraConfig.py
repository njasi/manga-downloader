from siteconfig.SiteConfig import SiteConfig


class AsuraConfig(SiteConfig):
    def __init__(self):
        super().__init__()
        self.base_url = "https://asurascans.com/"
        self.ignore_patterns = ["profile_images"]
        # self.ignore_classes
        self.images_wrapper = ".select-none"
        self.comments_wrapper = "comments-section .divide-y.divide-zinc-800/50"

    def get_chapters(self, start, end, _, manga_url=""):
        return [(manga_url.format(chapter=i), i, 0, []) for i in range(start, end + 1)]
