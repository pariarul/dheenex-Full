"""
Makes intern ID cards (Logo-Blue design) from interns.csv.

  interns.csv            name,photo            (photo = file name inside intern-photos/, or empty for a blank photo box)
  python make_intern_cards.py

Writes intern-cards/<Name>-Front.png for each intern and one shared intern-cards/Intern-Back.png.
Cards are 54 x 86 mm at 600 dpi.
"""
import csv
import pathlib
import re
import urllib.parse

from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "intern-cards"
OUT.mkdir(exist_ok=True)
PAGE = (HERE / "id-card.html").as_uri()

rows = list(csv.DictReader(open(HERE / "interns.csv", encoding="utf-8-sig")))
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True, args=["--allow-file-access-from-files"])
    page = browser.new_page(viewport={"width": 638, "height": 1012}, device_scale_factor=2)

    def shot(query, key, path):
        page.goto(f"{PAGE}?{urllib.parse.urlencode(query)}#{key}")
        page.reload()
        page.wait_for_selector("body[data-ready='1']")
        page.evaluate("document.fonts.ready")
        page.wait_for_timeout(300)
        page.screenshot(path=str(path))

    for r in rows:
        name = (r.get("name") or "").strip()
        if not name:
            continue
        photo = (r.get("photo") or "").strip()
        query = {"name": name.upper(), "photo": f"intern-photos/{photo}" if photo else "none"}
        safe = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-") or "Intern"
        shot(query, "b4i", OUT / f"{safe}-Front.png")
        print("wrote", f"{safe}-Front.png")
    shot({}, "b4b", OUT / "Intern-Back.png")
    print("wrote Intern-Back.png")
    browser.close()
