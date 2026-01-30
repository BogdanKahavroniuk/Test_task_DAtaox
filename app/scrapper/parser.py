from __future__ import annotations
from playwright.async_api import async_playwright, Browser

from app.scraper.detail import scrape_detail_page


class AutoRiaCarParser:
    """
    Async parser with a single browser instance.
    """

    def __init__(self):
        self._browser: Browser | None = None
        self._pw = None

    async def __aenter__(self):
        self._pw = await async_playwright().start()
        self._browser = await self._pw.chromium.launch(
            headless=True,
            args=["--no-sandbox"],
        )
        return self

    async def __aexit__(self, exc_type, exc, tb):
        if self._browser:
            await self._browser.close()
        if self._pw:
            await self._pw.stop()

    async def parse(self, url: str) -> dict:
        if not self._browser:
            raise RuntimeError("Parser must be used inside 'async with'")
        return await scrape_detail_page(self._browser, url)