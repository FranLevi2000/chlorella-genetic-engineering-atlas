# Methodology

## Research question

Which published primary scientific studies experimentally genetically modify **Chlorella** or an in-scope closely related/reclassified **Parachlorella** taxon?

## Inclusion criterion

A record is in scope when the experiment itself creates, edits or validates a genetically modified Chlorella/Parachlorella strain or cell line. Examples include stable or transient transformation, CRISPR/Cas editing, Agrobacterium-mediated transformation, electroporation/electrotransformation, biolistics, gene overexpression, and heterologous genes expressed with Chlorella as the host.

## Exclusion criterion

Exclude records where:

- the engineered organism is not Chlorella/Parachlorella;
- Chlorella is only biomass, a co-culture partner, or the source of a gene expressed elsewhere;
- the work is a review, perspective, corrigendum, thesis/dissertation or non-paper report when the target database is peer-reviewed scientific papers;
- a preprint duplicates a later peer-reviewed publication;
- the record discusses genetic engineering without experimentally modifying Chlorella itself.

## Retrieval

Focused OpenAlex searches cover modern and historical engineering terminology. Cursor pagination is used so searches are not limited to the first result page. Records are deduplicated primarily using DOI, falling back to OpenAlex ID.

## Screening

The deterministic screen combines:

1. presence of an in-scope taxon;
2. direct genetic-engineering terminology in the title or abstract;
3. sentence-level co-occurrence of Chlorella and engineering language;
4. experimental action language indicating strain creation or editing;
5. penalties where another organism appears to be the actual engineering target;
6. a `CHECK` state for records with strong titles but missing abstracts.

Near-duplicate titles are also collapsed.

## Final verification

Automated screening is intentionally not treated as ground truth. Candidate papers are manually reviewed and placed into confirmed, borderline or excluded categories with reasons retained for auditability.

## Limitations

No bibliographic source is perfectly comprehensive. Older papers may have incomplete metadata or no indexed abstract. Taxonomic changes can also alter discoverability. A publication-grade systematic review would additionally search multiple scholarly databases, perform backward/forward citation chasing, define a formal protocol in advance, and independently verify all borderline full texts.

## Ongoing monitoring

The weekly GitHub Actions monitor uses OpenAlex `from_created_date` with an 8-day overlapping lookback. This is deliberately different from filtering only on publication date: the aim is to capture works that have just entered the OpenAlex index even if their publication date is older. Retrieved records are run through the same deterministic shortlist classifier. The repository tracks seen OpenAlex IDs to avoid repeat alerts. New `KEEP` or `CHECK` candidates create a GitHub Issue; no issue is opened when the run finds nothing plausible.
