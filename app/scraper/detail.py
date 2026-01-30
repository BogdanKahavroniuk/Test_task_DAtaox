from __future__ import annotations
import re
from playwright.async_api import Browser, Page
from tenacity import retry, stop_after_attempt, wait_fixed

from app.scraper.parse import (
    parse_price_usd,
    parse_odometer,
    extract_vin,
    extract_car_number,
    normalize_phone,
)


@retry(stop=stop_after_attempt(3), wait=wait_fixed(1))
async def scrape_detail_page(browser: Browser, url: str) -> dict:
    page: Page = await browser.new_page()
    try:
        await page.goto(url, timeout=45_000, wait_until="domcontentloaded")

        body_text = await page.locator("body").inner_text()

        title = (await page.locator("h1").first.text_content() or "").strip()

        price_text = None
        for sel in [".price_value", "[data-currency='USD']"]:
            loc = page.locator(sel).first
            if await loc.count():
                price_text = await loc.text_content()
                break

        odometer = parse_odometer(body_text)
        price_usd = parse_price_usd(price_text)

        username = None
        seller = page.locator(".seller_info_name, a[href*='viewProfile']").first
        if await seller.count():
            username = (await seller.text_content()).strip()

        # image + count
        image_url = None
        img = page.locator("img").first
        if await img.count():
            image_url = await img.get_attribute("src")

        images_count = None
        m = re.search(r"1\s+з\s+(\d+)", body_text)
        if m:
            images_count = int(m.group(1))

        # phone (click)
        phone_number = None
        btn = page.locator("text=Показати").first
        if await btn.count():
            try:
                await btn.click(timeout=2000)
            except Exception:
                pass

        phone_number = normalize_phone(body_text)

        return {
            "url": url,
            "title": title,
            "price_usd": price_usd,
            "odometer": odometer,
            "username": username,
            "phone_number": phone_number,
            "image_url": image_url,
            "images_count": images_count,
            "car_number": extract_car_number(body_text),
            "car_vin": extract_vin(body_text),
        }

    finally:
        await page.close()