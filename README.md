# Chlorella Genetic Engineering Atlas

A reproducible literature-discovery workflow for finding published experimental genetic-engineering studies in **Chlorella** and closely related **Parachlorella** taxa.

The project was built to answer a deceptively difficult question: **what scientific papers have actually genetically modified Chlorella itself?** Broad scholarly searches return thousands of irrelevant records, including reviews, papers engineering other organisms with Chlorella genes, and studies that merely use already-engineered strains. This workflow narrows that search systematically.

## What it does

```mermaid
flowchart LR
    A[Focused OpenAlex queries] --> B[Cursor pagination]
    B --> C[Merge + DOI/OpenAlex deduplication]
    C --> D[Title + abstract screening]
    D --> E[KEEP / CHECK shortlist]
    E --> F[Human scientific verification]
    F --> G[Clean literature database]
```

The automated stage searches across transformation, CRISPR, Agrobacterium, electroporation, biolistics, overexpression and historical terminology. It then applies conservative rules designed around one central inclusion criterion:

> **Include primary research where Chlorella/Parachlorella itself is experimentally genetically modified.**

It deliberately excludes obvious reviews and many cases where another organism is engineered using a Chlorella-derived gene.

## Repository contents

- `chlorella_workflow.py` — end-to-end search and screening script. Uses only the Python standard library.
- `data/chlorella_genetic_engineering_cleaned.xlsx` — human-reviewed database produced during development.
- `METHODOLOGY.md` — scope, inclusion/exclusion logic, limitations and validation notes.
- `.gitignore` — prevents accidental upload of secrets and local Python files.

## Run it

You need Python 3 and a free OpenAlex API key.

### Easiest route

```bash
python3 chlorella_workflow.py
```

The script will ask you to paste your OpenAlex API key. The key is used for that run only and is **not written to disk**.

Or set it as an environment variable:

```bash
export OPENALEX_API_KEY="your_key_here"
python3 chlorella_workflow.py
```

You can also run the stages independently:

```bash
python3 chlorella_workflow.py search
python3 chlorella_workflow.py screen
```

Outputs are written into `data/`.

## Outputs

`chlorella_raw_candidates.csv` contains the broad deduplicated search universe.

`chlorella_strict_shortlist.csv` contains only records classified as `KEEP` or `CHECK` by the deterministic screen.

The included Excel workbook goes one step further: it contains a human-reviewed **Confirmed papers** sheet plus **Borderline**, **Excluded**, and **Methodology** sheets so the final decisions remain auditable.

## Why not just search “Chlorella genetic engineering”?

Because literature terminology varies dramatically across decades and databases. Relevant work may instead be described as stable transformation, electrotransformation, microprojectile bombardment, foreign-gene expression, genome editing, CRISPR/Cas9, Agrobacterium-mediated transformation, or other terms. Taxonomic changes also mean some historically relevant literature now sits under names such as *Parachlorella*.

At the same time, broad queries create large numbers of false positives. The workflow therefore prioritises **high-recall retrieval first, then strict screening**.

## Important limitation

This is a literature-intelligence workflow, **not a formal systematic review**. OpenAlex coverage, indexing quality and abstract availability vary. The automated screening is intentionally conservative but cannot replace reading ambiguous full texts. The final workbook therefore separates confirmed, borderline and excluded records instead of hiding uncertainty.

## Security

Do not hard-code API keys into this repository. `chlorella_workflow.py` reads the key from an environment variable or a temporary prompt.

## Weekly automated paper watch

The repository also contains a shareable GitHub Actions workflow at `.github/workflows/weekly-paper-watch.yml`.

Every Monday morning it:

1. queries OpenAlex for records **newly added to OpenAlex** during an overlapping 8-day window;
2. runs the same strict `KEEP / CHECK / DROP` screen used by the main workflow;
3. compares records against `data/seen_openalex_ids.txt` so the same paper does not repeatedly alert;
4. commits the updated watch state and latest matches back to the repository; and
5. opens a **GitHub Issue only when one or more new KEEP/CHECK candidates are found**.

The issue is the notification mechanism, so the monitoring itself remains visible and shareable as part of the repository. GitHub users can watch the repository/issues to receive GitHub/email notifications according to their own notification settings.

### One-time setup after uploading to GitHub

Create a free OpenAlex API key, then in your GitHub repository go to:

`Settings → Secrets and variables → Actions → New repository secret`

Create a secret named exactly:

`OPENALEX_API_KEY`

Paste your OpenAlex key as the value. The key is never committed to the repository.

Then open the **Actions** tab and run **Weekly Chlorella paper watch** manually once using `workflow_dispatch`. This confirms the secret and permissions are configured correctly. After that, the scheduled Monday run is automatic.

### Why it checks `created_date`

The watch filters on OpenAlex `from_created_date`, rather than only publication date. That means it can catch an older paper that is **newly indexed in OpenAlex**, not just papers whose publication date falls in the last week.

### Forking / sharing

Anyone can fork the repository and reproduce the weekly monitor. They only need to add their own `OPENALEX_API_KEY` repository secret and enable GitHub Actions in their fork.
