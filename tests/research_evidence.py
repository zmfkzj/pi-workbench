"""Exercise the real writing handoff with synthetic Korean text and local records."""

import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata
import unittest

WRITING = Path(__file__).resolve().parents[1] / 'vendor/research-agent-skills/skills/scientific-writing'
TEXT = '평균 점수가 3점 증가했다.'
MARKED = TEXT + ' [claim:C001] [evidence:E001]'


class EvidenceHandoff(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sources = [dict(evidence_id=f'E00{i}', title=title, authors=['김'], year=2022,
                             source_type='report', identifiers={'url': f'https://example.invalid/{i}'},
                             locator='표 2', confidentiality='public',
                             verification=dict(status='verified', source_opened=True,
                                               verified_by='synthetic', verified_on='2022-01-01'))
                        for i, title in enumerate(['연구 결과 1', '별개 자료 1'], 1)]
        self.header = (WRITING / 'assets/claim_evidence_template.csv').read_text().splitlines()[0]
        self.claim = ['C001', '결과', 'numeric', hashlib.sha256(TEXT.encode()).hexdigest(),
                      'E001', 'verified', 'not_estimated', 'descriptive']

    def call(self, tool, *args):
        manifest = {'schema_version': '1.0', 'sources': self.sources}
        (self.root / 'sources.json').write_text(json.dumps(manifest), encoding='utf-8')
        result = subprocess.run([sys.executable, '-B', WRITING / 'scripts' / tool, *args], cwd=self.root,
                                capture_output=True, encoding='utf-8', timeout=10)
        self.assertIn(result.returncode, (0, 1), result.stderr)
        report = json.loads(result.stdout)
        self.assertNotIn('점수', json.dumps(report, ensure_ascii=False))
        self.assertEqual(result.returncode == 0, report['status'] == 'pass')
        return {issue['code'] for issue in report['issues']}

    def audit(self, text=MARKED, strict=True):
        (self.root / 'manuscript.md').write_text(text, encoding='utf-8')
        with (self.root / 'claims.csv').open('w', encoding='utf-8', newline='') as f:
            f.write(self.header + '\n')
            if self.claim:
                csv.writer(f).writerow(self.claim)
        return self.call('audit_claims.py', 'manuscript.md', 'claims.csv', 'sources.json',
                         *(['--strict'] if strict else []))

    def test_reviewed_text_and_revisions(self):
        self.assertFalse(self.audit(unicodedata.normalize('NFD', MARKED.replace(' ', '  '))))
        changed = MARKED.replace('3점', '4점')
        self.assertIn('CLAIM_TEXT_CHANGED', self.audit(changed))
        self.assertFalse(self.audit(changed, strict=False))  # backward-compatible structure check
        self.assertIn('AMBIGUOUS_CLAIM_LINE', self.audit(MARKED + '\n' + MARKED))
        self.assertIn('CLAIM_NOT_USED_IN_MANUSCRIPT', self.audit('문장 삭제'))
        self.claim = None
        self.assertIn('EMPTY_CLAIM_REGISTRY', self.audit(''))

    def test_exact_evidence_and_opened_source(self):
        self.assertIn('UNREGISTERED_CLAIM_EVIDENCE', self.audit(MARKED + ' [@E002]'))
        self.assertIn('CLAIM_MARKER_MISSING_EVIDENCE_MARKER', self.audit(MARKED.replace('E001', 'E002')))
        self.sources[0]['locator'] = ''
        self.sources[0]['verification']['source_opened'] = False
        self.assertTrue({'MISSING_SOURCE_LOCATOR', 'UNVERIFIED_CLAIM_EVIDENCE'} <= self.audit())

    def test_source_verification_calendar_date(self):
        verification = self.sources[0]['verification']
        for value in ('2026-02-30', '2025-02-29', '0000-01-01', '20260228', '2026-W09-6', None):
            with self.subTest(value=value):
                verification['verified_on'] = value
                self.assertEqual(self.audit(), {'INVALID_VERIFICATION_DATE'})
        for value in ('2026-02-28', '2024-02-29'):
            verification['verified_on'] = value
            self.assertFalse(self.audit())

    def test_completed_review_dates(self):
        manifest = json.loads((WRITING / 'assets/manuscript_manifest_template.json').read_text())
        manifest['study_design'] = 'synthetic'
        for gate in ('human_verification', 'confidentiality_review'):
            manifest[gate].update(completed=True, verified_by='synthetic')
            for value in ('2026-02-30', '2024-02-29'):
                with self.subTest(gate=gate, value=value):
                    manifest[gate]['verified_on'] = value
                    (self.root / 'draft.json').write_text(json.dumps(manifest))
                    issues = self.call('validate_manifest.py', 'draft.json')
                    self.assertEqual(issues, {'INVALID_VERIFICATION_DATE'} if value == '2026-02-30' else set())

    def test_authorship_declaration_date(self):
        data = json.loads((WRITING / 'assets/authorship_template.json').read_text())
        author = data['authors'][0]
        author.update(name='synthetic', credit_roles=['software'])
        author['authorship_criteria'] = dict.fromkeys(author['authorship_criteria'], True)
        data['corresponding_author_id'] = author['author_id']
        data['accountability'].update(all_authors_approved=True, guarantor_author_ids=[author['author_id']])
        data['ai_use'].update(human_verification_complete=True, journal_policy_checked=True)
        for declaration in data['declarations'].values():
            declaration.update(status='verified', verified_by='synthetic', verified_on='2024-02-29',
                               content_sha256='a' * 64)
        for value in ('2024-02-29', '2026-02-30', '20260228'):
            with self.subTest(value=value):
                data['declarations']['funding']['verified_on'] = value
                (self.root / 'authors.json').write_text(json.dumps(data))
                issues = self.call('validate_authorship.py', 'authors.json')
                self.assertEqual(issues, set() if value == '2024-02-29' else {'INVALID_DECLARATION_DATE'})

    def test_korean_titles_with_same_number(self):
        self.assertNotIn('POSSIBLE_DUPLICATE_TITLE', self.call('check_references.py', 'sources.json'))
        self.sources[1]['title'] = unicodedata.normalize('NFD', self.sources[0]['title'])
        self.assertIn('POSSIBLE_DUPLICATE_TITLE', self.call('check_references.py', 'sources.json'))


if __name__ == '__main__':
    unittest.main()
