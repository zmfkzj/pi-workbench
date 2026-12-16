#!/usr/bin/env python3
# Modified by pi-workbench: safe reports and separate DOI lookup from citation verification.
"""Extract DOIs and retrieve records; does not check bibliographies or claims."""

import argparse
import json
from pathlib import Path
import re
import sys
import time
from typing import Dict, List, Tuple
from urllib.parse import quote, unquote

import requests


class CitationVerifier:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'CitationVerifier/1.0 (Literature Review Tool)'
        })

    def extract_dois(self, text: str) -> List[str]:
        """Extract unique DOI candidates, retaining balanced parentheses in suffixes."""
        dois = {}
        for match in re.finditer(r'(?<!\w)10\.[0-9]{4,9}/[\w.()/:;+%&-]+', text):
            doi = match.group().rstrip('.:;')
            # Markdown links and parenthesized prose add a closing parenthesis.
            extra = doi.count(')') - doi.count('(')
            while extra > 0 and doi.endswith(')'):
                doi = doi[:-1].rstrip('.:;')
                extra -= 1
            doi = unquote(doi)
            if doi.partition('/')[2] and not any(ch.isspace() for ch in doi):
                dois.setdefault(doi.casefold(), doi)
        return list(dois.values())

    def verify_doi(self, doi: str) -> Tuple[bool, Dict]:
        """True only for a successful handle lookup and matching Crossref record."""
        url = f"https://doi.org/api/handles/{quote(doi, safe='/')}"
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return False, {'error': f'DOI handle HTTP {response.status_code}'}
            data = response.json()
            if data.get('responseCode') != 1 or data.get('handle', '').casefold() != doi.casefold():
                return False, {'error': 'DOI handle not confirmed'}
        except (OSError, ValueError, AttributeError, TypeError):  # requests errors inherit OSError
            return False, {'error': 'DOI handle unavailable or malformed'}
        metadata = self._get_crossref_metadata(doi)
        if not metadata or 'error' in metadata:
            return False, {'handle_resolved': True, 'error': (metadata or {}).get('error', 'No Crossref record')}
        return True, metadata

    def _get_crossref_metadata(self, doi: str) -> Dict:
        """Retrieve metadata, not a comparison against the manuscript."""
        try:
            url = f"https://api.crossref.org/works/{quote(doi, safe='/')}"
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return {'error': f'Crossref HTTP {response.status_code}'}
            message = response.json()['message']
            titles = message.get('title')
            if (message.get('DOI', '').casefold() != doi.casefold() or not isinstance(titles, list)
                    or not titles or not titles[0].strip()):
                return {'error': 'Crossref identifier or title missing or inconsistent'}
            return {
                'title': titles[0],
                'authors': self._format_authors(message.get('author', [])),
                'year': self._extract_year(message),
                'journal': (message.get('container-title') or [''])[0],
                'volume': message.get('volume', ''),
                'pages': message.get('page', ''),
                'doi': doi
            }
        except (OSError, ValueError, AttributeError, TypeError, KeyError, IndexError):
            return {'error': 'Crossref unavailable or malformed'}

    def _format_authors(self, authors: List[Dict]) -> str:
        """Format author list."""
        if not authors:
            return ""

        formatted = []
        for author in authors[:3]:  # First 3 authors
            given = author.get('given', '')
            family = author.get('family', '')
            if family:
                formatted.append(f"{family}, {given[0]}." if given else family)

        if len(authors) > 3:
            formatted.append("et al.")

        return ", ".join(formatted)

    def _extract_year(self, message: Dict) -> str:
        """Extract publication year."""
        for field in ('published-print', 'published-online', 'issued'):
            date_parts = message.get(field, {}).get('date-parts')
            if date_parts and date_parts[0]:
                return str(date_parts[0][0])
        return ""

    def verify_url(self, url: str) -> Tuple[bool, int]:
        """
        Verify a URL is accessible.
        Returns (is_accessible, status_code)
        """
        try:
            response = self.session.head(url, timeout=10, allow_redirects=True)
            is_accessible = response.status_code < 400
            return is_accessible, response.status_code
        except Exception as e:
            return False, 0

    def verify_citations_in_file(self, filepath: str) -> Dict:
        """Report lookup outcomes for extracted DOIs, not verified citations."""
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        dois = self.extract_dois(content)

        report = {
            'total_dois': len(dois),
            'resolved': [],
            'unconfirmed': {},
            'scope': 'DOI and Crossref lookup only; bibliography and claims not checked',
            'metadata': {}
        }

        for doi in dois:
            print(f"Looking up DOI: {doi}")
            is_valid, metadata = self.verify_doi(doi)

            if is_valid:
                report['resolved'].append(doi)
                report['metadata'][doi] = metadata
            else:
                report['unconfirmed'][doi] = metadata

            time.sleep(0.5)  # Rate limiting

        return report

    def format_citation_apa(self, metadata: Dict) -> str:
        """Format citation in APA style."""
        authors = metadata.get('authors', '')
        year = metadata.get('year', 'n.d.')
        title = metadata.get('title', '')
        journal = metadata.get('journal', '')
        volume = metadata.get('volume', '')
        pages = metadata.get('pages', '')
        doi = metadata.get('doi', '')

        citation = f"{authors} ({year}). {title}. "
        if journal:
            citation += f"*{journal}*"
        if volume:
            citation += f", *{volume}*"
        if pages:
            citation += f", {pages}"
        if doi:
            citation += f". https://doi.org/{doi}"

        return citation

    def format_citation_nature(self, metadata: Dict) -> str:
        """Format citation in Nature style."""
        authors = metadata.get('authors', '')
        title = metadata.get('title', '')
        journal = metadata.get('journal', '')
        volume = metadata.get('volume', '')
        pages = metadata.get('pages', '')
        year = metadata.get('year', '')

        citation = f"{authors} {title}. "
        if journal:
            citation += f"*{journal}* "
        if volume:
            citation += f"**{volume}**, "
        if pages:
            citation += f"{pages} "
        if year:
            citation += f"({year})"

        return citation


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manuscript', type=Path, help='UTF-8 markdown or plain text file')
    filepath = parser.parse_args().manuscript
    output_file = filepath.with_name(filepath.stem + '_citation_report.json')
    verifier = CitationVerifier()
    try:
        if output_file.exists() or output_file.is_symlink():
            raise FileExistsError(f'report already exists: {output_file}')
        report = verifier.verify_citations_in_file(filepath)
        # Exclusive creation also protects aliases and files created during lookup.
        with output_file.open('x', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
    except (OSError, UnicodeError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 2

    print(report['scope'])
    print(f"Unique DOIs: {report['total_dois']}; resolved with records: {len(report['resolved'])}; "
          f"unconfirmed: {len(report['unconfirmed'])}")
    for doi, details in report['unconfirmed'].items():
        print(f"  - {doi}: {details['error']}")
    if report['metadata']:
        print('Draft citations from retrieved metadata (check manually):')
        for metadata in report['metadata'].values():
            print(verifier.format_citation_apa(metadata))
    print(f'Detailed report saved to: {output_file}')
    return 1 if not report['total_dois'] or report['unconfirmed'] else 0


if __name__ == "__main__":
    sys.exit(main())
