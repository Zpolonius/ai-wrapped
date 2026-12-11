#!/usr/bin/env python3
"""Draft a story data file from linkedin.json, in Danish or English.

Usage: python3 draft_cards.py linkedin.json data.json --lang da --name "Navn Efternavn"

This is a first draft: every number comes from the stats file, and only cards with data are made.
Read the result and rewrite titles so each one states this person's real finding.
"""
import argparse, json

T = {
 "da": {"locale": "da-DK", "order": "Ordre", "line": "Side", "months": list("jfmamjjasond"),
        "mnames": ["januar","februar","marts","april","maj","juni","juli","august","september","oktober","november","december"],
        "wd": ["Mandag","Tirsdag","Onsdag","Torsdag","Fredag","Lørdag","Søndag"],
        "ui": {"next":"Næste","prev":"Tilbage","again":"Forfra","pause":"Sæt på pause","play":"Afspil","looks":"Vælg look","cards":"Kort i årsopsummeringen",
               "lookNames":{"kvittering":"Kvittering","blueprint":"Blueprint","riso":"Riso","avis":"Avis","midnight":"Midnight"}},
        "cover_title": "Mit år på LinkedIn", "cover_text": "Historien kører selv. Tryk på et kort for at holde pause.",
        "posts": "Opslag", "imps": "Visninger", "newf": "Nye følgere", "comm": "Kommentarer givet", "hour": "Bedste time", "total": "I alt", "year": "Et år",
        "src_arch": "Kilde: LinkedIns dataeksport", "src_an": "Kilde: LinkedIn Analytics-eksport", "src_both": "Kilder: LinkedIns dataeksport og Analytics",
        "posts_title": "opslag. {m} var den travleste måned", "imps_title": "visninger. Toppen kom i {m}", "imps_text": "Bedste dag: {d} med {n} visninger.",
        "clock_title": "Du poster helst kl. {h}", "clock_center": "døgnet", "kl": "kl. ",
        "wd_title": "er din opslagsdag", "week_tag": "Ugen", "week": "Uge", "top_title": "opslag nåede længst", "top_tag": "Topopslag", "top_src": "Visninger pr. opslag fra Analytics",
        "tags_title": "hashtags bar året", "tags_tag": "Emnerne", "tags_text2": "Mest brugt: #{t}.",
        "give_title": "gange gav du andre et skulderklap", "give_tag": "Fællesskabet", "comments": "Kommentarer", "posts_l": "Opslag", "reactions": "Reaktioner",
        "give_src": "Reaktioner og kommentarer du gav på andres opslag", "per10": "1 prik = 10.",
        "fan_tag": "Top-heppe", "fan_title": "er din top-heppe-partner", "fan_text2": "Antal af dine kommentarer, der nævner personen.", "fan_src": "{k} af dine {n} kommentarer nævner en forbindelse ved navn",
        "net_title": "nye forbindelser i år", "net_tag": "Netværket", "net_text2": "Du har {n} forbindelser i alt.",
        "weeks_title": "uger med mindst ét opslag", "weeks_tag": "Rytmen", "weeks_cap": "Fremhævet: en uge med opslag. Længste stime: {n} uger i træk.",
        "rec_tag": "Kvittering", "persona": "Din persona: {p}", "rec_total": "Et godt år", "rec_src": "Levering: næste år. Fri fragt.",
        "pers": {"morning": ("Morgenskribenten", "Du er ude før kaffen er kold."), "lunch": ("Frokostskribenten", "Opslagene kommer, mens andre spiser."),
                 "evening": ("Aftenforfatteren", "Dagen går med arbejdet, aftenen med ordene."), "day": ("Arbejdsdagsskribenten", "Du poster midt i det hele.")}},
 "en": {"locale": "en-GB", "order": "Order", "line": "Line", "months": list("jfmamjjasond"),
        "mnames": ["January","February","March","April","May","June","July","August","September","October","November","December"],
        "wd": ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"],
        "ui": {"next":"Next","prev":"Back","again":"Again","pause":"Pause","play":"Play","looks":"Choose look","cards":"Cards in the story",
               "lookNames":{"kvittering":"Receipt","blueprint":"Blueprint","riso":"Riso","avis":"Newspaper","midnight":"Midnight"}},
        "cover_title": "My year on LinkedIn", "cover_text": "Every card is a line in the basket. The story plays by itself. Tap a card to pause.",
        "posts": "Posts", "imps": "Impressions", "newf": "New followers", "comm": "Comments given", "hour": "Best hour", "total": "Total", "year": "One year",
        "src_arch": "Source: LinkedIn data export", "src_an": "Source: LinkedIn Analytics export", "src_both": "Sources: LinkedIn data export and Analytics",
        "posts_title": "posts. {m} was the busiest month", "imps_title": "impressions. The peak came in {m}", "imps_text": "Best day: {d} with {n} impressions.",
        "clock_title": "You post best at {h}", "clock_center": "the day", "kl": "",
        "wd_title": "is your posting day", "week_tag": "The week", "week": "Week", "top_title": "posts went furthest", "top_tag": "Top posts", "top_src": "Impressions per post from Analytics",
        "tags_title": "hashtags carried the year", "tags_tag": "The topics", "tags_text2": "Most used: #{t}.",
        "give_title": "times you cheered others on", "give_tag": "Community", "comments": "Comments", "posts_l": "Posts", "reactions": "Reactions",
        "give_src": "Reactions and comments you gave on other people's posts", "per10": "1 dot = 10.",
        "fan_tag": "Top fan", "fan_title": "is your top cheer partner", "fan_text2": "How many of your comments name them.", "fan_src": "{k} of your {n} comments name a connection",
        "net_title": "new connections this year", "net_tag": "The network", "net_text2": "You have {n} connections in total.",
        "weeks_title": "weeks with at least one post", "weeks_tag": "The rhythm", "weeks_cap": "Highlighted: a week with a post. Longest streak: {n} weeks.",
        "rec_tag": "Receipt", "persona": "Your persona: {p}", "rec_total": "A good year", "rec_src": "Delivery: next year. Free shipping.",
        "pers": {"morning": ("The Morning Writer", "You post before the coffee is cold."), "lunch": ("The Lunch Writer", "Your posts land while others eat."),
                 "evening": ("The Evening Author", "Days for work, evenings for words."), "day": ("The Workday Writer", "You post in the middle of it all.")}},
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stats"); ap.add_argument("out"); ap.add_argument("--lang", choices=["da", "en"], default="da")
    ap.add_argument("--name", default=""); ap.add_argument("--look", default="kvittering")
    a = ap.parse_args()
    S = json.load(open(a.stats, encoding="utf-8")); L = T[a.lang]; Y = S["year"]
    P, G, N, A = S.get("posts"), S.get("given"), S.get("network"), S.get("analytics")
    src = L["src_both"] if P and A else (L["src_arch"] if P else L["src_an"])
    cards, n = [], 0
    def line():
        nonlocal n; n += 1; return f"{L['line']} {n}"
    hourfmt = (lambda h: f"kl. {h}") if a.lang == "da" else (lambda h: f"{(h % 12) or 12} {'am' if h < 12 else 'pm'}")
    items = []
    if P: items.append([L["posts"], P["count"]])
    if A and A.get("impressions"): items.append([L["imps"], A["impressions"]])
    if A and A.get("new_followers"): items.append([L["newf"], A["new_followers"]])
    if G: items.append([L["comm"], G["comments"]])
    if P and P.get("peak_hour") is not None: items.append([L["hour"], hourfmt(int(P["peak_hour"]))])
    items.append([L["total"], L["year"]])
    cards.append({"type": "cover", "tone": "A", "label": f"{L['order']} #{Y}", "tag": a.name, "title": L["cover_title"], "text": L["cover_text"],
                  "items": items[:5], "src": src})
    if P and P["count"]:
        v = [P["by_month"][str(m)] for m in range(1, 13)]; mi = v.index(max(v))
        cards.append({"type": "bars", "tone": "C", "label": line(), "tag": L["posts"], "big": f"{P['count']}", "count": P["count"],
                      "title": L["posts_title"].format(m=L["mnames"][mi]), "values": v, "labels": L["months"], "lowBelow": max(v) * .4, "labelAbove": max(v),
                      "alt": f"{L['posts']} {Y}", "src": L["src_arch"]})
    if A and A.get("impressions_from_daily"):
        v = [A["impressions_by_month"][str(m)] for m in range(1, 13)]; mi = v.index(max(v))
        c = {"type": "bars", "tone": "B", "label": line(), "tag": L["imps"], "big": f"{A['impressions']}", "count": A["impressions"],
             "title": L["imps_title"].format(m=L["mnames"][mi]), "values": v, "labels": L["months"], "lowBelow": max(v) * .4, "labelAbove": max(v) * .9,
             "alt": f"{L['imps']} {Y}", "src": L["src_an"] + (f". {A['note']}" if A.get("note") else "")}
        if A.get("best_day"):
            y_, m_, d_ = (int(x) for x in A["best_day"]["date"].split("-"))
            nice = f"{d_}. {L['mnames'][m_-1]}" if a.lang == "da" else f"{d_} {L['mnames'][m_-1]}"
            c["text"] = L["imps_text"].format(d=nice, n=f"{A['best_day']['impressions']:,}".replace(",", "." if a.lang == "da" else ","))
        cards.append(c)
    if P and P["count"]:
        h = int(P["peak_hour"])
        cards.append({"type": "clock", "tone": "C", "label": line(), "tag": L["hour"], "big": hourfmt(h), "count": h if a.lang == "da" else None,
                      "pre": L["kl"], "title": L["clock_title"].format(h=hourfmt(h) if a.lang == "en" else h), "hours": P["by_hour"], "highlightFrom": max(0, h - 1), "highlightTo": h + 2,
                      "centerLabel": L["clock_center"], "alt": L["clock_title"].format(h=hourfmt(h) if a.lang == "en" else h), "src": L["src_arch"]})
        if cards[-1]["count"] is None: del cards[-1]["count"]
        wd = [[L["wd"][d - 1], P["by_weekday_mon1"][str(d)]] for d in range(1, 8)]
        best = max(wd, key=lambda r: r[1])[0]
        cards.append({"type": "rows", "tone": "A", "label": line(), "tag": L["week_tag"], "big": best,
                      "title": L["wd_title"], "rows": wd, "highlight": 0, "src": L["src_arch"]})
        cards[-1]["rows"].sort(key=lambda r: -r[1]); cards[-1]["highlight"] = 1
    if A and A.get("top_posts"):
        tops = [t for t in A["top_posts"] if t.get("impressions")][:5]
        if tops:
            rows = [[(t.get("hook") or t.get("date") or "?")[:60], t["impressions"]] for t in tops]
            cards.append({"type": "rows", "tone": "D", "label": line(), "tag": L["top_tag"], "big": f"{len(rows)}", "count": len(rows),
                          "title": L["top_title"], "rows": rows, "highlight": 1, "labelWidth": 8, "src": L["top_src"]})
    if P and P.get("top_hashtags"):
        tags = list(P["top_hashtags"])[:10]
        cards.append({"type": "stamps", "tone": "A", "label": line(), "tag": L["tags_tag"], "big": f"{len(P['top_hashtags'])}", "count": len(P["top_hashtags"]),
                      "title": L["tags_title"], "items": ["#" + t for t in tags], "top": 1, "text2": L["tags_text2"].format(t=tags[0]), "src": L["src_arch"]})
    if G and (G["reactions"] or G["comments"]):
        tot = G["reactions"] + G["comments"]
        per = 10 if tot > 1500 else 1  # above ~1500 single dots get too small
        cards.append({"type": "dots", "tone": "A", "label": line(), "tag": L["give_tag"], "big": f"{tot}", "count": tot, "title": L["give_title"],
                      "total": round(G["reactions"] / per) + round(G["comments"] / per),
                      "groups": [{"n": round(G["reactions"] / per), "show": G["reactions"], "label": L["reactions"]},
                                 {"n": round(G["comments"] / per), "show": G["comments"], "label": L["comments"]}],
                      **({"text2": L["per10"]} if per > 1 else {}), "alt": L["give_src"], "src": L["give_src"]})
    if G and G.get("top_named"):
        top = G["top_named"]
        cards.append({"type": "rows", "tone": "A", "label": line(), "tag": L["fan_tag"], "big": top[0][0], "reveal": True, "teaser": "?",
                      "title": L["fan_title"], "rows": [[n, k] for n, k in top], "highlight": 1, "text2": L["fan_text2"],
                      "src": L["fan_src"].format(k=G["comments_naming_someone"], n=G["comments"])})
    if N and N.get("new_connections"):
        v = [N["new_by_month"][str(m)] for m in range(1, 13)]
        cards.append({"type": "bars", "tone": "C", "label": line(), "tag": L["net_tag"], "big": f"{N['new_connections']}", "count": N["new_connections"],
                      "title": L["net_title"], "values": v, "labels": L["months"], "lowBelow": 0, "labelAbove": max(v),
                      "text2": L["net_text2"].format(n=f"{N['connections_total']:,}".replace(",", "." if a.lang == "da" else ",")), "alt": L["net_title"], "src": L["src_arch"]})
    if P and P["count"]:
        wk = P["weeks_with_post"]; posted = set(P.get("iso_weeks_posted", []))
        cards.append({"type": "weeks", "tone": "C", "label": line(), "tag": L["weeks_tag"], "big": f"{wk}", "count": wk, "title": L["weeks_title"],
                      "cells": [{"label": f"{L['week']} {i}", "ok": i in posted} for i in range(1, 53)], "caption": L["weeks_cap"].format(n=P["longest_weekly_streak"]),
                      "alt": L["weeks_title"], "src": L["src_arch"]})
    h = int(P["peak_hour"]) if P and P.get("peak_hour") is not None else 12
    key = "morning" if h < 10 else "lunch" if 11 <= h <= 13 else "evening" if h >= 18 else "day"
    name, line_ = L["pers"][key]
    rec = [r for r in items if r[0] != L["total"]]
    cards.append({"type": "receipt", "tone": "B", "label": L["rec_tag"], "tag": f"{L['order']} #{Y}", "title": L["persona"].format(p=name), "text": line_,
                  "rows": rec, "totalLabel": L["total"], "totalValue": L["rec_total"], "src": L["rec_src"]})
    data = {"lang": a.lang, "locale": L["locale"], "title": f"LinkedIn Wrapped {Y}", "look": a.look, "seconds": 7, "ui": L["ui"], "cards": cards}
    json.dump(data, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"Drafted {len(cards)} cards -> {a.out}. Rewrite titles to state the real findings before building.")

if __name__ == "__main__":
    main()
