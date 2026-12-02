"""Fake barcode scanner — simulates scans via the API."""

import argparse
import logging
import random
import time

import httpx2

from statiegeld.config import get_settings
from statiegeld.scanner import send_scan
from statiegeld.seed import KNOWN_PRODUCTS


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description="Simulate barcode scans")
    parser.add_argument("--barcode", help="Specific barcode to scan")
    parser.add_argument("--count", type=int, default=5, help="Number of scans (default: 5)")
    parser.add_argument(
        "--interval", type=float, default=1.0, help="Seconds between scans (default: 1.0)"
    )
    parser.add_argument("--url", help="API URL (default: API_URL setting)")
    args = parser.parse_args()
    settings = get_settings()
    url = args.url or settings.api_url

    barcodes = [barcode for barcode, _, _ in KNOWN_PRODUCTS]
    headers = {"X-Api-Key": settings.require_api_key()}

    print(f"Fake scanner started — {args.count} scans to {url}")
    with httpx2.Client(headers=headers, timeout=10.0) as client:
        for i in range(args.count):
            barcode = args.barcode or random.choice(barcodes)  # noqa: S311
            send_scan(client, url, barcode)
            if i < args.count - 1:
                time.sleep(args.interval)
    print("Done!")


if __name__ == "__main__":
    main()
