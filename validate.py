"""App idea validator for GitHub Actions.

For each idea (a keyword people would search), runs two Apify Actors and puts the numbers side by side:
  - halhalha/keyword-demand: 0-100 demand score from free public signals (Google/YouTube autocomplete, Wikipedia, Hacker News)
  - halhalha/app-keyword-competition: App Store first-page competition, interest and gap scores
Writes a ranked Markdown table, a CSV and the raw JSON.
"""
from __future__ import annotations

import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apify_run import cell, fail, flag, lines, run_actor, set_output, summary, token_or_exit  # noqa: E402

DEMAND = os.environ.get("IDEA_DEMAND_ACTOR", "halhalha~keyword-demand")
COMPETITION = os.environ.get("IDEA_COMPETITION_ACTOR", "halhalha~app-keyword-competition")
COLUMNS = ["keyword", "demandScore", "demandReading", "competitionScore", "interestScore", "gapScore", "appStoreReading",
           "topRatingsTotal", "appsUnder1000Ratings", "appsNotUpdatedInMonths", "googleLongTailCount", "wikipediaMonthlyViews"]


def main() -> int:
    token = token_or_exit()
    ideas = list(dict.fromkeys(lines("INPUT_IDEAS")))
    if not ideas:
        fail("ideas is empty. Give app ideas as search keywords, one per line (e.g. habit tracker).")
    if len(ideas) > 100:
        fail(f"{len(ideas)} ideas given; the limit is 100 per run.")
    country = (os.environ.get("INPUT_COUNTRY") or "us").strip().lower()
    language = (os.environ.get("INPUT_LANGUAGE") or "en").strip().lower()
    quick = flag("INPUT_QUICK", True)
    demand, _ = run_actor(DEMAND, token, {"keywords": ideas, "language": language, "country": country,
                                          "expandAlphabet": not quick, "includeSuggestions": False, "maxSuggestions": 0})
    comp, _ = run_actor(COMPETITION, token, {"keywords": ideas, "countries": [country], "includeTopApps": False})
    d = {str(r.get("keyword", "")).lower(): r for r in demand}
    c = {str(r.get("keyword", "")).lower(): r for r in comp}
    rows = []
    for k in ideas:
        a, b = d.get(k.lower(), {}), c.get(k.lower(), {})
        rows.append({
            "keyword": k,
            "demandScore": a.get("demandScore"), "demandReading": a.get("reading"),
            "competitionScore": b.get("competitionScore"), "interestScore": b.get("interestScore"),
            "gapScore": b.get("gapScore"), "appStoreReading": b.get("reading"),
            "topRatingsTotal": b.get("topRatingsTotal"), "appsUnder1000Ratings": b.get("appsUnder1000Ratings"),
            "appsNotUpdatedInMonths": b.get("appsNotUpdatedInMonths"),
            "googleLongTailCount": a.get("googleLongTailCount"), "wikipediaMonthlyViews": a.get("wikipediaMonthlyViews"),
            "errors": "; ".join(x for x in (a.get("error"), b.get("error")) if x) or None,
        })
    # Rank: biggest App Store gap first, then demand. Rows with missing numbers go last.
    rows.sort(key=lambda r: (r["gapScore"] is None, -(r["gapScore"] or 0), -(r["demandScore"] or 0)))
    md = [f"## App idea check ({country.upper()} App Store, {language} suggestions)", "",
          "Sorted by App Store gap (interest but a weak first page), then by demand. Scores are 0-100 and come from public signals, not search volume.", "",
          "| # | Idea | Demand | App Store competition | Interest | Gap | Reading |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        md.append(f"| {i} | {cell(r['keyword'])} | {cell(r['demandScore'])} ({cell(r['demandReading'])}) | {cell(r['competitionScore'])} | "
                  f"{cell(r['interestScore'])} | **{cell(r['gapScore'])}** | {cell(r['appStoreReading'])} |")
    errs = [r for r in rows if r["errors"]]
    if errs:
        md += ["", "Not fully checked: " + "; ".join(f"{r['keyword']} ({r['errors']})" for r in errs)]
    md += ["", "_Demand from [halhalha/keyword-demand](https://apify.com/halhalha/keyword-demand), App Store numbers from "
           "[halhalha/app-keyword-competition](https://apify.com/halhalha/app-keyword-competition) on Apify._", ""]
    summary("\n".join(md))
    out_csv = os.environ.get("INPUT_CSV") or "app-ideas.csv"
    with open(out_csv, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS + ["errors"])
        w.writeheader()
        w.writerows(rows)
    out_json = os.environ.get("INPUT_REPORT") or "app-ideas.json"
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump({"ranked": rows, "demand": demand, "appStore": comp}, fh, ensure_ascii=False, indent=1)
    set_output("best", rows[0]["keyword"] if rows and rows[0]["gapScore"] is not None else "")
    set_output("csv", out_csv)
    set_output("report", out_json)
    if len(errs) == len(rows):
        print("::error::No idea could be checked.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
