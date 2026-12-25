"""熱流体・設備の物理の掘り下げ資料（hvac）の公称値とゼロ流量のページ L2-6・L2-7 の実験の性質と、ページの数字の一致（S232）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/nominal.py、図と表は src/Python/figures/fig_hvac_nominal.py。omc は呼ばない:
omc の結果は data/hvac-nominal-omc/ の CSV と messages.txt（src/Modelica/hvac-experiments/nominal/refresh_hvac_nominal.py が手元の omc 1.28.0-dev.beta.2 で書いた）を読み、
Python の計算と突き合わせる（式を写したものの照合で、独立の検証ではない）。確かめる問い（book/deep-dive/hvac/exercises/nominal.md）の解答の数字も、ここで計算し直して照合する。
`python3 tests/test_hvac_nominal.py --dump` は、各問いの値を表示する。
"""
import atexit
import csv
import importlib.util
import json
import math
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))

import fig_hvac_nominal as fig  # noqa: E402
import nominal as nm  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-nominal-omc'
PAGES = ('l2-6-nominal-values.md', 'l2-7-flow-regularization.md')


def omc_rows(name):
    with (OMC / name).open(newline='') as f:
        return list(csv.DictReader(f))


def read(path):
    return Path(path).read_text(encoding='utf-8')


class Buildings(unittest.TestCase):
    def test_k_and_the_widths_follow_the_nominal_pair(self):
        self.assertAlmostEqual(nm.bld_k(1.0, 1e4), 0.01, places=15)
        self.assertAlmostEqual(nm.bld_k(10.0, 1e6), 0.01, places=15)
        self.assertAlmostEqual(nm.bld_k(0.1, 100.0), 0.01, places=15)
        self.assertAlmostEqual(nm.bld_dp_turbulent(1.0, 1e4, 0.3), 900.0, places=9)
        self.assertAlmostEqual(nm.bld_dp_turbulent(10.0, 1e6, 0.3), 90000.0, places=6)
        self.assertAlmostEqual(nm.bld_dp_turbulent(0.1, 100.0, 0.3), 9.0, places=9)
        self.assertAlmostEqual(nm.bld_dp_turbulent(1.0, 1e4, 0.1), 100.0, places=9)
        self.assertAlmostEqual(nm.bld_dp_turbulent(1.0, 1e4, 0.01), 1.0, places=9)

    def test_scaling_m_flow_nominal_moves_k_but_not_the_width_in_dp(self):
        for m in (0.1, 1.0, 10.0):
            self.assertAlmostEqual(nm.flow_at(5000.0, m, 1e4), m * math.sqrt(0.5), places=9)
            self.assertAlmostEqual(nm.bld_dp_turbulent(m, 1e4, 0.3), 900.0, places=9)
            self.assertAlmostEqual(nm.flow_at(100.0, m, 1e4) / nm.sqrt_law(100.0, m, 1e4), 0.4664, places=3)

    def test_the_same_k_in_three_descriptions(self):
        r = [nm.flow_at(100.0, m, d) / nm.sqrt_law(100.0, m, d) for m, d in ((1.0, 1e4), (10.0, 1e6), (0.1, 100.0))]
        self.assertEqual([round(x, 4) for x in r], [0.4664, 0.0469, 1.0])
        for dp in (1e5,):
            for m, d in ((1.0, 1e4), (10.0, 1e6), (0.1, 100.0)):
                self.assertAlmostEqual(nm.flow_at(dp, m, d), 0.01 * math.sqrt(dp), places=9)

    def test_the_two_polynomials_are_not_exact_inverses_inside_the_region(self):
        k, m_t = 0.01, 0.3
        dp_t = (m_t / k) ** 2
        for dp in (-1500.0, -dp_t, 0.0, dp_t, 1500.0):                 # outside the region and at its edge they are exact inverses
            self.assertAlmostEqual(nm.bld_dp_flow(nm.bld_flow_dp(dp, k, m_t), k, m_t), dp, delta=1e-6 * max(1.0, abs(dp)))
        back = nm.bld_dp_flow(nm.bld_flow_dp(300.0, k, m_t), k, m_t)
        self.assertAlmostEqual(back, 210.27, places=1)                  # inside, 300 Pa comes back as 210 Pa
        self.assertAlmostEqual(nm.flow_at(100.0, 1.0, 1e4), 0.04664, places=5)
        self.assertAlmostEqual(nm.flow_from_m_form(100.0, 1.0, 1e4), 0.07833, places=5)
        self.assertAlmostEqual(nm.flow_from_m_form(100.0, 1.0, 1e4) / nm.flow_at(100.0, 1.0, 1e4), 1.68, places=2)
        self.assertAlmostEqual(nm.flow_from_m_form(900.0, 1.0, 1e4), 0.3, places=9)
        self.assertAlmostEqual(nm.flow_from_m_form(-100.0, 1.0, 1e4), -nm.flow_from_m_form(100.0, 1.0, 1e4), places=12)

    def test_the_dp_form_is_c2_at_the_edge(self):
        k, m_t = 0.01, 0.3
        dp_t = (m_t / k) ** 2
        h = 1e-4
        f = lambda x: nm.bld_flow_dp(x, k, m_t)  # noqa: E731
        for edge in (dp_t, -dp_t):
            self.assertAlmostEqual(f(edge - h), f(edge + h), delta=1e-5)
            d2l = (f(edge - 2 * h) - 2 * f(edge - h) + f(edge)) / h ** 2
            d2r = (f(edge) - 2 * f(edge + h) + f(edge + 2 * h)) / h ** 2
            self.assertAlmostEqual(d2l, d2r, delta=1e-3)                # the curvature agrees: C2
        self.assertAlmostEqual(nm.bld_slope_at_zero(1.0, 1e4, 0.3), 1.40625 * 0.3 / 900.0, places=12)

    def test_the_regularization_gap_shrinks_with_delta_m(self):
        gaps = [nm.reg_gap_max(dm)[0] for dm in (0.3, 0.1, 0.01, 0.001)]
        self.assertEqual([round(g * 100, 3) for g in gaps], [5.369, 1.790, 0.179, 0.018])
        self.assertAlmostEqual(nm.reg_gap_max(0.3)[1] * 100, 1.186, places=2)
        for hi, lo in zip(gaps, gaps[1:]):
            self.assertGreater(hi, lo)
        self.assertEqual([round(nm.dp_excess_at_flow(x), 2) for x in (0.01, 0.03, 0.1, 0.2)], [11.27, 3.82, 1.37, 1.03])


class MslFunctions(unittest.TestCase):
    def test_reg_root_and_reg_square_deviation(self):
        self.assertAlmostEqual((1 - nm.reg_root(0.01, 0.01) / math.sqrt(0.01)) * 100, 15.9, places=1)         # the library doc says 16 %
        self.assertAlmostEqual((nm.reg_square(0.01, 0.01) / 0.01 ** 2 - 1) * 100, 41.4, places=1)            # and 41 % for regSquare
        self.assertAlmostEqual(nm.reg_root(1.0, 0.01), 1.0, delta=3e-5)

    def test_reg_root2_and_reg_square2_are_odd_and_meet_the_outside(self):
        for x in (0.003, 0.009):
            self.assertAlmostEqual(nm.reg_root2(-x, 0.01, 1.0, 1.0), -nm.reg_root2(x, 0.01, 1.0, 1.0), places=12)
            self.assertAlmostEqual(nm.reg_square2(-x, 0.01, 1.0, 1.0), -nm.reg_square2(x, 0.01, 1.0, 1.0), places=12)
        self.assertAlmostEqual(nm.reg_root2(0.5, 0.01, 1.0, 1.0), math.sqrt(0.5), places=12)
        self.assertAlmostEqual(nm.reg_root2(-0.5, 0.01, 1.0, 3.0), -math.sqrt(3.0 * 0.5), places=12)         # the second density on the other side
        self.assertAlmostEqual(nm.reg_square2(0.5, 0.01, 1.0, 1.0), 0.25, places=12)
        self.assertEqual(nm.reg_root2(0.0, 0.01, 1.0, 3.0), 0.0)

    def test_reg_step_is_continuous_and_monotone(self):
        self.assertEqual(nm.reg_step(1.0, 1, 3, 0.005), 1)
        self.assertEqual(nm.reg_step(-1.0, 1, 3, 0.005), 3)
        xs = [i * 0.001 - 0.005 for i in range(11)]
        ys = [nm.reg_step(x, 1, 3, 0.005) for x in xs]
        self.assertEqual(ys, sorted(ys, reverse=True))
        self.assertAlmostEqual(nm.reg_step(0.0, 1, 3, 0.005), 2.0, places=12)

    def test_orifice_width(self):
        self.assertEqual(round(nm.orifice_dp_small(1.0, 1e4, False)), 1)
        self.assertEqual(round(nm.orifice_dp_small(1.0, 1e4, True)), 1542)
        self.assertAlmostEqual(nm.orifice_dp_small(0.5, 5.0, True), 3.08, places=2)
        r = nm.orifice_flow(100.0, 1.0, 1e4, True) / (1.0 / 100.0 * 10.0)
        self.assertAlmostEqual(r, 0.318, places=3)
        self.assertAlmostEqual(nm.orifice_flow(100.0, 1.0, 1e4, False) / (1.0 / 100.0 * 10.0), 1.0, places=9)
        small = nm.orifice_flow(0.5, 0.5, 5.0, False) / (0.5 / math.sqrt(5.0) * math.sqrt(0.5))
        self.assertAlmostEqual(small, 0.84, places=2)


class Newton(unittest.TestCase):
    def test_the_raw_law_flips_the_sign_every_step(self):
        path, ok = nm.newton_node(1000.0, 0.0, 0.0, nm.raw_flow(0.01), limit=8)
        self.assertFalse(ok)
        for a, b in zip(path, path[1:]):
            self.assertAlmostEqual(b, -a, delta=1e-9)
        self.assertEqual([round(p) for p in path[:3]], [1000, -1000, 1000])

    def test_convergence_needs_an_iterate_inside_the_region(self):
        table = {}
        for p0 in (1000.0, 500.0, 50.0, 5.0):
            table[p0] = [nm.newton_iterations(p0, 0.0, 0.0, nm.raw_flow(0.01))] + \
                        [nm.newton_iterations(p0, 0.0, 0.0, nm.bld_flow(1.0, 1e4, dm)) for dm in (1.0, 0.3, 0.1, 0.03, 0.01)]
        self.assertEqual(table, {1000.0: [None, 4, None, None, None, None], 500.0: [None, 4, 5, None, None, None],
                                 50.0: [None, 3, 4, 5, None, None], 5.0: [None, 3, 3, 3, 5, None]})
        path, ok = nm.newton_node(500.0, 0.0, 0.0, nm.bld_flow(1.0, 1e4, 0.3))
        self.assertTrue(ok)
        self.assertAlmostEqual(path[1], -149.86, delta=0.01)

    def test_a_nonzero_root_is_not_a_cycle(self):
        self.assertEqual(nm.newton_iterations(5.0, 1.0, 0.0, nm.raw_flow(0.01)), 45)


class NominalAttribute(unittest.TestCase):
    def test_inertia_flow_is_the_exact_solution(self):
        self.assertAlmostEqual(nm.inertia_flow(29.99), 1e-3, delta=1e-7)
        self.assertAlmostEqual(nm.inertia_flow(60.0), 2e-3, delta=1e-9)
        self.assertEqual(nm.inertia_flow(0.0), 0.0)
        dt = 1e-3
        for t in (0.3, 5.0, 31.0, 40.0):
            m = nm.inertia_flow(t)
            dm = (nm.inertia_flow(t + dt) - nm.inertia_flow(t - dt)) / (2 * dt)
            dp = 100.0 if t < 30.0 else 400.0
            self.assertAlmostEqual(4e4 * dm, dp - 1e8 * m * m, delta=1e-3)


class OmcRecord(unittest.TestCase):
    """手元の omc 1.28.0-dev.beta.2 の結果（記録）と、同じ条件の Python の計算の最大差。omc は呼ばない。"""

    def test_provenance_names_the_versions(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertIn('1.28.0-dev.beta.2', prov['omc'])
        self.assertEqual((prov['msl'], prov['buildings'], prov['date']), ('4.1.0', '12.1.2', '2026-12-25'))
        self.assertIn('1.27.2', prov['not_run_with'])
        for name in PAGES:
            page = read(DEEP / name)
            for text in ('1.28.0-dev.beta.2', '1.27.2 では未実行', 'MSL 4.1.0', 'Buildings 12.1.2', '実装の照合'):
                self.assertIn(text, page, name)

    def test_sweeps_match_python(self):
        rows = omc_rows('sweep.csv')
        self.assertEqual(len(rows), 510)
        worst = max(abs(nm.flow_at(float(r['dp']), float(r['mNom']), float(r['dpNom']), float(r['deltaM'])) - float(r['m_flow'])) / float(r['mNom']) for r in rows)
        self.assertLess(worst, 1e-7)
        m1 = [r for r in rows if r['case'] == 'm1' and 1.0 < float(r['dp']) < 300.0]               # from_dp = false (the default) still follows the dp form
        self.assertGreater(len(m1), 10)
        for r in m1:
            self.assertGreater(abs(nm.flow_from_m_form(float(r['dp']), 1.0, 1e4) / float(r['m_flow']) - 1.0), 0.2)
        self.assertEqual({r['case'] for r in rows}, {'m0.1', 'm1', 'm10', 'k_p6', 'k_p2', 'd0.1', 'd0.01', 'fromdp', 'lin_m', 'lin_dp'})

    def test_orifices_match_python(self):
        rows = omc_rows('orifice.csv')
        worst = max(abs(nm.orifice_flow(float(r['dp']), float(r['mNom']), float(r['dpNom']), r['case'].startswith('eps')) - float(r['m_flow'])) / float(r['mNom']) for r in rows)
        self.assertLess(worst, 1e-7)

    def test_regularization_functions_match_python(self):
        ref = {
            'regRoot': lambda x: nm.reg_root(x, 0.01), 'regSquare': lambda x: nm.reg_square(x, 0.01),
            'regRoot2Sym': lambda x: nm.reg_root2(x, 0.01, 1, 1), 'regRoot2Asym': lambda x: nm.reg_root2(x, 0.01, 1, 3),
            'regSquare2Sym': lambda x: nm.reg_square2(x, 0.01, 1, 1), 'regSquare2Asym': lambda x: nm.reg_square2(x, 0.01, 1, 3),
            'regRoot2Yd0': lambda x: nm.reg_root2(x, 0.01, 1, 1, True, 5), 'regStep': lambda x: nm.reg_step(x, 1, 3, 0.005),
            'bldDp': lambda x: nm.bld_flow_dp(x, 1, 0.1), 'bldM': lambda x: nm.bld_dp_flow(x, 1, 0.1),
        }
        rows = omc_rows('functions.csv')
        self.assertEqual(len(rows), 19)
        for name, fn in ref.items():
            worst = max(abs(fn(float(r['x'])) - float(r[name])) for r in rows)
            self.assertLess(worst, 1e-7, name)

    def test_nominal_attribute_runs(self):
        stats = {(r['nominal'], r['setting']): r for r in omc_rows('nominal_stats.csv')}
        series = omc_rows('nominal_series.csv')
        exact = [nm.inertia_flow(float(r['time_s'])) for r in series]
        errors = {}
        for key in series[0]:
            if key == 'time_s':
                continue
            nom, setting = key.split('|')
            errors[(nom, setting)] = max(abs(float(r[key]) - e) for r, e in zip(series, exact))
        self.assertEqual(len(errors), 9)
        for (nom, setting), err in errors.items():
            tol = 1e-9 if '1e-9' in setting else 1e-6
            nominal = {'nominal=1': 1.0, 'nominal=1e-3': 1e-3, 'nominal=1e3': 1e3}[nom]
            self.assertTrue(0.05 < err / (tol * nominal) < 20, (nom, setting))                 # the error is of the order of tolerance * nominal
            self.assertEqual(stats[(nom, setting)]['state_events'], '0')
        big, right = errors[('nominal=1e3', 'default')], errors[('nominal=1e-3', 'default')]
        self.assertGreater(big / nm.inertia_flow(60.0), 0.85)                                  # as large as the flow itself
        self.assertLess(right, big * 1e-3)
        steps = {k: int(v['steps']) for k, v in stats.items()}
        self.assertLess(steps[('nominal=1e3', 'default')], steps[('nominal=1', 'default')])
        self.assertLess(steps[('nominal=1', 'default')], steps[('nominal=1e-3', 'default')])
        self.assertEqual(stats[('nominal=1e3', 'dassl')]['solver'], 'dassl')
        self.assertEqual(stats[('nominal=1', 'default')]['solver'], 'cvode')

    def test_flow_through_zero(self):
        rows = {r['label']: r for r in omc_rows('zero_flow_stats.csv')}
        self.assertEqual(len(rows), 7)
        for r in rows.values():
            self.assertEqual((r['rc'], r['state_events'], r['time_events']), ('0', '0', '0'))
        self.assertEqual([int(rows[k]['steps']) for k in ('bld_d0.3', 'bld_d0.1', 'bld_d0.03', 'bld_d0.01', 'bld_d0.001', 'msl')], [175, 190, 195, 207, 203, 134])
        t = {k: float(v['T_end']) for k, v in rows.items()}
        self.assertAlmostEqual(t['bld_d0.1'] - t['bld_d0.3'], 0.090, delta=0.001)
        self.assertAlmostEqual(t['bld_d0.001'] - t['bld_d0.3'], 0.093, delta=0.001)
        self.assertLess(max(t[k] for k in ('bld_d0.1', 'bld_d0.03', 'bld_d0.01', 'bld_d0.001')) - min(t[k] for k in ('bld_d0.1', 'bld_d0.03', 'bld_d0.01', 'bld_d0.001')), 0.0035)
        self.assertAlmostEqual(float(rows['bld_d0.3']['m_max']), 0.4472, places=3)
        self.assertGreater(len(read(OMC / 'messages.txt')), 100)

    def test_reverse_flow_without_allow_flow_reversal(self):
        rows = {r['label']: r for r in omc_rows('reverse.csv')}
        bare = rows['bare_norev']
        self.assertEqual((bare['rc'], bare['terminated_by_assertion']), ('0', '0'))               # the bare resistor runs on with the negative flow
        self.assertAlmostEqual(float(bare['T_at_m_min']), 353.15, places=2)
        self.assertAlmostEqual(float(rows['bare_rev']['T_at_m_min']), 293.15, places=2)
        self.assertIn('t=15.120000', bare['first_message'])
        self.assertIn('Variable violating min/max constraint', bare['first_message'])
        for label in ('vol_bld_norev', 'vol_msl_norev'):
            self.assertEqual((rows[label]['rc'], rows[label]['terminated_by_assertion'], rows[label]['last_time']), ('255', '1', '15'))
        messages = read(OMC / 'messages.txt')
        self.assertIn('Model has flow reversal, but the parameter allowFlowReversal is set to false', messages)
        self.assertIn('Reversing flow occurs even though allowFlowReversal is false', messages)

    def test_far_from_nominal(self):
        rows = {r['m_flow']: r for r in omc_rows('far_from_nominal.csv')}
        self.assertEqual(rows['0.001']['rc'], '255')
        self.assertIn('239.006 K > dTMax=200 K', rows['0.001']['first_message'])
        self.assertAlmostEqual(float(rows['0.01']['T_out']) - 273.15, 23.9 + 20.0, delta=0.1)
        self.assertEqual((rows['0.01']['rc'], rows['0.1']['rc']), ('0', '0'))

    def test_stream_mixing_near_zero_flow(self):
        rows = omc_rows('mixing.csv')
        by = {}
        for r in rows:
            by.setdefault(r['label'], {})[float(r['time'])] = float(r['T'])
        self.assertEqual(set(by), {'default', 'th1e-7', 'th1e-3', 'th1e-10'})
        self.assertEqual(by['default'], by['th1e-7'])                                           # the default threshold reads as 1e-7
        self.assertAlmostEqual(by['default'][0.0], 333.15, places=3)                            # (2*80 + 1*20)/3 = 60 degC
        self.assertAlmostEqual(by['default'][1.0], 308.15, places=2)
        self.assertAlmostEqual(by['th1e-3'][0.4], 308.15, places=2)
        self.assertGreater(by['th1e-10'][1.0], 332.8)
        for lab in by:
            self.assertEqual(len(by[lab]), 51)


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_nominal_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_matches_the_committed_data(self):
        a, values = built()
        names = sorted(p.name for p in a.iterdir())
        for name in names:
            self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-nominal' / name).read_bytes(), f'{name}: data/hvac-nominal が最新でない')
            if name.endswith('.svg'):
                self.assertLess(len((a / name).read_bytes()), 40000)
        self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-nominal').iterdir()), names)
        self.assertEqual(sum(n.endswith('.svg') for n in names), 4)
        self.assertLess(float(values['sweep_maxdiff']), 1e-7)
        self.assertLess(float(values['orifice_maxdiff']), 1e-7)
        self.assertLess(float(values['fn_maxdiff']), 1e-7)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 60)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/nominal.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L2-6-1')
def _():
    return [nm.bld_k(2.0, 2e4), nm.bld_m_turbulent(2.0, 0.3), nm.bld_dp_turbulent(2.0, 2e4, 0.3), 2e4, 0.09]


@check('L2-6-2')
def _():
    a, b = nm.flow_at(100.0, 1.0, 1e4), nm.flow_at(100.0, 0.1, 100.0)
    return [a, b, a / b, b / a, nm.bld_dp_turbulent(1.0, 1e4, 0.3), nm.bld_dp_turbulent(0.1, 100.0, 0.3)]


@check('L2-6-3')
def _():
    series = omc_rows('nominal_series.csv')
    err = max(abs(float(r['nominal=1e3|default']) - nm.inertia_flow(float(r['time_s']))) for r in series)
    return [1e-6 * 1e3, 1e-6 * 1e3 / 0.002 * 100, err, err / nm.inertia_flow(60.0) * 100]


@check('L2-7-1')
def _():
    path, _ok = nm.newton_node(800.0, 0.0, 0.0, nm.raw_flow(0.01), limit=2)
    return [path[1], path[2], path[1] / path[0]]


@check('L2-7-2')
def _():
    flow = nm.bld_flow(1.0, 1e4, 0.3)
    path, _ok = nm.newton_node(500.0, 0.0, 0.0, flow, limit=3)
    return [nm.newton_iterations(500.0, 0.0, 0.0, flow), path[1], path[2]]


@check('L2-7-3')
def _():
    rows = {r['label']: r for r in omc_rows('reverse.csv')}
    return [float(rows['bare_norev']['T_at_m_min']) - 273.15, float(rows['bare_rev']['T_at_m_min']) - 273.15,
            float(rows['bare_norev']['first_message'].split(':')[0].replace('t=', ''))]


NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


def tokens(text):
    """数字のトークン。ID・リンクの行き先・コードブロック・ファイル名の中の数字は除く。"""
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    body = token.lstrip('-')
    digits = re.split('e', body)[0].replace('.', '').lstrip('0')
    want = float(token)
    if not token.startswith('-'):
        value = abs(value)
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{value:.{sig}g}') == want:
            return True
    return float(f'{value:.1g}') == want and len(digits) <= 1


def parse():
    text = read(EXERCISES)
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in
                re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.answers = parse()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）nominal'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        self.assertEqual(list(self.problems), sorted(self.problems, key=lambda p: [int(x) for x in re.findall(r'\d+', p)]))
        for page in ('L2-6', 'L2-7'):
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, page)
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            got = [t for t in tokens(self.answers[pid]) if significant(t) and t.lstrip('-') not in given]
            values = CHECKS[pid]()
            for t in got:
                self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
            for v in values:
                self.assertTrue(any(matches(t, v) for t in tokens(self.answers[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
        self.assertGreater(verified, 12)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/nominal\.md\]\(exercises/nominal\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に nominal.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
