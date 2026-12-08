"""Shared helpers for the render and check scripts: local fonts and the export stylesheet."""
import os, shutil, subprocess

FONT_CACHE = os.path.expanduser("~/.cache/ai-wrapped-fonts")
FACES = [("Sofia Sans Condensed", "sofia-sans-condensed", [700, 800]), ("Instrument Sans", "instrument-sans", [400, 600]),
         ("IBM Plex Mono", "ibm-plex-mono", [700]), ("IBM Plex Sans", "ibm-plex-sans", [400, 600]),
         ("Archivo Black", "archivo-black", [400]), ("Space Grotesk", "space-grotesk", [400, 600]),
         ("Source Serif 4", "source-serif-4", [700]), ("Inter", "inter", [400, 600, 800])]
LOOKS = ["kvittering", "blueprint", "riso", "avis", "midnight"]

def font_css():
    """Install the fonts from npm once (Google Fonts are often blocked in sandboxes) and return @font-face rules."""
    base = os.path.join(FONT_CACHE, "node_modules", "@fontsource")
    if not os.path.isdir(os.path.join(base, "inter")) and shutil.which("npm"):
        os.makedirs(FONT_CACHE, exist_ok=True)
        subprocess.run(["npm", "init", "-y"], cwd=FONT_CACHE, capture_output=True)
        subprocess.run(["npm", "i", "--silent"] + [f"@fontsource/{d}" for _, d, _ in FACES], cwd=FONT_CACHE, capture_output=True)
    css = ""
    for name, d, weights in FACES:
        for w in weights:
            f = os.path.join(base, d, "files", f"{d}-latin-{w}-normal.woff2")
            if os.path.exists(f):
                css += f"@font-face{{font-family:'{name}';font-weight:{w};src:url('file://{f}') format('woff2')}}\n"
    if not css:
        print("warning: fonts not available locally; the page falls back to Google Fonts or system fonts")
    return css

# Turns the swipe story into fixed 4:5 frames: no controls, square corners, each card fills the frame.
EXPORT_CSS = """.looks,.bars,.nav{display:none!important}
.app{max-width:none!important;grid-template-rows:minmax(0,1fr)!important}
.track{overflow:hidden!important;scroll-behavior:auto!important}
.card{margin:0!important;border-radius:0!important;overflow:hidden!important;padding:34px 34px 28px!important}"""

def card_overflows(page, i):
    return page.evaluate(f"""(()=>{{const c=document.querySelectorAll('.card')[{i}];const b=c.getBoundingClientRect().bottom+1;
      return [...c.children].filter(ch=>!ch.classList.contains('confetti')).some(ch=>ch.getBoundingClientRect().bottom>b)}})()""")

def apply_overrides(page, overrides):
    """overrides: list of [card_index, field, text] to change text only in the export (e.g. remove 'tap to pause')."""
    for i, sel, text in overrides or []:
        page.evaluate("([i,sel,t])=>{const c=document.querySelectorAll('.card')[i];const el=c&&c.querySelector(sel);if(el)el.textContent=t}", [i, sel, text])
