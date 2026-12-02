"""Barcode scanner service — reads a USB barcode scanner via evdev.

Only runs on Linux (Raspberry Pi): it reads key events from the scanner device and posts each
scanned barcode to the API.

Usage:
    uv run statiegeld-scanner --device /dev/input/event0
    uv run statiegeld-scanner --list

Requires the `scanner` extra: uv sync --extra scanner
"""

import argparse
import logging
import sys
import time

import httpx2

from statiegeld.config import get_settings

logger = logging.getLogger(__name__)

# Scanners emit barcodes as a burst of key presses; anything longer than a GTIN is garbage.
MAX_BARCODE_LENGTH = 14


def list_devices() -> None:
    from evdev import InputDevice
    from evdev import list_devices as evdev_list

    devices = [InputDevice(path) for path in evdev_list()]
    if not devices:
        print("No input devices found.")
        return
    for dev in devices:
        print(f"  {dev.path}: {dev.name} ({dev.phys})")


def send_scan(client: httpx2.Client, api_url: str, barcode: str) -> None:
    try:
        response = client.post(api_url, json={"barcode": barcode})
        data = response.json()
    except (httpx2.HTTPError, ValueError) as exc:
        logger.error("%s -> request failed: %s", barcode, exc)
        return

    if response.is_success:
        logger.info("%s -> %s (+€%.2f)", barcode, data["product"], data["deposit"])
    else:
        logger.warning("%s -> HTTP %s: %s", barcode, response.status_code, data.get("detail"))


def scan_loop(device_path: str, api_url: str, api_key: str, cooldown: float) -> None:
    from evdev import InputDevice, ecodes

    digit_keys = {getattr(ecodes, f"KEY_{d}"): str(d) for d in range(10)}

    device = InputDevice(device_path)
    device.grab()  # exclusive access, prevents ghost keyboard input
    logger.info("Scanner active on %s: %s", device.path, device.name)
    logger.info("Scans will be sent to %s (cooldown %ss)", api_url, cooldown)

    barcode = ""
    last_scan_times: dict[str, float] = {}
    with httpx2.Client(headers={"X-Api-Key": api_key}, timeout=10.0) as client:
        try:
            for event in device.read_loop():
                if event.type != ecodes.EV_KEY or event.value != 1:  # key-down only
                    continue
                if event.code in digit_keys:
                    barcode = (barcode + digit_keys[event.code])[-MAX_BARCODE_LENGTH:]
                    continue
                if event.code != ecodes.KEY_ENTER or not barcode:
                    continue

                now = time.monotonic()
                if now - last_scan_times.get(barcode, float("-inf")) < cooldown:
                    logger.info("%s -> skipped (cooldown %ss)", barcode, cooldown)
                else:
                    last_scan_times[barcode] = now
                    send_scan(client, api_url, barcode)
                barcode = ""
        except KeyboardInterrupt:
            logger.info("Scanner stopped.")
        finally:
            device.ungrab()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    parser = argparse.ArgumentParser(description="USB barcode scanner service")
    parser.add_argument("--device", help="Input device path (e.g. /dev/input/event0)")
    parser.add_argument("--list", action="store_true", help="List available input devices")
    parser.add_argument("--url", help="API URL (default: API_URL setting)")
    parser.add_argument(
        "--cooldown",
        type=float,
        default=1.0,
        help="Minimum seconds between identical scans (default: 1.0)",
    )
    args = parser.parse_args()

    try:
        import evdev  # noqa: F401
    except ImportError:
        sys.exit("evdev is not installed (Linux only). Install with: uv sync --extra scanner")

    if args.list:
        list_devices()
        return
    if not args.device:
        sys.exit("Specify a device with --device, or use --list to see available devices.")

    settings = get_settings()
    scan_loop(
        args.device,
        args.url or settings.api_url,
        settings.require_api_key(),
        args.cooldown,
    )


if __name__ == "__main__":
    main()
