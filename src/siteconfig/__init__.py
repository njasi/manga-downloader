from siteconfig.SiteConfig import SiteConfig
from siteconfig.ComixConfig import ComixConfig
from siteconfig.AsuraConfig import AsuraConfig
from siteconfig.MangaTownConfig import MangaTownConfig
from siteconfig.CoffeeMangaConfig import CoffeeMangaConfig

import logging
logger = logging.getLogger(__name__)

def select_config(manga_url):
    configs = [ComixConfig(), AsuraConfig(), MangaTownConfig(), CoffeeMangaConfig()]
    for config in configs:
        if config.base_url in manga_url:
            return config

    logger.warning("No site config found, returning generic config")
    return SiteConfig()
