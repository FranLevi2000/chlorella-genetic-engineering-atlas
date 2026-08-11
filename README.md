# Chlorella Genetic Engineering Atlas

An automated scientific literature discovery and monitoring workflow for genetic engineering research in *Chlorella* and related taxa.

The project searches scientific literature, screens papers against defined inclusion criteria, builds a structured database of relevant studies, and automatically checks for newly indexed research each week.

The current literature database is included in this repository — **you do not need to rerun the historical search to use it.**

---

## What this project does

Scientific literature searches can return thousands of superficially relevant results, even when the actual body of experimental literature is relatively small.

This workflow was built to turn that process into a reproducible pipeline:

**OpenAlex → literature retrieval → deduplication → automated screening → structured database → weekly monitoring**

The worked example focuses on papers where *Chlorella* or closely related/reclassified taxa are themselves experimentally genetically modified.

This includes approaches such as:

- CRISPR/Cas genome editing
- Agrobacterium-mediated transformation
- electroporation
- nuclear transformation
- particle bombardment / biolistics
- overexpression
- heterologous gene expression

The workflow excludes papers where, for example, a *Chlorella* gene is expressed in another organism but *Chlorella* itself is not genetically modified.

---

# Use the database

If you just want the literature dataset, **you do not need to run any code**.

Go to:

`data/`

The cleaned database contains the papers identified through the historical search and subsequent screening.

The database records information such as:

- paper title
- publication year
- authors
- species
- transformation / engineering method
- gene or target
- DOI
- publication link
- screening status

This is the main output of the project.

---

# How the workflow works

## 1. Literature discovery

`chlorella_workflow.py`

The historical workflow queries OpenAlex using multiple search strategies designed to maximise recall across different terminology used in the literature.

Candidate records are retrieved and deduplicated using publication identifiers.

The broad search intentionally prioritises recall over precision.

---

## 2. Screening

Retrieved papers are screened using explicit inclusion and exclusion logic.

### Inclusion criterion

Primary scientific research in which *Chlorella*, *Parachlorella*, or another included Chlorella-related taxon is itself experimentally genetically modified.

Examples include:

- stable or transient transformation
- CRISPR/Cas genome editing
- gene knockout/disruption
- transgene integration
- overexpression
- heterologous gene introduction
- development of genetic transformation systems

### Exclusions

The workflow removes or flags records such as:

- reviews and perspectives
- theses and dissertations
- corrigenda
- duplicate publication records
- papers engineering another organism using a gene derived from *Chlorella*
- papers where *Chlorella* is only used as biomass, feedstock or a co-culture organism
- studies of existing engineered strains where no new genetic modification is performed

More detail is available in [`METHODOLOGY.md`](METHODOLOGY.md).

---

# Automated weekly literature monitoring

The database is designed to remain useful after the initial search.

`weekly_watch.py` checks OpenAlex for **newly indexed literature from the previous eight days**.

It does not repeat the full historical search.

Instead, it:

1. searches only recently indexed records
2. applies the same relevance-screening logic
3. compares results against papers already seen
4. identifies new `KEEP` or `CHECK` candidates
5. updates the repository's monitoring data
6. creates a GitHub Issue when a plausible new paper is detected

The monitor runs automatically every Monday using GitHub Actions:

`.github/workflows/weekly-paper-watch.yml`

The eight-day search window intentionally overlaps consecutive weekly runs to reduce the chance of missing records around indexing boundaries.

---

# Running the historical search yourself

You only need to do this if you want to:

- reproduce the original search
- modify the methodology
- experiment with different search terms
- adapt the workflow to another research question

### Requirements

Python 3.12+

Install the dependencies:

```bash
pip install -r requirements.txt
```

Then run:

```bash
python chlorella_workflow.py
```

The workflow uses the OpenAlex API.

Do not store API keys directly in the source code.

---

# Running the weekly monitor

The weekly monitor is designed primarily to run through GitHub Actions.

Add an OpenAlex API key as a repository secret:

`Settings → Secrets and variables → Actions`

Create:

```text
OPENALEX_API_KEY
```

The GitHub Action can then run `weekly_watch.py` without exposing the API key publicly.

The workflow can also be triggered manually from the repository's **Actions** tab.

---

# Repository structure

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
│   └── current literature database and monitoring data
│
└── .github/
    └── workflows/
        └── weekly-paper-watch.yml
```

---

# Reusing the workflow for other scientific questions

Although this repository uses *Chlorella* genetic engineering as its worked example, the underlying architecture is reusable.

A different literature-monitoring project can be created by changing:

- search queries
- organism/topic terminology
- inclusion terms
- exclusion terms
- screening rules

The same general pipeline can then be used for topics such as:

```text
microalgae + carbon capture
CRISPR + cyanobacteria
algae + wastewater treatment
microalgae + biofuel production
```

The retrieval and monitoring infrastructure does not need to be rebuilt from scratch.

---

# Limitations

This workflow is intended as a literature discovery and monitoring tool rather than a replacement for formal systematic-review methodology.

OpenAlex coverage and metadata are not complete for every publication, particularly older literature.

Automated screening can also produce false positives or false negatives when abstracts are missing or terminology is unusual.

For this reason, uncertain records are retained as `CHECK` candidates rather than automatically treated as confirmed literature.

---

# Data sources

Literature metadata is retrieved through the OpenAlex API.

OpenAlex IDs and DOIs are retained where available to make records traceable back to their original publication metadata.

---

## Why this project exists

The initial research question was simple:

> **What scientific papers have actually genetically engineered Chlorella?**

A conventional keyword search produced thousands of results despite the relevant experimental literature being much smaller.

This project turns that search into a reproducible system that can identify the existing literature **and continue watching for new work as it appears**.
