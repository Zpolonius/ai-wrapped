# Before anything is shared

A Wrapped is made to be posted. Go through this list with the person before a public version
(LinkedIn, a shared link) and offer a cut version with the flagged cards removed or reworded.

Flag, don't silently drop:
- Private repo names, customer or client names, product codenames.
- Internal tools, team names, cost or savings figures, headcount.
- Project folder names from `local_usage.mjs` (often contain customer names).
- Quotes from prompts or chats: only ever with the person's explicit yes.
- Colleagues' names, and anything about the person's family or health.

Never collect:
- Prompt or chat text into the data file. Only counts, dates and names of tools.
- Tokens, keys or the content of any file in the repos (`git_stats.py` reads commit metadata only).

Things to say plainly on the cards:
- AI-signed commits are a lower bound.
- Chat counts from past-chat search are "about" or "at least" when a window was capped.
- Repos you could not read (e.g. moved to an organisation) are missing from the totals.

Third-party "wrapped" tools often upload counts and quotes to their own server and publish the
story at a public link. This skill keeps everything local until the person chooses to publish.
