"""Archive Lens screenings into reports/.

Usage: python3 scripts/archive.py screenings.json [ratings.json]

screenings.json is a JSON list of Lens records (or an object keyed by record number).
ratings.json is an optional object of team ratings keyed by record number.
Writes reports/<rec>.json and reports/<rec>.md for each record, then rebuilds
reports/index.json and reports/README.md from every report in the folder.
"""
import json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "reports")
PTS = {"Green": 1.0, "Amber": 0.5}
HUMAN = {"10": ("Key differentiating capability", 14), "11": ("Strategic fit", 8)}


def pts(r, mx):
    return mx * PTS.get(r, 0)


def num(x):
    return int(x) if float(x).is_integer() else x


def final(rec, rt):
    if not rt or rt.get("10") not in ("Green", "Amber", "Red", "Gray") or rt.get("11") not in ("Green", "Amber", "Red", "Gray") or not rt.get("generated"):
        return None
    p1 = sum(pts(r["r"], r["max"]) for r in rec["rows"])
    p2 = pts(rt["10"], 14) + pts(rt["11"], 8)
    total = p1 + p2
    allr = [r["r"] for r in rec["rows"]] + [rt["10"], rt["11"]]
    gray, red = "Gray" in allr, "Red" in allr
    if total <= 49 and not gray:
        status = "STOP"
    elif red or gray or total <= 69:
        status = "HOLD"
    else:
        status = "ADVANCE"
    return {"part2": num(p2), "total": num(total), "status": status}


LENS = "https://claude.ai/artifact/SjKxr1SL5CeLHatRdPprH9"
ROW_ORDER = ("Green", "Amber", "Red", "Gray")


def cell(t):
    return str(t or "").replace("|", "/").replace("\n", " ")


def src_links(srcs):
    return "; ".join(f"[{cell(s.get('t') or 'source')}]({s.get('u', '')})" for s in srcs or [])


def md(rec, rt, fr):
    rows = rec["rows"]
    p1 = num(sum(pts(r["r"], r["max"]) for r in rows))
    counts = {k: sum(1 for r in rows if r["r"] == k) for k in ROW_ORDER}
    steps = {str(k): v for k, v in (rec.get("steps") or {}).items()}
    limited = {str(n) for n in rec.get("limited") or []}
    name = rec["name"]
    out = [f"# Lens final brief: {name}", ""]

    # Summary, in the order of the output instructions (Section 3, Step 5)
    out += ["## Summary", "",
            f"{name} is saved to Lens. Part 1 subtotal: {p1} of 78.", "",
            f"{counts['Green']} Green, {counts['Amber']} Amber, {counts['Red']} Red, {counts['Gray']} Gray.", ""]
    for r in rows:
        if r["r"] not in ("Red", "Gray"):
            continue
        lim = " Public evidence is limited." if str(r["n"]) in limited else ""
        if r["r"] == "Red":
            out.append(f"- Row {r['n']} {r['c']} (Red): {cell(r.get('f'))} Mitigation: {cell(steps.get(str(r['n']), ''))}{lim}")
        else:
            out.append(f"- Row {r['n']} {r['c']} (Gray): {cell(r.get('q') or r.get('f'))}{lim}")
    if counts["Red"] or counts["Gray"]:
        out.append("")
    out += [f"Open in Lens: {LENS}#s-{rec['rec']}", ""]

    # Final score and status (Scoring and Status Rules), once the team has rated
    out += ["## Final score and status", ""]
    if fr:
        out += [f"**{fr['total']} of 100. Status: {fr['status']}.**", "",
                f"Part 1 (AI-rated, Rows 1 to 9): {p1} of 78. Part 2 (team-rated, Rows 10 and 11): {fr['part2']} of 22.", "",
                f"Rated by {rt.get('reviewer') or 'an unnamed reviewer'} on {rt.get('generated')}. Row 10: {rt.get('10')}. Row 11: {rt.get('11')}.", ""]
        if fr["status"] == "HOLD" and (counts["Red"] or counts["Gray"] or "Red" in (rt.get("10"), rt.get("11")) or "Gray" in (rt.get("10"), rt.get("11"))):
            out += ["Status rule applied: any row rated Red or Gray places the startup on Hold until it is resolved.", ""]
        elif fr["status"] == "HOLD":
            out += ["Status rule applied: a total of 50 to 69 places the startup on Hold.", ""]
        elif fr["status"] == "STOP":
            out += ["Status rule applied: a total of 0 to 49 with no Gray rows is a Stop.", ""]
        else:
            out += ["Status rule applied: a total of 70 to 100 with no Red or Gray rows is Advance.", ""]
    else:
        out += ["Awaiting Partnership Team ratings on Rows 10 and 11 to unlock the final score and status.", ""]

    # Record header fields (Section 3, Step 1)
    out += ["## Startup", "",
            "| Field | Value |", "|---|---|",
            f"| Record number | {rec['rec']} |", f"| Startup | {cell(name)} |", f"| Website | {rec['site']} |",
            f"| Screening date | {rec['date']} |", f"| Industry | {cell(rec.get('industry'))} |", f"| Stage | {cell(rec.get('stage'))} |",
            f"| Team | {cell(rec.get('team'))} |", f"| Capital | {cell(rec.get('capital'))} |", f"| What it does | {cell(rec.get('what'))} |", ""]

    # Part 1 scorecard
    out += ["## Part 1: AI-rated criteria (Rows 1 to 9)", "",
            "| Row | Criterion | Rating | Points | Finding | Sources | Step 2 question |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['n']} | {cell(r['c'])} | {r['r']} | {num(pts(r['r'], r['max']))} of {r['max']} | {cell(r.get('f'))} | {src_links(r.get('src'))} | {cell(r.get('q') or 'None')} |")
    out += ["", f"Part 1 subtotal: {p1} of 78.", ""]

    # Part 2 evidence for the team
    out += ["## Part 2: Team-rated criteria (Rows 10 and 11)", ""]
    for n, (c, mx) in HUMAN.items():
        d = (rec.get("p2") or {}).get(n, {})
        rating = (rt or {}).get(n)
        out += [f"### Row {n}. {c} (max {mx}): {rating + ', ' + str(num(pts(rating, mx))) + ' points' if rating else 'not rated yet'}", ""]
        out += [f"- {cell(e.get('t'))} ([{cell(e.get('s') or 'source')}]({e.get('u', '')}))" for e in d.get("ev", [])] or ["- No evidence listed."]
        out += ["", f"Next question: {cell(d.get('q') or 'None')}", ""]

    # Other fields
    out += ["## Other flags", "", cell(rec.get("other") or "None identified"), "",
            "## Signals", ""]
    out += [f"- {cell(s)}" for s in rec.get("signals") or []] or ["None."]
    out += ["", "## Mitigation steps for Red rows", ""]
    out += [f"- Row {k}: {cell(v)}" for k, v in sorted(steps.items(), key=lambda kv: int(kv[0]) if kv[0].isdigit() else 99)] or ["None (no Red rows)."]
    out += ["", "## Limited public evidence", "",
            ("Rows " + ", ".join(sorted(limited, key=int)) + ". The team should confirm these directly with the vendor.") if limited else "None.", ""]
    return "\n".join(out)


def main():
    recs = json.load(open(sys.argv[1]))
    if isinstance(recs, dict):
        recs = list(recs.values())
    ratings = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
    os.makedirs(ROOT, exist_ok=True)
    for rec in recs:
        rid = rec["rec"]
        if not all(ch.isalnum() or ch == "-" for ch in rid):
            raise SystemExit(f"bad record number: {rid}")
        rt = ratings.get(rid) or {}
        doc = {"screening": rec, "teamRatings": rt}
        json.dump(doc, open(os.path.join(ROOT, rid + ".json"), "w"), indent=2, ensure_ascii=False)
        open(os.path.join(ROOT, rid + ".md"), "w").write(md(rec, rt, final(rec, rt)))
    index = []
    for fn in sorted(os.listdir(ROOT)):
        if not fn.endswith(".json") or fn == "index.json":
            continue
        doc = json.load(open(os.path.join(ROOT, fn)))
        rec, rt = doc["screening"], doc.get("teamRatings") or {}
        counts = {k: sum(1 for r in rec["rows"] if r["r"] == k) for k in ("Green", "Amber", "Red", "Gray")}
        index.append({"rec": rec["rec"], "name": rec["name"], "site": rec["site"], "date": rec["date"], "industry": rec.get("industry", ""),
                      "stage": rec.get("stage", ""), "part1": num(sum(pts(r["r"], r["max"]) for r in rec["rows"])), "counts": counts, "final": final(rec, rt)})
    index.sort(key=lambda x: (x["date"], x["rec"]), reverse=True)
    json.dump(index, open(os.path.join(ROOT, "index.json"), "w"), indent=2, ensure_ascii=False)
    lines = ["# Lens screening reports", "", "Archived from the Lens screening hub. Newest first.", "", "| Startup | Date | Industry | Part 1 | Final |", "|---|---|---|---|---|"]
    for x in index:
        f = f"{x['final']['total']} of 100, {x['final']['status']}" if x["final"] else "Awaiting team rating"
        lines.append(f"| [{x['name']}]({x['rec']}.md) | {x['date']} | {x['industry']} | {x['part1']} of 78 | {f} |")
    open(os.path.join(ROOT, "README.md"), "w").write("\n".join(lines) + "\n")
    print(f"archived {len(recs)} record(s); index has {len(index)}")


if __name__ == "__main__":
    main()
