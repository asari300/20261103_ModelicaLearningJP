"""SimpleHouse の「12 秒（コンパイル 3.4 s、積分 0.12 s）」の出どころと、それを写した場所を CI のログの写しに当てる（S191）。

標準ライブラリだけ、通信しない、omc を呼ばない。記録は data/simplehouse-run-time-2026-12/（CI の buildings ジョブのログを写した CSV と出どころ）。

- 1: 12 s・3.4 s・0.12 s を丸めて出す run は 42465933711（S025 の最初の run）で、教材が引いていた 42466555449 のログ（real 16.301 s、timeCompile 7.62 s、timeSimulation 0.153 s）からは出ない
- 2: 12 s・3.4 s・0.12 s を書く文は、run 42465933711 を引き、42466555449 を引かない（章・README・STATUS・外部ライブラリの README・図解・ノート・図のモジュール）
- 3: 16 章・演習 16 の算術（50 回、100 回、予算 1 時間と 30 分）と内訳（3.52 s、omc の合計 5.14 s、omc の外 6.98 s）が、写したログの値から出る。run ごとの揺れの幅（11.7〜21.6 s）を 16 章が書く
- 4: 12 s を `t_run` として使う図のモジュール・ノート・計算の既定値は、写したログの real の丸めと同じ
- 字数: 16 章は直す前の 4537 字（上限 4000 を超えている）を超えない
"""
import csv
import importlib.util
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/simplehouse-run-time-2026-12'
RUN_TIME = '42465933711'     # 12 s・3.4 s・0.12 s が出ているログ
RUN_FINAL = '42466555449'    # S025 の作業記録が引いていた run（2 回目の試行で全ジョブ成功）
CH16_BEFORE = 4537


def text(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def rows():
    with (DATA / 'ci_simplehouse_times.csv').open(encoding='utf-8', newline='') as f:
        out = {}
        for r in csv.DictReader(f):
            out[r['run']] = {k: (float(v) if v and k.endswith('_s') else v) for k, v in r.items()}
        return out


def module(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / 'src/Python/figures'))
    spec.loader.exec_module(m)
    return m


MARKER = re.compile(r'12 秒|12 s（CI|(?<![\d.])3\.4 s|(?<![\d.])0\.12 s')
SENTENCE_SITES = ('book/chapters/16-library-comparison.md', 'src/Modelica/external/README.md', 'doc/reports/STATUS.md', 'README.md',
                  'src/marimo/ch16_library_selection_matrix.py',
                  'book/figures/explainers/ch16-library-selection-matrix.src.html', 'book/figures/explainers/ch16-library-selection-matrix.html')
TIME_ONLY = ('book/chapters/16-library-comparison.md', 'src/marimo/ch16_library_selection_matrix.py',
             'book/figures/explainers/ch16-library-selection-matrix.src.html', 'book/figures/explainers/ch16-library-selection-matrix.html')


class WhereTheNumbersCameFrom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = rows()
        cls.t = cls.r[RUN_TIME]

    def test_the_log_of_the_first_s025_run_gives_12_s_3_4_s_and_0_12_s(self):
        self.assertEqual((round(self.t['real_s']), round(self.t['timeCompile_s'], 1), round(self.t['timeSimulation_s'], 2)), (12, 3.4, 0.12))
        self.assertEqual(round(self.t['step_s']), 12)                          # GitHub の step の所要時間も同じ

    def test_the_run_the_documents_cited_does_not_give_them(self):
        f = self.r[RUN_FINAL]
        self.assertEqual((round(f['real_s']), round(f['timeCompile_s'], 1), round(f['timeSimulation_s'], 2)), (16, 7.6, 0.15))

    def test_the_omc_fields_add_up(self):
        for run, r in self.r.items():
            if r['timeFrontend_s'] != '':
                parts = sum(r[k] for k in ('timeFrontend_s', 'timeBackend_s', 'timeSimCode_s', 'timeTemplates_s', 'timeCompile_s', 'timeSimulation_s'))
                self.assertAlmostEqual(parts, r['timeTotal_s'], delta=0.001, msg=run)   # 6 欄の和は timeTotal と 0.15 ms ずれる（欄に入らない時間）
            self.assertLess(abs(r['real_s'] - r['step_s']), 1.0, run)      # step の所要時間は real と 1 s 以内


class EverySentenceCitesTheRightRun(unittest.TestCase):
    def test_sentences_with_the_numbers_cite_the_run_that_has_them(self):
        for rel in SENTENCE_SITES:
            hits = [s for s in re.split(r'。|\n', text(rel)) if MARKER.search(s) or ".0f} s（CI" in s]
            self.assertTrue(hits, rel)
            for s in hits:
                self.assertIn(RUN_TIME, s, f'{rel}: {s[:80]}')
                self.assertNotIn(RUN_FINAL, s, f'{rel}: {s[:80]}')

    def test_the_pages_that_only_talk_about_the_time_do_not_cite_the_other_run(self):
        for rel in TIME_ONLY:
            self.assertNotIn(RUN_FINAL, text(rel), rel)
            self.assertIn(RUN_TIME, text(rel), rel)

    def test_the_figure_module_records_the_run_that_has_them(self):
        fcm = module('src/Python/figures/fig_catalog_matrix.py', 'fcm_s191')
        for string in ('12 秒', '3.4 s', '0.12 s'):
            self.assertEqual([run for s, _, run in fcm.RECORDED if s == string], [RUN_TIME], string)


class ArithmeticFromTheLog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = rows()
        cls.t = cls.r[RUN_TIME]
        cls.ch = text('book/chapters/16-library-comparison.md')
        cls.ex = text('book/exercises/16-library-comparison.md')
        reals = [r['real_s'] for r in cls.r.values()]
        cls.lo, cls.hi = min(reals), max(reals)

    def test_the_chapter_gives_the_spread_of_the_runs(self):
        self.assertIn(f'{len(self.r)} つの run', self.ch)
        self.assertIn(f'{self.lo:.1f}〜{self.hi:.1f} s', self.ch)
        self.assertIn(f'{50 * self.lo / 60:.0f}〜{50 * self.hi / 60:.0f} 分', self.ch)
        self.assertIn(f'{math.floor(3600 / self.hi)}〜{math.floor(3600 / self.lo)} 回', self.ch)

    def test_the_chapter_and_the_exercise_split_the_12_s(self):
        t = self.t
        omc = t['timeTotal_s']
        for s in (f'{round(t["timeCompile_s"], 1) + round(t["timeSimulation_s"], 2):.2f}', f'{omc:.2f}', f'{t["real_s"] - omc:.2f}', f'{omc - t["timeCompile_s"] - t["timeSimulation_s"]:.2f}'):
            self.assertIn(s, self.ch, s)
        self.assertEqual((f'{t["real_s"]:.2f}', f'{round(t["timeCompile_s"], 1) + round(t["timeSimulation_s"], 2):.2f}'), ('12.12', '3.52'))
        for s in (f'{omc:.2f}', f'{t["real_s"] - omc:.2f}'):
            self.assertIn(s, self.ex, s)

    def test_the_old_remainder_is_gone(self):
        for body in (self.ch, self.ex):
            self.assertNotIn('8.48', body)

    def test_the_budget_numbers_follow_t_run_of_12_s(self):
        fcm = module('src/Python/figures/fig_catalog_matrix.py', 'fcm_s191b')
        t = float(round(self.t['real_s']))
        self.assertEqual(fcm.T_RUN['buildings'], t)
        self.assertEqual((50 * t, 50 * t / 60, math.floor(3600 / t), 100 * t, 100 * t / 60, math.floor(1800 / t)), (600, 10, 300, 1200, 20, 150))
        v = fcm.budget_values()
        self.assertEqual((v['expr_total'], v['total_min'], v['expr_nmax'], v['ex_total'], v['ex_min'], v['ex_nmax']),
                         ('50 × 12 s = 600 s', '10 分', 'floor(3600 / 12) = 300', '100 × 12 s = 1200 s', '20 分', 'floor(1800 / 12) = 150'))

    def test_the_other_places_that_use_12_s_use_the_same_value(self):
        self.assertIn('T_RUN = 12.0', text('src/Python/figures/fig_optimization.py'))
        self.assertIn('t_run=12.0', text('src/Python/optimization/doe.py'))
        self.assertIn('"12 s（SimpleHouse の記録、16 章）": 12.0', text('src/marimo/dd_optimization_sweep.py'))

    def test_chapter_16_does_not_grow(self):
        sys.path.insert(0, str(ROOT / 'doc/sessions/S047-book-plan'))
        import inventory
        n = next(r['字'] for r in inventory.inventory() if r['n'] == 16)
        self.assertLessEqual(n, CH16_BEFORE)


if __name__ == '__main__':
    unittest.main()
