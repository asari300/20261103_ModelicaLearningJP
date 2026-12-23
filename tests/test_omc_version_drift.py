"""omc 1.27.2 の記録を 1.28.0-dev.beta.2 で回し直した差（S196）の、報告書・CSV・教材の行の照合。

標準ライブラリだけ。omc・FMPy・ネットワークは使わない。data/omc-version-drift-2026-12/ の CSV を読み、
(1) 分類を、リポジトリの 1.27.2 の記録（data/<dir>/）との比較で計算し直して要約と照合する
(2) 「同じ」の記録が、1.27.2 の記録と文字列で一致することを確かめる
(3) 報告書の表と数字が CSV と合うことを確かめる
(4) impact.csv の path:line に、その match が今もあることを確かめる。
"""
import csv
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/omc-version-drift-2026-12'
REPORT = ROOT / 'doc/reports/2026-12-23-omc-1.28-drift.md'
sys.path.insert(0, str(ROOT / 'src/Modelica/omc-version-drift'))
import compare_records as cr  # noqa: E402


def table(name):
    with (DATA / name).open(newline='') as f:
        return list(csv.DictReader(f))


SUMMARY = table('summary.csv')
RERUN = [r for r in SUMMARY if r['class'] != 'not_rerun']
OLD = [r for r in RERUN if '1.27.2' in r['old_omc']]  # 1.27.2 の記録を回し直したもの
TEXT = REPORT.read_text(encoding='utf-8')


class Classification(unittest.TestCase):
    def test_every_class_is_recomputed_from_the_two_csvs(self):
        for r in RERUN:
            cls, st, _ = cr.compare_file(r['file'], ROOT / 'data' / r['dir'] / r['file'], DATA / r['dir'] / r['file'])
            self.assertEqual(cls, r['class'], (r['dir'], r['file']))
            self.assertEqual((st['n_round'], st['n_number'], st['n_behave']),
                             (int(r['cells_round']), int(r['cells_number']), int(r['cells_behave'])), (r['dir'], r['file']))

    def test_same_means_the_strings_are_equal(self):
        same = [r for r in OLD if r['class'] == 'same']
        self.assertEqual(len(same), 16)
        for r in same:
            a = cr.read(ROOT / 'data' / r['dir'] / r['file'])
            b = cr.read(DATA / r['dir'] / r['file'])
            ign = [i for i, c in enumerate(a[0]) if c in cr.IGNORE]
            strip = lambda rows: [[cr.TMP.sub('<tmp>', c) for i, c in enumerate(row) if i not in ign] for row in rows]  # noqa: E731
            self.assertEqual(strip(a), strip(b), (r['dir'], r['file']))

    def test_round_stays_within_the_threshold(self):
        for r in OLD:
            if r['class'] == 'round':
                self.assertLessEqual(float(r['max_rel_diff']), cr.ROUND_REL, r['file'])
                self.assertEqual(int(r['cells_number']) + int(r['cells_behave']), 0, r['file'])

    def test_the_1_28_records_reproduce(self):
        new = [r for r in RERUN if '1.27.2' not in r['old_omc']]
        self.assertEqual(len(new), 8)
        self.assertEqual({r['class'] for r in new}, {'same'})

    def test_not_rerun_reasons_are_the_four_known_ones(self):
        c = Counter(r['note'] for r in SUMMARY if r['class'] == 'not_rerun')
        self.assertEqual(sum(c.values()), 99)
        self.assertEqual(c['needs FMPy (not installed; not added)'], 20)
        self.assertEqual(c['calls the GitHub API (not fetched)'], 3)

    def test_cells_csv_lists_only_the_changed_cells(self):
        cells = table('cells.csv')
        self.assertEqual(len(cells), 564)
        self.assertEqual({c['class'] for c in cells}, {'number', 'behave'})
        self.assertEqual(sum(int(r['cells_number']) + int(r['cells_behave']) for r in RERUN if int(r['rows_old'] or 0) <= 300), 564)


class Report(unittest.TestCase):
    def test_header_says_dev_version(self):
        head = TEXT[:900]
        self.assertIn('開発版', head)
        self.assertIn('1.28.0-dev', head)
        for w in ('バージョン',):
            self.assertNotIn(w, TEXT)

    def test_result_table_matches_summary(self):
        c = Counter(r['class'] for r in OLD)
        self.assertEqual(sum(c.values()), 39)
        self.assertIn('1.27.2 の記録を回し直した 39 ファイル', TEXT)
        for label, key in (('同じ（全桁）', 'same'), ('丸めの範囲で同じ', 'round'), ('数字が違う', 'number'), ('ふるまいが違う', 'behave')):
            m = re.search(r'^\| %s \| (\d+) \|' % re.escape(label), TEXT, re.M)
            self.assertIsNotNone(m, label)
            self.assertEqual(int(m.group(1)), c[key], label)

    def test_data_counts_in_the_header(self):
        self.assertIn('違ったセル 564 個', TEXT)
        self.assertIn('ふるまいの差 %d 件' % len(table('behaviour.csv')), TEXT)
        imp = table('impact.csv')
        self.assertIn('教材の行 %d 個' % len(imp), TEXT)
        self.assertIn('（%d 行、%d ファイル）' % (len(imp), len({r['path'] for r in imp})), TEXT)

    def test_every_same_and_round_file_is_named_in_the_table(self):
        rows = {'same': '| 同じ（全桁） |', 'round': '| 丸めの範囲で同じ |'}
        for want, head in rows.items():
            cell = next(r for r in TEXT.split('\n') if r.startswith(head)).split('|')[3]
            names = set(re.findall(r'[A-Za-z0-9_]+', cell))
            for r in OLD:
                if r['class'] == want:
                    self.assertIn(r['file'][:-4], names, r['file'])

    def test_cvode_numbers_in_section_4(self):
        rows = {(r['model'], r['method']): r for r in table_methods('solver-om/methods.csv')}
        for model, steps, f, err in (('RC', '55', '77', '8.099e-06'), ('Stiff2', '133', '185', '6.889e-06'), ('RoomControl', '1158', '2057', '0.02372')):
            r = rows[(model, 'auto')]
            self.assertEqual((r['steps'], r['f_calls'], r['max_error']), (steps, f, err), model)
            self.assertIn('%s / %s / %s' % (steps, f, err), TEXT)
        old = {(r['model'], r['method']): r for r in table_methods('../solver-om/methods.csv', root=True)}
        for model, steps, f, err in (('RC', '507', '511', '8.957e-07'), ('Stiff2', '581', '607', '5.523e-07'), ('RoomControl', '1552', '3075', '0.04011')):
            r = old[(model, 'cvode')]
            self.assertEqual((r['steps'], r['f_calls'], r['max_error']), (steps, f, err), model)
            self.assertIn('%s / %s / %s' % (steps, f, err), TEXT)

    def test_euler_step_statistics(self):
        new = {(r['method'], r['intervals']): r for r in table('open-causes-2026-12/euler_steps.csv')}
        self.assertEqual(new[('euler', '500')]['reported_steps'], '757')
        old = ROOT / 'data/open-causes-2026-12/euler_steps.csv'
        with old.open(newline='') as f:
            o = {(r['method'], r['intervals']): r for r in csv.DictReader(f)}
        self.assertEqual(o[('euler', '500')]['reported_steps'], '99212')
        self.assertIn('99212 → 757', TEXT)

    def test_ci_failure_is_in_the_csv(self):
        steps = table('ci_steps.csv')
        self.assertTrue(any('0.00126' in ' '.join(r.values()) for r in steps))
        self.assertIn('0.00126', TEXT)


def table_methods(rel, root=False):
    p = (ROOT / 'data' / rel.replace('../', '')) if root else DATA / rel
    with p.open(newline='') as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if r['build'] == 'default']


class Impact(unittest.TestCase):
    def test_every_listed_line_still_has_its_match(self):
        imp = table('impact.csv')
        self.assertEqual(len(imp), 145)
        cache = {}
        for r in imp:
            lines = cache.setdefault(r['path'], (ROOT / r['path']).read_text(encoding='utf-8').split('\n'))
            self.assertIn(r['match'], lines[int(r['line']) - 1], '%s:%s' % (r['path'], r['line']))

    def test_paths_cited_in_section_7_exist(self):
        sec = TEXT.split('## 7.')[1].split('## 8.')[0]
        for path, line in re.findall(r'`((?:book|src)/[^`:]+\.(?:md|py)):(\d+)`', sec):
            self.assertTrue((ROOT / path).is_file(), path)
            self.assertLessEqual(int(line), len((ROOT / path).read_text(encoding='utf-8').split('\n')), path)
        shorts = re.findall(r'`((?:deep-dive/)?[a-z0-9/-]+\.md):(\d+)`', sec)
        self.assertTrue(shorts)


class Layout(unittest.TestCase):
    def test_provenance_and_inventory(self):
        import json
        p = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.28.0-dev.beta.2', p['omc'])
        self.assertIn('4.1.0', p['msl'])
        self.assertGreaterEqual(len(table('inventory.csv')), 20)
        for sub in {r['dir'] for r in SUMMARY if r['class'] != 'not_rerun'}:
            self.assertTrue((DATA / sub / 'provenance.json').is_file() or (ROOT / 'data' / sub).is_dir(), sub)


if __name__ == '__main__':
    unittest.main()
