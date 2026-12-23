"""06 章の数（パッケージの構成、replaceable・redeclare、ThermalPlant の入出力）を、実在のファイルから数え直して本文・演習と照合する（S081）。

MSL の extends の段数は手元のライブラリを読んだもので、ここでは見ない（CI の core に MSL は無い）。
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Modelica'))

import model_counts as mc

CHAPTER = (ROOT / 'book/chapters/06-design.md').read_text(encoding='utf-8')
EXERCISE = (ROOT / 'book/exercises/06.md').read_text(encoding='utf-8')
PACKAGE_DIR = ROOT / 'src/Modelica/ModelicaLearningJP'
PACKAGE = (PACKAGE_DIR / 'package.mo').read_text(encoding='utf-8')
PLANT = (ROOT / 'src/Modelica/ThermalPlant/ThermalPlant.mo').read_text(encoding='utf-8')
MODELS = mc.models(PACKAGE)
COUNTS = mc.count_package()


def words(text, *names):
    return sum(len(re.findall(rf'\b{n}\b', text)) for n in names)


class PackageStructure(unittest.TestCase):
    def test_package_order_lists_the_models_in_the_same_order(self):
        order = (PACKAGE_DIR / 'package.order').read_text(encoding='utf-8').split()
        self.assertEqual(order, list(MODELS))
        self.assertEqual(len(order), 8)

    def test_the_package_has_no_extends_partial_or_block(self):
        self.assertEqual((words(PACKAGE, 'extends'), words(PACKAGE, 'partial'), words(PACKAGE, 'block')), (0, 0, 0))

    def test_replaceable_and_redeclare_are_all_in_fluid_circuit(self):
        self.assertEqual((words(PACKAGE, 'replaceable'), words(PACKAGE, 'redeclare')), (1, 3))
        body = MODELS['FluidCircuit']
        self.assertEqual((words(body, 'replaceable'), words(body, 'redeclare')), (1, 3))

    def test_four_models_own_equations_and_four_only_connect(self):
        own = [n for n, c in COUNTS.items() if c['unknowns'] or c['equations']]
        connect_only = [n for n, c in COUNTS.items() if not (c['unknowns'] or c['equations'])]
        self.assertEqual((len(own), len(connect_only)), (4, 4))


class ThermalPlantInterface(unittest.TestCase):
    def test_two_inputs_one_output_and_a_balanced_model(self):
        self.assertEqual(len(re.findall(r'(?m)^\s*input\s', PLANT)), 2)
        self.assertEqual(len(re.findall(r'(?m)^\s*output\s', PLANT)), 1)
        # 03 章の規則（parameter・constant・input 以外が未知数）で、model_counts が output の T を数える（S105）
        self.assertEqual(mc.count_model(PLANT)['unknowns'], ['T'])
        self.assertEqual(mc.count_model(PLANT)['equations'], 1)


class ChapterAndExercise(unittest.TestCase):
    def test_the_chapter_table_matches_the_counts(self):
        for text in ('| 8 と 8（並びも同じ） |', '| 4 と 4 |', '| 0・0・0 |', '| 1 と 3（すべて `FluidCircuit`） |', '| 2 と 1 |'):
            self.assertIn(text, CHAPTER)

    def test_the_chapter_lists_the_four_grep_lines(self):
        lines = [i for i, line in enumerate(PACKAGE.splitlines(), 1) if re.search('extends|partial|replaceable|redeclare', line)]
        self.assertEqual(len(lines), 4)
        self.assertIn('4 行', CHAPTER)

    def test_the_chapter_marks_how_the_snippets_were_run(self):
        # S190: 説明用のスニペットは 2026-12-23 に手元の omc 1.27.2 で実行した（data/chapter-run-status-2026-12/）。以前は「実行していません」「未実行」と書き、この試験もそれを守っていた。
        self.assertNotIn('実行していません', CHAPTER)
        self.assertIn('次は説明用で、手元の omc で実行しました', CHAPTER)
        self.assertIn('手元で実行（omc 1.27.2、2026-12-23）', CHAPTER)

    def test_exercise_one_uses_the_package_defaults(self):
        rc = MODELS['RC']
        self.assertEqual((re.search(r'parameter Real R\(.*?\)=(\d+)', rc).group(1), re.search(r'parameter Real C\(.*?\)=(\d+)', rc).group(1)), ('1', '1'))
        self.assertIn('2×1 = 2 秒、2×3 = 6 秒', EXERCISE)

    def test_exercise_two_matches_the_package(self):
        self.assertIn('model は 8、`package.order` は 8 行', EXERCISE)
        self.assertIn('`redeclare` は 3 回', EXERCISE)

    def test_exercise_three_sources_have_the_stated_defaults(self):
        self.assertRegex(CHAPTER, r'model SmallSource\n  extends Source;\n  parameter Real power\(unit="W"\)=100;')
        self.assertRegex(CHAPTER, r'model LargeSource\n  extends Source;\n  parameter Real power\(unit="W"\)=200;')
        self.assertIn('200 W', EXERCISE)

    def test_exercise_five_model_lacks_replaceable(self):
        bad = re.search(r'(?ms)^model Fixed\n.*?^end Fixed;', EXERCISE).group(0)
        self.assertNotIn('replaceable', bad)
        self.assertIn('redeclare', EXERCISE)


if __name__ == '__main__':
    unittest.main()
