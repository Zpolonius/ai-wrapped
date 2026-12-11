# AI Wrapped

**Your year with AI agents, as a story you can swipe through.**

A skill for [Claude](https://claude.ai) that turns a year of working with AI agents (Claude, Claude Code,
Gemini, Antigravity, Codex) and your GitHub commits into an animated, Wrapped-style year in review.
You get a private web page, a LinkedIn carousel PDF and an MP4 video. Every number is counted by a
script from your own data, and no prompt text ever leaves your computer.

![One card in each of the five looks: midnight, receipt, blueprint, riso and newspaper](docs/looks.png)

<p align="center"><img src="docs/demo.gif" width="300" alt="Animated demo: numbers count up, bars grow, a receipt prints"></p>

<sub>All screenshots use the made-up sample data in `assets/example-data.json`.</sub>

## What you get

- **A swipe story** of 9 to 14 cards. Each card has one big number and one chart: commits per month,
  the share written by agents, lines of code, tokens, your busiest hour on a 24-hour clock, your build
  day, your stack, the skills you built, a lesson, and a receipt with your persona ("The Evening Builder").
- **Five looks**, switchable in the page: *Receipt*, *Blueprint*, *Riso*, *Newspaper* and *Midnight*, the
  near-black "Midnight Kinetic" look of [zpolonius.dk](https://zpolonius.dk) with its blue-violet gradient.
- **Animations**: numbers count up, bars grow, dots pop, the receipt prints with confetti. The story
  autoplays like a social story, pauses on tap, and turns static for people who prefer reduced motion.
- **A LinkedIn carousel**: 1080×1350 PDF per look, ready to upload as a document post.
- **A video**: MP4 in 4:5 for the feed or 9:16 for stories.

The design idea: the year is a webshop order. Each card is a line in the basket, and the last card
is the receipt.

## Install

**Claude (web, desktop, mobile).** Download [`dist/ai-wrapped.zip`](dist/ai-wrapped.zip) (click **Download raw
file** on that page), or zip the `skills/ai-wrapped` folder yourself. In Claude, go to
**Customize > Skills**, click **+**, then **Create skill > Upload a skill**, and pick the zip. Skills need
code execution to be turned on.

**Claude Code.** Copy the folder into your personal skills:

```bash
git clone https://github.com/Zpolonius/ai-wrapped.git
mkdir -p ~/.claude/skills
cp -r ai-wrapped/skills/ai-wrapped ~/.claude/skills/
```

## Use

Just ask:

> Make my AI wrapped for 2026

> Lav min AI wrapped for 2026 på dansk, den skal på LinkedIn

Claude asks one question about scope (year, sources, language, who will see it), then collects the
numbers, builds the story, checks it, and publishes it as a private page. Ask for the carousel or the
video when you want them.

## Where the numbers come from

| Source | How | What it gives |
|---|---|---|
| GitHub | `git_stats.py` on history-only clones | commits per month, hour and weekday, streak, busiest day, file types, agent-signed commits, lines added and deleted |
| Your computers | you run `local_usage.mjs` on each machine | Claude Code prompts, sessions, skills, tools, models and tokens; Codex sessions and tokens; Antigravity conversations; Gemini CLI prompts |
| Gemini app | a Google Takeout export (HTML or JSON), read by `local_usage.mjs` | prompts per month, hour and weekday |
| Chats with Claude | Claude's past-chat search | themes of the year, decks and posts made |

`local_usage.mjs` runs on macOS, Windows and Linux with Node.js 18 or newer:

```bash
node local_usage.mjs work-pc 2026
node local_usage.mjs laptop 2026 "Takeout/My Activity/Gemini Apps/MyActivity.html"
```

It writes a small JSON file with numbers only. Open it and read it before you share it.

## Privacy

- **No prompt text, code or file contents** are collected. `git_stats.py` reads commit metadata only;
  `local_usage.mjs` reads timestamps and counts, and writes no prompt text to its output file.
- **Nothing is uploaded** by the scripts. The page is private until you choose to share it.
- Before a public version, the skill walks you through a checklist: private repo names, customer names
  in project folders, internal figures. See `skills/ai-wrapped/references/privacy.md`.

## Honest numbers

- **Agent-signed commits undercount.** Many people commit the agent's work themselves. The skill asks
  for your own estimate, leads with it, and shows the signed commits as the lower bound.
- **Lines of code** leave out lock files, `node_modules`, build output, vendored, minified and generated
  files, and any single file change over 3,000 lines.
- **Tokens:** cache reads are often 90 % or more of all tokens. The story leads with the tokens your
  agents *wrote*, converted to roughly how many pages of text that is.

## Run the scripts yourself

```bash
cd skills/ai-wrapped/scripts
python3 git_stats.py ~/repos --year 2026 --tz Europe/Copenhagen --author "Your Name" --lines --out git.json
python3 build_page.py ../assets/example-data.json out/index.html
python3 check_page.py out/index.html --shots out/qa          # QA: errors, overflow, autoplay, reduced motion
python3 render_carousel.py out/index.html --out out/carousel --looks kvittering,riso
python3 render_video.py out/index.html --out out/wrapped.mp4 --format feed
```

Requirements: Python 3 with Playwright (Chromium) and Pillow, Node.js, git, and ffmpeg for video. The
render scripts install the fonts from npm on first use.

## LinkedIn Wrapped

The repo also holds a second skill, **linkedin-wrapped**, built on the same story engine and looks. It turns
your LinkedIn year into a story: posts per month, your best posting hour and weekday, the hashtags you
used most, the reactions and comments you gave, new connections, your weekly posting streak, and a receipt
with your persona. With the Analytics export it adds impressions and your posts that went furthest.

Install it the same way: download [`dist/linkedin-wrapped.zip`](dist/linkedin-wrapped.zip) and upload it in
Claude, or copy `skills/linkedin-wrapped` into `~/.claude/skills/`. Then ask:

> Make my LinkedIn wrapped for 2026

**It only uses LinkedIn's official exports, never a browser.** LinkedIn's User Agreement forbids bots and
scrapers, and the account at risk is your own. The skill asks you for two exports:

- **Data archive:** Settings & Privacy > Data privacy > Get a copy of your data. It arrives by email.
- **Analytics export (optional):** Analytics > Content, last 365 days, Export.

The script never reads your messages, and the text of the comments you wrote is not copied into the output.

## Repository layout

```
skills/ai-wrapped/
├── SKILL.md                  workflow Claude follows
├── assets/template.html      the story engine: one data file in, one page out
├── assets/example-data.json  sample data for a made-up person
├── scripts/                  counting, building, QA, carousel and video
└── references/               data sources, card catalog, tokens and lines, privacy
skills/linkedin-wrapped/      the LinkedIn version: same engine, counts LinkedIn's exports
dist/ai-wrapped.zip           the AI skill, zipped for upload in Claude
dist/linkedin-wrapped.zip     the LinkedIn skill, zipped for upload in Claude
```

## Credits

Made by [Zacharias Polonius](https://zpolonius.dk) with Claude. Inspired by the year-in-review
stories from music and commerce apps. Not affiliated with Anthropic, Spotify or Shopify.

## License

[MIT](LICENSE)
