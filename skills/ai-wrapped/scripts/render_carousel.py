#!/usr/bin/env python3
"""Render a built story page as LinkedIn carousel PDFs (and PNG slides), 1080x1350 per slide.

Usage: python3 render_carousel.py out/index.html --out out/carousel [--looks kvittering,riso] [--overrides overrides.json]

overrides.json is an optional list of [card_index, css_selector, text] that changes text only
in the export, e.g. [[0, "p", "A year with AI agents, told in numbers."]] to drop "tap to pause".
Upload the PDF to LinkedIn as a document post.
"""
import argparse, json, os
from playwright.sync_api import sync_playwright
from PIL import Image
from _common import LOOKS, EXPORT_CSS, font_css, card_overflows, apply_overrides

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html"); ap.add_argument("--out", default="carousel")
    ap.add_argument("--looks", default="kvittering"); ap.add_argument("--overrides")
    a = ap.parse_args()
    ov = json.load(open(a.overrides, encoding="utf-8")) if a.overrides else []
    css = font_css() + EXPORT_CSS + "*,*::before,*::after{transition:none!important;animation-duration:0s!important;animation-delay:0s!important}.confetti{display:none}"
    url = "file://" + os.path.abspath(a.html)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for look in a.looks.split(","):
            if look not in LOOKS:
                print("skip unknown look", look); continue
            pg = b.new_page(viewport={"width": 600, "height": 750}, device_scale_factor=1.8)
            errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"{url}#{look}"); pg.add_style_tag(content=css)
            pg.evaluate("document.getElementById('pp').click()")
            apply_overrides(pg, ov)
            pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(600)
            n = pg.evaluate("document.querySelectorAll('.card').length")
            d = os.path.join(a.out, look); os.makedirs(d, exist_ok=True); files, over = [], []
            for i in range(n):
                pg.evaluate(f"(()=>{{const t=document.getElementById('track'),c=document.querySelectorAll('.card');t.scrollLeft=c[{i}].offsetLeft;c.forEach(x=>x.classList.add('on'))}})()")
                # count-ups run on animation frames; wait, then pin the final numbers
                pg.wait_for_timeout(1700)
                pg.evaluate(f"document.querySelectorAll('.card')[{i}].querySelectorAll('[data-to]').forEach(e=>e.textContent=(e.dataset.pre||'')+Number(e.dataset.to).toLocaleString(((()=>{{try{{return JSON.parse(document.getElementById('wrapped-data').textContent).locale}}catch(e){{return ''}}}})()||document.documentElement.lang))+(e.dataset.suf||''))")
                pg.wait_for_timeout(100)
                if card_overflows(pg, i): over.append(i + 1)
                f = os.path.join(d, f"slide-{i+1:02d}.png"); pg.screenshot(path=f); files.append(f)
            ims = [Image.open(f).convert("RGB").resize((1080, 1350), Image.LANCZOS) for f in files]
            pdf = os.path.join(a.out, f"wrapped-{look}.pdf")
            ims[0].save(pdf, save_all=True, append_images=ims[1:], resolution=144)
            print(f"{look}: {n} slides -> {pdf}" + (f"; content cut off on slides {over}" if over else "") + (f"; errors {errs}" if errs else ""))
            pg.close()
        b.close()

if __name__ == "__main__":
    main()
