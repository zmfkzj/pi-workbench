"""Offline regressions for the two research citation scripts (synthetic records only)."""

import importlib.util
import io
import json
import os
import sys
import tempfile
import unicodedata
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch


SKILLS = Path(__file__).resolve().parents[1] / 'vendor/research-agent-skills/skills'
DOI = '10.0000/abc'
ENTRY = dict(doi=DOI, title='미세먼지와 수면', author='김', year='2021')
RECORD = dict(DOI=DOI, title=[ENTRY['title']], author=[{'family': '김'}], issued={'date-parts': [[2021]]})


def load(skill):
    spec = importlib.util.spec_from_file_location(skill, SKILLS / skill / 'scripts/verify_citations.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bib = load('citation-verification')
with patch.dict(sys.modules, requests=SimpleNamespace(Session=Mock)):
    review = load('literature-review')


def cli(module, *args):
    output = io.StringIO()
    with patch.object(sys, 'argv', ['verify_citations.py', *map(str, args)]), \
            redirect_stdout(output), redirect_stderr(output), patch('time.sleep'):
        return module.main(), output.getvalue()


class Bibliography(unittest.TestCase):
    def setUp(self):
        network = patch('urllib.request.urlopen', side_effect=AssertionError('unexpected network call'))
        network.start()
        self.addCleanup(network.stop)

    @patch.object(bib, 'crossref_record', return_value=RECORD)
    def test_unicode_and_required_comparisons(self, lookup):
        self.assertEqual(bib.similarity('!!!', '…'), 0)
        self.assertLess(bib.similarity('A+B 연구', 'A-B 연구'), 1)
        self.assertLess(bib.similarity(r'$\alpha$ study', r'$\beta$ study'), 1)
        decomposed = unicodedata.normalize('NFD', ENTRY['title'])
        self.assertEqual(bib.check_entry(dict(ENTRY, title=decomposed))['status'], 'verified')
        for change in (dict(title='해수면 상승'), dict(author='박'), dict(year='2020')):
            self.assertEqual(bib.check_entry(dict(ENTRY, **change))['status'], 'mismatch')
        for field in ('title', 'author', 'year'):
            self.assertEqual(bib.check_entry(dict(ENTRY, **{field: ''}))['status'], 'uncertain')
        lookup.return_value = dict(RECORD, author=[])
        self.assertEqual(bib.check_entry(ENTRY)['status'], 'uncertain')
        lookup.return_value = dict(RECORD, DOI='10.0000/other')
        self.assertEqual(bib.check_entry(ENTRY)['status'], 'error')

    @patch.object(bib, 'http_json')
    def test_lookup_not_found_vs_unavailable(self, fetch):
        fetch.return_value = None
        self.assertEqual(bib.check_entry(ENTRY)['status'], 'doi-not-found')
        fetch.return_value = {'message': None}
        self.assertEqual(bib.check_entry(ENTRY)['status'], 'error')
        fetch.side_effect = [None, TimeoutError()]
        self.assertEqual(bib.check_entry(ENTRY)['status'], 'error')
        fetch.side_effect = [None, dict(doi='https://doi.org/' + DOI, title=ENTRY['title'], publication_year=2021,
                                      authorships=[{'author': {'display_name': '김'}}])]
        self.assertEqual(bib.check_entry(ENTRY)['status'], 'verified')

    @patch.object(bib, 'http_json')
    def test_title_search_never_verifies(self, fetch):
        entry = dict(ENTRY, doi='')
        for record, status in ((RECORD, 'found-add-doi'), (dict(RECORD, author=[]), 'uncertain')):
            fetch.side_effect = [{'message': {'items': [record]}}, {'results': []}]
            with patch.object(bib, 'arxiv_search', return_value=[]):
                self.assertEqual(bib.check_entry(entry)['status'], status)
        fetch.side_effect = [{'message': {'items': []}}, {'results': []}]
        with patch.object(bib, 'arxiv_search', side_effect=TimeoutError()):
            self.assertEqual(bib.check_entry(entry)['status'], 'error')

    @patch.object(bib, 'crossref_record', return_value=RECORD)
    def test_cli_subset_and_no_clobber(self, lookup):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'refs.bib'
            path.write_text('', encoding='utf-8')
            self.assertEqual(cli(bib, path)[0], 2)
            original = '@article{ok, title={미세먼지와 수면}, author={김}, year=2021, doi={10.0000/abc}}'.encode()
            path.write_bytes(original)
            for keys in ('missing', 'ok, missing'):
                code, output = cli(bib, path, '--keys', keys)
                self.assertEqual(code, 2)
                self.assertIn('missing', output)
            lookup.assert_not_called()
            report = Path(tmp) / 'report.json'
            self.assertEqual(cli(bib, path, '--keys', 'ok', '--json', report)[0], 0)
            self.assertFalse(json.loads(report.read_bytes())[0]['claims_checked'])
            self.assertEqual(cli(bib, path, '--json', path)[0], 2)
            self.assertEqual(path.read_bytes(), original)
            code, output = cli(bib, '--doi', DOI)
            self.assertEqual(code, 1)
            self.assertIn('doi-only', output)


class Manuscript(unittest.TestCase):
    def test_extraction(self):
        text = '10.0000/abc. [test](https://doi.org/10.0000/A(1)). 10.0000/ABC; <10.0000/z>, 110.0000/bad'
        self.assertEqual(review.CitationVerifier().extract_dois(text), [DOI, '10.0000/A(1)', '10.0000/z'])

    def test_paths_and_collisions(self):
        original = '원고\r\n'.encode()
        with tempfile.TemporaryDirectory(suffix='.md') as tmp:
            for i, suffix in enumerate(('.md', '.MD', '.txt', '')):
                path = Path(tmp) / f'paper{i}{suffix}'
                report = Path(tmp) / f'paper{i}_citation_report.json'
                path.write_bytes(original)
                self.assertEqual(cli(review, path)[0], 1)
                self.assertEqual(path.read_bytes(), original)
                self.assertEqual(json.loads(report.read_bytes())['total_dois'], 0)
                report.write_bytes(b'prior report')
                self.assertEqual(cli(review, path)[0], 2)
                self.assertEqual(report.read_bytes(), b'prior report')
            report.unlink()
            os.link(path, report)
            self.assertEqual(cli(review, path)[0], 2)
            self.assertEqual(path.read_bytes(), original)

    def test_resolution_is_not_verification(self):
        handle = Mock(status_code=200, json=Mock(return_value={'responseCode': 1, 'handle': DOI}))
        record = Mock(status_code=200, json=Mock(return_value={'message': RECORD}))
        malformed = Mock(status_code=200, json=Mock(side_effect=ValueError('invalid JSON')))
        for responses, expected in (([handle, record], 0), ([handle, malformed], 1),
                                    ([handle, Mock(status_code=429)], 1), ([TimeoutError()], 1),
                                    ([Mock(status_code=404)], 1), ([malformed], 1)):
            with tempfile.TemporaryDirectory() as tmp, patch.object(review.requests, 'Session') as session:
                session.return_value.get.side_effect = responses
                path = Path(tmp) / 'paper.MD'
                path.write_text(DOI + '.', encoding='utf-8')
                self.assertEqual(cli(review, path)[0], expected)
                report = json.loads((Path(tmp) / 'paper_citation_report.json').read_bytes())
                self.assertNotIn('verified', report)
                self.assertEqual(report['resolved'], [] if expected else [DOI])
                self.assertEqual(list(report['metadata']), report['resolved'])
                if expected:
                    self.assertIn('error', report['unconfirmed'][DOI])
                    self.assertEqual(report['unconfirmed'][DOI].get('handle_resolved', False), len(responses) == 2)
                self.assertEqual(path.read_bytes(), (DOI + '.').encode())


if __name__ == '__main__':
    unittest.main()
