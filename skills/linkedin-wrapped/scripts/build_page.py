#!/usr/bin/env python3
"""Fill the story template with a data file and write one self-contained HTML page.

Usage: python3 build_page.py data.json out/index.html

The data is placed in a <script type="application/json"> block and rendered by the page
with escaping, so text from the data can never run as markup or code. The script also
checks the data shape and prints warnings for things that commonly go wrong.
"""
import html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "template.html")
TYPES = {"cover", "bars", "dots", "clock", "rows", "duo", "stamps", "weeks", "receipt"}
NEEDS = {"bars": ["values"], "dots": ["total", "groups"], "clock": ["hours"], "rows": ["rows"],
         "duo": ["before", "after"], "stamps": ["items"], "weeks": ["cells"], "receipt": ["rows"], "cover": ["items"]}

def check(d):
    warn = []
    cards = d.get("cards")
    if not isinstance(cards, list) or not cards:
        return ["data has no cards"], warn
    errs = []
    for i, c in enumerate(cards, 1):
        t = c.get("type")
        if t not in TYPES:
            errs.append(f"card {i}: unknown type {t!r} (use one of {sorted(TYPES)})")
            continue
        for k in NEEDS.get(t, []):
            if k not in c:
                errs.append(f"card {i} ({t}): missing {k!r}")
        if "count" in c and not isinstance(c["count"], (int, float)):
            errs.append(f"card {i}: count must be a number")
        if isinstance(c.get("title"), str) and len(c["title"]) > 70:
            warn.append(f"card {i}: title is {len(c['title'])} characters; aim for under 60 so it fits a phone")
        if t == "rows" and len(c.get("rows", [])) > 9:
            warn.append(f"card {i}: {len(c['rows'])} rows; 8 or fewer fit a phone without scrolling")
        if t == "stamps" and len(c.get("items", [])) > 14:
            warn.append(f"card {i}: {len(c['items'])} stamps; 14 or fewer fit")
        if t == "dots" and c.get("total", 0) > 1500:
            warn.append(f"card {i}: {c['total']} dots; above ~1500 the dots get too small, consider dots per 10")
    if cards[0].get("type") != "cover":
        warn.append("first card is not a cover")
    if cards[-1].get("type") != "receipt":
        warn.append("last card is not a receipt")
    return errs, warn

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as fh:
        d = json.load(fh)
    errs, warn = check(d)
    for w in warn:
        print("warning:", w)
    if errs:
        for e in errs:
            print("error:", e)
        sys.exit(1)
    tpl = open(TEMPLATE, encoding="utf-8").read()
    data = json.dumps(d, ensure_ascii=False)
    # Inside a <script> block only "</" and "<!--" can break out; escape both.
    data = data.replace("</", "<\\/").replace("<!--", "<\\!--")
    lang = re.sub(r"[^A-Za-z-]", "", str(d.get("lang", "en")))[:12] or "en"
    title = html.escape(str(d.get("title", "AI Wrapped")))[:80]
    out = tpl.replace("__LANG__", lang).replace("__TITLE__", title).replace("__DATA__", data)
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])), exist_ok=True)
    with open(sys.argv[2], "w", encoding="utf-8") as fh:
        fh.write(out)
    print(f"Wrote {sys.argv[2]} with {len(d['cards'])} cards.")

if __name__ == "__main__":
    main()
