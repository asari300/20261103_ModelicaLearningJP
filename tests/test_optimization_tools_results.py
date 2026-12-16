"""GitHub の API から拾ったリポジトリの状態（data/optimization-tools/）の形と、L3-5・L3-8 のページの表との照合（S144）。通信しない。"""
import csv
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/optimization-tools'
PAGES = ROOT / 'book/deep-dive/optimization'


def table(name):
    return list(csv.DictReader((DATA / name).read_text(encoding='utf-8').splitlines()))


class Repos(unittest.TestCase):
    def setUp(self):
        self.repos = {r['repo']: r for r in table('repos.csv')}

    def test_provenance_names_the_day(self):
        prov = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual(prov['date'], '2026-12-17')
        self.assertTrue(prov['source'].startswith('GitHub REST API'))

    def test_nine_repositories_with_valid_dates(self):
        self.assertEqual(len(self.repos), 9)
        for r in self.repos.values():
            self.assertRegex(r['pushed'], r'^\d{4}-\d{2}-\d{2}$')
            self.assertGreaterEqual(r['pushed'], r['created'])
            self.assertIn(r['archived'], ('true', 'false'))
            self.assertEqual(r['default_branch'], 'master')

    def test_the_state_the_pages_rely_on(self):
        r = self.repos
        self.assertEqual({k: v['archived'] for k, v in r.items() if v['archived'] == 'true'}.keys(), {'OpenModelica/OMOptim', 'OpenModelica/OpenModelica-doc'})
        self.assertEqual(r['OpenModelica/OpenModelica-doc']['pushed'], '2019-06-17')    # S138 が見つけた値と同じ
        self.assertEqual(r['OpenModelica/OMSysIdent']['pushed'], '2021-10-14')           # S127 の値と同じ（[334]）
        self.assertEqual(r['lbl-srg/GenOpt']['pushed'], '2016-10-17')                    # S127 の値と同じ（[337]）
        self.assertEqual((r['lbl-srg/GenOpt']['latest_release_tag'], r['lbl-srg/GenOpt']['latest_release_date']), ('v3.1.1', '2016-03-30'))
        self.assertEqual((r['ibpsa/project1-boptest']['latest_release_tag'], r['ibpsa/project1-boptest']['latest_release_date']), ('v0.9.0', '2025-11-18'))

    def test_boptest_has_twelve_test_case_folders(self):
        self.assertEqual(len(table('boptest_testcases.csv')), 12)


class Distribution(unittest.TestCase):
    def test_what_the_local_packages_contain(self):
        d = {r['item']: r['present'] for r in table('omc_distribution.csv')}
        self.assertEqual(d['OMSimulator (command)'], 'yes')
        self.assertEqual(d['libomsensplugin.so (the OMSens_Qt plugin for OMEdit)'], 'yes')
        for item in ('OMOptim (command)', 'OMSysIdent (any file named OMSysIdent*)', 'Python module OMPython (system python3)', 'Python module OMSens (system python3)'):
            self.assertEqual(d[item], 'no', item)


class Pages(unittest.TestCase):
    def test_pages_say_the_day_and_that_nothing_was_installed_or_run(self):
        l35 = (PAGES / 'l3-5-om-tools.md').read_text(encoding='utf-8')
        l38 = (PAGES / 'l3-8-boptest-genopt.md').read_text(encoding='utf-8')
        for text in (l35, l38):
            self.assertIn('2026-12-17', text)
        self.assertIn('入れていません', l35)
        self.assertIn('未実行', l38)

    def test_last_push_dates_in_the_page_tables_match_the_csv(self):
        text = (PAGES / 'l3-5-om-tools.md').read_text(encoding='utf-8')
        for r in table('repos.csv'):
            name = r['repo'].split('/')[1]
            m = re.search(rf'^\| {re.escape(name)} \| [^|]+ \| (\d{{4}}-\d{{2}}-\d{{2}}) \|', text, re.M)
            if m:
                self.assertEqual(m.group(1), r['pushed'], name)


if __name__ == '__main__':
    unittest.main()
