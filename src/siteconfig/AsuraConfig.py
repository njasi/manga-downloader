from siteconfig.SiteConfig import SiteConfig


import asyncio
import logging
logger = logging.getLogger(__name__)

class AsuraConfig(SiteConfig):
    def __init__(self):
        super().__init__()
        self.base_url = "https://asurascans.com/"
        self.ignore_patterns = ["profile_images"]
        self.ignore_classes = []
        self.images_wrapper = ".select-none"
        self.comments_wrapper = "#comments-section" # .divide-y.divide-zinc-800\/50"
        self.fetch_method = "direct-request" # direct-request | page-eval
        self.load_more_comments = False

    async def get_chapters(self, start, end, _, manga_url=""):
        return [(manga_url.format(chapter=i), i, 0, []) for i in range(start, end + 1)]

    async def get_comments(self, page, pdf_page, chap_dir, goto=True):
        if not self.load_more_comments:
            logger.info("Comment loading disabled, skipping loading additional comments...")
            return await super().get_comments(page, pdf_page, chap_dir, goto=goto)

        max_wait = 20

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

        interval = await pdf_page.evaluate(
            """
            () => {
            let findAndClick = () => {
                buttons = [...document.getElementsByTagName("button")].filter(ele => ele.innerText == "Load More Comments")
                if (buttons.length > 0){
                    buttons[0].click();
                } 
            }
            interval = setInterval(findAndClick, 500);
            return interval
            }
            """
        )

        print(interval)

        while max_wait > 0:

            # NOTE: do multiple checks to ensure you dont see it when 
            #       its still loading...
            comment_btn_count = 0
            for _ in range(10):
                comment_btn_count += await pdf_page.get_by_role(
                    "button", name="Load More Comments"
                ).count()

                await asyncio.sleep(0.1)

            if comment_btn_count == 0:
                logger.debug("Did not find load comments button, finished loading comments.")
                
                # remove the interval
                await pdf_page.evaluate("""
                    (interval) => {
                        clearInterval(interval);
                    }
                """, interval)
                
                break
            logger.debug("Found load comments button, polling for 1 second")
            
            max_wait -= 1


        return await super().get_comments(page, pdf_page, chap_dir, goto=False)