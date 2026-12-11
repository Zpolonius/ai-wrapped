#!/usr/bin/env python3
"""Count a year on LinkedIn from LinkedIn's own exports and write the numbers as JSON.

Inputs (both optional, at least one):
  --archive  the data archive (zip or unzipped folder) from Settings > Data privacy >
             Get a copy of your data. Uses Shares.csv, Comments.csv, Reactions.csv,
             Connections.csv, Invitations.csv. Never reads messages.
  --analytics one or more creator-analytics .xlsx exports (Analytics > Posts / Audience > Export).

Usage:
  python3 linkedin_stats.py --archive Basic_LinkedInDataExport.zip --analytics Content.xlsx \
      --year 2026 --tz Europe/Copenhagen --out linkedin.json

Privacy: output holds counts, hashtags, your own post hooks (first line) for your top posts,
and company names of new connections only as counts. No connection names, no messages,
no text of comments you wrote.
"""
import argparse, collections, csv, datetime, io, json, os, re, sys, zipfile
from zoneinfo import ZoneInfo

csv.field_size_limit(10**8)
STOP = set("""og i at det en til er som på de med for af den har ikke der var jeg du vi kan om men et så
the a an and or to of in on for is are it this that with as be at by from you your i we our my me not was
will can have has just more about what how all one so do if they them their its than then there here when
fra eller også bare skal vil kun når hvor hvad hvis selv mig dig os jer sig sin sit sine min mit mine din dit
dine vores jeres deres man nu får få blev bliver være været have havde ud op ind over under efter før ved""".split())

def read_member(src, name):
    """Return the text of an export file by base name, from a zip or a folder (case-insensitive)."""
    want = name.lower()
    if os.path.isdir(src):
        for root, _, files in os.walk(src):
            for f in files:
                if f.lower() == want:
                    return open(os.path.join(root, f), encoding="utf-8-sig", errors="replace").read()
        return None
    with zipfile.ZipFile(src) as z:
        for n in z.namelist():
            if os.path.basename(n).lower() == want:
                return z.read(n).decode("utf-8-sig", errors="replace")
    return None

def rows(text, must):
    """CSV rows as dicts. Skips LinkedIn's 'Notes:' preamble by finding the header line that holds `must`."""
    if not text:
        return []
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if must.lower() in l.lower() and "," in l), None)
    if start is None:
        return []
    return list(csv.DictReader(io.StringIO("".join(lines[start:]))))

def parse_dt(s, tz):
    s = (s or "").strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d %b %Y", "%m/%d/%y, %I:%M %p", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            d = datetime.datetime.strptime(s, fmt)
            if fmt.startswith("%Y-%m-%d %H"):
                d = d.replace(tzinfo=datetime.timezone.utc).astimezone(tz)  # archive timestamps are UTC
            return d
        except ValueError:
            pass
    return None

def streak_weeks(dates):
    weeks = sorted({(d.isocalendar()[0], d.isocalendar()[1]) for d in dates})
    best = cur = 0; prev = None
    for y, w in weeks:
        idx = datetime.date.fromisocalendar(y, w, 1)
        cur = cur + 1 if prev and (idx - prev).days == 7 else 1
        best = max(best, cur); prev = idx
    return best

def hook(text):
    first = next((l.strip() for l in (text or "").splitlines() if l.strip()), "")
    first = re.sub(r"\s+", " ", first)
    return first[:110] + ("…" if len(first) > 110 else "")

def read_analytics(paths, year):
    """Tolerant reader for creator-analytics xlsx: finds tables by their header words, not by position."""
    from openpyxl import load_workbook
    out = {"impressions": None, "members_reached": None, "daily": {}, "top_posts": {}, "followers_total": None,
           "new_followers": {}, "demographics": [], "files": []}
    for p in paths:
        wb = load_workbook(p, read_only=True, data_only=True)
        out["files"].append(os.path.basename(p))
        for ws in wb.worksheets:
            grid = [[c for c in r] for r in ws.iter_rows(values_only=True)]
            low = lambda v: str(v).strip().lower() if v is not None else ""
            for r in grid:  # key/value summary lines
                if len(r) >= 2 and isinstance(r[1], (int, float)):
                    k = low(r[0])
                    if k.startswith("impressions") and out["impressions"] is None: out["impressions"] = r[1]
                    if k.startswith("members reached"): out["members_reached"] = r[1]
                if r and r[0] and str(r[0]).lower().startswith("total followers"):
                    v = r[1] if len(r) > 1 else None
                    if isinstance(v, (int, float)): out["followers_total"] = v
            for i, r in enumerate(grid):
                heads = [low(x) for x in r]
                if "date" in heads and ("impressions" in heads or "engagements" in heads) and "new followers" not in heads:
                    di, ii = heads.index("date"), heads.index("impressions") if "impressions" in heads else None
                    ei = heads.index("engagements") if "engagements" in heads else None
                    for rr in grid[i + 1:]:
                        if not rr or rr[di] is None: continue
                        d = rr[di] if isinstance(rr[di], datetime.datetime) else parse_dt(str(rr[di]), datetime.timezone.utc)
                        if not d or d.year != year: continue
                        k = d.date().isoformat()
                        cur = out["daily"].setdefault(k, {"impressions": 0, "engagements": 0})
                        if ii is not None and isinstance(rr[ii], (int, float)): cur["impressions"] = rr[ii]
                        if ei is not None and isinstance(rr[ei], (int, float)): cur["engagements"] = rr[ei]
                if "date" in heads and "new followers" in heads:
                    di, fi = heads.index("date"), heads.index("new followers")
                    for rr in grid[i + 1:]:
                        if not rr or rr[di] is None: continue
                        d = rr[di] if isinstance(rr[di], datetime.datetime) else parse_dt(str(rr[di]), datetime.timezone.utc)
                        if d and d.year == year and isinstance(rr[fi], (int, float)):
                            out["new_followers"][d.date().isoformat()] = rr[fi]
                # TOP POSTS: possibly two side-by-side tables, each with Post URL + publish date + a metric
                for j, h in enumerate(heads):
                    if h == "post url" and j + 2 < len(heads) and heads[j + 2] in ("engagements", "impressions"):
                        metric = heads[j + 2]
                        for rr in grid[i + 1:]:
                            if len(rr) <= j + 2 or not rr[j]: continue
                            url = str(rr[j]).strip()
                            pd = rr[j + 1]
                            pd = pd if isinstance(pd, datetime.datetime) else parse_dt(str(pd), datetime.timezone.utc)
                            if pd and pd.year != year: continue
                            post = out["top_posts"].setdefault(url, {"url": url, "date": pd.date().isoformat() if pd else None})
                            if isinstance(rr[j + 2], (int, float)): post[metric] = rr[j + 2]
                if "top demographics" in heads and "value" in heads:
                    ti, vi = heads.index("top demographics"), heads.index("value")
                    pi = heads.index("percentage") if "percentage" in heads else None
                    for rr in grid[i + 1:]:
                        if not rr or not rr[ti]: continue
                        pct = rr[pi] if pi is not None else None
                        if isinstance(pct, str):
                            m = re.search(r"[\d.,]+", pct); pct = float(m.group().replace(",", ".")) / (100 if "%" in pct else 1) if m else None
                        out["demographics"].append({"type": str(rr[ti]), "value": str(rr[vi]), "share": pct})
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive"); ap.add_argument("--analytics", nargs="*", default=[])
    ap.add_argument("--year", type=int, default=datetime.date.today().year); ap.add_argument("--tz", default="UTC")
    ap.add_argument("--out", default="linkedin.json")
    a = ap.parse_args()
    if not a.archive and not a.analytics:
        sys.exit("Give --archive and/or --analytics")
    tz = ZoneInfo(a.tz); Y = a.year
    res = {"year": Y, "timezone": a.tz, "sources": {}}
    posts = []
    if a.archive:
        shares = rows(read_member(a.archive, "Shares.csv"), "ShareLink")
        comments = rows(read_member(a.archive, "Comments.csv"), "Date")
        reactions = rows(read_member(a.archive, "Reactions.csv"), "Type")
        conns = rows(read_member(a.archive, "Connections.csv"), "Connected On")
        invites = rows(read_member(a.archive, "Invitations.csv"), "Direction")
        res["sources"]["archive"] = {"Shares.csv": len(shares), "Comments.csv": len(comments), "Reactions.csv": len(reactions),
                                     "Connections.csv": len(conns), "Invitations.csv": len(invites)}
        for s in shares:
            d = parse_dt(s.get("Date"), tz)
            if not d or d.year != Y: continue
            text = s.get("ShareCommentary") or ""
            text = text.replace('""', '"')
            posts.append({"d": d, "text": text, "link": (s.get("ShareLink") or "").strip(),
                          "media": bool((s.get("MediaUrl") or "").strip()), "url": bool((s.get("SharedUrl") or "").strip())})
        by_m = collections.Counter(p["d"].month for p in posts); by_h = collections.Counter(p["d"].hour for p in posts)
        by_wd = collections.Counter(p["d"].isoweekday() for p in posts)
        tags = collections.Counter(t.lower() for p in posts for t in re.findall(r"#([\wæøåÆØÅ]+)", p["text"]))
        words = collections.Counter(w for p in posts for w in re.findall(r"[a-zæøåA-ZÆØÅ]{4,}", re.sub(r"#\w+|https?://\S+", " ", p["text"]).lower()) if w not in STOP)
        lens = [len(p["text"]) for p in posts if p["text"]]
        def ends_with_question(t):  # ignore trailing hashtag/link lines
            body = [l.strip() for l in t.strip().splitlines() if l.strip() and not re.fullmatch(r"(#\S+\s*)+|https?://\S+", l.strip())]
            return bool(body) and body[-1].endswith("?")
        qs = sum(1 for p in posts if ends_with_question(p["text"]))
        res["posts"] = {
            "count": len(posts), "by_month": {str(m): by_m[m] for m in range(1, 13)}, "by_hour": {str(h): by_h[h] for h in range(24)},
            "by_weekday_mon1": {str(d): by_wd[d] for d in range(1, 8)},
            "peak_hour": max(by_h, key=by_h.get) if by_h else None, "peak_weekday_mon1": max(by_wd, key=by_wd.get) if by_wd else None,
            "with_media": sum(p["media"] for p in posts), "with_link": sum(p["url"] for p in posts),
            "avg_chars": round(sum(lens) / len(lens)) if lens else 0, "longest_chars": max(lens) if lens else 0,
            "ending_with_question": qs, "weeks_with_post": len({p["d"].isocalendar()[:2] for p in posts}),
            "iso_weeks_posted": sorted({p["d"].isocalendar()[1] for p in posts if p["d"].isocalendar()[0] == Y}),
            "longest_weekly_streak": streak_weeks([p["d"] for p in posts]),
            "top_hashtags": dict(tags.most_common(10)), "top_words": dict(words.most_common(25)),
        }
        cy = [c for c in comments if (parse_dt(c.get("Date"), tz) or datetime.datetime(1, 1, 1)).year == Y]
        ry = [r for r in reactions if (parse_dt(r.get("Date"), tz) or datetime.datetime(1, 1, 1)).year == Y]
        cm = collections.Counter(parse_dt(c["Date"], tz).month for c in cy)
        # Top fan: connections named at the start of (or early in) the person's own comments.
        # Only names and counts leave this script, never the comment text.
        full = sorted({f"{(c.get('First Name') or '').strip()} {(c.get('Last Name') or '').strip()}" for c in conns
                       if (c.get("First Name") or "").strip() and (c.get("Last Name") or "").strip()}, key=len, reverse=True)
        named = collections.Counter(); naming = 0
        for c in cy:
            msg = (c.get("Message") or "")[:160]
            for n in full:
                if msg.startswith(n) or (" " + n) in msg:
                    named[n] += 1; naming += 1; break
        res["given"] = {"comments": len(cy), "comments_by_month": {str(m): cm[m] for m in range(1, 13)},
                        "reactions": len(ry), "reactions_by_type": dict(collections.Counter((r.get("Type") or "").upper() for r in ry).most_common()),
                        "comments_naming_someone": naming, "top_named": [[n, k] for n, k in named.most_common(5)]}
        ny = []
        for c in conns:
            d = parse_dt(c.get("Connected On"), tz)
            if d and d.year == Y: ny.append((d, (c.get("Company") or "").strip()))
        nm = collections.Counter(d.month for d, _ in ny)
        res["network"] = {"connections_total": len(conns), "new_connections": len(ny), "new_by_month": {str(m): nm[m] for m in range(1, 13)},
                          "new_connection_companies": dict(collections.Counter(c for _, c in ny if c).most_common(10)),
                          "invitations_sent": sum(1 for i in invites if (i.get("Direction") or "").upper() == "OUTGOING" and (parse_dt(i.get("Sent At"), tz) or datetime.datetime(1, 1, 1)).year == Y),
                          "invitations_received": sum(1 for i in invites if (i.get("Direction") or "").upper() == "INCOMING" and (parse_dt(i.get("Sent At"), tz) or datetime.datetime(1, 1, 1)).year == Y)}
    if a.analytics:
        an = read_analytics(a.analytics, Y)
        daily = an["daily"]
        best = max(daily.items(), key=lambda kv: kv[1]["impressions"]) if daily else None
        imp_m = collections.Counter(); eng_m = collections.Counter()
        for k, v in daily.items():
            imp_m[int(k[5:7])] += v["impressions"]; eng_m[int(k[5:7])] += v["engagements"]
        tops = list(an["top_posts"].values())
        by_link = {p["link"].rstrip("/"): p for p in posts}
        for t in tops:  # attach your own first line to each top post when the archive has it
            m = re.search(r"(\d{15,})", t["url"])
            hit = by_link.get(t["url"].rstrip("/")) or next((p for p in posts if m and m.group(1) in p["link"]), None)
            if hit: t["hook"] = hook(hit["text"])
        tops.sort(key=lambda t: -(t.get("impressions") or 0))
        res["analytics"] = {"files": an["files"], "impressions": an["impressions"] if an["impressions"] is not None else sum(v["impressions"] for v in daily.values()),
                            "impressions_from_daily": sum(v["impressions"] for v in daily.values()), "engagements": sum(v["engagements"] for v in daily.values()),
                            "members_reached": an["members_reached"], "days_covered": len(daily),
                            "impressions_by_month": {str(m): imp_m[m] for m in range(1, 13)}, "engagements_by_month": {str(m): eng_m[m] for m in range(1, 13)},
                            "best_day": {"date": best[0], **best[1]} if best else None,
                            "top_posts": tops[:10], "followers_total": an["followers_total"],
                            "new_followers": sum(an["new_followers"].values()) if an["new_followers"] else None,
                            "demographics": an["demographics"][:15]}
        if daily and len(daily) < 300:
            res["analytics"]["note"] = f"Daily data covers {len(daily)} days; LinkedIn exports at most the period chosen in Analytics (365 days max)."
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False, default=str)
    p = res.get("posts", {}); an = res.get("analytics", {})
    print(f"{p.get('count', 0)} posts, {res.get('given', {}).get('comments', 0)} comments given, "
          f"{an.get('impressions') or 0} impressions. Wrote {a.out}")

if __name__ == "__main__":
    main()
