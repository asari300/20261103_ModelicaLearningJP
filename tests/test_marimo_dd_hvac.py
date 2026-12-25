"""空調・熱の掘り下げ資料の marimo ノートブック src/marimo/dd_hvac_*.py の試験（S241）。marimo を import しない（core で回る）。

- 静的: 構文、`marimo.App(` と `app.run()`、`# no-mo:` の行、外部 URL なし、`/home/` なし、参照するパスの実在、対応するページへのリンク、
  ノートの中に算法を書かない（セル以外の関数がない）、README・索引に載っている、ページが名前を挙げるノートが実在する
- 数値: 部品 src/marimo/_dd_hvac.py の compare_* が、ページの既定の値で計算し直して data/hvac-*/ の CSV の全部の値と一致する（件数も固定する。
  減ると、比べなくなったことに気づける）。数値は標準ライブラリだけの Python（src/Python/hvac/）の計算で、omc・FMPy・ネットワークは使わない。
  冷凍サイクルの R134a の物性は data/hvac-refcycle-omc/cases.csv（omc の記録、読むだけ）から読む。
実際の marimo の実行は CI の marimo ジョブ（scripts/marimo_check.sh）。
"""
import ast
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
import _dd_hvac as dd  # noqa: E402

NOTEBOOKS = sorted((ROOT / 'src/marimo').glob('dd_hvac_*.py'))
PAGES = ROOT / 'book/deep-dive/hvac'
PATH_REF = re.compile(r'(?:\.\./\.\./)?((?:book|data|src|doc)/[A-Za-z0-9_./-]+\.(?:md|svg|csv|py|json))')
EXTERNAL = re.compile(r'(?:<(?:script|link|iframe|img)\b[^>]*\b(?:src|href)\s*=\s*["\']?(?:https?:)?//|@import|fonts\.(?:googleapis|gstatic)\.com|https?://)', re.I)
# ノート → 対応するページ（冒頭の 3 行に書くページ）
PAGE_OF = {
    'dd_hvac_psychro.py': ('l1-1-psychrometrics.md', 'l1-2-air-processes.md', 'l2-1-moist-air-formulas.md', 'l3-1-moistair-media.md'),
    'dd_hvac_hx.py': ('l1-3-heat-exchanger.md', 'l2-2-effectiveness-ntu.md'),
    'dd_hvac_pumpfan.py': ('l1-4-pump-fan-curve.md', 'l2-3-affinity-power.md', 'l3-2-fluid-movers.md'),
    'dd_hvac_envelope.py': ('l1-6-wall-heat-transmission.md', 'l2-12-wall-finite-difference.md', 'l2-13-convection-radiation.md'),
    'dd_hvac_refcycle.py': ('l1-5-refrigeration-cycle.md', 'l2-8-cycle-losses.md', 'l3-4-r134a-media.md'),
    'dd_hvac_vent.py': ('l2-15-ventilation-co2.md', 'l2-16-multizone.md'),
    'dd_hvac_solar.py': ('l1-7-solar-position.md', 'l1-8-weather-data.md', 'l2-14-window-solar-gain.md'),
}
# 比べる関数 → 比べる値の数（対応する CSV は _dd_hvac.py の各 compare_* にある）。CSV の行数や列を変えたら、ここも変える
CHECKED = {
    'compare_states': 42, 'compare_coil': 30, 'compare_approx': 68, 'compare_altitude': 25, 'compare_wetbulb': 3,
    'compare_main': 16, 'compare_ua_sweep': 35, 'compare_eps_ntu': 35, 'compare_part_load': 76, 'compare_cells': 27,
    'compare_operating_point': 54, 'compare_affinity': 20, 'compare_part_load_pump': 40, 'compare_fan': 4,
    'compare_wall_static': 37, 'compare_position': 12, 'compare_convergence': 21, 'compare_radiation': 28, 'compare_surface': 24,
    'compare_cop_sweeps': 66, 'compare_eta_and_losses': 102, 'compare_isentropic': 7,
    'compare_co2_and_loads': 40, 'compare_stack_and_rooms': 21,
    'compare_surfaces': 72, 'compare_latitude': 144, 'compare_pane': 42,
}


def read(path):
    return Path(path).read_text(encoding='utf-8')


class NotebookFiles(unittest.TestCase):
    def test_the_notebooks_exist(self):
        self.assertEqual({p.name for p in NOTEBOOKS}, set(PAGE_OF))

    def test_each_is_a_marimo_script_without_algorithms(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                tree = ast.parse(text)
                self.assertRegex(text, r'(?m)^app = marimo\.App\(')
                self.assertRegex(text, r'if __name__ == "__main__":\n    app\.run\(\)\n$')
                self.assertRegex(text, r'(?m)^# no-mo: ')
                # セル（`def _(...)`）だけ。計算をノートに書き写さない
                self.assertEqual({n.name for n in tree.body if isinstance(n, ast.FunctionDef)}, {'_'})
                self.assertNotIn('run_modelica(', text)

    def test_no_external_url_and_no_absolute_home_path(self):
        for path in NOTEBOOKS + [ROOT / 'src/marimo/_dd_hvac.py']:
            text = read(path)
            with self.subTest(path.name):
                self.assertIsNone(EXTERNAL.search(text))
                self.assertNotIn('/home/', text)

    def test_referenced_paths_exist_and_the_page_is_linked_near_the_top(self):
        for path in NOTEBOOKS:
            text = read(path)
            with self.subTest(path.name):
                for ref in sorted(set(PATH_REF.findall(text))):
                    self.assertTrue((ROOT / ref).is_file(), ref)
                head = text[:text.index('## スライド 1')]
                for page in PAGE_OF[path.name]:
                    self.assertIn(f'book/deep-dive/hvac/{page}', head, '冒頭の 3 行に対応ページのリンクが必要')
                self.assertIn('動かすもの', head)
                self.assertIn('見るもの', head)
                self.assertIn('確かめること', head)

    def test_listed_in_the_readme_and_the_index(self):
        readme, index = read(ROOT / 'src/marimo/README.md'), read(PAGES / 'index.md')
        for name in PAGE_OF:
            with self.subTest(name):
                self.assertIn(f'[{name}]({name})', readme)
                self.assertIn(f'src/marimo/{name}', index)

    def test_the_notebook_a_page_names_exists(self):
        for page in PAGES.glob('*.md'):
            for name in re.findall(r'src/marimo/(dd_hvac_\w+\.py)', read(page)):
                with self.subTest(f'{page.name}: {name}'):
                    self.assertIn(name, PAGE_OF)
                    self.assertTrue((ROOT / 'src/marimo' / name).is_file())

    def test_every_compare_function_is_called_by_a_notebook(self):
        text = ''.join(read(p) for p in NOTEBOOKS)
        for name in CHECKED:
            with self.subTest(name):
                self.assertIn(f'dd.{name}()', text)


class PageNumbers(unittest.TestCase):
    """ページの CSV と、部品の計算（ノートが呼ぶ関数）の一致。一致しない名前の並びが空であることと、比べた値の数。"""

    def test_the_set_of_compare_functions_is_the_set_checked_here(self):
        self.assertEqual({n for n in dir(dd) if n.startswith('compare_')}, set(CHECKED))

    def test_every_page_csv_matches(self):
        for name, count in CHECKED.items():
            n, bad = getattr(dd, name)()
            with self.subTest(name):
                self.assertEqual(bad, [])
                self.assertEqual(n, count)

    def test_near_does_not_hide_a_difference(self):
        # 照合が通っただけで、誤差が大きい値を見逃さないこと
        self.assertTrue(dd.near(1.0, 1.0 + 1e-12))
        self.assertFalse(dd.near(1.0, 1.0 + 1e-6))


class NotebookInputs(unittest.TestCase):
    """ノートの対話が選ぶ範囲で、部品が例外を出さず、向きが正しい。"""

    def test_the_slide_questions(self):
        # 向流は並流より熱量が大きい。静揚程があると運転点の流量は小さい。冬至の南壁は夏至より多い
        self.assertGreater(dd.exchanger_row('counter', dd.fhx.UA, dd.fhx.C_H, dd.fhx.C_C)['q'], dd.exchanger_row('parallel', dd.fhx.UA, dd.fhx.C_H, dd.fhx.C_C)['q'])
        self.assertGreater(dd.pump_point(0.0)['v_l_s'], dd.pump_point(5.0)['v_l_s'])
        summer, winter = dd.wall_by_latitude(dd.LAT)
        self.assertGreater(winter, summer)

    def test_the_stack_needs_a_temperature_difference(self):
        # 対話の温度差の下限が 5 K なのは、0 K で割り算になるため（ノートのスライダー）
        with self.assertRaises(ZeroDivisionError):
            dd.stack_row(5.0, 0.65, 0.0, 3.0)
        self.assertGreater(dd.stack_row(5.0, 0.65, 5.0, 3.0)['ach'], 0.0)

    def test_every_table_choice_of_the_cycle_notebook_can_be_computed(self):
        for te in dd.TE_LIST:
            self.assertGreater(dd.cycle_row(dd.pick_case(1, Te=te))['cop_c'], 0.0)
            dd.isentropic_row(te)
        for tc in dd.TC_LIST:
            self.assertGreater(dd.cycle_row(dd.pick_case(2, Tc=tc))['cop_c'], 0.0)
        for eta in dd.ETA_LIST:
            self.assertLess(dd.waterfall(eta)['real'], dd.waterfall(eta)['carnot'])
        for k in dd.DT_LIST:
            dd.superheat_row(k)
            dd.subcool_row(k)

    def test_the_coil_notebook_inputs(self):
        for t in (0.0, 20.0, 40.0):
            for phi in (10.0, 50.0, 100.0):
                dd.state_row(t, phi)


if __name__ == '__main__':
    unittest.main()
