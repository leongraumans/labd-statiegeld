"""Open Food Facts API client — looks up product info by barcode."""

import logging
import re
from dataclasses import dataclass

import httpx2

from statiegeld.models import ProductType
from statiegeld.schemas import BARCODE_PATTERN

logger = logging.getLogger(__name__)

API_URL = "https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
FIELDS = "product_name,packaging_tags,packaging_text,quantity"
MAX_NAME_LENGTH = 255

# One shared client gives connection pooling and keep-alive across lookups.
_client = httpx2.Client(timeout=5.0, headers={"User-Agent": "StatiegeldTracker/1.0"})

CAN_TAGS = {"en:can", "en:drink-can", "en:aluminum-can", "en:metal-can"}
BOTTLE_TAGS = {"en:bottle", "en:pet-bottle", "en:plastic-bottle", "en:glass-bottle", "en:bouteille"}

CAN_KEYWORDS = {"can", "blik", "canette", "dose", "tin"}
BOTTLE_KEYWORDS = {"bottle", "fles", "bouteille", "flasche", "pet"}


@dataclass(frozen=True, slots=True)
class LookupResult:
    name: str
    type: ProductType


def classify(packaging_tags: list[str], packaging_text: str, quantity: str) -> ProductType:
    tags = {t.lower() for t in packaging_tags}
    if tags & CAN_TAGS:
        return ProductType.CAN
    if tags & BOTTLE_TAGS:
        return ProductType.BOTTLE

    # Whole-word matching, so e.g. "pecan" or "petit" don't count as packaging hints.
    words = set(re.findall(r"\w+", f"{packaging_text} {quantity}".lower()))
    if words & CAN_KEYWORDS:
        return ProductType.CAN
    if words & BOTTLE_KEYWORDS:
        return ProductType.BOTTLE
    return ProductType.UNKNOWN


def lookup(barcode: str) -> LookupResult | None:
    """Look up a barcode via Open Food Facts; None if the product is unknown or unreachable."""
    if not re.fullmatch(BARCODE_PATTERN, barcode):
        return None
    try:
        response = _client.get(API_URL.format(barcode=barcode), params={"fields": FIELDS})
        data = response.json()
    except (httpx2.HTTPError, ValueError) as exc:
        logger.warning("Open Food Facts lookup for %s failed: %s", barcode, exc)
        return None

    if not isinstance(data, dict) or data.get("status") != 1:
        return None
    product = data.get("product") or {}
    name = str(product.get("product_name") or "").strip()[:MAX_NAME_LENGTH]
    if not name:
        return None

    product_type = classify(
        product.get("packaging_tags") or [],
        str(product.get("packaging_text") or ""),
        str(product.get("quantity") or ""),
    )
    return LookupResult(name=name, type=product_type)
