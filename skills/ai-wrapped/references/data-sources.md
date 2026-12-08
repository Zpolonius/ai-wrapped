# Where the numbers come from

Collect from every source that is available, count in code, and never estimate a number in prose.
Each source below says what it gives, how to get it, and what stays private.

## 1. GitHub commits (usually the backbone)

- List the person's repos (a repo-listing tool if present, else `gh repo list OWNER --limit 200`).
  Pick the ones pushed to in the year.
- Clone history only, no file contents, one at a time: `git clone --bare --filter=blob:none URL DIR/NAME.git`.
  Private repos may need access first (an add-repo tool, or the person's own token). If a repo can't be
  reached, say so on the projects card instead of silently leaving it out.
- Run `scripts/git_stats.py DIR --year YYYY --tz Area/City --author "Name" --author email` . The author
  filter keeps colleagues' commits out of shared repos; check `skipped_other_authors` in the output.
- Gives: commits, by month, hour, weekday, busiest day, streak, active days, file types, top repos,
  and commits an agent signed (Claude, Gemini/Antigravity, Copilot, Codex, Cursor).
- The AI share is a lower bound: an agent only counts when it signed the commit. Say so on the card.

## 2. Chats with Claude (claude.ai)

- Past-chat tools (`recent_chats` with `before`/`after` windows of a month each, `conversation_search`
  for topics) give titles, dates and summaries. Windows that return the maximum (20) are incomplete:
  split them or write "about" / "at least".
- Good for: themes of the year (count titles per theme), the most used skill, decks or posts made.
- Memory files and the person's own logbooks give stated facts (time saved, lessons) to quote.

## 3. Local agents on the person's computers: `scripts/local_usage.mjs`

The person runs it on each computer; it writes `ai-usage-MACHINE-YEAR.json` with numbers only.

```
node local_usage.mjs work-pc 2026
node local_usage.mjs laptop 2026 "Takeout/My Activity/Gemini Apps/MyActivity.html"
```

macOS: run in Terminal from the folder the file is in (`cd ~/Downloads`). Windows: PowerShell
(`cd $HOME\Downloads`). Needs Node.js 18+ (nodejs.org, LTS) - the native Claude Code installer does
not always bring Node.

| Tool | Where it reads | What it counts |
|---|---|---|
| Claude Code | `~/.claude/history.jsonl`, `~/.claude/projects/**/*.jsonl` | prompts, sessions, days, streak, hours, slash commands, skills, tools, MCP servers, models, tokens, subagents, interruptions |
| Codex | `~/.codex/sessions`, `archived_sessions` | sessions per month |
| Antigravity | `~/.gemini/antigravity`, `antigravity-ide`, `antigravity-cli` | conversations per month (files are binary; never opened) |
| Gemini CLI | `~/.gemini/tmp/*/logs.json` | prompts per month |
| Gemini app | Google Takeout file given as 3rd argument | prompts per month, hour, weekday, active days |

Project folder names can reveal customers; tell the person to read the file before sending it.
If a computer is connected through a device bridge with a shell, run the script there instead.

## 4. The Gemini app (Google Takeout)

Conversations live in Google's account, not on the computer:
1. takeout.google.com, Deselect all.
2. Tick My Activity, click "All activity data included", Deselect all, tick only Gemini Apps, OK.
3. Keep the format Takeout offers: the script reads both HTML and JSON (HTML is often the only
   choice). Dates in the HTML are in the account's language; English, Danish, German, French and
   numeric formats are handled, and the script reports if it could not read a date for every activity.
4. Create export, wait for the email, unzip. File: `Takeout/My Activity/Gemini Apps/MyActivity.html`
   (or `.json`; folder names can be in the account's language). Dragging the file into the terminal
   window pastes its full path.
If "Keep activity" was off in Gemini, there is nothing to export. Prefer that the person runs
`local_usage.mjs` on the file, so prompt text never leaves their computer.

## 5. Other chat exports

ChatGPT (Settings > Data controls > Export) and claude.ai (Settings > Privacy > Export data) send a
zip with `conversations.json`. Count messages by `create_time` / `created_at` in code; never quote
them without asking.
