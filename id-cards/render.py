"""Renders every ID card design to a print-quality PNG (1276 x 2024 px = 54 x 86 mm at 600 dpi)."""
import pathlib
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
NAMES = {
    "v1": "DheeneX-ID-Card-1-White-Classic",
    "v2": "DheeneX-ID-Card-2-Navy-Gold",
    "v3": "DheeneX-ID-Card-3-Gradient",
    "v4": "DheeneX-ID-Card-4-Side-Stripe",
    "v5": "DheeneX-ID-Card-5-Black-Premium",
    "back": "DheeneX-ID-Card-Back",
}

with sync_playwright() as p:
    # file:// pages can't fetch() other files in Chrome unless this is allowed
    browser = p.chromium.launch(channel="chrome", headless=True, args=["--allow-file-access-from-files"])
    page = browser.new_page(viewport={"width": 638, "height": 1012}, device_scale_factor=2)
    for key, name in NAMES.items():
        page.goto((HERE / "id-card.html").as_uri() + "#" + key)
        page.reload()
        page.wait_for_selector("body[data-ready='1']")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(400)
        page.screenshot(path=str(HERE / f"{name}.png"))
        print("wrote", name)
    browser.close()
