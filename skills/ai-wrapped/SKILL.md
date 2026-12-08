---
name: ai-wrapped
description: Build a Spotify/Shopify-Wrapped-style year-in-review of someone's own AI use - Claude, Claude Code, Gemini, Antigravity, Codex, GitHub commits, lines of code and tokens - as an animated swipe story with four looks, plus a LinkedIn carousel PDF and an MP4 video. Use whenever someone asks for an "AI wrapped", "year in review" or "årsopsummering" of how they used AI or coding agents, wants stats on their Claude or Gemini use, token usage or lines of code written with agents, or wants to post their AI year on LinkedIn, even if they don't say "wrapped".
---

# AI Wrapped

Turns a person's year with AI agents into a story they can swipe through, share as a private
page, post as a LinkedIn carousel, or export as video. Every number is counted by a script from
real data; nothing is estimated in prose and no prompt text leaves the person's machines.

The idea behind the design: the year is a webshop order. Each card is one line in the basket,
one big number with one picture, and the last card is the receipt with a persona.

## Workflow

1. **Agree on scope in one question** (skip what the person already said): which year, which
   sources (GitHub, chats with Claude, Claude Code / Gemini on their computers), the language of
   the story, and who will see it (only them, colleagues, LinkedIn). The audience decides what may
   go on the cards, so ask it up front.
2. **Collect the numbers.** Follow `references/data-sources.md`. Start the slow parts first:
   give the person `scripts/local_usage.mjs` with the command for their OS and, if they use the
   Gemini app, the Takeout steps; then do GitHub (`scripts/git_stats.py`, with `--lines` and full
   clones for lines of code) and chats while they run it. Tokens and lines have traps (cache reads,
   generated files): read `references/tokens-and-lines.md` before making those cards.
   Don't wait for their files to build a first draft; add a card when they arrive.
3. **Write the data file.** Copy `assets/example-data.json`, keep its structure, and fill it in the
   person's language and number locale. `references/card-catalog.md` lists every card type and field.
   Pick 9-12 cards from what the data actually shows - the finding, not the topic, is the title.
   A good spine: cover, volume over the year (bars; say what the peak is, e.g. "most in March and October", not a slogan like "March was the year"), share done by agents (dots), lines of code
   (bars per month), output tokens with a pages-written comparison, time of day
   (clock), weekday or projects (rows), stack (rows), an effect they told you about (duo),
   skills they built (stamps), a lesson (weeks + quote), receipt with a persona drawn from the
   strongest pattern (e.g. "The Evening Builder" when most work is after 18:00).
4. **Build and check.** `python3 scripts/build_page.py data.json out/index.html`, then
   `python3 scripts/check_page.py out/index.html --shots out/qa` and look at
   `out/qa/contact-sheet.jpg`. Fix what it reports (usually a card with too much content: shorten
   text or cut rows) and rebuild. Then publish the page as an artifact if the session can, otherwise
   send the HTML file.
5. **Privacy pass** before anything public: go through `references/privacy.md` with the person and
   offer a cut version.
6. **Exports on request:**
   - LinkedIn carousel: `python3 scripts/render_carousel.py out/index.html --out out/carousel --looks kvittering,riso`
     gives a 1080x1350 PDF per look. Upload it to LinkedIn as a document post.
   - Video: first `python3 scripts/render_video.py out/index.html --probe --cards 2,3,10` and look at
     the frames, then the full render `--out out/wrapped.mp4 [--format story] [--look riso]`. It takes
     about 7 s of real time per second of video; run it in the foreground with a long timeout, or in
     batches with `--cards`.
   - Both accept `--overrides overrides.json` (`[[card_index, "p", "new text"]]`) to swap texts that
     only make sense in the live page, like "tap to pause", for the export.

## The AI share: ask, don't just count

Agent signatures undercount badly: many people commit the agent's work themselves. Before making
the "share written by agents" card, ask the person for their own estimate. If theirs is higher, lead
with it, marked as their estimate, and show the signed commits as the lower bound beneath (dots in
three groups: agent-signed, agent-written but committed by the person, written by the person).

## The looks

`kvittering` (receipt: lime, coral, ink), `blueprint` (blue drawing grid, mono type), `riso`
(pink, blue, yellow with halftone), `avis` (newspaper: black, white, red, serif) and `midnight`
(the Midnight Kinetic design of zpolonius.dk: near-black, Inter, blue and green marks, a blue-violet gradient
card and a folded-paper card). The viewer switches at the top; the choice is remembered and can be
linked with `#midnight` etc. Every card uses tone `A`-`D`, so a card looks right in every look
without per-look work. Set `look` in the data for the default.

## Requirements

Python 3 with Playwright (Chromium) and Pillow, Node.js for fonts and `local_usage.mjs`, ffmpeg for
video, git. The render scripts install the eight fonts from npm into `~/.cache/ai-wrapped-fonts`
on first use, because Google Fonts is often blocked in sandboxes.

## Finishing

Report what was counted and what is missing (repos without access, capped chat windows, machines
not yet counted) and say on the cards where a number is a lower bound. Tell the person which
checks ran (script errors, overflow per card and look, autoplay, pause, reduced motion, count-ups)
and what they found.
