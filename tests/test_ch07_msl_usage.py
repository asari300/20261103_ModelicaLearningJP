"""07 章の「教材が名前で引く MSL のクラス」の数を、package.mo から数え直して本文・演習と照合する（S082）。

数えるのは src/Modelica/msl_usage.py（正規表現）。端子の型の列は配布元のソースを手で読んだもので、ここでは照合しない。
CI のログ（run 46892562086）の通知文と checkModel の印字は、リポジトリに記録が無いので、本文に書いた文字列が残っていることだけを見る。
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Modelica'))

import msl_usage as mu

CHAPTER = (ROOT / 'book/chapters/07-msl.md').read_text(encoding='utf-8')
EXERCISE = (ROOT / 'book/exercises/07.md').read_text(encoding='utf-8')
SUMMARY = mu.summary()
# MSL の部品を引くこと自体が主題の実験のモデル（S272、language L3-1 の StateGraph）。07 章が数えるのは教材の package.mo で、ここは範囲の外。
# 許すのは名前を決めたこの 4 ファイルだけ（フォルダごとは許さない）。test_hvac_hx.py の見張りも同じ表を読む
# 4 つ目は language L2-11 の TableRoom（MSL の CombiTimeTable を引くことが主題。S280）
# 13 個目は language L2-6 の names/MediaLab.mo（MSL の Media の 4 つの媒体と混合気体を引くことが主題。S288）。名前は ^ で先頭から見る
# 5〜12 は language L3-8 の events/blocks/ の 8 ファイル（MSL の Blocks と ComplexMath の部品を引くことが主題。S286）。ファイルごとに、使ってよい MSL のパッケージを MSL_BLOCKS_ALLOWED で決める
MSL_BLOCKS_ALLOWED = {'language-experiments/events/blocks/BlkHyst.mo': r'Modelica\.Blocks\.(Logical|Math)\.',
                      'language-experiments/events/blocks/BlkOnOff.mo': r'Modelica\.Blocks\.(Logical|Math)\.',
                      'language-experiments/events/blocks/BlkLimiter.mo': r'Modelica\.Blocks\.(Sources|Math|Nonlinear)\.',
                      'language-experiments/events/blocks/BlkPBlocks.mo': r'Modelica\.Blocks\.(Sources|Math)\.',
                      'language-experiments/events/blocks/BlkComplex.mo': r'Modelica\.ComplexMath\.',
                      'language-experiments/events/blocks/BrokenBlkBand.mo': r'Modelica\.Blocks\.(Logical|Math)\.',
                      'language-experiments/events/blocks/BrokenBlkType.mo': r'Modelica\.Blocks\.(Logical|Math)\.',
                      'language-experiments/events/blocks/BrokenBlkComplex.mo': r'Modelica\.ComplexMath\.',
                      'language-experiments/names/MediaLab.mo': r'^Modelica\.Media\.(Interfaces|Water|Incompressible|Air|IdealGases)\.'}
MSL_BY_DESIGN = frozenset({'language-experiments/events/sm/SmStateGraph.mo', 'language-experiments/events/sm/BrokenSmNoRoot.mo', 'language-experiments/events/sm/BrokenSmNoInitial.mo',
                           'language-experiments/data/TableRoom.mo', *MSL_BLOCKS_ALLOWED})


def table_rows(text, first_cell):
    """`| first_cell | ... |` の形の表の行を、セルの並びで返す。"""
    return [[c.strip() for c in m.group(0).strip('|\n').split('|')] for m in re.finditer(r'(?m)^\|.*\|$', text) if re.match(first_cell, m.group(0).strip('| ').split('|')[0].strip())]


class Counts(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual((len(SUMMARY['classes']), SUMMARY['uses']), (15, 16))
        self.assertEqual(dict(SUMMARY['by_top']), {'Electrical': 4, 'Mechanics': 4, 'Fluid': 3, 'Thermal': 3, 'Media': 1})
        self.assertEqual(sum(SUMMARY['by_top'].values()), 15)

    def test_no_blocks_and_no_units(self):
        for name in ('Blocks', 'Units', 'Math', 'Constants'):
            self.assertEqual(SUMMARY['by_top'][name], 0)

    def test_only_package_mo_names_msl_classes(self):
        # 掘り下げ資料 hvac の実験のモデル（S216〜S218）は MSL・Buildings を引く。07 章が数えるのは教材のパッケージ package.mo で、実験は範囲の外（07 章の「範囲」の行）
        for path in sorted((ROOT / 'src/Modelica').rglob('*.mo')):
            if path.name != 'package.mo' and 'hvac-experiments' not in path.parts and path.relative_to(ROOT / 'src/Modelica').as_posix() not in MSL_BY_DESIGN:
                self.assertIsNone(re.search(r'\bModelica\.\w', path.read_text(encoding='utf-8')), path.name)

    def test_the_by_design_table_is_small_and_every_file_in_it_really_names_msl(self):
        self.assertEqual(len(MSL_BY_DESIGN), 13)
        for rel in MSL_BY_DESIGN:
            text = (ROOT / 'src/Modelica' / rel).read_text(encoding='utf-8')
            if rel in MSL_BLOCKS_ALLOWED:
                # 使ってよいのは、そのファイルの正規表現が許す MSL のパッケージだけ（Modelica. で始まる名前を全部見る）
                names = re.findall(r'\bModelica\.\w[\w.]*', text)
                self.assertTrue(names, rel)
                for name in names:
                    self.assertRegex(name + '.', MSL_BLOCKS_ALLOWED[rel], (rel, name))
                continue
            want = r'\bModelica\.Blocks\.Sources\.CombiTimeTable\b' if rel.endswith('/TableRoom.mo') else r'\bModelica\.StateGraph\.'
            self.assertIsNotNone(re.search(want, text), rel)
        # events/blocks/ の、MSL を引かない 2 つ（式で書いた形と、箱のまま使わない形）は、見張りの中に残る
        for rel in ('language-experiments/events/blocks/BlkMinMax.mo',):
            self.assertNotIn(rel, MSL_BY_DESIGN)
            self.assertIsNone(re.search(r'\bModelica\.\w', (ROOT / 'src/Modelica' / rel).read_text(encoding='utf-8')), rel)
        # 同じフォルダの、StateGraph を使わないモデルは、見張りの中に残る
        for rel in ('language-experiments/events/sm/SmWhen.mo', 'language-experiments/events/sm/SmSpec.mo', 'language-experiments/events/ThermoWhen.mo'):
            self.assertNotIn(rel, MSL_BY_DESIGN)
            self.assertIsNone(re.search(r'\bModelica\.\w', (ROOT / 'src/Modelica' / rel).read_text(encoding='utf-8')), rel)

    def test_the_requested_version_is_4_1_0_everywhere(self):
        self.assertIn('uses(Modelica(version="4.1.0"))', mu.mc.PACKAGE.read_text(encoding='utf-8'))
        for name in ('ModelicaLearningJP/check.mos', 'verify.mos', 'msl_version.mos'):
            self.assertIn('loadModel(Modelica, {"4.1.0"})', (ROOT / 'src/Modelica' / name).read_text(encoding='utf-8'), name)

    def test_buildings_still_requests_4_0_0(self):
        # S104: 統一したのは教材の要求だけ。Buildings v12.1.0 の uses は 4.0.0 なので、その側の読み込みの指定は変えない
        self.assertIn('loadModel(Modelica, {"4.0.0"})', (ROOT / 'src/Modelica/external/verify-buildings.mos').read_text(encoding='utf-8'))

    def test_every_class_exists_in_the_top_level_list(self):
        self.assertEqual(len(mu.TOP_LEVEL), 17)
        for c in SUMMARY['classes']:
            self.assertIn(c.split('.')[1], mu.TOP_LEVEL)


class Chapter(unittest.TestCase):
    def test_the_package_table_lists_the_17_packages_with_the_counts(self):
        rows = {r[0]: int(r[2]) for r in table_rows(CHAPTER, r'^[A-Z]\w+$') if len(r) == 3 and r[2].isdigit()}
        self.assertEqual(set(rows), set(mu.TOP_LEVEL))
        for name, n in rows.items():
            with self.subTest(name):
                self.assertEqual(n, SUMMARY['by_top'][name])

    def test_the_class_table_matches_the_models(self):
        rows = {r[0].strip('`'): r[1] for r in table_rows(CHAPTER, r'^`(Electrical|Mechanics|Fluid|Thermal|Media)\.')}
        self.assertEqual({'Modelica.' + c for c in rows}, set(SUMMARY['classes']))
        for c, model in rows.items():
            with self.subTest(c):
                self.assertEqual([model], SUMMARY['models']['Modelica.' + c])

    def test_the_chapter_quotes_the_counts_and_the_ci_facts(self):
        for text in ('異なる 15 個で、使用は 16 回', 'Electrical 4、Mechanics 4、Fluid 3、Thermal 3、Media 1', '合計 15', 'run 46892562086',
                     'requested package Modelica of version 4.0.0. Modelica 4.1.0 is used instead', 'Buildings requested package Modelica of version 4.0.0', '`"4.1.0"`', '23 と 23', '12 と 12', '72 と 72'):
            self.assertIn(text, CHAPTER)

    def test_cited_numbers_match_the_list(self):
        prose = re.sub(r'(?m)^\| \[\d+\].*$', '', CHAPTER)
        cited = set(re.findall(r'\[(\d+)\](?!\()', prose))
        for lo, hi in re.findall(r'\[(\d+)\]〜\[(\d+)\]', prose):  # 範囲 [211]〜[214] は間も引いたことにする
            cited |= {str(n) for n in range(int(lo), int(hi) + 1)}
        listed = set(re.findall(r'(?m)^\| \[(\d+)\] ', CHAPTER))
        self.assertEqual(cited, listed)


class ExerciseAnswers(unittest.TestCase):
    def test_answers_agree_with_the_count(self):
        heat = [c for c in SUMMARY['classes'] if SUMMARY['models'][c] == ['HeatCapacityComponents']]
        self.assertEqual(len(heat), 3)
        self.assertIn('3 つ', EXERCISE)
        fluid = [c for c in SUMMARY['classes'] if c.split('.')[1] in ('Fluid', 'Media')]
        self.assertEqual(len(fluid), 4)
        self.assertIn('4 つ', EXERCISE)
        self.assertEqual(sorted({m for ms in SUMMARY['models'].values() for m in ms}), ['FluidCircuit', 'HeatCapacityComponents', 'RCComponents', 'SpringMassComponents'])
        self.assertIn('4 つの model', EXERCISE)


if __name__ == '__main__':
    unittest.main()
