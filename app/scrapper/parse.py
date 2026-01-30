from __future__ import annotations
import re

VIN_RE = re.compile(r"\b[A-HJ-NPR-Z0-9]{17}\b")
PHONE_RE = re.compile(r"(?:\+?380)\d{9}")
CAR_NUMBER_RE = re.compile(r"\b[А-ЯA-ZІЇЄ]{2}\s?\d{4}\s?[А-ЯA-ZІЇЄ]{2}\b")


def parse_price_usd(text: str | None) -> int | None:
    if not text:
        return None
    digits = re.sub(r"[^\d]", "", text)
    return int(digits) if digits else None


def parse_odometer(text: str | None) -> int | None:
    """
    95 тис. км -> 95000
    240 000 км -> 240000
    """
    if not text:
        return None

    t = text.lower().replace("\xa0", " ")
    m = re.search(r"(\d[\d\s]*)", t)
    if not m:
        return None

    value = int(m.group(1).replace(" ", ""))
    if "тис" in t:
        return value * 1000
    return value


def extract_vin(text: str | None) -> str | None:
    if not text:
        return None
    m = VIN_RE.search(text)
    return m.group(0) if m else None


def extract_car_number(text: str | None) -> str | None:
    if not text:
        return None
    m = CAR_NUMBER_RE.search(text)
    return m.group(0).replace("  ", " ") if m else None


def normalize_phone(text: str | None) -> str | None:
    if not text:
        return None
    m = PHONE_RE.search(text.replace(" ", ""))
    return m.group(0) if m else None