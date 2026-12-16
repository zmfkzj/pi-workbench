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


class Safety(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / 'results.json'

    def cli(self, script, *args, code=0):
        run = subprocess.run([sys.executable, '-B', script, *args], capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stderr or run.stdout)
        return run.stdout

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
        second = io.BytesIO(b'{"results":[{"id":2}]}')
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
            (io.BytesIO(b'rawBody envKey'), 'JSON'),
            (io.BytesIO(b'{"results":[{"url":"?token=directToken"}]}'), 'withheld'),
            (io.BytesIO(b'{"results":[{}],"meta":{"next_cursor":"private%40example.org"}}'), 'withheld'),
        ]:
            with self.subTest(expected=expected):
                log = self.paginate(response, code=1, extra=('-o', str(self.output)))
                self.assertIn(expected, log)
        self.paginate(io.BytesIO(b'{"errCode":1,"errMsg":"rawBody"}'), api='europepmc', code=1)
        first = io.BytesIO(b'{"meta":{"next_cursor":"p2"},"results":[{"id":1}]}')
        self.paginate(first, URLError('rawReason'), code=1, extra=('-o', str(self.output)))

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
