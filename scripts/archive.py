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


def md(rec, rt, fr):
    p1 = num(sum(pts(r["r"], r["max"]) for r in rec["rows"]))
    out = [f"# {rec['name']}", "", f"Record {rec['rec']}. Screened {rec['date']}. Website: {rec['site']}", "", rec.get("what", ""), "",
           f"- Industry: {rec.get('industry', '')}", f"- Stage: {rec.get('stage', '')}", f"- Capital: {rec.get('capital', '')}", f"- Team: {rec.get('team', '')}", "",
           f"## Part 1: {p1} of 78", "", "| Row | Criterion | Rating | Points | Finding |", "|---|---|---|---|---|"]
    for r in rec["rows"]:
        f = r.get("f", "").replace("|", "/")
        src = "; ".join(f"[{s.get('t', 'source')}]({s.get('u', '')})" for s in r.get("src", []))
        extra = ""
        if r.get("q") and r["q"].lower() != "none":
            extra += f" Step 2: {r['q']}"
        if str(r["n"]) in (rec.get("steps") or {}):
            extra += f" Mitigation: {rec['steps'][str(r['n'])]}"
        out.append(f"| {r['n']} | {r['c']} | {r['r']} | {num(pts(r['r'], r['max']))} of {r['max']} | {f} {src}{extra.replace('|', '/')} |")
    out += ["", f"Other flags: {rec.get('other') or 'None identified'}", ""]
    if rec.get("signals"):
        out += ["Signals:", *[f"- {s}" for s in rec["signals"]], ""]
    if rec.get("limited"):
        out += [f"Public evidence limited on rows: {', '.join(str(n) for n in rec['limited'])}", ""]
    out += ["## Part 2: Partnership Team", ""]
    for n, (c, mx) in HUMAN.items():
        d = (rec.get("p2") or {}).get(n, {})
        rating = (rt or {}).get(n) or "Not rated yet"
        out += [f"### Row {n}. {c} (max {mx}): {rating}", ""]
        out += [f"- {e.get('t', '')} ([{e.get('s', 'source')}]({e.get('u', '')}))" for e in d.get("ev", [])]
        if d.get("q"):
            out += ["", f"Suggested question: {d['q']}"]
        out.append("")
    if fr:
        out += ["## Final brief", "", f"Final score {fr['total']} of 100. Status: {fr['status']}. Rated by {rt.get('reviewer') or 'an unnamed reviewer'} on {rt.get('generated')}.", ""]
    else:
        out += ["Final score: awaiting Partnership Team ratings on Rows 10 and 11.", ""]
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
