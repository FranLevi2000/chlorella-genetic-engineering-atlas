import urllib.request
import urllib.parse
import urllib.error
import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path


# ==========================================================
# SETTINGS
# ==========================================================

API_KEY = os.environ.get("OPENALEX_API_KEY", "").strip()

if not API_KEY:
    raise RuntimeError(
        "OPENALEX_API_KEY is missing. "
        "Add it as a GitHub Actions repository secret."
    )

BASE_URL = "https://api.openalex.org/works"

folder = Path(__file__).resolve().parent
data_folder = folder / "data"
data_folder.mkdir(exist_ok=True)

seen_file = data_folder / "seen_openalex_ids.txt"
new_candidates_file = data_folder / "new_candidates.md"

# Look back 8 days to avoid missing papers near weekly boundaries
today_utc = datetime.now(timezone.utc).date()
from_date = today_utc - timedelta(days=8)

# Keep the weekly monitor lightweight
search_queries = [
    'Chlorella AND (CRISPR OR Cas9 OR "genome editing" OR "gene editing")',
    'Chlorella AND ("genetic transformation" OR transformant OR transgenic)',
    'Chlorella AND (Agrobacterium OR electroporation OR electrotransformation)',
    'Chlorella AND (overexpression OR "heterologous expression" OR "foreign gene")',
    'Parachlorella AND (CRISPR OR transformation OR transgenic)',
    'Auxenochlorella AND (CRISPR OR transformation OR transgenic)'
]


# ==========================================================
# HELPERS
# ==========================================================

def reconstruct_abstract(inverted_index):
    if not inverted_index:
        return ""

    words = []

    for word, positions in inverted_index.items():
        for position in positions:
            words.append((position, word))

    words.sort()

    return " ".join(
        word for position, word in words
    )


def clean(text):
    if not text:
        return ""

    return " ".join(
        str(text).lower().split()
    )


def get_authors(paper):
    authors = []

    for authorship in paper.get("authorships", []):
        author = authorship.get("author") or {}
        name = author.get("display_name", "")

        if name:
            authors.append(name)

    return "; ".join(authors)


def load_seen_ids():
    if not seen_file.exists():
        return set()

    with open(
        seen_file,
        "r",
        encoding="utf-8"
    ) as f:

        return {
            line.strip()
            for line in f
            if line.strip()
        }


def save_seen_ids(ids):
    with open(
        seen_file,
        "w",
        encoding="utf-8"
    ) as f:

        for openalex_id in sorted(ids):
            f.write(openalex_id + "\n")


# ==========================================================
# SCREENING TERMS
# ==========================================================

chlorella_terms = [
    "chlorella",
    "parachlorella",
    "auxenochlorella"
]


strong_engineering_terms = [
    "genetic transformation",
    "stable transformation",
    "nuclear transformation",
    "chloroplast transformation",
    "transgenic",
    "crispr",
    "cas9",
    "cas12",
    "genome editing",
    "gene editing",
    "transformant",
    "transformants",
    "agrobacterium",
    "electroporation",
    "electrotransformation",
    "particle bombardment",
    "biolistic",
    "overexpression",
    "overexpressed",
    "heterologous expression",
    "foreign gene",
    "exogenous gene",
    "stable integration"
]


review_terms = [
    "this review",
    "in this review",
    "review article",
    "mini-review",
    "minireview",
    "perspective",
    "recent advances",
    "recent progress",
    "overview"
]


other_organism_patterns = [
    "transgenic arabidopsis",
    "engineered arabidopsis",
    "arabidopsis expressing",
    "transgenic saccharomyces",
    "engineered saccharomyces",
    "saccharomyces expressing",
    "recombinant escherichia coli",
    "escherichia coli expressing",
    "e. coli expressing",
    "transgenic chlamydomonas",
    "chlamydomonas expressing",
    "xenopus oocytes",
    "transgenic soybean"
]


# ==========================================================
# CLASSIFIER
# ==========================================================

def classify_paper(title, abstract, work_type):
    title_clean = clean(title)
    abstract_clean = clean(abstract)

    combined = (
        title_clean
        + " "
        + abstract_clean
    )

    if not any(
        term in combined
        for term in chlorella_terms
    ):
        return (
            "DROP",
            "No Chlorella-related organism"
        )

    if any(
        term in combined
        for term in review_terms
    ):
        return (
            "DROP",
            "Review/perspective"
        )

    if any(
        pattern in combined
        for pattern in other_organism_patterns
    ):
        return (
            "DROP",
            "Another organism appears to be engineered"
        )

    title_has_chlorella = any(
        term in title_clean
        for term in chlorella_terms
    )

    title_has_engineering = any(
        term in title_clean
        for term in strong_engineering_terms
    )

    combined_has_engineering = any(
        term in combined
        for term in strong_engineering_terms
    )

    if (
        title_has_chlorella
        and title_has_engineering
    ):
        return (
            "KEEP",
            "Title directly indicates Chlorella engineering"
        )

    if (
        title_has_chlorella
        and combined_has_engineering
    ):
        return (
            "CHECK",
            "Chlorella and engineering evidence in record"
        )

    return (
        "DROP",
        "Insufficient evidence of direct Chlorella engineering"
    )


# ==========================================================
# OPENALEX REQUEST
# ==========================================================

def openalex_request(params):
    params["api_key"] = API_KEY

    url = (
        BASE_URL
        + "?"
        + urllib.parse.urlencode(params)
    )

    try:

        with urllib.request.urlopen(
            url,
            timeout=20
        ) as response:

            return json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as error:

        if error.code == 429:
            raise RuntimeError(
                "OpenAlex rate limit reached. "
                "Try again after the daily quota resets."
            )

        raise


# ==========================================================
# SEARCH
# ==========================================================

seen_ids = load_seen_ids()

newly_seen_ids = set()

candidate_papers = {}

successful_queries = 0

rate_limited = False


print(
    f"Checking papers newly indexed since {from_date}"
)


for query_number, query in enumerate(
    search_queries,
    start=1
):

    print(
        f"[{query_number}/{len(search_queries)}] {query}",
        flush=True
    )

    params = {
        "search": query,
        "filter": f"from_created_date:{from_date}",
        "per-page": 100
    }

    try:

        data = openalex_request(params)

    except RuntimeError as error:

        print(
            f"  ERROR: {error}",
            flush=True
        )

        if "rate limit" in str(error).lower():
            rate_limited = True
            break

        continue

    except Exception as error:

        print(
            f"  ERROR: {error}",
            flush=True
        )

        continue


    successful_queries += 1

    results = data.get(
        "results",
        []
    )

    print(
        f"  retrieved: {len(results)}",
        flush=True
    )


    for paper in results:

        openalex_id = paper.get(
            "id",
            ""
        )

        if not openalex_id:
            continue

        newly_seen_ids.add(
            openalex_id
        )


        if openalex_id in seen_ids:
            continue


        title = paper.get(
            "display_name",
            ""
        )

        abstract = reconstruct_abstract(
            paper.get(
                "abstract_inverted_index"
            )
        )

        work_type = paper.get(
            "type",
            ""
        )


        status, reason = classify_paper(
            title,
            abstract,
            work_type
        )


        if status not in [
            "KEEP",
            "CHECK"
        ]:
            continue


        doi = paper.get(
            "doi",
            ""
        )

        year = paper.get(
            "publication_year",
            ""
        )

        authors = get_authors(
            paper
        )


        candidate_papers[
            openalex_id
        ] = {

            "status": status,
            "reason": reason,
            "title": title,
            "year": year,
            "authors": authors,
            "doi": doi,
            "openalex_id": openalex_id

        }


    # Small pause between successful requests
    time.sleep(1)


# ==========================================================
# FAIL CLEARLY IF RATE-LIMITED
# ==========================================================

if rate_limited:

    raise RuntimeError(
        "Weekly literature check stopped because "
        "the OpenAlex daily rate limit was reached."
    )


if successful_queries == 0:

    raise RuntimeError(
        "No OpenAlex queries completed successfully. "
        "The literature check did not run."
    )


# ==========================================================
# UPDATE SEEN IDS
# ==========================================================

seen_ids.update(
    newly_seen_ids
)

save_seen_ids(
    seen_ids
)


# ==========================================================
# CREATE NOTIFICATION FILE
# ==========================================================

if candidate_papers:

    with open(
        new_candidates_file,
        "w",
        encoding="utf-8"
    ) as f:

        f.write(
            "# New Chlorella genetic-engineering candidates\n\n"
        )

        f.write(
            f"Checked OpenAlex records newly indexed since "
            f"**{from_date}**.\n\n"
        )


        for paper in candidate_papers.values():

            f.write(
                f"## [{paper['status']}] "
                f"{paper['title']}\n\n"
            )

            if paper["year"]:

                f.write(
                    f"- **Year:** {paper['year']}\n"
                )

            if paper["authors"]:

                f.write(
                    f"- **Authors:** {paper['authors']}\n"
                )

            f.write(
                f"- **Screen:** {paper['reason']}\n"
            )

            if paper["doi"]:

                f.write(
                    f"- **DOI:** {paper['doi']}\n"
                )

            f.write(
                f"- **OpenAlex:** {paper['openalex_id']}\n\n"
            )


else:

    if new_candidates_file.exists():
        new_candidates_file.unlink()


# ==========================================================
# SUMMARY
# ==========================================================

print()
print("================================")
print("WEEKLY WATCH COMPLETE")
print("--------------------------------")
print(
    "Successful OpenAlex queries:",
    successful_queries
)
print(
    "Newly indexed records seen:",
    len(newly_seen_ids)
)
print(
    "New plausible candidates:",
    len(candidate_papers)
)
print("================================")
