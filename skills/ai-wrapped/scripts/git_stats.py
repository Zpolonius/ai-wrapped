#!/usr/bin/env python3
"""Count a year of commits across git repos and write the numbers as JSON.

Reads only commit metadata (dates, authors, commit messages for AI co-author
markers, and changed file names for file types). Never reads file contents.

Usage:
  python3 git_stats.py REPOS_DIR --year 2026 --tz Europe/Copenhagen \
      [--author "Name" --author email@x.dk] [--out git.json]

REPOS_DIR holds one clone per repo. Bare, blob-less clones are enough and fast:
  git clone --bare --filter=blob:none https://github.com/OWNER/REPO.git REPOS_DIR/REPO.git

--lines also counts lines added and deleted. That needs the file contents of every commit, so
clone without the filter for it (git clone --bare URL), or the run fetches blobs one by one.
Lock files, build output, vendored code, minified and generated files are left out, and any
single file change above --max-file-lines (default 3000) is counted as skipped, not as code.
"""
import argparse, collections, datetime, fnmatch, json, os, re, subprocess, sys
from zoneinfo import ZoneInfo

# Markers agents leave in commit messages or author fields. Order matters only for labels.
AGENTS = [
    ("Claude", r"co-authored-by:\s*claude|generated with .?claude|claude code|noreply@anthropic\.com|^claude$"),
    ("Gemini/Antigravity", r"antigravity|gemini"),
    ("Copilot", r"copilot"),
    ("Codex", r"\bcodex\b|openai"),
    ("Cursor", r"cursor(agent)?@|co-authored-by:\s*cursor"),
]

# Not code a person or agent wrote line by line.
SKIP_GLOBS = ["*package-lock.json", "*yarn.lock", "*pnpm-lock.yaml", "*poetry.lock", "*Cargo.lock", "*Gemfile.lock",
              "*composer.lock", "*pubspec.lock", "*go.sum", "*.min.js", "*.min.css", "*.map", "*.g.dart", "*.freezed.dart",
              "*.pb.go", "*_pb2.py", "*.snap", "*.svg", "*.lock"]
SKIP_DIRS = re.compile(r"(^|/)(node_modules|vendor|dist|build|\.next|out|coverage|Pods|\.dart_tool|generated|__generated__)(/|$)")

def is_code(path):
    p = path.replace("\\", "/")
    return not SKIP_DIRS.search(p) and not any(fnmatch.fnmatch(p, g) for g in SKIP_GLOBS)

def numstat_path(p):
    # "src/{old => new}/f.ts" or "old.ts => new.ts" -> the new path
    p = re.sub(r"\{[^{}]* => ([^{}]*)\}", r"\1", p)
    return p.split(" => ")[-1].replace("//", "/")

def repo_name(d):
    return d[:-4] if d.endswith(".git") else d

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repos_dir")
    ap.add_argument("--year", type=int, default=datetime.date.today().year)
    ap.add_argument("--tz", default="UTC")
    ap.add_argument("--author", action="append", default=[], help="keep only commits whose author name or email matches (repeatable)")
    ap.add_argument("--out", default="git.json")
    ap.add_argument("--lines", action="store_true", help="also count lines added/deleted (needs full clones)")
    ap.add_argument("--max-file-lines", type=int, default=3000)
    a = ap.parse_args()
    tz = ZoneInfo(a.tz)
    authors = [x.lower() for x in a.author]
    hour, wd, month, ext, days, agents = (collections.Counter() for _ in range(6))
    repos, total, ai_total, skipped_authors = {}, 0, 0, collections.Counter()
    added = deleted = ai_added = skipped_files = skipped_lines = 0
    add_m, add_ext, del_m = collections.Counter(), collections.Counter(), collections.Counter()
    biggest = None
    for d in sorted(os.listdir(a.repos_dir)):
        path = os.path.join(a.repos_dir, d)
        if not os.path.isdir(path):
            continue
        if a.lines and subprocess.run(["git", "-C", path, "config", "remote.origin.promisor"], capture_output=True, text=True).stdout.strip() == "true":
            print(f"note: {d} is a blob-less clone; --lines will fetch file contents on demand (slow). Re-clone without --filter.", file=sys.stderr)
        r = subprocess.run(["git", "-C", path, "log", "--all", "--no-merges",
                            f"--since={a.year}-01-01T00:00", f"--until={a.year}-12-31T23:59:59",
                            "--date=iso-strict", "--pretty=format:%x1e%H%x1f%ad%x1f%an%x1f%ae%x1f%B%x00", "--numstat" if a.lines else "--name-only"],
                           capture_output=True, text=True, errors="replace")
        if r.returncode != 0:
            print(f"skipped {d}: {r.stderr.strip()[:120]}", file=sys.stderr)
            continue
        n = ai = 0
        for chunk in r.stdout.split("\x1e"):
            if not chunk.strip():
                continue
            head, _, files = chunk.partition("\x00")
            parts = head.split("\x1f")
            if len(parts) < 5:
                continue
            sha, date, name, email, body = parts[0], parts[1], parts[2], parts[3], parts[4]
            who = f"{name} {email}".lower()
            agent_author = bool(re.search(r"\bagent\b|\[bot\]|\bbot\b", name.lower())) or any(re.search(pat, who) for _, pat in AGENTS)
            if authors and not any(x in who for x in authors) and not agent_author:
                skipped_authors[name] += 1
                continue
            try:
                dt = datetime.datetime.fromisoformat(date).astimezone(tz)
            except ValueError:
                continue
            if dt.year != a.year:
                continue
            n += 1
            hour[dt.hour] += 1
            wd[dt.isoweekday()] += 1  # 1 = Monday
            month[dt.month] += 1
            days[dt.date().isoformat()] += 1
            text = f"{body}\n{name}\n{email}".lower()
            hit = False
            for label, pat in AGENTS:
                if re.search(pat, text, re.M):
                    agents[label] += 1
                    hit = True
            if not hit and agent_author:
                agents["Other agent"] += 1
                hit = True
            if hit:
                ai += 1
            c_add = 0
            for f in files.splitlines():
                f = f.strip()
                if not f:
                    continue
                if a.lines:
                    cols = f.split("\t")
                    if len(cols) < 3:
                        continue
                    f = numstat_path(cols[2])
                    if cols[0] != "-" and is_code(f):
                        ad, de = int(cols[0]), int(cols[1])
                        if ad > a.max_file_lines:
                            skipped_files += 1; skipped_lines += ad
                        else:
                            added += ad; deleted += de; c_add += ad
                            add_m[dt.month] += ad; del_m[dt.month] += de
                            b_ = os.path.basename(f)
                            if "." in b_ and not b_.startswith("."):
                                add_ext[b_.rsplit(".", 1)[1].lower()] += ad
                base = os.path.basename(f)
                if "." in base and not base.startswith("."):
                    ext[base.rsplit(".", 1)[1].lower()] += 1
            if hit:
                ai_added += c_add
            if c_add and (biggest is None or c_add > biggest["lines_added"]):
                biggest = {"repo": repo_name(d), "date": dt.date().isoformat(), "lines_added": c_add, "subject": body.strip().splitlines()[0][:80] if body.strip() else ""}
        if n:
            repos[repo_name(d)] = {"commits": n, "ai_commits": ai}
        total += n
        ai_total += ai
    ds = sorted(datetime.date.fromisoformat(x) for x in days)
    streak = best = 0
    prev = None
    for x in ds:
        streak = streak + 1 if prev and (x - prev).days == 1 else 1
        best = max(best, streak)
        prev = x
    busiest = max(days.items(), key=lambda kv: kv[1]) if days else None
    evening = sum(v for h, v in hour.items() if h >= 18)
    out = {
        "year": a.year, "timezone": a.tz,
        "commits": total, "ai_marked_commits": ai_total,
        "ai_marked_note": "Only commits where an agent signed itself (co-author line, author, or message). The real share is usually higher.",
        "agents": dict(agents.most_common()),
        "repos": dict(sorted(repos.items(), key=lambda kv: -kv[1]["commits"])),
        "active_days": len(days), "longest_streak_days": best,
        "busiest_day": {"date": busiest[0], "commits": busiest[1]} if busiest else None,
        "by_hour": {str(h): hour[h] for h in range(24)},
        "by_weekday_mon1": {str(d): wd[d] for d in range(1, 8)},
        "by_month": {str(m): month[m] for m in range(1, 13)},
        "evening_share_from_18": round(evening / total, 3) if total else 0,
        "peak_hour": max(hour, key=hour.get) if hour else None,
        "file_types": dict(ext.most_common(15)),
        "skipped_other_authors": dict(skipped_authors.most_common(10)),
    }
    if a.lines:
        out["lines"] = {"added": added, "deleted": deleted, "net": added - deleted,
                        "added_in_ai_marked_commits": ai_added,
                        "ai_share_of_added": round(ai_added / added, 3) if added else 0,
                        "added_by_month": {str(m): add_m[m] for m in range(1, 13)},
                        "deleted_by_month": {str(m): del_m[m] for m in range(1, 13)},
                        "added_by_file_type": dict(add_ext.most_common(12)),
                        "biggest_commit": biggest,
                        "skipped_huge_file_changes": skipped_files, "skipped_huge_lines": skipped_lines,
                        "note": "Lock files, build output, vendored, minified and generated files are excluded; single file changes above the limit are skipped."}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print(f"{total} commits in {len(repos)} repos, {ai_total} AI-marked" + (f", +{added:,}/-{deleted:,} lines" if a.lines else "") + f". Wrote {a.out}")

if __name__ == "__main__":
    main()
