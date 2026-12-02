"""04 章の接続の式と、RCComponents・HeatCapacityComponents の式の内訳を、本文・演習・package.mo に照合する（S080）。

接続の式は src/Modelica/model_counts.py が package.mo から数える。部品の式の内訳（PARTS）は MSL v4.0.0 の部品のソースを
読んで数えた値で、この試験は表の足し算を見る。合計が CI の checkModel の印字（run 46891730483、23/23 と 12/12。
リポジトリ内に記録は無く、ログからの転記）と合うことで、内訳の総数を守る。部品の中身そのものは照合しない。
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Modelica'))

import model_counts as mc

CHAPTER = (ROOT / 'book/chapters/04-acausal.md').read_text(encoding='utf-8')
EXERCISE = (ROOT / 'book/exercises/04.md').read_text(encoding='utf-8')
PACKAGE = (ROOT / 'src/Modelica/ModelicaLearningJP/package.mo').read_text(encoding='utf-8')
COUNTS = mc.count_package()
MODELS = mc.models(PACKAGE)

# 部品名: (変数, 式)。MSL v4.0.0 のソースを読んだ値（本文の表と同じ）
PARTS = {
    'RCComponents': {'source': (6, 4), 'resistor': (9, 7), 'capacitor': (6, 4), 'ground': (2, 1)},
    'HeatCapacityComponents': {'ambient': (2, 1), 'conductor': (6, 4), 'capacity': (4, 3)},
}
CI = {'RCComponents': 23, 'HeatCapacityComponents': 12, 'SpringMassComponents': 23}  # run 46891730483 の checkModel の印字


def row(name):
    m = re.search(rf'(?m)^\| {name} \| (\d+) \| (\d+) \|', CHAPTER)
    return (int(m.group(1)), int(m.group(2))) if m else None


class Breakdown(unittest.TestCase):
    def test_connection_sets_and_equations_from_package_mo(self):
        self.assertEqual((COUNTS['RCComponents']['connection_sets'], COUNTS['RCComponents']['connection_equations']), ([2, 2, 3], 7))
        self.assertEqual((COUNTS['HeatCapacityComponents']['connection_sets'], COUNTS['HeatCapacityComponents']['connection_equations']), ([2, 2], 4))

    def test_parts_plus_connections_equal_the_ci_count(self):
        for name, parts in PARTS.items():
            variables = sum(v for v, _ in parts.values())
            equations = sum(e for _, e in parts.values()) + COUNTS[name]['connection_equations']
            with self.subTest(name):
                self.assertEqual((variables, equations), (CI[name], CI[name]))

    def test_the_chapter_tables_match_parts(self):
        for name, parts in PARTS.items():
            for part, expected in parts.items():
                with self.subTest(name, part=part):
                    self.assertEqual(row(part), expected)
            totals = (sum(v for v, _ in parts.values()), sum(e for _, e in parts.values()))
            self.assertIn(f'| 部品の合計 | {totals[0]} | {totals[1]} |', CHAPTER)
            self.assertIn(f'| connect | 0 | {COUNTS[name]["connection_equations"]} |', CHAPTER)
        self.assertEqual(CHAPTER.count('| 全体 | 23 | 23 |'), 1)
        self.assertEqual(CHAPTER.count('| 全体 | 12 | 12 |'), 1)

    def test_the_chapter_quotes_the_ci_run(self):
        self.assertGreaterEqual(CHAPTER.count('run 46891730483'), 2)


class WorkedNumbers(unittest.TestCase):
    def test_initial_heat_flow_and_slope(self):
        heat = MODELS['HeatCapacityComponents']
        self.assertIn('ThermalConductor conductor(G=10)', heat)
        self.assertIn('HeatCapacitor capacity(C=1000, T(start=283.15, fixed=true))', heat)
        self.assertIn('FixedTemperature ambient(T=293.15)', heat)
        q = 10 * (293.15 - 283.15)
        self.assertAlmostEqual(q, 100.0)
        self.assertAlmostEqual(q / 1000, 0.1)
        for text in ('+100 W', '-100 W', '0.1 K/s'):
            self.assertIn(text, EXERCISE)


class ExerciseAnswers(unittest.TestCase):
    def test_three_pins_make_one_set_of_three_equations(self):
        c = mc.count_model('equation\n  connect(a, b);\n  connect(b, c);\n')
        self.assertEqual((c['connection_sets'], c['connection_equations']), ([3], 3))

    def test_without_ground_the_counts_still_balance_at_21(self):
        body = MODELS['RCComponents'].replace('    connect(source.n, ground.p);\n', '')
        c = mc.count_model(body)
        self.assertEqual((c['connection_sets'], c['connection_equations']), ([2, 2, 2], 6))
        parts = {k: v for k, v in PARTS['RCComponents'].items() if k != 'ground'}
        self.assertEqual((sum(v for v, _ in parts.values()), sum(e for _, e in parts.values()) + c['connection_equations']), (21, 21))

    def test_bad_connector_has_two_potentials_and_one_flow(self):
        bad = re.search(r'(?ms)^connector Bad\n(.*?)^end Bad;', EXERCISE).group(1)
        decls = re.findall(r'(?m)^\s*(flow\s+)?Real\s+\w+;', bad)
        self.assertEqual((sum(1 for f in decls if not f), sum(1 for f in decls if f)), (2, 1))

    def test_spring_mass_components_sets(self):
        c = COUNTS['SpringMassComponents']
        self.assertEqual((c['connection_sets'], c['connection_equations']), ([3, 3], 6))
        self.assertEqual(CI['SpringMassComponents'] - c['connection_equations'], 17)
        self.assertIn('23-6 = 17', EXERCISE)


if __name__ == '__main__':
    unittest.main()
