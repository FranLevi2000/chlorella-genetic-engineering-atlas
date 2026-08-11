# Chlorella Genetic Engineering Atlas

A reproducible literature-discovery and monitoring workflow for finding published experimental genetic-engineering studies in **Chlorella** and closely related **Parachlorella** taxa.

The project was built to answer a deceptively difficult question:

> **What scientific papers have actually genetically modified Chlorella itself?**

Broad scholarly searches return thousands of superficially relevant records, including reviews, papers engineering other organisms with Chlorella genes, and studies that simply use already-engineered strains.

This workflow turns that search into a reproducible pipeline:

**OpenAlex → literature retrieval → deduplication → automated screening → curated database → weekly monitoring**

---

## Use the database

If you just want the literature dataset, **you do not need to run any code or repeat the OpenAlex search**.

The current results are already included in the `data/` folder:

### `data/confirmed_papers.csv`

A lightweight version of the confirmed literature database that can be viewed directly on GitHub.

### `data/chlorella_genetic_engineering_cleaned.xlsx`

The full human-reviewed database, including:

- **Confirmed papers**
- **Borderline records**
- **Excluded records**
- **Methodology**

The database records information such as publication year, paper title, species, genetic-engineering method, gene or target, authors, DOI and publication link.

---

## What the workflow does

The automated search covers terminology associated with:

- CRISPR/Cas genome editing
- genetic transformation
- Agrobacterium-mediated transformation
- electroporation
- electrotransformation
- particle bombardment / biolistics
- nuclear transformation
- overexpression
- heterologous gene expression
- historical transformation terminology

Candidate papers are then screened around one central inclusion criterion:

> **Include primary research where Chlorella or Parachlorella itself is experimentally genetically modified.**

The workflow deliberately excludes obvious reviews and many false positives where, for example, a Chlorella-derived gene is expressed in another organism but Chlorella itself is never genetically modified.

---

## Repository structure

```text
chlorella-genetic-engineering-atlas/
│
├── README.md
├── METHODOLOGY.md
├── LICENSE
├── requirements.txt
│
├── chlorella_workflow.py
├── weekly_watch.py
│
├── data/
│   ├── confirmed_papers.csv
│   ├── chlorella_genetic_engineering_cleaned.xlsx
│   └── monitoring data
│
└── .github/
    └── workflows/
        └── weekly-paper-watch.yml
```

---

## Reproduce the historical search

You **do not need to do this to use the existing database**.

The historical workflow is included so the search can be reproduced, audited, modified or adapted to another research question.

You need Python 3 and an OpenAlex API key.

Run:

```bash
python3 chlorella_workflow.py
```

The script will ask you to paste your OpenAlex API key. The key is used for that run only and is **not written to disk**.

Alternatively, set it as an environment variable:

```bash
export OPENALEX_API_KEY="your_key_here"
python3 chlorella_workflow.py
```

Individual stages can also be run separately:

```bash
python3 chlorella_workflow.py search
python3 chlorella_workflow.py screen
```

Outputs are written to `data/`.

---

## How the historical search works

### 1. High-recall literature retrieval

The workflow queries OpenAlex using multiple search strategies.

This is intentionally broad.

Relevant literature can use very different terminology across publication years, including stable transformation, electrotransformation, microprojectile bombardment, foreign-gene expression, genome editing and CRISPR/Cas9.

Taxonomic changes also mean some relevant literature now appears under names such as *Parachlorella*.

### 2. Deduplication

Records returned by multiple queries are consolidated to prevent the same paper appearing repeatedly.

### 3. Automated screening

Candidate records are screened using explicit inclusion and exclusion rules.

The automated stage classifies records as:

- `KEEP` — strong evidence of direct Chlorella genetic engineering
- `CHECK` — potentially relevant but requires verification
- `DROP` — does not meet the inclusion criteria

### 4. Human-reviewed database

Automated screening narrows the search universe, but ambiguous records are not treated as automatically resolved.

The included Excel workbook therefore preserves confirmed, borderline and excluded records separately so that final decisions remain auditable.

Full scope and screening logic are documented in `METHODOLOGY.md`.

---

# Weekly automated paper watch

The project does not need to repeat the historical search every week.

Instead, `weekly_watch.py` checks only **recently indexed literature** and applies the same screening logic.

The GitHub Actions workflow is located at:

```text
.github/workflows/weekly-paper-watch.yml
```

Every Monday it:

1. queries OpenAlex for records newly added during an overlapping 8-day window;
2. screens the new records using the `KEEP / CHECK / DROP` logic;
3. compares them against papers already seen;
4. records the updated monitoring state;
5. identifies plausible new genetic-engineering papers; and
6. opens a **GitHub Issue when a new `KEEP` or `CHECK` candidate is detected**.

This means the database can be monitored continuously without repeatedly searching the entire historical literature.

---

## Why monitor OpenAlex `created_date`?

The weekly monitor uses the date a record was **added to OpenAlex**, rather than relying only on publication date.

This matters because an older publication can be indexed by OpenAlex today.

Monitoring newly indexed records therefore reduces the chance of missing relevant literature simply because the original paper is not new.

The 8-day window also deliberately overlaps consecutive weekly runs to reduce the chance of missing records around indexing boundaries.

---

## Set up the weekly monitor

Anyone who forks this repository can run their own copy of the monitor.

Create an OpenAlex API key, then go to:

```text
Settings
→ Secrets and variables
→ Actions
→ New repository secret
```

Create a secret named:

```text
OPENALEX_API_KEY
```

Paste your OpenAlex key as the value.

The key remains private and is not committed to the repository.

Then go to the **Actions** tab and manually run **Weekly Chlorella Paper Watch** once to confirm the configuration.

After that, the scheduled Monday check runs automatically.

---

## Reusing the workflow for other research questions

Although this repository uses Chlorella genetic engineering as its worked example, the underlying architecture is reusable.

A new literature-monitoring workflow can be created by changing:

- search queries
- organism or topic terminology
- inclusion terms
- exclusion terms
- screening rules

For example, the same architecture could be adapted to questions around:

```text
microalgae + carbon capture
CRISPR + cyanobacteria
algae + wastewater treatment
microalgae + biofuel production
```

The core pipeline remains:

**retrieve → deduplicate → screen → structure → monitor**

---

## Limitations

This is a **literature-intelligence workflow, not a formal systematic review**.

OpenAlex coverage, metadata quality and abstract availability vary, particularly for older literature.

Automated screening can also produce false positives or false negatives when abstracts are unavailable or unusual terminology is used.

For this reason, the workflow does not hide uncertainty. Ambiguous records can be retained for human verification, and the final database distinguishes confirmed, borderline and excluded records.

---

## Security

API keys should never be hard-coded into the repository.

`chlorella_workflow.py` reads the OpenAlex key from an environment variable or temporary prompt.

The automated GitHub workflow accesses its key through the private repository secret:

```text
OPENALEX_API_KEY
```

Someone viewing or cloning this repository **does not have access to the repository owner's API key**. Anyone wishing to rerun or fork the workflow should use their own OpenAlex key.

---

## Why this project exists

The initial research question was simple:

> **What scientific papers have actually genetically engineered Chlorella?**

Answering it was not.

A broad literature search produced thousands of records despite the genuinely relevant experimental literature being much smaller.

This project turns that problem into a reproducible system that can identify the existing literature, make the screening decisions auditable, and **continue watching for new research as it appears**.
