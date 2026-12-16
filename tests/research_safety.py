"""Offline CLI regressions for research review findings 2, 12 and 13."""

import io
import json
import os
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError, URLError


SKILLS = Path(__file__).resolve().parents[1] / 'vendor/research-agent-skills/skills'
PAGINATE = SKILLS / 'paper-lookup/scripts/paginate.py'
INDEX = SKILLS / 'paper-corpus-rag/scripts/paper_index.py'
PREFLIGHT = SKILLS / 'arxiv-submission/scripts/arxiv_preflight.py'


class SafetyCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / 'results.json'

    def cli(self, script, *args, code=0):
        run = subprocess.run([sys.executable, '-B', script, *args], capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stderr or run.stdout)
        return run.stdout


class PaperLookup(SafetyCase):
    def paginate(self, *responses, api='openalex', extra=(), code=0):
        args = [str(PAGINATE), '--verbose', '--api', api, '--query',
                'search=test&API%5FKEY=directKey&mailto=personal%40example.org&token=directToken', *extra]
        out, err = io.StringIO(), io.StringIO()
        with (patch.dict(os.environ, OPENALEX_API_KEY='envKey', OPENALEX_EMAIL='private@example.org',
                         CROSSREF_MAILTO='private@example.org'),
              patch.object(sys, 'argv', args), patch.object(sys, 'path', sys.path.copy()),
              patch.dict(sys.modules), patch('time.sleep'),
              patch('urllib.request.urlopen', side_effect=responses) as fetch,
              redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exit_):
            sys.modules.pop('_common', None)
            runpy.run_path(str(PAGINATE), run_name='__main__')
        self.assertEqual(exit_.exception.code, code)
        self.assertEqual(fetch.call_count, len(responses))
        result = self.output.read_text() if self.output.exists() else out.getvalue()
        self.assertNotRegex(result + out.getvalue() + err.getvalue(),
                            r'envKey|directKey|directToken|personal|private|rawBody|rawReason|Traceback')
        if code:
            self.assertFalse(self.output.exists())
            self.assertEqual(out.getvalue(), '')
            return err.getvalue()
        if api == 'openalex' and responses:
            self.assertIn('api_key=envKey', fetch.call_args.args[0].full_url)
        return json.loads(result)

    def test_paginator_dry_run_stdout_and_file(self):
        preview = self.paginate(extra=('--dry-run',))
        self.assertIn('api_key=REDACTED', preview['first_url'])
        first = io.BytesIO(b'{"meta":{"count":2,"next_cursor":"p2"},"results":[{"id":1}]}')
        second = io.BytesIO(b'{"meta":{"next_cursor":null},"results":[{"id":2}]}')
        result = self.paginate(first, second)
        self.assertIn('search=test', result['query'])
        self.assertEqual(result['records'], [{'id': 1}, {'id': 2}])
        saved = self.paginate(io.BytesIO(b'{"message":{"items":[]}}'), api='crossref',
                              extra=('-o', str(self.output)))
        self.assertIn('mailto=REDACTED', saved['query'])

    def test_paginator_failures_and_reflections(self):
        http = HTTPError('https://example.org/?api_key=envKey', 429, 'rawReason', {}, io.BytesIO(b'rawBody'))
        for response, expected in [
            (URLError('rawReason envKey'), 'could not reach'), (http, 'HTTP 429'),
            (Exception('rawReason envKey'), 'malformed response'),
            (io.BytesIO(b'rawBody envKey'), 'JSON'),
            (io.BytesIO(b'{"meta":{},"results":[{"url":"?token=directToken"}]}'), 'withheld'),
            (io.BytesIO(b'{"results":[{}],"meta":{"next_cursor":"private%40example.org"}}'), 'withheld'),
        ]:
            with self.subTest(expected=expected):
                log = self.paginate(response, code=1, extra=('-o', str(self.output)))
                self.assertIn(expected, log)
        self.paginate(io.BytesIO(b'{"errCode":1,"errMsg":"rawBody"}'), api='europepmc', code=1)
        for failure in (URLError('rawReason'), io.BytesIO(b'{"error":"rawBody envKey"}')):
            first = io.BytesIO(b'{"meta":{"next_cursor":"p2"},"results":[{"id":1}]}')
            self.paginate(first, failure, code=1, extra=('-o', str(self.output)))

    def test_paginator_rejects_malformed_pages(self):
        with patch.dict(sys.modules), patch.object(sys, 'path', sys.path.copy()):
            sys.modules.pop('_common', None)
            apis = runpy.run_path(str(PAGINATE))['APIS']
        malformed = {
            'europepmc': [dict(resultList={'result': []}), dict(hitCount=False, resultList={'result': []}),
                          dict(hitCount=0, resultList={'result': {}}), dict(errCode='envKey', errMsg='rawBody'),
                          dict(hitCount=1, resultList={'result': [None]})],
            'openalex': [dict(results=[]), dict(meta=[], results=[]), dict(meta={}, results=None),
                         dict(meta={'count': -1}, results=[]), dict(meta={}, results=['rawBody']),
                         dict(meta={'next_cursor': ['directToken']}, results=[{}])],
            'crossref': [dict(message=[]), dict(message={}), dict(message={'items': ''}),
                         dict(status='failed', message={'items': []}), dict(message={'items': [1]})],
            'biorxiv': [dict(messages=[], collection=[]), dict(messages=['rawBody'], collection=[]),
                        dict(messages=[{'status': 'rawReason'}], collection=[]),
                        dict(messages=[{'status': 'ok'}], collection={}),
                        dict(messages=[{'status': 'no articles found'}], collection=[{}]),
                        dict(messages=[{'status': 'no articles found', 'error': 'rawBody'}], collection=[]),
                        dict(messages=[{'status': 'ok', 'total': 'directToken'}], collection=[])],
        }
        for name, pages in malformed.items():
            api = apis[name]
            for payload in [None, {}, {'error': 'request rejected'}, *pages]:
                with self.subTest(api=name, payload=payload):
                    with self.assertRaises(RuntimeError) as error:
                        api.parse(payload, api.initial_state)
                    self.assertNotRegex(str(error.exception),
                                        r'envKey|rawBody|rawReason|directToken|request rejected')

    def test_paginator_empty_and_error_envelopes(self):
        for api, payload in {
            'europepmc': dict(hitCount=0, resultList={'result': []}, nextCursorMark='*'),
            'openalex': dict(meta={'count': 0}, results=[]),
            'crossref': dict(status='ok', message={'items': [], 'total-results': 0}),
            'biorxiv': dict(messages=[{'status': 'ok', 'total': '0'}], collection=[]),
            'medrxiv': dict(messages=[{'status': 'no articles found'}], collection=[]),
        }.items():
            with self.subTest(api=api):
                result = self.paginate(io.BytesIO(json.dumps(payload).encode()), api=api)
                self.assertEqual(result['records'], [])
                self.assertEqual(result['reconciliation']['pages_fetched'], 1)
                if api == 'medrxiv':
                    self.assertIsNone(result['reconciliation']['expected_total'])
                    self.assertTrue(result['reconciliation']['notes'])
                else:
                    self.assertEqual(result['reconciliation']['expected_total'], 0)
                payload['error'] = 'rawBody envKey directToken'
                self.paginate(io.BytesIO(json.dumps(payload).encode()), api=api, code=1,
                              extra=('-o', str(self.output)))

    def test_paginator_continuations(self):
        for api, pages in {
            'europepmc': [dict(hitCount=2, resultList={'result': [{'id': i}]}, nextCursorMark='p2')
                          for i in (1, 2)],
            'crossref': [dict(message={'items': [{'id': 1}], 'next-cursor': 'p2', 'total-results': 2}),
                         dict(message={'items': [{'id': 2}]})],
            'biorxiv': [dict(messages=[{'status': 'ok', 'count': 1, 'total': '2'}], collection=[{'id': i}])
                        for i in (1, 2)],
        }.items():
            with self.subTest(api=api):
                result = self.paginate(*(io.BytesIO(json.dumps(page).encode()) for page in pages), api=api)
                self.assertEqual(result['records'], [{'id': 1}, {'id': 2}])
                self.assertTrue(result['reconciliation']['complete'])
                self.assertIn('/1/json' if api == 'biorxiv' else 'p2', result['provenance']['urls'][1])


class PaperCorpus(SafetyCase):
    def test_corpus_guards_and_incremental_updates(self):
        papers, db = self.root / 'papers', self.root / 'index.sqlite'

        def index(folder, code=0):
            return self.cli(INDEX, 'index', folder, '--db', db, code=code)

        index(papers, 2)
        self.assertFalse(db.exists())
        papers.mkdir()
        paper = papers / 'one.md'
        paper.write_text('original')
        index(papers)
        before = db.read_bytes()
        other = self.root / 'other'
        other.mkdir()
        (other / paper.name).write_text('replacement')
        for folder in [self.root / 'papres', paper, other]:
            index(folder, 2)
            self.assertEqual(db.read_bytes(), before)
        paper.unlink()
        index(papers, 2)
        paper.write_text('  ')
        index(papers, 1)
        self.assertEqual(db.read_bytes(), before)
        paper.write_text('original')
        updated = papers / 'two.txt'
        updated.write_text('added')
        self.assertIn('1 unchanged', index(papers))
        paper.unlink()
        updated.write_text('updated')
        index(papers)
        with closing(sqlite3.connect(db)) as con:
            self.assertEqual(con.execute('SELECT path, n_chunks FROM docs').fetchall(), [('two.txt', 1)])
            self.assertEqual(con.execute('SELECT text FROM chunks').fetchall(), [('updated',)])
            con.execute('DROP TABLE corpus_root')  # legacy populated index
        before = db.read_bytes()
        index(other, 2)
        self.assertEqual(db.read_bytes(), before)


class ArxivSubmission(SafetyCase):
    def test_matching_bbl_only(self):
        main = self.root / 'main.tex'
        header = r'\pdfoutput=1\documentclass{article}\begin{document}'
        main.write_text(header + r'\bibliography{refs}\end{document}')
        (self.root / 'unrelated.bbl').touch()
        (self.root / 'Main.bbl').touch()
        (self.root / 'other').mkdir()
        (self.root / 'other/main.bbl').touch()
        report = json.loads(self.cli(PREFLIGHT, self.root, '--json', code=1))
        self.assertIn('main.bbl', report['findings'][0]['message'])
        (self.root / 'Main.bbl').unlink()
        (self.root / 'main.bbl').touch()
        self.cli(PREFLIGHT, self.root)
        main.rename(self.root / 'second.tex')
        self.cli(PREFLIGHT, self.root, code=1)


if __name__ == '__main__':
    unittest.main()
