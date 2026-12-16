"""手元の omc と FMPy で書いた data/solver-borrow/ の CSV の形と、L3-9 のページに書く主張の前提を見る（S141）。
omc・FMPy・cmake は呼ばない。ただし、FMU の右辺を式から書き直した右辺で、自作の積分器をここで解き直し、CSV の数字と照合する。"""
import csv
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/solvers'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import adaptive  # noqa: E402
import fig_solver_borrow as fig  # noqa: E402
import implicit  # noqa: E402
import rk  # noqa: E402

BORROW = ROOT / 'data/solver-borrow'
PAGE = ROOT / 'book/deep-dive/solvers/l3-9-borrowing-solvers.md'
C, G, T_ENV, Q, T0, STOP = 1000.0, 10.0, 293.15, 500.0, 293.15, 600.0
T_EQ = T_ENV + Q / G


def table(name, folder=BORROW):
    return list(csv.DictReader((folder / name).read_text(encoding='utf-8').splitlines()))


def exact(t):
    return T_EQ + (T0 - T_EQ) * math.exp(-t * G / C)


def f(t, y):
    return (G * (T_ENV - y) + Q) / C


def rhs_rows():
    return {(r['integrator'], r['setting']): r for r in table('rhs_borrow.csv')}


def four(x):
    return float(f'{x:.4g}')


class FormulaReproduction(unittest.TestCase):
    """FMU の導関数を式に置き換えても、CSV の「FMU の右辺」の数字が再現できる（FMU を動かした結果が式と同じ値の関数だったことの確認）。"""

    def test_euler_and_rk4(self):
        rows = rhs_rows()
        for name, table_ in (('Euler', rk.EULER), ('RK4', rk.RK4)):
            for h in (30, 10, 3, 1):
                got = rk.integrate(table_, f, T0, STOP, float(h))
                err = max(abs(y - exact(t)) for t, y in got)
                row = rows[(name, f'h = {h} s')]
                self.assertEqual(float(row['max_error_K']), four(err), (name, h))
                self.assertEqual(int(row['f_calls']), (len(got) - 1) * table_.stages, (name, h))

    def test_dormand_prince(self):
        rows = rhs_rows()
        for rtol, atol in adaptive.TOLERANCES:
            attempts, evals = adaptive.integrate(f, T0, STOP, rtol, atol, 10.0)
            accepted = [a for a in attempts if a['accepted']]
            err = max(abs(a['y5'] - exact(a['t'] + a['h'])) for a in accepted)
            row = rows[('Dormand-Prince 5(4)', f'rtol = {rtol:g}, atol = {atol:g}')]
            self.assertEqual(float(row['max_error_K']), four(err))
            self.assertEqual((int(row['steps']), int(row['f_calls'])), (len(accepted), evals))

    def test_backward_euler_on_a_linear_problem_is_exact_in_one_newton_step(self):
        """後退 Euler の 1 刻みは線形方程式。差分のヤコビアンでも 1 回の Newton 反復で解けるので、閉形式と一致する。"""
        rows = rhs_rows()
        for h in (30.0, 10.0):
            y, worst = T0, 0.0
            for i in range(round(STOP / h)):
                jac, _ = implicit.fd_jacobian_dense(lambda v: [f(0.0, v[0])], [y])
                lu, _ = implicit.dense_factor([[1.0 - h * jac[0][0]]])
                g = -h * f(0.0, y)
                dy, _ = implicit.dense_solve(lu, [g])
                y -= dy[0]
                worst = max(worst, abs(y - exact((i + 1) * h)))
            self.assertAlmostEqual(float(rows[('Backward Euler', f'h = {h:g} s')]['max_error_K']), worst, delta=5e-4 * worst)


class Shape(unittest.TestCase):
    def test_every_number_agrees_with_the_formula_and_with_l3_6(self):
        rows = table('comparison.csv')
        self.assertGreaterEqual(len(rows), 22)
        self.assertEqual({r['result'] for r in rows}, {'agree'})

    def test_errors_fall_with_the_step_and_with_the_tolerance(self):
        rows = rhs_rows()
        for name, orders in (('Euler', 1.0), ('RK4', 4.0)):
            errs = [float(rows[(name, f'h = {h} s')]['max_error_K']) for h in (30, 10, 3, 1)]
            self.assertEqual(errs, sorted(errs, reverse=True), name)
            slope = math.log(errs[-2] / errs[-1]) / math.log(3.0)       # h = 3 s から 1 s
            self.assertAlmostEqual(slope, orders, delta=0.35, msg=name)
        dp = [float(rows[('Dormand-Prince 5(4)', f'rtol = {r:g}, atol = {a:g}')]['max_error_K']) for r, a in adaptive.TOLERANCES]
        self.assertEqual(dp, sorted(dp, reverse=True))

    def test_borrowed_euler_is_fmpys_euler_and_cvode_follows_the_importer_tolerance(self):
        me = table('me_error.csv', ROOT / 'data/solver-fmu-types')
        cs = table('fmu_tolerance.csv', ROOT / 'data/solver-om')
        by = {r['relative_tolerance']: float(r['max_error_K']) for r in me if r['solver'] == 'CVode' and r['setting'] == 'relative_tolerance'}
        self.assertGreater(by['0.001'], by['1e-06'])
        self.assertGreater(by['1e-06'], by['1e-08'])
        cs_cvode = {r['max_error_K'] for r in cs if r['fmu'] == 'ThermalPlantCVODE' and r['how'].endswith(('= 0.001', '= 1e-10'))}
        self.assertEqual(cs_cvode, {'0.0005793'})          # ページに書く「1e-3 でも 1e-10 でも 0.0005793 K」

    def test_events_a_borrowed_integrator_needs_its_own_event_code(self):
        rows = {(r['variant'], r['step_s']): r for r in table('events_borrow.csv')}
        none = rows[('RK4, no event handling', '10')]
        self.assertEqual((none['switches'], none['exact_switches']), ('0', '127'))
        self.assertAlmostEqual(float(none['final_T_K']), 278.15 + 3000 / 100, places=2)      # 暖房の定常 308.15 K
        checked = {s: rows[('RK4, event indicators checked at the end of each step', s)] for s in ('10', '1')}
        self.assertEqual(checked['1']['switches'], '127')
        self.assertLess(int(checked['10']['switches']), 127)

    def test_fmpy_before_0_3_30_does_not_reinitialise_cvode_after_an_event_without_a_state_change(self):
        rows = {(r['fmpy'], r['variant']): r for r in table('cvode_events.csv')}
        exact_n = {r['exact_switches'] for r in rows.values()}
        self.assertEqual(exact_n, {'127'})
        self.assertEqual(rows[('0.3.26', 'stock')]['switches'], '68')                               # S135 の 68 回
        self.assertEqual(rows[('0.3.26', 'CVode re-initialised after every state event')]['switches'], '127')
        self.assertEqual(rows[('0.3.32', 'stock')]['switches'], '127')
        small = [int(rows[('0.3.26', v)]['switches']) for v in ('stock', 'maximum step 100 s', 'maximum step 10 s')]
        self.assertEqual(small, sorted(small))                                                       # 最大刻みを縮めるほど増えるが、127 には届かない
        self.assertLess(small[-1], 127)
        s135 = table('me_events.csv', ROOT / 'data/solver-fmu-types')
        self.assertIn('68', [r['switches'] for r in s135 if r['model'] == 'RoomControl' and r['solver'] == 'CVode'])

    def test_cs_cvode_error_comes_from_not_reinitialising_at_the_input_change(self):
        rows = {r['fmu']: r for r in table('cs_reinit.csv')}
        stock = rows['OpenModelica CS, CVODE']
        fixed = rows['OpenModelica CS, CVODE, re-initialised at every fmi2DoStep']
        self.assertEqual(stock['closed_loop_max_diff_K'], '0.01272')                                 # 32 章の 0.0127 K
        self.assertEqual(stock['step6_diff_K'], '-0.0421')                                           # S017 の −0.042 K
        self.assertLess(float(fixed['closed_loop_max_diff_K']), float(stock['closed_loop_max_diff_K']) / 10)
        self.assertLess(abs(float(fixed['step6_diff_K'])), abs(float(stock['step6_diff_K'])) / 10)
        self.assertEqual(rows['OpenModelica CS, default (forward Euler)']['closed_loop_max_diff_K'], '0.02391')   # 32 章の 0.0239 K

    def test_provenance_names_the_versions_and_the_one_line_that_was_rewritten(self):
        prov = json.loads((BORROW / 'provenance.json').read_text(encoding='utf-8'))
        self.assertEqual(prov['omc'], 'OpenModelica 1.27.2')
        self.assertEqual(set(prov['fmpy_runs']), {'0.3.26', '0.3.32'})
        self.assertIn('didEventStep', prov['cs_patch']['old'])
        self.assertNotIn('/ho' + 'me/', json.dumps(prov))

    def test_the_page_quotes_the_table_rows_of_the_figure_module(self):
        text = PAGE.read_text(encoding='utf-8')
        for line in fig.CLAIMS({'rows': fig.all_rows(fig.Data())}):
            self.assertIn(line, text)


if __name__ == '__main__':
    unittest.main()
