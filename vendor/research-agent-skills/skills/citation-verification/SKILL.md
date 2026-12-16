---
name: citation-verification
description: Check bibliography entries against Crossref, OpenAlex and arXiv. Distinguish DOI lookups, candidate records and metadata matches; verify claim support separately. Use for .bib checks, missing DOIs or possible citation errors before submission.
license: MIT
compatibility: Python 3.9+ standard library; needs network access to api.crossref.org, api.openalex.org and export.arxiv.org.
metadata:
  version: "1.0"
  category: literature-review
  maintainer: Kalaris Labs
  author: Kalaris Labs (Sayan Chowdhury)
  tags: citations, hallucination, DOI, Crossref, OpenAlex, arXiv, references, research integrity
---
<!-- Modified by pi-workbench: separate identifier, metadata and claim checks. -->

# Citation Verification

Language models (and tired humans) produce references that look right but are
not: plausible titles that were never published, real DOIs attached to the wrong
paper, wrong years, invented co-authors. Citing a paper that does not exist can
lead to desk rejection, a correction, or a misconduct inquiry. This skill makes
verification systematic.

## Non-negotiable rules

1. **Never write a reference from memory.** Every entry must come from a
   retrievable record (Crossref, OpenAlex, arXiv, PubMed, publisher page).
2. **Separate DOI lookup from metadata matching.** `verified` requires a retrieved
   record with the same DOI, matching nonempty normalized title and first author's
   surname, and the same four-digit publication year. Normalization preserves Unicode;
   review name order, transliteration, formulas and online vs print dates manually.
3. **Report missing evidence.** List unconfirmed entries separately. Never edit the
   original bibliography without permission or invent missing fields.
4. **Check each claim separately.** Neither a lookup nor a metadata match establishes
   support. Read the relevant passage and cite its location; report inaccessible or
   unsupported claims. Also check remaining authors and publication details.

## Workflow

The script sends DOIs or title/author queries to external services. Obtain consent
before sharing confidential material. `CROSSREF_MAILTO` is optional.

```bash
export CROSSREF_MAILTO=you@university.edu   # polite pool: faster, fewer rate limits
python scripts/verify_citations.py references.bib --json citation-report.json
python scripts/verify_citations.py --doi 10.1038/nature14539 10.1126/science.aaa8415
python scripts/verify_citations.py references.bib --keys smith2020,li2023   # re-check a subset
```

Each entry gets a status:

| Status | Meaning | Action |
|---|---|---|
| `verified` | DOI and all three bibliographic fields agree | Check remaining details and claim support |
| `doi-only` | Identifier found without comparison fields (including `--doi`) | Supply the bibliography for comparison |
| `found-add-doi` | Title search suggested a DOI for matching metadata | Confirm the work and version, then recheck by DOI |
| `mismatch` | At least one comparable field differs | Check the intended work and version |
| `doi-not-found` | Neither Crossref nor OpenAlex indexed that DOI | Check the registry or publisher |
| `uncertain` | Incomplete comparison or tentative title match | Check manually |
| `unverifiable` | No DOI or comparable title | Obtain a source record |
| `not-found` | No close match among returned candidates | Try other indexes or library catalogs |
| `error` | Lookup unavailable or invalid response | Retry or check manually; absence is not established |

Exit `0` requires at least one entry and **only** `verified` metadata matches.
Exit `1` means review is needed, including DOI-only requests and suggestions.
Exit `2` means input/output error, including missing `--keys` (the batch stops
before lookup), an empty bibliography or an existing `--json` destination.

## Handling the hard cases

- **Conference papers without DOIs** (NeurIPS, ICML, ICLR, many CS venues): the script
  falls back to arXiv. Cite the proceedings version with a `url` to the official
  proceedings page, and optionally keep `eprint` for the arXiv ID.
- **Preprint vs published**: if both exist, cite the peer-reviewed version unless
  the venue asks otherwise. OpenAlex links versions of the same work.
- **Books and chapters**: check ISBN via the publisher or Open Library. Crossref covers many but not all.
- **Datasets and software**: verify DataCite DOIs (`https://api.datacite.org/dois/{doi}`) or
  Zenodo/Software Heritage identifiers.
- **Retractions**: check each DOI against Retraction Watch data (in Crossref as
  `update-to` / `relation` metadata) and never cite a retracted paper as support.
- **Non-English or old literature**: absence from these indexes is common. Confirm via
  library catalogs and document the source.

## Reporting to the user

Summarize as a table: key, status, problem, and the fix you applied or propose.
Distinguish metadata matches from claim support. Do not auto-add a suggested
DOI: title searches can return multiple editions or works with identical metadata.

## Related skills

- `bibtex-hygiene`: duplicates, missing fields, capitalization and formatting in the `.bib` file.
- `citation-management`: finding and exporting references from literature databases.
- `literature-review`: systematic searching and screening.
