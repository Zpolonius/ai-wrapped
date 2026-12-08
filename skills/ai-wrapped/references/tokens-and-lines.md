# Tokens and lines of code

Two numbers people love in a Wrapped, and both are easy to get wrong. Count them in code, label
estimates "about", and say what is left out.

## Lines of code (`git_stats.py --lines`)

Needs full clones (`git clone --bare URL`, no `--filter`); the script warns if a clone is blob-less.
Output under `lines`: added, deleted, net, `added_in_ai_marked_commits` and its share, per month,
per file type, the biggest single commit, and how many huge file changes were skipped.

- Left out on purpose: lock files, `node_modules`, `vendor`, `dist`/`build`, minified, source maps,
  generated code (`.g.dart`, `_pb2.py`...), SVG, binaries, and any single file change above
  `--max-file-lines` (default 3000). Say so in the card's `src`.
- "Added" includes docs, JSON and HTML; show the file-type split if code vs. content matters.
- The AI share of lines is a lower bound for the same reason as commits: only signed commits count.
- Good cards: big = lines added; `bars` per month; text = share in AI-signed commits; `text2` or a
  receipt row = biggest commit. Keep the deleted count in `src` - deleting is part of the work.

## Tokens (`local_usage.mjs`)

Claude Code: `claudeCode.tokens` (input, output, cacheWrite, cacheRead), `tokensByMonth`,
`outputTokensByMonth`, `outputTokensByModel`, `busiestTokenDay`. Codex: `codex.tokens`
(input, cachedInput, output, reasoning) and `tokensByMonth`, from each session's last running total.
Gemini CLI, Antigravity and the Gemini app don't log tokens in a readable form; leave them out.

- Cache reads are usually 80-95 % of all tokens: re-reading context, not new work. Lead with
  **output tokens** (what the agents wrote) and mention the total, or the number looks inflated.
- Comparisons make a token number land. Compute them, round, and say "about":
  1 token ≈ 0.75 English words (fewer in most other languages); a printed page ≈ 500 words;
  a novel ≈ 90,000 words. So output tokens × 0.75 / 500 ≈ pages written.
- Don't turn tokens into money unless the person is on pay-per-use API pricing and asks; on a
  subscription the token count says nothing about what they paid.
- Good cards: big = output tokens, title = "pages written by your agents"; `bars` of tokens per
  month; `rows` of output tokens per model; busiest token day in `text2`.
