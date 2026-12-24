"""13〜24 章の本文の独立の監査（S198、記号 b）が見つけた誤りの直し。標準ライブラリだけ、通信しない、omc・cargo・FMPy を呼ばない。

どの項目も、先に再計算・コードの挙動・記録のファイルで事実を決め、章の文がそれに合うことを見る（直す前はここが落ちた）。

- 1: 13 章「時定数は最大 3 つ」。nExt = 3 の壁の蓄熱 3 つに空気の容量が加わると状態は 4 つ（直列の RC 鎖は時定数が互いに異なる 4 つ）
- 2: 13 章「AixLib の README に IBPSA の記述は無い」。12 章は「見つからなかった」と書く。要旨を経由して読んだ README の不在を言い切らない
- 3: 14 章「ClaRa の最新の版と更新日が未確認」。S117 が 1.9.0 と、サイトとソースの頭書きのライセンスの食い違いを記録している
- 3b: 14 章「同じ燃料で電力を熱に置き換える」。抽気を最大にしてもボイラの熱は 2.9 % 減る（同じではなく、ほぼ同じ）
- 4: 15 章「VCLib は実行していない」「OpenModelica での動作・VCLib の版は未確認」。S111 が版 1.0.4 の読み込みの失敗を記録している（17 章はそう書く）
- 5: 18 章「次は 19 章で IDE の歴史」「Spoken Tutorial は 19 章の前提」。19 章は版の年表。和集合 27 は、ほかの組に重なりが無いことに依る
- 6: 21 章「C 製は 100 s 後に 300.64 K」。T_eq = 305 K（TEnv + Q/G）の値で、書かないと章の CI の条件（T_eq = 343.15 K）の 324.76 K と読み違える
- 7: 22 章「parameter は初期化の前に設定して以後は固定する」。固定は variability=fixed だけで、tunable は通信点で変えられる
- 8: 23 章「実行時の順序の試験は無い」。順序を入れ替えると、手元の cargo のモック試験が落ちる（data/chapter-bodies-2026-12-b/）
- 9: 24 章「start を output、end を input に固定する（build_ssp.py:62）」。固定する 2 つ組は 58 行（62 行は拒否する raise）
- 字数: 12 章の字（doc/sessions/S047-book-plan/inventory.py と同じ数え方）は、上限を超えている章は直す前の値を、上限の内側の章は上限を、超えない
"""
import csv
import importlib.util
import math
import random
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import fig_fossee_map as ffm  # noqa: E402

CH = ROOT / 'book/chapters'
DATA = ROOT / 'data/chapter-bodies-2026-12-b'


def text(path):
    return Path(path).read_text(encoding='utf-8')


def chapter(n):
    return text(next(CH.glob(f'{n:02d}-*.md')))


class T(unittest.TestCase):
    """失敗の表示にページ全体を出さない。"""

    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:70]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:70]}')


def jacobi_eigenvalues(a, sweeps=100):
    """対称行列の固有値（Jacobi 法）。4x4 程度の小さな行列用。"""
    n = len(a)
    a = [row[:] for row in a]
    for _ in range(sweeps):
        off = sum(a[i][j] ** 2 for i in range(n) for j in range(n) if i != j)
        if off < 1e-24 * sum(a[i][i] ** 2 for i in range(n)):
            break
        for p in range(n - 1):
            for q in range(p + 1, n):
                if abs(a[p][q]) < 1e-300:
                    continue
                theta = (a[q][q] - a[p][p]) / (2 * a[p][q])
                t = (1 if theta >= 0 else -1) / (abs(theta) + math.sqrt(theta * theta + 1))
                c = 1 / math.sqrt(t * t + 1)
                s = t * c
                for k in range(n):
                    akp, akq = a[k][p], a[k][q]
                    a[k][p], a[k][q] = c * akp - s * akq, s * akp + c * akq
                for k in range(n):
                    apk, aqk = a[p][k], a[q][k]
                    a[p][k], a[q][k] = c * apk - s * aqk, s * apk + c * aqk
    return sorted(a[i][i] for i in range(n))


def time_constants(caps, conds):
    """直列の RC 鎖（caps[i] の節点が i、conds[i] は節点 i と i+1 の間、最後の conds は外気との間）の時定数 [s]。"""
    n = len(caps)
    k = [[0.0] * n for _ in range(n)]
    for i, g in enumerate(conds):
        k[i][i] += g
        if i + 1 < n:
            k[i + 1][i + 1] += g
            k[i][i + 1] -= g
            k[i + 1][i] -= g
    m = [[k[i][j] / math.sqrt(caps[i] * caps[j]) for j in range(n)] for i in range(n)]
    return sorted(1 / lam for lam in jacobi_eigenvalues(m))


class OneElementTimeConstants(T):
    """1: 壁の蓄熱 3 つと空気の容量 1 つで時定数は 4 つ。章は「最大 3 つ」と書いていた。"""

    def test_a_series_chain_of_three_wall_capacities_and_the_air_has_four_distinct_time_constants(self):
        rng = random.Random(20261223)
        for _ in range(12):
            walls = [rng.uniform(1e6, 6e6) for _ in range(3)]
            air = rng.uniform(1e4, 1e6)
            conds = [rng.uniform(5, 500) for _ in range(4)]       # 空気-壁 3 つ-外気の 4 つの抵抗
            with_air = time_constants([air] + walls, conds)
            walls_only = time_constants(walls, conds[1:])
            self.assertEqual(len(with_air), 4)
            self.assertEqual(len(walls_only), 3)
            for tc in (with_air, walls_only):
                for a, b in zip(tc, tc[1:]):
                    self.assertGreater(b / a, 1.0 + 1e-9)          # どれも別の値

    def test_the_record_of_the_run_treats_the_air_as_a_state(self):
        src = text(ROOT / 'src/Modelica/external/verify_aixlib.py')
        self.assertIn("volAir.U", src)
        self.assertIn("air_energy_J", src)

    def test_the_chapter_counts_the_air_among_the_time_constants(self):
        ch = chapter(13)
        self.assertNotIn('時定数は最大 3 つ', ch)
        self.assertIn('空気の容量を足すと 4 つ', ch)
        self.assertIn('時定数は最大 4 つ', ch)


class IbpsaReadmeWording(T):
    """2: 12 章は「見つからなかった」。13 章も、要旨を経由して読んだ README の不在を言い切らない。"""

    def test_chapter_12_says_not_found(self):
        self.assertIn('AixLib と Buildings v12.1.0 の README に IBPSA の記述は見つからなかった', chapter(12))

    def test_chapter_13_and_its_notebook_say_the_same(self):
        ch = chapter(13)
        self.assertNotIn('README に IBPSA の記述は無い', ch)
        self.assertIn('README に IBPSA の記述は見つからなかった', ch)
        nb = text(ROOT / 'src/marimo/ch13_aixlib_order_and_uses.py')
        self.assertNotIn('README に記述は無い', nb)


class ClaraVersionAndLicenceRecorded(T):
    """3: S117 が ClaRa の版（1.9.0）と、サイトとソースの頭書きのライセンスの食い違いを記録した。14 章は最新の版が未確認と書いていた。"""

    def test_the_repository_records_version_and_licence(self):
        readme = text(ROOT / 'src/Modelica/external/README.md')
        row = next(line for line in readme.splitlines() if line.startswith('| ライセンス | ソースの頭書きは BSD 3-Clause'))
        self.assertIn('配布元のサイトは Modelica License 2.0', row)
        self.assertIn('タグ無し、1.9.0', readme)

    def test_the_chapter_uses_the_record(self):
        ch = chapter(14)
        self.assertNotIn('最新の版と更新日', ch)
        self.assertIn('1.9.0', ch)
        self.assertIn('BSD 3-Clause', ch)
        self.assertIn('Modelica License 2.0', ch)


class ExtractionFuel(T):
    """3b: 14 章「同じ燃料で電力を熱に置き換える」。抽気 2 kg/s でボイラの熱は 6180 kW から 6000 kW（2.9 % 減）で、同じではない。"""

    def test_the_boiler_heat_at_full_extraction_is_not_the_same(self):
        h1, h2, h3, h_ext, h_ret, m = 200.0, 210.0, 3300.0, 2700.0, 300.0, 2.0
        boiler0 = m * (h3 - h2)
        boiler_full = m * h3 - (0.0 * h2 + m * h_ret)
        self.assertEqual((boiler0, boiler_full), (6180.0, 6000.0))
        self.assertAlmostEqual(1 - boiler_full / boiler0, 0.029, places=3)

    def test_the_chapter_says_almost(self):
        ch = chapter(14)
        self.assertNotIn('、同じ燃料で電力を熱に', ch)
        self.assertIn('ほぼ同じ燃料で電力を熱に', ch)


class VclibLoadFailureRecorded(T):
    """4: S111 が VCLib（版 1.0.4）の読み込みの失敗を記録した。15 章は「実行していない」「OpenModelica での動作は未確認」とだけ書いていた。"""

    def test_the_records_hold_the_failure_and_the_version(self):
        readme = text(ROOT / 'src/Modelica/external/README.md')
        self.assertIn('Expected file', readme)
        self.assertIn('HPS_model/Components', readme)
        research = text(ROOT / 'doc/research/libraries-2026-12-09.md')
        self.assertIn('version 1.0.4', research)
        self.assertIn('Failed to load package VCLib', research)

    def test_chapter_17_already_says_it_did_not_load(self):
        self.assertIn('動かなかった', chapter(17))

    def test_chapter_15_says_it_too(self):
        ch = chapter(15)
        self.assertNotIn('VCLib の版、OpenModelica での動作', ch)
        self.assertNotIn('どちらのライブラリも実行していない', ch)
        self.assertNotIn('VCLib と VCLibPy は実行していない。', ch)
        for s in ('1.0.4', '読み込みに失敗'):
            self.assertIn(s, ch)

    def test_the_notebook_and_the_exercise_do_not_copy_the_old_sentence(self):
        self.assertNotIn('VCLib・VCLibPy は実行していない', text(ROOT / 'src/marimo/ch15_heat_pump_cop.py'))
        self.assertNotIn('VCLib の版と OpenModelica での動作', text(ROOT / 'book/exercises/15-vclib.md'))


class NextChapterAndOverlap(T):
    """5: 18 章の「次の章」と図の矢印は、IDE の歴史だった頃の 19 章を指す。和集合 27 の条件が書かれていない。"""

    def test_chapter_19_is_a_table_of_versions(self):
        self.assertTrue(chapter(19).startswith('# 19 Modelica とその周りの版の年表'))

    def test_chapter_18_describes_it_so(self):
        ch = chapter(18)
        self.assertNotIn('IDE の歴史', ch)
        self.assertIn('版の年表', ch)
        self.assertNotIn('03・04・19 章', ch)

    def test_only_one_pair_of_the_three_words_overlaps(self):
        words = ('heat transfer', 'fluid', 'thermodynamics')
        sets = {w: {b[0] for b in ffm.BOOKS if w in b[2].lower()} for w in words}
        self.assertEqual([len(sets[w]) for w in words], [9, 11, 8])
        pairs = {(a, b): sets[a] & sets[b] for i, a in enumerate(words) for b in words[i + 1:]}
        self.assertEqual({k: v for k, v in pairs.items() if v}, {('heat transfer', 'fluid'): {10}})
        self.assertEqual(len(set.union(*sets.values())), 27)

    def test_the_chapter_says_the_other_pairs_do_not_overlap(self):
        self.assertIn('ほかの組に重なりは無い', chapter(18))


class ThermalFmuHundredSeconds(T):
    """6: 300.64 K は T_eq = TEnv + Q/G = 305 K の 100 s（C 製の試験は TEnv 300 K、Q 50 W）。章の CI の条件（Q 500 W、T_eq = 343.15 K）なら同じ厳密解で 324.76 K。"""

    def test_the_record_is_the_exact_update_of_that_input(self):
        t0, c, g = 293.15, 1000.0, 10.0
        t_inf = 300 + 50 / g
        self.assertAlmostEqual(t_inf + (t0 - t_inf) * math.exp(-100 * g / c), 300.6406286221184, places=9)

    def test_the_condition_of_the_chapter_gives_another_value(self):
        self.assertAlmostEqual(293.15 + 500 / 10 + (293.15 - 343.15) * math.exp(-1), 324.756, places=3)

    def test_the_chapter_states_the_input_next_to_the_value(self):
        line = next(x for x in chapter(21).splitlines() if '300.6406286221184' in x)
        self.assertIn('T_eq = 305 K', line)


class FixedParameter(T):
    """7: 初期化の後に変えられないのは variability=fixed。tunable は通信点で変えられる（掘り下げ L3-2 と同じ読み）。"""

    def test_the_deep_dive_states_the_rule_with_both_words(self):
        dd = text(ROOT / 'book/deep-dive/optimization/l3-2-fmi-flags.md')
        self.assertIn('`fixed` の変数は `fmi2ExitInitializationMode` の後に値が変わらず、`tunable` は通信点で変えられる', dd)

    def test_the_thermal_fmu_parameters_are_fixed(self):
        root = ET.parse(ROOT / 'src/C/thermal-fmu/modelDescription.xml').getroot()
        params = {v.get('name'): v.get('variability') for v in root.iter('ScalarVariable') if v.get('causality') == 'parameter'}
        self.assertEqual(params, {'C': 'fixed', 'G': 'fixed'})

    def test_the_chapter_and_the_glossary_name_the_condition(self):
        ch = chapter(22)
        self.assertNotIn('`parameter` は初期化の前に設定して以後は固定する', ch)
        self.assertIn('`fixed` の `parameter` は初期化の前に設定し以後は固定', ch)
        gl = next(x for x in text(ROOT / 'book/glossary.md').splitlines() if x.startswith('- **causality・variability・initial**'))
        self.assertIn('`tunable`', gl)


class RustOrderMutation(T):
    """8: ソースの順序を入れ替えると、既存のモック試験が落ちる。記録は data/chapter-bodies-2026-12-b/rust_order_mutation.csv（手元の cargo）。"""

    @classmethod
    def setUpClass(cls):
        with (DATA / 'rust_order_mutation.csv').open(newline='') as f:
            cls.rows = {r['id']: r for r in csv.DictReader(f)}
        cls.src = text(ROOT / 'src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs').splitlines()
        cls.tests = ''.join(text(p) for p in (ROOT / 'src/Rust/fmi-feedthrough/tests').glob('*.rs'))

    def names(self, key, row):
        return set(filter(None, self.rows[row][key].split(';')))

    def test_every_recorded_test_exists_and_the_eight_are_all_accounted_for(self):
        every = self.names('passed_tests', 'base') | self.names('ignored_tests', 'base')
        self.assertEqual(len(every), 8)
        self.assertEqual(len(re.findall(r'#\[test\]', self.tests)), 8)
        for n in every:
            self.assertIn(f'fn {n}(', self.tests)
        for r in ('M1', 'M2'):
            self.assertEqual(self.names('failed_tests', r) | self.names('passed_tests', r) | self.names('ignored_tests', r), every)

    def test_the_mutated_lines_are_the_ones_of_the_source(self):
        self.assertIn('drop(instance); drop(lib); Ok(())', self.src[int(self.rows['M1']['source_line']) - 1])
        self.assertIn('let lib=Library(raw);', self.src[int(self.rows['M2']['source_line']) - 1])

    def test_both_swaps_are_caught_and_the_success_path_swap_by_one_test(self):
        self.assertEqual(self.names('failed_tests', 'M1'), {'success_terminates_then_frees'})
        self.assertGreaterEqual(len(self.names('failed_tests', 'M2')), 4)
        self.assertEqual(self.names('failed_tests', 'base'), set())

    def test_the_chapter_does_not_say_there_is_no_such_test(self):
        ch = chapter(23)
        self.assertNotIn('実行時の順序の試験は無い', ch)
        self.assertNotIn('実行時の順序の試験、', ch)
        self.assertIn('入れ替えるとモックの試験が落ちる', ch)

    def test_the_explainer_and_the_notebook_do_not_copy_the_old_sentence(self):
        for rel in ('book/figures/explainers/ch23-rust-ownership-order.src.html', 'book/figures/explainers/ch23-rust-ownership-order.html',
                    'src/marimo/ch23_rust_fmi_order.py'):
            s = text(ROOT / rel)
            self.assertNotIn('実行時の順序を見る試験は無い', s, rel)
            self.assertNotIn('実行時の順序の試験', s, rel)


class SspLineOfTheFixedPair(T):
    """9: start を output、end を input に固定する 2 つ組のリストは 58 行。62 行はそれに合わない接続を拒否する raise。"""

    def test_the_chapter_cites_the_line_of_the_pair(self):
        src = text(ROOT / 'src/Python/ssp/build_ssp.py').splitlines()
        pair = next(i for i, x in enumerate(src, 1) if "[('start', 'output'), ('end', 'input')]" in x)
        self.assertEqual(pair, 58)
        self.assertIn('invalid connection endpoint', src[61])
        ch = chapter(24)
        self.assertIn(f'start を output、end を input に固定する（`build_ssp.py:{pair}`）', ch)
        self.assertNotIn('input に固定する（`build_ssp.py:62`）', ch)


class CharacterCeiling(T):
    """字数: 上限を超えている章は直す前の値を、上限の内側の章は上限を、超えない（B 4000・C 3500、13〜15 章は A 5000）。"""

    BEFORE = {13: 6444, 14: 5205, 15: 5031, 16: 4518, 17: 5130, 18: 3483, 19: 3493, 20: 3979, 21: 3998, 22: 3993, 23: 3491, 24: 3462}
    CAP = {13: 5000, 14: 5000, 15: 5000, 16: 4000, 17: 3500, 18: 3500, 19: 3500, 20: 4000, 21: 4000, 22: 4000, 23: 3500, 24: 3500}

    def test_no_chapter_grows_past_its_limit(self):
        spec = importlib.util.spec_from_file_location('inventory', ROOT / 'doc/sessions/S047-book-plan/inventory.py')
        inv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inv)
        now = {r['n']: r['字'] for r in inv.inventory()}
        over = {n: (now[n], self.CAP[n] if b <= self.CAP[n] else b) for n, b in self.BEFORE.items()
                if now[n] > (self.CAP[n] if b <= self.CAP[n] else b)}
        self.assertEqual(over, {})


if __name__ == '__main__':
    unittest.main()
