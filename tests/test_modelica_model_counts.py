"""03 章の未知数と方程式の数を、package.mo から数え直して本文・演習と照合する（S079）。

数えるのは src/Modelica/model_counts.py（正規表現）。OpenModelica の checkModel の印字（CI、run 46891730483）は
このリポジトリに記録が無いので、ここでは照合しない。本文の表と演習の答えが package.mo の数と食い違えば落ちる。
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Modelica'))

import model_counts as mc

CHAPTER = (ROOT / 'book/chapters/03-language.md').read_text(encoding='utf-8')
EXERCISE = (ROOT / 'book/exercises/03.md').read_text(encoding='utf-8')
PACKAGE = (ROOT / 'src/Modelica/ModelicaLearningJP/package.mo').read_text(encoding='utf-8')
COUNTS = mc.count_package()


def snippet(text, name):
    m = re.search(rf'(?ms)^model {name}\n.*?^end {name};', text)
    return m.group(0)


class PackageCounts(unittest.TestCase):
    def test_the_four_equation_models_are_balanced(self):
        expected = {'RC': (1, 1), 'SpringMass': (2, 2), 'HeatCapacity': (1, 1), 'RoomControl': (2, 2)}
        for name, (unknowns, equations) in expected.items():
            with self.subTest(name):
                self.assertEqual((len(COUNTS[name]['unknowns']), COUNTS[name]['equations']), (unknowns, equations))

    def test_every_state_has_an_initial_condition(self):
        for name in ('RC', 'SpringMass', 'HeatCapacity', 'RoomControl'):
            with self.subTest(name):
                self.assertEqual(len(COUNTS[name]['states']), COUNTS[name]['initial_conditions'])

    def test_rc_components_connection_sets(self):
        c = COUNTS['RCComponents']
        self.assertEqual(c['connection_sets'], [2, 2, 3])
        self.assertEqual(c['connection_equations'], 7)

    def test_the_chapter_table_matches_the_count(self):
        for name in ('RC', 'SpringMass', 'HeatCapacity', 'RoomControl'):
            row = re.search(rf'(?m)^\| {name} \|(.*)\|$', CHAPTER)
            self.assertTrue(row, name)
            names, number, equations, initial = [c.strip() for c in row.group(1).split('|')]
            with self.subTest(name):
                self.assertEqual(names.replace(' ', '').split(','), COUNTS[name]['unknowns'])
                self.assertEqual((int(number), int(equations), int(initial)),
                                 (len(COUNTS[name]['unknowns']), COUNTS[name]['equations'], COUNTS[name]['initial_conditions']))

    def test_the_chapter_quotes_the_connection_numbers_and_the_ci_run(self):
        for text in ('2+2+3 = 7', '`[2, 2, 3]` と 7', 'run 46891730483', '23 の式と 23 の変数'):
            self.assertIn(text, CHAPTER)


class ExerciseAnswers(unittest.TestCase):
    def test_tank_is_one_equation_short_and_one_more_balances_it(self):
        tank = mc.count_model(snippet(EXERCISE, 'Tank'))
        self.assertEqual((len(tank['unknowns']), tank['equations']), (2, 1))
        fixed = mc.count_model(snippet(EXERCISE, 'Tank').replace('end Tank;', '  q=0.1*h;\nend Tank;'))
        self.assertEqual((len(fixed['unknowns']), fixed['equations']), (2, 2))

    def test_replacing_the_ground_connect_keeps_the_sets(self):
        body = mc.models(PACKAGE)['RCComponents'].replace('connect(source.n, ground.p)', 'connect(capacitor.n, ground.p)')
        c = mc.count_model(body)
        self.assertEqual((c['connection_sets'], c['connection_equations']), ([2, 2, 3], 7))

    def test_spring_mass_without_fixed_on_x_is_one_condition_short(self):
        body = mc.models(PACKAGE)['SpringMass'].replace('start=1, fixed=true', 'start=1')
        c = mc.count_model(body)
        self.assertEqual((len(c['states']), c['initial_conditions']), (2, 1))

    def test_bad_model_is_balanced_after_the_fix(self):
        bad = snippet(EXERCISE, 'Bad')
        self.assertIn('Q := 10*', bad)
        c = mc.count_model(bad.replace('Q := 10*', 'Q = 10*'))
        self.assertEqual((len(c['unknowns']), c['equations']), (2, 2))


if __name__ == '__main__':
    unittest.main()
