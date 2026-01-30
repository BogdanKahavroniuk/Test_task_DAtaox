from __future__ import annotations
import asyncio
import re
from urllib.parse import urljoin, urlparse

import httpx
from selectolax.parser import HTMLParser
from tenacity import retry, stop_after_attempt, wait_fixed

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/120",
    "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
}


@retry(stop=stop_after_attempt(3), wait=wait_fixed(1))
async def _fetch(client: httpx.AsyncClient, url: str) -> str:
    r = await client.get(url, timeout=30)
    r.raise_for_status()
    return r.text


def _extract_pages(html: str) -> int:
    pages = re.findall(r"[?&]page=(\d+)", html)
    return max(map(int, pages)) if pages else 1


def _extract_links(base: str, html: str) -> list[str]:
    tree = HTMLParser(html)
    urls: set[str] = set()

    for a in tree.css("a"):
        href = a.attributes.get("href")
        if href and "auto_" in href and href.endswith(".html"):
            urls.add(urljoin(base, href.split("?")[0]))

    return list(urls)


async def collect_all_card_urls(start_url: str, concurrency: int = 10) -> list[str]:
    base = f"{urlparse(start_url).scheme}://{urlparse(start_url).netloc}"

    async with httpx.AsyncClient(headers=HEADERS, follow_redirects=True) as client:
        first_html = await _fetch(client, start_url)
        last_page = _extract_pages(first_html)

        sem = asyncio.Semaphore(concurrency)
        results: list[str] = []

        async def worker(page: int):
            async with sem:
                url = re.sub(r"page=\d+", f"page={page}", start_url)
                html = await _fetch(client, url)
                results.extend(_extract_links(base, html))

        await asyncio.gather(*(worker(p) for p in range(1, last_page + 1)))

    return list(dict.fromkeys(results))