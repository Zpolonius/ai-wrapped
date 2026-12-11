#!/usr/bin/env python3
"""Film the animated story as an MP4 (1080x1350 for the LinkedIn feed, or 1080x1920 for stories).

A browser can't screenshot fast enough for smooth real-time video, so the page runs slowed down
(CSS animations via the DevTools protocol, JS timers via a patched clock) and one frame is taken
per 1/30 s of page time. Each card becomes one encoded scene; scenes are joined without re-encoding.

Usage: python3 render_video.py out/index.html --out out/video.mp4 [--look kvittering]
       [--format feed|story] [--seconds 4.5] [--cards 1,2,3] [--probe] [--overrides overrides.json]

--probe saves 4 frames per card (0.3 s, 0.8 s, 1.5 s, 3 s) to look at before a full render.
A full render takes about 7 s of real time per second of video.
"""
import argparse, asyncio, json, os, shutil, subprocess, time
from playwright.async_api import async_playwright
from _common import EXPORT_CSS, font_css

RATE, FPS = 0.15, 30

async def run(a):
    css = font_css() + EXPORT_CSS
    w, h = (600, 750) if a.format == "feed" else (600, 1067)
    out_w, out_h = (1080, 1350) if a.format == "feed" else (1080, 1920)
    work = a.out + ".work"; os.makedirs(work, exist_ok=True)
    init = f"""(()=>{{const r={RATE},o=performance.now.bind(performance),b=o();performance.now=()=>b+(o()-b)*r;
      const raf=window.requestAnimationFrame.bind(window);window.requestAnimationFrame=cb=>raf(()=>cb(performance.now()));}})()"""
    ov = json.load(open(a.overrides, encoding="utf-8")) if a.overrides else []
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": w, "height": h}, device_scale_factor=out_w / w)
        await pg.add_init_script(init)
        await pg.goto("file://" + os.path.abspath(a.html) + "#" + a.look)
        await pg.add_style_tag(content=css)
        await pg.evaluate("document.getElementById('pp').click()")
        for i, sel, text in ov:
            await pg.evaluate("([i,sel,t])=>{const c=document.querySelectorAll('.card')[i];const el=c&&c.querySelector(sel);if(el)el.textContent=t}", [i, sel, text])
        await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(500)
        cdp = await pg.context.new_cdp_session(pg)
        await cdp.send("Animation.enable"); await cdp.send("Animation.setPlaybackRate", {"playbackRate": RATE})
        n = await pg.evaluate("document.querySelectorAll('.card').length")
        cards = [int(x) - 1 for x in a.cards.split(",")] if a.cards else list(range(n))
        scenes = []
        for i in cards:
            hold = a.seconds + (2 if i == n - 1 else 0) - (0.5 if i == 0 else 0)
            d = os.path.join(work, f"frames{i:02d}"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
            # park on a neighbour so the target card re-enters and its animations replay
            await pg.evaluate(f"(()=>{{const t=document.getElementById('track'),c=document.querySelectorAll('.card');t.scrollLeft=c[{(i+1)%n}].offsetLeft}})()")
            await pg.wait_for_timeout(600)
            await pg.evaluate(f"(()=>{{const t=document.getElementById('track'),c=document.querySelectorAll('.card');c[{i}].classList.remove('on');t.scrollLeft=c[{i}].offsetLeft}})()")
            frames = int(hold * FPS); step = 1 / FPS / RATE; t0 = time.perf_counter(); late = 0
            keep = {int(FPS * x) for x in (0.3, 0.8, 1.5, 3.0)} if a.probe else None
            for k in range(frames):
                due = t0 + k * step; now = time.perf_counter()
                if now < due: await asyncio.sleep(due - now)
                elif now - due > step: late += 1
                if keep is not None and k not in keep: continue
                await pg.screenshot(path=f"{d}/f{k:04d}.jpg", type="jpeg", quality=92)
            print(f"card {i+1}: {frames} frames" + (f", {late} late" if late else ""), flush=True)
            if a.probe: continue
            tmp = os.path.join(work, f"scene{i:02d}.tmp.mp4"); final = os.path.join(work, f"scene{i:02d}.mp4")
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{d}/f%04d.jpg",
                                "-vf", f"scale={out_w}:{out_h}:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "18",
                                "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp])
            if r.returncode == 0:
                os.replace(tmp, final); scenes.append(final)
        await b.close()
    if a.probe:
        print("probe frames in", work); return
    lst = os.path.join(work, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(s)}'\n" for s in scenes)
    tmp = a.out + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, a.out)
    print("video:", a.out)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html"); ap.add_argument("--out", default="wrapped.mp4"); ap.add_argument("--look", default="kvittering")
    ap.add_argument("--format", choices=["feed", "story"], default="feed"); ap.add_argument("--seconds", type=float, default=4.5)
    ap.add_argument("--cards"); ap.add_argument("--probe", action="store_true"); ap.add_argument("--overrides")
    asyncio.run(run(ap.parse_args()))

if __name__ == "__main__":
    main()
