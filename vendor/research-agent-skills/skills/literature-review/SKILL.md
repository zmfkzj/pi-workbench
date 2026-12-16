---
name: literature-review
description: Conduct systematic and scoping literature reviews by searching databases, screening studies, extracting data and synthesizing findings. Look up DOIs with verify_citations.py and separately check bibliographic details and claim support. Use for literature review sections, research gaps or citation checks in a review, not for a single paper or database record.
license: MIT
allowed-tools: Read Write Edit Bash
compatibility: DOI lookup requires Python 3, requests and network access to doi.org and api.crossref.org. External search, AI figures and PDF generation use separate optional tools.
metadata:
  version: '1.8'
  category: literature-review
  maintainer: Kalaris Labs
  openclaw:
    primaryEnv: OPENROUTER_API_KEY
    envVars:
    - name: OPENROUTER_API_KEY
      required: false
      description: OpenRouter API key for the skill's LLM-powered steps.
  tags: literature review, systematic review, PubMed, arXiv, evidence synthesis, citations
---
<!-- Modified by pi-workbench: clarify DOI lookup, manual checks and optional external tools. -->

# Literature Review

## Overview

Conduct systematic, comprehensive literature reviews following rigorous academic methodology. Search multiple literature databases, synthesize findings thematically, verify all citations for accuracy, and generate professional output documents in markdown and PDF formats.

Use available, authorized search and database tools. The `parallel-cli` examples require an installed, authenticated service; otherwise use available search tools and public databases and report coverage gaps. Do not transmit confidential materials or use paid services without explicit permission.

## When to Use This Skill

Use this skill when:
- Conducting a systematic literature review for research or publication
- Synthesizing current knowledge on a specific topic across multiple sources
- Performing meta-analysis or scoping reviews
- Writing the literature review section of a research paper or thesis
- Investigating the state of the art in a research domain
- Identifying research gaps and future directions
- Requiring verified citations and professional formatting

## Figures and reporting

Use a flow diagram when required by the reporting standard (e.g., PRISMA).
Base it on recorded searches, screening counts and exclusions; reconcile counts
before drawing. A local table or diagram may be sufficient. AI figures are
optional, not a condition of completion. Ask before sending data to an external
image service or incurring costs, and check any generated figure against the records.

---

## Core Workflow

A literature review runs in seven phases, documented in full with commands and templates
in [references/core_workflow.md](references/core_workflow.md):

1. **Planning and scoping** — the question, inclusion and exclusion criteria, and scope.
2. **Systematic literature search** — multi-database searching with recorded queries.
3. **Screening and selection** — title/abstract then full-text screening with counts kept
   for the PRISMA flow.
4. **Data extraction and quality assessment** — structured extraction and risk-of-bias
   or quality appraisal.
5. **Synthesis and analysis** — thematic or quantitative synthesis across studies.
6. **Citation verification** — every citation checked against the actual source.
7. **Document generation** — assembling the review with a complete bibliography.

Record every search string and date as you go: a review that cannot reproduce its own
search is not systematic. Per-database search guidance and citation styles are in
[references/search_and_citation.md](references/search_and_citation.md), and a full worked
review is in [references/example_workflow.md](references/example_workflow.md).

### Citation checks

1. **Identifier lookup only.** With permission to query external services, run
   `python scripts/verify_citations.py review.md` on UTF-8 text. It sends extracted
   DOIs to doi.org and Crossref. Inspect extraction manually for unusual suffixes,
   punctuation and omitted references. `resolved` means the handle and a matching
   Crossref record were retrieved. `unconfirmed` includes incomplete lookups,
   outages and malformed responses; missing Crossref records do not prove that
   identifiers are invalid. Exit `0` requires at least one DOI and all lookups
   complete, `1` means none found or some unconfirmed, `2` means input/output error.
   The sibling `review_citation_report.json` is created exclusively; preserve or move
   existing reports before rerunning. Treat references to verification by this script
   in the bundled examples as DOI lookup only.
2. **Bibliography.** Compare every reference, including those without DOIs, against
   the actual source: title, authors, year, venue and version. The separate
   `citation-verification` skill can help compare `.bib` entries. Draft citations
   generated from retrieved metadata are not checked against the manuscript.
3. **Claims.** Read the relevant source passages, record their locations and check
   each claim against them. Report missing or contradictory evidence separately.
   Neither script verifies claim support.

## Best Practices

### Search Strategy
1. **Scope the search**: Use available tools for initial broad coverage before querying specialized databases
2. **Justify coverage**: Choose databases and preprint inclusion based on the protocol. A database count is not proof of completeness.
3. **Keep a search log**: Record sanitized queries, dates, result counts, failures and retrieval limits. Do not include credentials or confidential text.
4. **Test and refine**: Pilot the search before screening. Do not equate citation counts with study quality.

### Screening and Selection
1. **Use clear criteria**: Document inclusion/exclusion criteria before screening
2. **Screen systematically**: Title → Abstract → Full text
3. **Document exclusions**: Record reasons for excluding studies
4. **Consider dual screening**: For systematic reviews, have two reviewers screen independently

### Synthesis
1. **Organize thematically**: Group by themes, NOT by individual studies
2. **Synthesize across studies**: Compare, contrast, identify patterns
3. **Be critical**: Evaluate quality and consistency of evidence
4. **Identify gaps**: Note what's missing or understudied

### Quality and Reproducibility
1. **Assess study quality**: Use appropriate quality assessment tools
2. **Check all citations**: Distinguish identifier lookup, bibliographic agreement and claim support as above
3. **Document methodology**: Provide enough detail for others to reproduce
4. **Follow guidelines**: Use PRISMA for systematic reviews

### Writing
1. **Be objective**: Present evidence fairly, acknowledge limitations
2. **Be systematic**: Follow structured template
3. **Be specific**: Include numbers, statistics, effect sizes where available
4. **Be clear**: Use clear headings, logical flow, thematic organization

## Common Pitfalls to Avoid

1. **Single database search**: Misses relevant papers; always search multiple databases
2. **No search documentation**: Makes review irreproducible; document all searches
3. **Study-by-study summary**: Lacks synthesis; organize thematically instead
4. **Unverified citations**: Do not treat a resolving DOI as evidence for a claim
5. **Too broad search**: Yields thousands of irrelevant results; refine with specific terms
6. **Too narrow search**: Misses relevant papers; include synonyms and related terms
7. **Ignoring preprints**: Misses latest findings; include bioRxiv, medRxiv, arXiv
8. **No quality assessment**: Treats all evidence equally; assess and report quality
9. **Publication bias**: Only positive results published; note potential bias
10. **Outdated search**: Field evolves rapidly; clearly state search date

## Integration with Other Skills

This skill works seamlessly with other scientific skills:

### Optional Web Search & Extraction (parallel-web skill)
- **parallel-cli search**: Broad academic and general web search with domain filtering — use for initial scoping, finding papers, citation chaining, and supplementary searches
- **parallel-cli extract**: Fetch full content from paper URLs, journal websites, and preprint servers — use for reading abstracts, extracting reference lists, and verifying paper details
- **parallel-cli search --include-domains**: Academic-focused search across scholarly domains (arxiv.org, pubmed, nature.com, etc.)

### Database Access Skills
- **gget**: PubMed, bioRxiv, COSMIC, AlphaFold, Ensembl, UniProt
- **bioservices**: ChEMBL, KEGG, Reactome, UniProt, PubChem
- **datacommons-client**: Demographics, economics, health statistics

### Analysis Skills
- **pydeseq2**: RNA-seq differential expression (for methods sections)
- **scanpy**: Single-cell analysis (for methods sections)
- **anndata**: Single-cell data (for methods sections)
- **biopython**: Sequence analysis (for background sections)

### Visualization Skills
- **matplotlib**: Generate figures and plots for review
- **seaborn**: Statistical visualizations

### Writing Skills
- **brand-guidelines**: Apply institutional branding to PDF
- **internal-comms**: Adapt review for different audiences
- **venue-templates**: Access venue-specific writing style guides when preparing reviews for publication

### Venue-Specific Writing Styles

When preparing a literature review for a specific journal, consult the **venue-templates** skill for writing style guidance:
- `venue_writing_styles.md`: Master style comparison across venues
- `nature_science_style.md`: Nature/Science flowing abstract style, story-driven structure
- `cell_press_style.md`: Cell Press graphical abstracts, Highlights format
- `medical_journal_styles.md`: NEJM/Lancet/JAMA structured abstracts, PRISMA compliance

These guides help adapt your review's tone, abstract format, and structure to match the target venue's expectations.

## Resources

### Bundled Resources

**Scripts:**
- `scripts/verify_citations.py`: Extract DOIs, retrieve available records and draft citations; does not compare the manuscript or check claims
- `scripts/generate_pdf.py`: Convert markdown to professional PDF
- `scripts/search_databases.py`: Process, deduplicate, and format search results

**References:**
- `references/citation_styles.md`: Detailed citation formatting guide (APA, Nature, Vancouver, Chicago, IEEE)
- `references/database_strategies.md`: Comprehensive database search strategies

**Assets:**
- `assets/review_template.md`: Complete literature review template with all sections

### External Resources

**Guidelines:**
- PRISMA (Systematic Reviews): http://www.prisma-statement.org/
- Cochrane Handbook: https://training.cochrane.org/handbook
- AMSTAR 2 (Review Quality): https://amstar.ca/

**Tools:**
- MeSH Browser: https://meshb.nlm.nih.gov/search
- PubMed Advanced Search: https://pubmed.ncbi.nlm.nih.gov/advanced/
- Boolean Search Guide: https://www.ncbi.nlm.nih.gov/books/NBK3827/

**Citation Styles:**
- APA Style: https://apastyle.apa.org/
- Nature Portfolio: https://www.nature.com/nature-portfolio/editorial-policies/reporting-standards
- NLM/Vancouver: https://www.nlm.nih.gov/bsd/uniform_requirements.html

## Dependencies

### Optional CLI Tools
Use an authorized `parallel-cli` installation only when available.

### Required Python Packages
```bash
uv pip install requests  # For the DOI lookup script
```

### Required System Tools
```bash
# For PDF generation
brew install pandoc  # macOS
apt-get install pandoc  # Linux

# For LaTeX (PDF generation)
brew install --cask mactex  # macOS
apt-get install texlive-xetex  # Linux
```

Check dependencies:
```bash
python scripts/generate_pdf.py --check-deps
```

## Summary

This literature-review skill provides:

1. **Systematic methodology** following academic best practices
2. **Parallel-web powered search** using `parallel-cli search` for fast, broad academic literature discovery with scholarly domain filtering
3. **Multi-database integration** via existing scientific skills (gget, bioservices, datacommons-client)
4. **Citation checks** separating DOI lookup, bibliographic comparison and claim support
5. **Professional output** in markdown and PDF formats
6. **Comprehensive guidance** covering the entire review process
7. **Quality assurance** with verification and validation tools
8. **Reproducibility** through detailed documentation requirements

Conduct thorough, rigorous literature reviews that meet academic standards and provide comprehensive synthesis of current knowledge in any domain.

## Agent operating procedure

1. **Check the environment.** Confirm the research question, databases, date range and inclusion criteria.
2. **Pin down the inputs.** Confirm formats, identifiers and parameters from the data or the user. Ask rather than guess any value that changes the result.
3. **Run a small version first.** Run the search on one database with a narrow query and check that the results are relevant.
4. **Execute the full task** using the instructions and references above.
5. **Validate the result.** Every reference is retrieved from a real record with a resolvable identifier; counts and search strings are recorded.
6. **Report.** State what was run (versions, commands, parameters), what was checked, and what is still uncertain.

| If this happens | Do this |
|---|---|
| An API rate-limits or returns errors | Back off and retry, reduce the batch size, or switch database, and report the gap. |
| A function, flag or endpoint in these instructions is missing in the installed version | Check the installed version's own documentation (`help()`, `--help`, official docs), adapt, and tell the user. Never invent an API. |
| A required input, identifier or parameter is ambiguous | Ask the user, or state the assumption explicitly before running. |

**Integrity rules**

- Never fabricate results, parameters, identifiers, citations or statistics. If something cannot be run or verified, say so plainly.
- Never summarize a paper you have not retrieved; never cite from memory.
- Treat version-specific details here as possibly outdated: confirm them against the official documentation for the installed version.
- Ask before actions that cost money, consume shared GPUs or cloud quota, touch personal or patient data, or cannot be undone.

## Related skills

- `systematic-review-prisma`: Plan, run and report systematic reviews and meta-analyses to PRISMA 2020 standards.
- `citation-management`: Searches OpenAlex, PubMed, and Google Scholar, extracts metadata from DOIs, PMIDs, PMCIDs, arXiv IDs, and URLs via CrossRef, PubMed, and ar…
- `paper-lookup`: Search 18 scholarly APIs for papers, preprints, citations, open-access full text, repository records, and journal OA status, and return res…
