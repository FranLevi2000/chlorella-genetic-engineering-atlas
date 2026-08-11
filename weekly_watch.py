#!/usr/bin/env python3
"""Weekly Chlorella genetic-engineering literature watch.

Designed for GitHub Actions. It searches only works newly added to OpenAlex since
LOOKBACK_DAYS ago, applies the same deterministic screening rules as the main
workflow, compares against a tracked seen-ID file, and writes any new plausible
matches to data/latest_weekly_matches.csv plus data/weekly_issue.md.

Environment variables:
  OPENALEX_API_KEY   required
  LOOKBACK_DAYS      optional, default 8
"""

import csv
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from chlorella_workflow import SEARCH_QUERIES, add_paper, classify, title_similarity

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
SEEN_FILE = DATA_DIR / "seen_openalex_ids.txt"
MATCHES_FILE = DATA_DIR / "latest_weekly_matches.csv"
ISSUE_FILE = DATA_DIR / "weekly_issue.md"


def get_key():
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if not key:
        raise SystemExit("OPENALEX_API_KEY is required for weekly_watch.py")
    return key


def load_seen():
    if not SEEN_FILE.exists():
        return set()
    return {line.strip() for line in SEEN_FILE.read_text(encoding="utf-8").splitlines() if line.strip()}


def save_seen(seen):
    SEEN_FILE.write_text("\n".join(sorted(seen)) + "\n", encoding="utf-8")


def search_new():
    key = get_key()
    lookback = int(os.environ.get("LOOKBACK_DAYS", "8"))
    since = date.today() - timedelta(days=lookback)
    store = {}

    for i, query in enumerate(SEARCH_QUERIES, 1):
        print(f"[{i}/{len(SEARCH_QUERIES)}] {query}")
        cursor = "*"
        while cursor:
            params = {
                "search": query,
                "filter": f"from_created_date:{since.isoformat()}",
                "per-page": 100,
                "cursor": cursor,
                "api_key": key,
            }
            url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
            try:
                with urllib.request.urlopen(url, timeout=30) as response:
                    data = json.loads(response.read().decode("utf-8"))
            except Exception as exc:
                print("  request error:", exc)
                break
            results = data.get("results", [])
            if not results:
                break
            for paper in results:
                add_paper(store, paper, query)
            cursor = (data.get("meta") or {}).get("next_cursor")
            time.sleep(0.08)

    print(f"Unique newly-indexed candidates: {len(store)}")
    return list(store.values()), since


def shortlist(rows, seen):
    kept = []
    for row in rows:
        oid = (row.get("OpenAlex_ID") or "").strip()
        doi = (row.get("DOI") or "").strip()
        identity = oid or doi
        if not identity or identity in seen:
            continue
        status, confidence, reason = classify(row.get("Title", ""), row.get("Abstract", ""))
        if status not in {"KEEP", "CHECK"}:
            continue
        row["Screen_status"] = status
        row["Screen_confidence"] = confidence
        row["Screen_reason"] = reason
        kept.append(row)

    # Fuzzy-title dedupe within this week's candidates.
    deduped = []
    for paper in kept:
        if any(title_similarity(paper.get("Title", ""), x.get("Title", "")) >= 0.92 for x in deduped):
            continue
        deduped.append(paper)
    deduped.sort(key=lambda r: (0 if r["Screen_status"] == "KEEP" else 1,
                                -int(r["Screen_confidence"])))
    return deduped


def write_outputs(matches, since):
    if matches:
        fields = list(matches[0].keys())
        with MATCHES_FILE.open("w", newline="", encoding="utf-8-sig") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(matches)
    else:
        MATCHES_FILE.write_text("", encoding="utf-8")

    lines = [
        f"# New Chlorella genetic-engineering candidates ({date.today().isoformat()})",
        "",
        f"OpenAlex records newly indexed since **{since.isoformat()}** were searched and screened using the repository's strict inclusion rules.",
        "",
    ]
    if not matches:
        lines.append("No new KEEP/CHECK candidates were found.")
    else:
        lines.append(f"Found **{len(matches)}** new plausible candidate(s):")
        lines.append("")
        for r in matches:
            title = r.get("Title", "Untitled")
            year = r.get("Year", "")
            status = r.get("Screen_status", "")
            confidence = r.get("Screen_confidence", "")
            doi = r.get("DOI", "") or r.get("Landing_page", "")
            reason = r.get("Screen_reason", "")
            lines.append(f"- **[{status} {confidence}%] {title}** ({year})")
            if doi:
                lines.append(f"  - Link: {doi}")
            if reason:
                lines.append(f"  - Screen: {reason}")
    ISSUE_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    seen = load_seen()
    rows, since = search_new()
    matches = shortlist(rows, seen)
    write_outputs(matches, since)

    # Mark every newly retrieved candidate as seen so the same indexed record does
    # not repeatedly trigger later weeks. The lookback overlap protects against
    # delayed scheduling while seen IDs prevent duplicate notifications.
    for row in rows:
        identity = (row.get("OpenAlex_ID") or row.get("DOI") or "").strip()
        if identity:
            seen.add(identity)
    save_seen(seen)

    # GitHub Actions reads this to decide whether to open an issue.
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as fh:
            fh.write(f"match_count={len(matches)}\n")
    print(f"Weekly matches: {len(matches)}")


if __name__ == "__main__":
    main()
