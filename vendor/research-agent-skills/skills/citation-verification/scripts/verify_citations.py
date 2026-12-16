#!/usr/bin/env python3
# Modified by pi-workbench: distinguish DOI lookup, bibliographic agreement and unresolved checks.
"""Compare references with indexed metadata or look up DOI records.

A title search can only suggest candidates; inspect them before citing.

Usage:
    python verify_citations.py refs.bib                    # verify every entry
    python verify_citations.py refs.bib --keys a2020,b2021 # subset
    python verify_citations.py --doi 10.1038/nature14539   # one or more DOIs
    python verify_citations.py refs.bib --json report.json

Set CROSSREF_MAILTO=you@example.org to use Crossref's polite pool (faster, fewer 429s).
Exit codes: 0 all metadata matches, 1 needs review, 2 input/output error.
DOI-only lookups do not verify references. Claims are never checked. Standard library only.
"""

from __future__ import annotations

import argparse
import difflib
import http.client
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

UA = "research-agent-skills-citation-verification/1.0 (https://github.com/KalarisLabs/research-agent-skills)"
TITLE_WEAK = 0.75
LOOKUP_ERRORS = (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, IndexError, AttributeError, ET.ParseError)


def http_json(url: str, retries: int = 3) -> dict | None:
    mailto = os.environ.get("CROSSREF_MAILTO") if urllib.parse.urlsplit(url).hostname == "api.crossref.org" else None
    headers = {"User-Agent": UA + (f" mailto:{mailto}" if mailto else ""), "Accept": "application/json"}
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:  # noqa: S310
                data = json.loads(r.read().decode("utf-8"))
                if not isinstance(data, dict):
                    raise ValueError("invalid API response")
                return data
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return None
            if exc.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(2 ** attempt * 2)
                continue
            raise
        except urllib.error.URLError:
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
                continue
            raise
    return None


# --- minimal BibTeX reader (same grammar as bibtex-hygiene/scripts/bib_lint.py) ---
def _value(text: str, i: int) -> tuple[str, int]:
    parts = []
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if text[i] == "{":
            depth, j = 0, i
            while j < len(text):
                if text[j] == "{":
                    depth += 1
                elif text[j] == "}":
                    depth -= 1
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


def parse_bib(text: str) -> list[dict]:
    out = []
    for m in re.finditer(r"@(\w+)\s*[{(]\s*([^,\s]+)\s*,", text):
        if m.group(1).lower() in ("comment", "preamble", "string"):
            continue
        entry, i = {"_type": m.group(1).lower(), "_key": m.group(2)}, m.end()
        while True:
            fm = re.match(r"\s*([A-Za-z][\w:-]*)\s*=\s*", text[i:])
            if not fm:
                break
            v, i = _value(text, i + fm.end())
            entry[fm.group(1).lower()] = re.sub(r"\s+", " ", v).strip()
            cm = re.match(r"\s*,", text[i:])
            if not cm:
                break
            i += cm.end()
        out.append(entry)
    return out


def norm(s: str) -> str:
    # Preserve operators and TeX names: e.g. A+B and A-B must not verify as equal.
    s = unicodedata.normalize("NFC", re.sub(r"[{}]", "", s or "").casefold())
    return " ".join(s.split()) if any(ch.isalnum() for ch in s) else ""


def similarity(a: str, b: str) -> float:
    left, right = norm(a), norm(b)
    return difflib.SequenceMatcher(None, left, right).ratio() if left and right else 0.0


def first_surname(authors: str) -> str:
    first = (authors or "").split(" and ")[0].strip()
    surname = first.split(",")[0] if "," in first else (first.split()[-1] if first.split() else "")
    return norm(surname)


def crossref_record(doi: str) -> dict | None:
    data = http_json(f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='/')}")
    if data is None:  # 404; a malformed response is not a negative lookup.
        return None
    if not isinstance(data.get("message"), dict):
        raise ValueError("invalid Crossref record")
    return data["message"]


def crossref_search(title: str, author: str) -> list[dict]:
    q = urllib.parse.urlencode({"query.bibliographic": f"{title} {author}".strip(), "rows": 3,
                                "select": "DOI,title,author,issued,container-title,type"})
    data = http_json(f"https://api.crossref.org/works?{q}")
    items = data["message"]["items"]
    if not isinstance(items, list):
        raise ValueError("invalid Crossref results")
    return items


def openalex_search(title: str) -> list[dict]:
    q = urllib.parse.urlencode({"search": title, "per-page": 3, "select": "id,doi,title,publication_year,authorships"})
    data = http_json(f"https://api.openalex.org/works?{q}")
    items = data["results"]
    if not isinstance(items, list):
        raise ValueError("invalid OpenAlex results")
    return items


def arxiv_search(title: str, author: str) -> list[dict]:
    """arXiv Atom API; many ML/physics papers exist only as preprints or DOI-less proceedings."""
    query = f'ti:"{" ".join(norm(title).split()[:15])}"' + (f" AND au:{author}" if author else "")
    url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({"search_query": query, "max_results": 5})
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:  # noqa: S310
        root = ET.fromstring(r.read())  # noqa: S314
    ns = {"a": "http://www.w3.org/2005/Atom"}
    if root.tag != "{http://www.w3.org/2005/Atom}feed":
        raise ValueError("invalid arXiv results")
    out = []
    for entry in root.findall("a:entry", ns):
        arxiv_id = re.sub(r"v\d+$", "", (entry.findtext("a:id", "", ns) or "").rsplit("/abs/", 1)[-1])
        first = entry.find("a:author/a:name", ns)
        out.append({"doi": f"10.48550/arXiv.{arxiv_id}" if arxiv_id else "",
                    "title": " ".join((entry.findtext("a:title", "", ns) or "").split()),
                    "year": int((entry.findtext("a:published", "", ns) or "0")[:4] or 0) or None,
                    "first_author": norm(first.text.split()[-1]) if first is not None and first.text else ""})
    return out


def cr_fields(rec: dict) -> dict:
    authors = rec.get("author") or []
    year = None
    for k in ("published-print", "published-online", "issued"):
        parts = (rec.get(k) or {}).get("date-parts") or [[None]]
        if parts[0] and parts[0][0]:
            year = parts[0][0]
            break
    titles = rec.get("title") or [""]
    if not isinstance(titles, list):
        raise ValueError("invalid Crossref title")
    return {"doi": rec.get("DOI", ""), "title": titles[0], "year": year,
            "first_author": norm(authors[0].get("family", "")) if authors else "",
            "venue": (rec.get("container-title") or [""])[0]}


def clean_doi(value: str) -> str:
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)\s*", "", value.strip(), flags=re.I)


def oa_fields(item: dict) -> dict:
    first = ((item.get("authorships") or [{}])[0].get("author") or {}).get("display_name")
    return {"doi": clean_doi(item.get("doi") or ""), "title": item.get("title") or "",
            "year": item.get("publication_year"), "first_author": first_surname(first)}


def check_entry(e: dict) -> dict:
    title, doi = e.get("title", ""), clean_doi(e.get("doi", ""))
    year = str(e.get("year", "")).strip()
    author = first_surname(e.get("author", ""))
    problems = []
    res = {"key": e.get("_key", doi), "doi": doi, "title": title, "status": "uncertain",
           "problems": problems, "suggestion": None, "claims_checked": False}

    def compare(record: dict) -> tuple[float, bool, bool]:
        return (similarity(title, record["title"]),
                bool(re.fullmatch(r"[1-9][0-9]{3}", year)) and year == str(record["year"]),
                bool(author) and author == record["first_author"])

    def score(record: dict) -> float:
        sim, year_ok, author_ok = compare(record)
        return sim + 0.2 * year_ok + 0.2 * author_ok

    try:
        if doi:
            rec = crossref_record(doi)
            if rec is None:
                oa = http_json(f"https://api.openalex.org/works/doi:{urllib.parse.quote(doi, safe='/')}")
                if oa is None:
                    res["status"] = "doi-not-found"
                    problems.append("DOI not indexed by Crossref or OpenAlex; check the publisher or registry")
                    return res
                got = oa_fields(oa)
            else:
                got = cr_fields(rec)
            if clean_doi(got["doi"]).casefold() != doi.casefold():
                raise ValueError("missing or inconsistent record DOI")
            if not any((title, author, year)):
                res["status"] = "doi-only"
                problems.append("DOI found; no bibliography to compare")
                return res
            sim, year_ok, author_ok = compare(got)
            for field, supplied, actual, agrees in (
                ("title", norm(title), norm(got["title"]), sim == 1),
                ("year", year, got["year"], year_ok),
                ("first author", author, got["first_author"], author_ok),
            ):
                if not supplied or not actual:
                    problems.append(f"missing {field} in entry or record")
                elif not agrees:
                    res["status"] = "mismatch"
                    problems.append(f"{field} '{supplied}' vs record '{actual}'")
            if not problems:
                res["status"] = "verified"
            return res

        if not norm(title):
            res["status"] = "unverifiable"
            problems.append("no DOI and no comparable title")
            return res
        # A title search suggests candidates, never an identifier-verified citation.
        candidates = [cr_fields(item) for item in crossref_search(title, author)]
        candidates.extend(oa_fields(item) for item in openalex_search(title))
        best = max(candidates, key=score, default=None)
        if not best or compare(best) != (1.0, True, True):
            candidates.extend(arxiv_search(title, author))
            best = max(candidates, key=score, default=None)
        if best and compare(best) == (1.0, True, True) and best.get("doi"):
            res["status"] = "found-add-doi"
            res["suggestion"] = best
        elif best and similarity(title, best["title"]) >= TITLE_WEAK:
            res["suggestion"] = best
            problems.append("candidate only; confirm identifier, title, first author and year manually")
        else:
            res["status"] = "not-found"
            problems.append("no close title match in the returned results")
    except LOOKUP_ERRORS:
        res["status"] = "error"
        problems.append("lookup failed or returned an invalid record; retry or check manually")
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bib", nargs="?")
    ap.add_argument("--doi", nargs="+", default=[])
    ap.add_argument("--keys", help="comma-separated subset of citation keys")
    ap.add_argument("--json", metavar="PATH", help="write the full report as JSON")
    ap.add_argument("--delay", type=float, default=0.2, help="seconds between API calls (default 0.2)")
    args = ap.parse_args()
    if not args.bib and not args.doi:
        ap.error("give a .bib file or --doi")
    entries: list[dict] = [{"_key": d, "doi": d} for d in args.doi]
    if args.bib:
        try:
            with open(args.bib, encoding="utf-8") as fh:
                entries += parse_bib(fh.read())
        except (OSError, UnicodeDecodeError, ValueError, IndexError) as exc:
            print(f"error: cannot read {args.bib}: {exc}", file=sys.stderr)
            return 2
    if args.keys is not None:
        wanted = {key.strip() for key in args.keys.split(",")}
        if "" in wanted:
            print("error: empty citation key", file=sys.stderr)
            return 2
        missing = wanted.difference(e["_key"] for e in entries)
        if missing:
            print(f"error: missing citation keys: {', '.join(sorted(missing))}", file=sys.stderr)
            return 2
        entries = [e for e in entries if e["_key"] in wanted]
    if not entries:
        print("error: no entries to check", file=sys.stderr)
        return 2
    report = []
    for e in entries:
        r = check_entry(e)
        report.append(r)
        mark = {"verified": "OK  ", "doi-only": "DOI ", "found-add-doi": "DOI+", "mismatch": "FAIL", "doi-not-found": "FAIL",
                "not-found": "FAIL", "uncertain": "??  ", "unverifiable": "??  ", "error": "ERR "}[r["status"]]
        print(f"{mark} {r['key']}: {r['status']}")
        for p in r["problems"]:
            print(f"       - {p}")
        if r.get("suggestion") and r["status"] == "found-add-doi":
            print(f"       + candidate DOI (confirm before adding): {r['suggestion']['doi']}")
        time.sleep(args.delay)
    if args.json:
        try:
            with open(args.json, "x", encoding="utf-8") as fh:
                json.dump(report, fh, indent=2, ensure_ascii=False)
        except OSError as exc:
            print(f"error: cannot create report: {exc}", file=sys.stderr)
            return 2
    bad = [r for r in report if r["status"] != "verified"]
    print(f"\n{len(report)} checked: {len(report) - len(bad)} metadata verified, {len(bad)} need attention; claims not checked")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
