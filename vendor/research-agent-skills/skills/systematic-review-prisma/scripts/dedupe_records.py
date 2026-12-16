#!/usr/bin/env python3
# Modified by pi-workbench
"""Deduplicate search exports from several databases before screening.

Reads RIS (.ris), CSV (.csv with title/doi/year/authors columns, e.g. PubMed,
Scopus, Web of Science exports) and BibTeX (.bib). Matches compatible records
by DOI or an unambiguous Unicode title + year + authors key. Retains conflicts
for review. Writes a screening CSV and prints counts and a removal log as JSON.

Usage:
    python dedupe_records.py pubmed.ris scopus.csv wos.bib -o screening.csv --summary counts.json

Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

RIS_MAP = {"TI": "title", "T1": "title", "DO": "doi", "PY": "year", "Y1": "year", "AU": "authors", "A1": "authors",
           "JO": "journal", "T2": "journal", "JF": "journal", "AB": "abstract", "N2": "abstract", "UR": "url"}


def norm_doi(d: str) -> str:
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", (d or "").strip(), flags=re.I).lower()


def normalized(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.casefold().split()))


def metadata_key(record: dict) -> tuple | None:
    title, authors = (normalized(record.get(field, "")) for field in ("title", "authors"))
    year = record.get("year", "")
    if (re.fullmatch(r"[1-9][0-9]{3}", year) and any(c.isalnum() for c in title)
            and any(c.isalpha() for c in authors)):
        return title, year, authors
    return None


def read_ris(path: Path) -> list[dict]:
    recs, cur = [], {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])  - ?(.*)$", line)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "ER":
            recs.append(cur)
            cur = {}
        elif tag in RIS_MAP:
            key = RIS_MAP[tag]
            if key == "authors":
                cur["authors"] = f"{cur['authors']}; {val}" if cur.get("authors") else val
            elif key == "year":
                cur.setdefault("year", val[:4])
            else:
                cur.setdefault(key, val)
    if cur:
        recs.append(cur)
    return recs


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for r in rows:
        low = {k.strip().lower(): (v or "").strip() for k, v in r.items() if k}
        pick = lambda *names: next((low[n] for n in names if low.get(n)), "")  # noqa: E731
        out.append({"title": pick("title", "article title", "document title", "ti"),
                    "doi": pick("doi", "do"), "year": pick("year", "publication year", "py", "publication_year")[:4],
                    "pmid": pick("pmid", "pubmed id"),
                    "authors": pick("authors", "author", "author full names", "au"),
                    "journal": pick("journal", "source title", "journal/book", "so"),
                    "abstract": pick("abstract", "ab")})
    return out


def _bib_value(text: str, i: int) -> tuple[str, int]:
    parts = []
    while True:
        while text[i].isspace():
            i += 1
        if text[i] == "{":
            depth, j = 0, i
            while True:
                depth += (text[j] == "{") - (text[j] == "}")
                if depth == 0:
                    break
                j += 1
            parts.append(text[i + 1:j])
            i = j + 1
        elif text[i] == '"':
            j = text.index('"', i + 1)
            parts.append(text[i + 1:j])
            i = j + 1
        else:
            m = re.match(r"[^,}\s#]+", text[i:])
            parts.append(m.group(0) if m else "")
            i += m.end() if m else 1
        while i < len(text) and text[i].isspace():
            i += 1
        if i < len(text) and text[i] == "#":
            i += 1
            continue
        return "".join(parts), i


def read_bib(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"@(\w+)\s*[{(]\s*([^,\s]+)\s*,", text):
        if m.group(1).lower() in ("comment", "string", "preamble"):
            continue
        f, i = {}, m.end()
        while True:
            fm = re.match(r"\s*([A-Za-z][\w:-]*)\s*=\s*", text[i:])
            if not fm:
                break
            v, i = _bib_value(text, i + fm.end())
            f[fm.group(1).lower()] = re.sub(r"\s+", " ", re.sub(r"(?<!\\)[{}]", "", v)).strip()
            cm = re.match(r"\s*,", text[i:])
            if not cm:
                break
            i += cm.end()
        out.append({"title": f.get("title", ""), "doi": f.get("doi", ""), "year": f.get("year", "")[:4],
                    "pmid": f.get("pmid", ""),
                    "authors": f.get("author", ""), "journal": f.get("journal", f.get("booktitle", "")),
                    "abstract": f.get("abstract", "")})
    return out


READERS = {".ris": read_ris, ".txt": read_ris, ".csv": read_csv, ".bib": read_bib}


def deduplicate(records: list[dict]) -> tuple[list[dict], list[dict]]:
    # Inspect the whole export before attaching DOI-less records to a candidate.
    dois = defaultdict(set)
    for r in records:
        r["_doi"] = norm_doi(r.get("doi", ""))
        r["_key"] = metadata_key(r)
        if r.get("doi") and not re.fullmatch(r"10\.[0-9]{4,9}/\S+", r["_doi"]):
            r["dedup_review"] = "invalid DOI"
        elif r["_doi"] and r["_key"]:
            dois[r["_key"]].add(r["_doi"])

    groups = defaultdict(list)
    for r in records:
        doi, key = r["_doi"], r["_key"]
        if "dedup_review" in r:
            continue
        if doi:
            groups[doi].append(r)
        elif not key:
            r["dedup_review"] = "incomplete metadata"
        elif len(dois[key]) > 1:
            r["dedup_review"] = "multiple candidate DOIs"
        else:
            groups[next(iter(dois[key]), key)].append(r)

    # A partial record must never bridge two conflicting records, in either order.
    for group in groups.values():
        if len(group) < 2:
            continue
        for field in ("title", "authors", "year", "journal", "pmid"):
            if len({normalized(r[field]) for r in group if r.get(field)}) > 1:
                for r in group:
                    r["dedup_review"] = f"conflicting {field}"
                break
        else:
            # Prefer a record that directly supports both kinds of match in the audit log.
            original = next((r for r in group if r["_doi"] and r["_key"]), group[0])
            original["sources"] = ";".join(dict.fromkeys(r["source_id"] for r in group))
            for r in group:
                if r is not original:
                    r["_duplicate_of"] = original

    kept = [r for r in records if "_duplicate_of" not in r]
    for index, r in enumerate(kept, 1):
        r["record_id"] = f"R{index:05d}"
        r.setdefault("sources", r["source_id"])

    removals = []
    for r in records:
        if "_duplicate_of" not in r:
            continue
        original = r["_duplicate_of"]
        reason = "doi" if r["_doi"] else "title_year_authors"
        removals.append({"source_id": r["source_id"], "source_record": r["source_record"],
                         "kept_record_id": original["record_id"], "reason": reason})
        for field in ("title", "year", "doi", "pmid", "abstract", "journal", "authors"):
            if not original.get(field) and r.get(field):
                original[field] = r[field]
    return kept, removals


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=Path("deduplicated.csv"))
    ap.add_argument("--summary", type=Path, help="save the JSON counts, source paths and removal log")
    args = ap.parse_args()

    # A rerun must not replace an input or previously screened decisions.
    targets = [args.output] + ([args.summary] if args.summary else [])
    if len({p.resolve() for p in targets}) != len(targets) or any(p.exists() or p.is_symlink() for p in targets):
        ap.error("choose distinct, unused CSV and summary paths")

    records = []
    per_source, source_paths = {}, {}
    for index, path in enumerate(args.inputs, 1):
        reader = READERS.get(path.suffix.lower())
        if not reader:
            print(f"error: unsupported file type {path.suffix} ({path})", file=sys.stderr)
            return 2
        try:
            recs = reader(path)
        except (OSError, csv.Error, IndexError, ValueError) as exc:
            print(f"error: {path}: {exc}", file=sys.stderr)
            return 2
        source_id = f"S{index:04d}"
        per_source[source_id] = len(recs)
        source_paths[source_id] = str(path)
        for number, r in enumerate(recs, 1):
            r.update(source_id=source_id, source_record=number)
            records.append(r)

    merged, removals = deduplicate(records)
    fields = ["record_id", "title", "authors", "year", "journal", "doi", "pmid", "sources", "abstract",
              "source_id", "source_record", "dedup_review",
              "screen_title_abstract", "screen_full_text", "exclusion_reason"]
    with args.output.open("x", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(merged)
    summary = {"per_source": per_source, "source_paths": source_paths, "records_identified": len(records),
               "duplicates_removed": len(removals), "records_to_screen": len(merged), "removals": removals}
    if args.summary:
        with args.summary.open("x", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
