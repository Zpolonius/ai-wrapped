---
name: linkedin-wrapped
description: Build a Spotify/Shopify-Wrapped-style year-in-review of someone's own LinkedIn year - posts, impressions, best posting hour and weekday, top posts, hashtags, followers, comments and reactions given, new connections, top fan - as an animated swipe story with five looks, plus a LinkedIn carousel PDF and an MP4 video, from LinkedIn's official exports. Use whenever someone asks for a "LinkedIn wrapped", a LinkedIn year in review or "årsopsummering", stats on their own LinkedIn posts or profile, or wants to post a recap of their LinkedIn year, even if they don't say "wrapped".
---

# LinkedIn Wrapped

Turns a person's LinkedIn year into a story they can swipe through, share as a private page,
post as a carousel, or export as video. Every number is counted by a script from LinkedIn's own
exports. Same story engine and five looks (receipt, blueprint, riso, newspaper, midnight) as the ai-wrapped skill, so the two can sit side by side.

## Data comes from LinkedIn's exports, not from reading LinkedIn in a browser

LinkedIn's User Agreement (section 8.2) forbids software, bots and browser extensions that scrape
or automate activity on the site, and LinkedIn restricts accounts it catches. A browser agent
scrolling someone's activity feed or analytics pages is exactly that, and the person's own,
professional account is what's at risk. So:

- Get the numbers from the two official exports below. They hold everything the story needs.
- A browser may at most **open** the export pages for the person (the links below) so they can
  click Export or Request archive themselves. Don't read, scroll, click or collect anything on
  LinkedIn with a browser tool, and never like, comment, post or message.
- If the person asks for browser scraping anyway, explain the account risk in two sentences and
  offer the exports; it's their account, so if they still want it, they do it themselves.

## Workflow

1. **One question for scope** (skip what's known): year, language of the story (da or en),
   the person's name for the cover, and who will see it. Audience decides what may be shown.
2. **Ask for the two exports** - start this first, the archive can take up to a day:
   - **Data archive:** Settings & Privacy > Data privacy > Get a copy of your data
     (https://www.linkedin.com/mypreferences/d/download-my-data). Pick "Want something in
     particular?" and tick Posts (Shares), Comments, Reactions, Connections, Invitations.
     Arrives by email as a zip.
   - **Analytics export:** https://www.linkedin.com/analytics/creator/content/ , set the period to
     the past 365 days, Export (.xlsx). Optionally the same from the Audience tab for followers.
   Either one alone still makes a story; both make the full one. Details and what each file
   holds: `references/linkedin-exports.md`.
3. **Count:** `python3 scripts/linkedin_stats.py --archive <zip or folder> --analytics <xlsx ...>
   --year YYYY --tz Area/City --out linkedin.json`. It never reads messages, and the text of
   comments the person wrote is not copied into the output.
4. **Draft the cards:** `python3 scripts/draft_cards.py linkedin.json data.json --lang da --name "Name"`.
   It only makes cards that have data. Then read `data.json` and rewrite each title so it states
   this person's real finding (e.g. "Kunden smutter..." went furthest because it was a strong
   first line, not "Top posts"). Card types and fields: `references/card-catalog.md`. Choose a
   persona for the receipt from the strongest pattern you see.
5. **Build and check:** `python3 scripts/build_page.py data.json out/index.html` and
   `python3 scripts/check_page.py out/index.html --shots out/qa`; look at
   `out/qa/contact-sheet.jpg`, fix what it reports, rebuild. Publish the page as an artifact if
   the session can, otherwise send the HTML file.
6. **Privacy pass** with `references/privacy.md` before anything public.
7. **Exports on request:** `scripts/render_carousel.py` (LinkedIn document post, 1080x1350 PDF) and
   `scripts/render_video.py` (MP4, feed 4:5 or story 9:16; probe a few frames first with `--probe`).
   Use `--overrides` to swap "tap to pause" on the cover for a plain intro in exports.

## The top-fan card

`draft_cards.py` adds a surprise card when the person's comments name people in their network: the
connection they named most is hidden behind a shaking "?" and revealed with confetti (`"reveal": true`),
with the top 5 underneath. It counts connections whose full name opens (or appears early in) a comment,
so it measures who the person cheers on most, not who cheers on them. LinkedIn exports nothing about
who reacted to or commented on the person's own posts, so that direction can't be counted; say so if
asked, and don't offer to read it through a browser.

These are real names in what may become a public post. Ask before publishing them, and suggest the
person gives the people named a heads-up.

## Reading the numbers right

- Impressions in the Analytics export cover only the period chosen there (365 days at most);
  LinkedIn keeps per-post numbers for about 1,000 days but demographics for only 180.
- Comments.csv and Reactions.csv hold what the person **gave** on others' posts, not what their
  posts received. Engagement received comes from Analytics. Say "given" on those cards.
- Archive timestamps are UTC; the script converts them to the person's time zone, so the
  best-hour card is in their local time.
- Top posts are matched to the person's own first line (hook) through the post id in the URL.
  The hook is their own public text; still ask before using it in a public version.

## Requirements

Python 3 with openpyxl, Playwright (Chromium) and Pillow; Node.js/npm for the fonts; ffmpeg for
video. The render scripts install the fonts from npm into `~/.cache/ai-wrapped-fonts` on first use.

## Finishing

Report what was counted, which export was missing or short (e.g. Analytics covering fewer days
than the year), what the checks found, and offer the carousel or video.
