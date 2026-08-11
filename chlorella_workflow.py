#!/usr/bin/env python3
"""Chlorella Genetic Engineering Atlas

A standard-library-only workflow that:
1) searches OpenAlex for candidate papers using focused queries and cursor pagination;
2) deduplicates records by DOI/OpenAlex ID;
3) applies a conservative, rule-based screen for papers where Chlorella/Parachlorella
   itself appears to be genetically modified;
4) writes both the raw candidate set and a strict shortlist as CSV files.

The final scientific inclusion decision should still be audited manually.
"""

import csv
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
RAW_FILE = DATA_DIR / "chlorella_raw_candidates.csv"
SHORTLIST_FILE = DATA_DIR / "chlorella_strict_shortlist.csv"

SEARCH_QUERIES = [
    'Chlorella AND "genetic transformation"',
    'Chlorella AND "stable transformation"',
    'Chlorella AND "nuclear transformation"',
    'Chlorella AND "chloroplast transformation"',
    'Chlorella AND transformant',
    'Chlorella AND transgenic',
    'Chlorella AND CRISPR',
    'Chlorella AND Cas9',
    'Chlorella AND "genome editing"',
    'Chlorella AND "gene editing"',
    'Chlorella AND knockout',
    'Chlorella AND Agrobacterium',
    'Chlorella AND "Agrobacterium-mediated transformation"',
    'Chlorella AND electroporation AND transformation',
    'Chlorella AND electrotransformation',
    'Chlorella AND "particle bombardment"',
    'Chlorella AND biolistic',
    'Chlorella AND "gene gun"',
    'Chlorella AND "PEG-mediated transformation"',
    'Chlorella AND "protoplast transformation"',
    'Chlorella AND "glass bead transformation"',
    'Chlorella AND "heterologous expression"',
    'Chlorella AND "foreign gene"',
    'Chlorella AND "exogenous gene"',
    'Chlorella AND "recombinant expression"',
    'Chlorella AND overexpression',
    'Chlorella AND overexpressed',
    'Chlorella AND "genetically engineered"',
    'Auxenochlorella AND "genetic transformation"',
    'Auxenochlorella AND CRISPR',
    'Auxenochlorella AND transformation',
    'Parachlorella AND "genetic transformation"',
    'Parachlorella AND CRISPR',
    'Parachlorella AND transformation',
    'Chlorella AND "DNA transformation"',
    'Chlorella AND "gene transfer"',
    'Chlorella AND "foreign DNA"',
    'Chlorella AND plasmid AND transformation',
    'Chlorella AND "selectable marker"',
    'Chlorella AND "expression vector"',
]

CHLORELLA_TERMS = ["chlorella", "auxenochlorella", "parachlorella"]
CREATION_TERMS = [
    "genetic transformation", "stable transformation", "stable genetic transformation",
    "nuclear transformation", "chloroplast transformation", "electrotransformation",
    "agrobacterium-mediated transformation", "agrobacterium mediated transformation",
    "particle bombardment", "microprojectile bombardment", "biolistic transformation",
    "crispr", "cas9", "cas12", "genome editing", "gene editing", "knockout",
    "knock-out", "gene disruption", "overexpression", "overexpressed",
    "heterologous expression", "foreign gene", "exogenous gene", "transformation vector",
    "selectable marker", "stable integration", "marker-free transformation",
]
CREATION_ACTION_TERMS = [
    "we transformed", "we generated", "we constructed", "we introduced", "we established",
    "we developed", "was transformed", "were transformed", "successfully transformed",
    "transformants were obtained", "transformants were generated", "transformants were selected",
    "was introduced into", "were introduced into", "was integrated", "were integrated",
    "was overexpressed", "were overexpressed", "gene was introduced", "gene was inserted",
    "mutant was generated", "mutants were generated", "knockout strain", "knockout mutant",
    "edited strain", "edited strains", "genome-edited", "genome edited",
]
REVIEW_TERMS = [
    "this review", "in this review", "review article", "mini-review", "minireview",
    "this perspective", "recent advances", "recent progress", "we review",
]
OTHER_ORGANISMS = [
    "arabidopsis", "saccharomyces", "escherichia coli", "e. coli", "nicotiana",
    "tobacco", "xenopus", "volvox", "chlamydomonas", "rice", "oryza",
]


def clean(text):
    return " ".join((text or "").lower().split())


def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""
    items = []
    for word, positions in inverted_index.items():
        for pos in positions:
            items.append((pos, word))
    items.sort()
    return " ".join(word for _, word in items)


def get_authors(paper):
    names = []
    for authorship in paper.get("authorships", []):
        name = (authorship.get("author") or {}).get("display_name", "")
        if name:
            names.append(name)
    return "; ".join(names)


def add_paper(store, paper, query):
    doi = paper.get("doi") or ""
    oid = paper.get("id") or ""
    key = doi or oid
    if not key:
        return
    if key not in store:
        primary = paper.get("primary_location") or {}
        source = primary.get("source") or {}
        store[key] = {
            "Title": paper.get("display_name", ""),
            "Year": paper.get("publication_year", ""),
            "Publication_date": paper.get("publication_date", ""),
            "Authors": get_authors(paper),
            "Journal": source.get("display_name", ""),
            "Type": paper.get("type", ""),
            "Abstract": reconstruct_abstract(paper.get("abstract_inverted_index")),
            "DOI": doi,
            "OpenAlex_ID": oid,
            "Landing_page": primary.get("landing_page_url", ""),
            "Cited_by_count": paper.get("cited_by_count", 0),
            "Number_of_query_hits": 1,
            "Search_queries": query,
        }
    elif query not in store[key]["Search_queries"]:
        store[key]["Search_queries"] += "; " + query
        store[key]["Number_of_query_hits"] += 1


def get_api_key():
    key = os.environ.get("OPENALEX_API_KEY", "").strip()
    if not key:
        key = input("Paste your OpenAlex API key (it will not be saved): ").strip()
    if not key:
        raise SystemExit("No OpenAlex API key supplied.")
    return key


def search_openalex(max_per_query=2000):
    api_key = get_api_key()
    store = {}
    for i, query in enumerate(SEARCH_QUERIES, 1):
        print(f"\n[{i}/{len(SEARCH_QUERIES)}] {query}")
        cursor = "*"
        retrieved = 0
        while cursor and retrieved < max_per_query:
            params = {
                "search": query,
                "per-page": 100,
                "cursor": cursor,
                "api_key": api_key,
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
            retrieved += len(results)
            cursor = (data.get("meta") or {}).get("next_cursor")
            print(f"  retrieved {retrieved}; unique candidates {len(store)}")
            time.sleep(0.1)

    rows = list(store.values())
    rows.sort(key=lambda r: (-int(r.get("Number_of_query_hits", 0) or 0),
                             -int(r.get("Cited_by_count", 0) or 0)))
    fields = list(rows[0].keys()) if rows else []
    with RAW_FILE.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved {len(rows)} unique candidates to {RAW_FILE}")


def title_similarity(a, b):
    return SequenceMatcher(None, clean(a), clean(b)).ratio()


def split_sentences(text):
    return re.split(r"(?<=[.!?])\s+", text)


def classify(title, abstract):
    title_c = clean(title)
    abstract_c = clean(abstract)
    combined = title_c + ". " + abstract_c
    if not any(t in combined for t in CHLORELLA_TERMS):
        return "DROP", 0, "No Chlorella-related organism"
    if any(t in combined for t in REVIEW_TERMS):
        return "DROP", 0, "Review/perspective"

    score = 0
    reasons = []
    title_has_chlorella = any(t in title_c for t in CHLORELLA_TERMS)
    title_has_creation = any(t in title_c for t in CREATION_TERMS)
    if title_has_chlorella and title_has_creation:
        score += 8
        reasons.append("Title directly describes Chlorella genetic modification")

    linked = 0
    for sentence in split_sentences(combined):
        if any(t in sentence for t in CHLORELLA_TERMS) and any(t in sentence for t in CREATION_TERMS):
            linked += 1
    if linked:
        score += 5
        reasons.append("Chlorella linked to engineering in title/abstract")
    if any(t in combined for t in CREATION_ACTION_TERMS):
        score += 5
        reasons.append("Experimental strain-creation language detected")

    patterns = []
    for organism in OTHER_ORGANISMS:
        patterns.extend([
            f"transgenic {organism}", f"engineered {organism}", f"{organism} expressing",
            f"{organism} overexpressing", f"{organism} was transformed",
            f"{organism} were transformed", f"recombinant {organism}",
        ])
    if any(p in combined for p in patterns):
        score -= 12
        reasons.append("Another organism appears to be engineered instead")

    if not abstract_c:
        if title_has_chlorella and title_has_creation:
            return "CHECK", 85, "Strong title evidence but no abstract"
        return "DROP", 20, "No abstract and weak title evidence"

    if score >= 12:
        return "KEEP", min(99, 75 + score), "; ".join(reasons)
    if score >= 7:
        return "CHECK", min(92, 60 + score * 2), "; ".join(reasons)
    return "DROP", max(40, 75 - score), "; ".join(reasons)


def screen_raw():
    if not RAW_FILE.exists():
        raise SystemExit(f"Raw file not found: {RAW_FILE}. Run 'search' first.")
    retained = []
    with RAW_FILE.open("r", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            status, confidence, reason = classify(row.get("Title", ""), row.get("Abstract", ""))
            if status in {"KEEP", "CHECK"}:
                row["Screen_status"] = status
                row["Screen_confidence"] = confidence
                row["Screen_reason"] = reason
                retained.append(row)

    deduped = []
    for paper in retained:
        if any(title_similarity(paper.get("Title", ""), x.get("Title", "")) >= 0.92 for x in deduped):
            continue
        deduped.append(paper)
    deduped.sort(key=lambda r: (0 if r["Screen_status"] == "KEEP" else 1,
                                -int(r["Screen_confidence"])))

    fields = list(deduped[0].keys()) if deduped else []
    with SHORTLIST_FILE.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(deduped)
    keep = sum(r["Screen_status"] == "KEEP" for r in deduped)
    check = sum(r["Screen_status"] == "CHECK" for r in deduped)
    print(f"\nShortlist saved to {SHORTLIST_FILE}")
    print(f"KEEP: {keep} | CHECK: {check} | Total: {len(deduped)}")


def main():
    mode = (sys.argv[1].lower() if len(sys.argv) > 1 else "all")
    if mode not in {"search", "screen", "all"}:
        raise SystemExit("Usage: python3 chlorella_workflow.py [search|screen|all]")
    if mode in {"search", "all"}:
        search_openalex()
    if mode in {"screen", "all"}:
        screen_raw()


if __name__ == "__main__":
    main()
