"""
Records promo.html into an MP4 (1080x1920, 30 fps) using the installed Google Chrome and ffmpeg.

  python render.py                 -> promo.mp4 (30 s)
  python render.py --stills 2 9 15 -> PNG stills at those seconds (for checking the design)
"""
import argparse
import pathlib
import shutil
import subprocess
import tempfile

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
PAGE = (HERE / "promo.html").as_uri()
W, H, FPS, SECONDS = 1080, 1920, 30, 30


def open_page(p):
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
    page.goto(PAGE, wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(500)
    return browser, page


def stills(times):
    with sync_playwright() as p:
        browser, page = open_page(p)
        for t in times:
            page.evaluate(f"seek({t})")
            out = HERE / f"still-{t:05.1f}s.png"
            page.screenshot(path=str(out))
            print("wrote", out.name)
        browser.close()


def video():
    frames = pathlib.Path(tempfile.mkdtemp(prefix="dheenex-frames-"))
    try:
        with sync_playwright() as p:
            browser, page = open_page(p)
            total = FPS * SECONDS
            for i in range(total):
                page.evaluate(f"seek({i / FPS})")
                page.screenshot(path=str(frames / f"{i:04d}.jpg"), type="jpeg", quality=92)
                if i % 150 == 0:
                    print(f"frame {i}/{total}", flush=True)
            browser.close()
        out = HERE / "DheeneX-Web-Development-30s.mp4"
        cmd = [
            imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
            "-framerate", str(FPS), "-i", str(frames / "%04d.jpg"),
            "-vf", "scale=in_range=pc:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-color_range", "tv", "-movflags", "+faststart",
            str(out),
        ]
        subprocess.run(cmd, check=True)
        print("wrote", out.name, f"{out.stat().st_size / 1e6:.1f} MB")
    finally:
        shutil.rmtree(frames, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stills", nargs="*", type=float)
    args = ap.parse_args()
    if args.stills:
        stills(args.stills)
    else:
        video()
