#!/usr/bin/env python3
"""QA for a built story page: script errors, cards that overflow, sideways scroll,
navigation, autoplay, pause, reduced motion, and that every count-up lands on its number.
Saves one screenshot per card and look plus a contact sheet to look at.

Usage: python3 check_page.py out/index.html [--shots out/qa] [--looks kvittering,riso]
Exit code 1 if a hard problem is found.
"""
import argparse, os, sys
from playwright.sync_api import sync_playwright
from _common import LOOKS, font_css

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--shots", default="qa")
    ap.add_argument("--looks", default=",".join(LOOKS))
    a = ap.parse_args()
    url = "file://" + os.path.abspath(a.html)
    os.makedirs(a.shots, exist_ok=True)
    problems, notes, shots = [], [], []
    css = font_css()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h, name in [(390, 844, "phone"), (1280, 800, "desktop")]:
            pg = b.new_page(viewport={"width": w, "height": h})
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url + "#kvittering")
            pg.add_style_tag(content=css)
            pg.wait_for_timeout(400)
            n = pg.evaluate("document.querySelectorAll('.card').length")
            if name == "phone":
                pg.wait_for_timeout(int(pg.evaluate("((()=>{try{return JSON.parse(document.getElementById('wrapped-data').textContent).seconds}catch(e){return 0}})()||7)")*1000) + 900)
                if pg.evaluate("document.getElementById('pos').textContent").split("/")[0].strip() != "2":
                    problems.append("autoplay did not move to card 2")
                pg.click("#pp")
                w1 = pg.evaluate("document.querySelectorAll('#bars b')[1].style.width"); pg.wait_for_timeout(1200)
                if w1 != pg.evaluate("document.querySelectorAll('#bars b')[1].style.width"):
                    problems.append("pause did not stop the progress bar")
            else:
                pg.click("#pp")
            for look in [l for l in a.looks.split(",") if l] if name == "phone" else ["kvittering"]:
                pg.click(f"#looks button[data-l={look}]")
                for i in range(n):
                    pg.evaluate(f"document.querySelectorAll('.card')[{i}].scrollIntoView({{inline:'start',behavior:'auto'}})")
                    pg.wait_for_timeout(2700)
                    over = pg.evaluate(f"(()=>{{const c=document.querySelectorAll('.card')[{i}];return c.scrollHeight>c.clientHeight+2}})()")
                    if over:
                        notes.append(f"{name}/{look}: card {i+1} needs scrolling inside the card")
                    wide = pg.evaluate(f"(()=>{{const c=document.querySelectorAll('.card')[{i}];return [...c.querySelectorAll('.big,h1,h2,.rows span,.lbl span')].filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent.slice(0,30))}})()")
                    if wide:
                        problems.append(f"{name}/{look}: card {i+1} text wider than its box: {wide}")
                    f = os.path.join(a.shots, f"{name}-{look}-{i+1:02d}.jpg")
                    pg.screenshot(path=f, type="jpeg", quality=80); shots.append(f)
            bad = pg.evaluate("[...document.querySelectorAll('[data-to]')].filter(e=>{const t=(e.dataset.pre||'')+Number(e.dataset.to).toLocaleString(((()=>{try{return JSON.parse(document.getElementById('wrapped-data').textContent).locale}catch(e){return ''}})()||document.documentElement.lang))+(e.dataset.suf||'');return e.textContent!==t}).map(e=>e.textContent)")
            if bad:
                problems.append(f"{name}: count-ups did not land: {bad}")
            if pg.evaluate("document.documentElement.scrollWidth>innerWidth"):
                problems.append(f"{name}: page scrolls sideways")
            pg.keyboard.press("ArrowLeft"); pg.wait_for_timeout(700)
            if errs:
                problems.append(f"{name}: script errors {errs}")
            pg.close()
        ctx = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
        q = ctx.new_page(); q.goto(url); q.wait_for_timeout(8000)
        if q.evaluate("document.getElementById('pos').textContent").split("/")[0].strip() != "1":
            problems.append("reduced motion: autoplay should be off")
        if q.evaluate("getComputedStyle(document.querySelector('.card.on>.line')).opacity") != "1":
            problems.append("reduced motion: content not visible")
        b.close()
    try:
        from PIL import Image
        ph = [s for s in shots if "/phone-" in s]
        if ph:
            cols = 8; tw, th = 156, 338
            sheet = Image.new("RGB", (cols * tw, ((len(ph) + cols - 1) // cols) * th), "white")
            for k, s in enumerate(ph):
                sheet.paste(Image.open(s).resize((tw, th)), ((k % cols) * tw, (k // cols) * th))
            sheet.save(os.path.join(a.shots, "contact-sheet.jpg"), quality=85)
            print("contact sheet:", os.path.join(a.shots, "contact-sheet.jpg"))
    except ImportError:
        pass
    for x in notes:
        print("note:", x)
    for x in problems:
        print("PROBLEM:", x)
    print("OK" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)

if __name__ == "__main__":
    main()
