"""L2-11 の表との照合（S284）: 表の節点の時刻の行の扱い。omc を呼ばない、代役の結果だけ。

1.27.2 の最初の run（52545461330）で、一定の補間の Tout・Q の表との最大差が 8 と 600（節点の跳びの大きさ）になって落ちた。原因は次の run（52555870175）のログで読めた（S285）:
1.27.2 は事象の行を節点の約 1e-10 s 後に 2 行（左・右の順）書く。なぜ状態事象として探すのかは未確認。
照合は、跳びのある節点から NODE_TOL 秒以内の行で、表の左の値か右の値のどちらかと合えば良いとする。節点から離れた行は今までどおり 1e-9。
"""
import csv
import io
import re
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import data_io as D  # noqa: E402
import _dd_language as dd  # noqa: E402
from test_language_data import fake_factory, ci_lines, ci_number, T7, T11  # noqa: E402

DATA = ROOT / 'data/language-data'
CI = ROOT / 'data/language-ci-1272/diag_run52545461330.csv'
CI2 = ROOT / 'data/language-ci-1272/diag_run52555870175.csv'
RUN = '52545461330'

NODES = [3600.0 * r[0] for r in D.TABLE]            # 0, 1 h, ..., 5 h
JUMP_NODES = [t for t in NODES[1:-1]] + [NODES[-1]]  # 一定の補間で跳ぶのは 1 h・2 h（Tout のみ・Q は 600 のまま）・3 h・4 h・5 h
EPS = 1e-9


def side_values(b, mode='constant'):
    """(Tout の左, 右, Q の左, 右) at the node time b."""
    t = [(r[0], r[1]) for r in D.TABLE]
    q = [(r[0], r[2]) for r in D.TABLE]
    return (D.table_y(t, b, mode=mode, side='left'), D.table_y(t, b, mode=mode, side='right'),
            D.table_y(q, b, mode=mode, side='left'), D.table_y(q, b, mode=mode, side='right'))


def result_with(variant, mode='constant', skip=()):
    """A result on the 100 s grid; at every node the rows of `variant` (what a version might write)."""
    times, tout, q = [], [], []

    def add(t, to, qq):
        times.append(t)
        tout.append(to)
        q.append(qq)
    for i in range(0, 181):
        t = 100.0 * i
        if t in NODES[1:-1] and t not in skip:
            lo, ro, lq, rq = side_values(t, mode)
            if variant == 'pair':               # 手元の 1.28: 同じ時刻の行が 2 つ（左・右）
                add(t, lo, lq), add(t, ro, rq)
            elif variant == 'one_left':         # 1 行だけで、左の値
                add(t, lo, lq)
            elif variant == 'one_right':
                add(t, ro, rq)
            elif variant == 'early_right':      # 節点の直前の行がもう右の値、節点の行は右
                add(t - EPS, ro, rq), add(t, ro, rq)
            elif variant == 'late_left':        # 節点の行は左、直後の行はまだ左の値
                add(t, lo, lq), add(t + EPS, lo, lq)
            elif variant == 'plus_pair':        # CI の 1.27.2（run 52555870175）: 節点の時刻そのものに左の値の行 1 つ、約 1e-10 s 後に左・右の順で 2 行
                add(t, lo, lq), add(t + 1.091e-10, lo, lq), add(t + 1.091e-10, ro, rq)
            elif variant == 'both':             # 直前が右の値、直後が左の値（逆の並び）
                add(t - EPS, ro, rq), add(t + EPS, lo, lq)
            else:
                raise ValueError(variant)
        else:
            add(t, D.table_y([(r[0], r[1]) for r in D.TABLE], t, mode=mode), D.table_y([(r[0], r[2]) for r in D.TABLE], t, mode=mode))
    return {'time': times, 'T': [10.0] * len(times), 'Tout': tout, 'Q': q}


def errors(res, key='constant'):
    return D.y_errors(key, res)


class NodeRows(unittest.TestCase):
    def test_every_order_of_the_rows_at_a_node_passes(self):
        for variant in ('pair', 'one_left', 'one_right', 'early_right', 'late_left', 'both', 'plus_pair'):
            e = errors(result_with(variant))
            self.assertLessEqual(max(e), 1e-9, (variant, e))

    def test_the_jumps_are_what_the_old_check_missed(self):
        # 節点の近くの行が反対側の値を持つと、跳びの大きさ（Tout 8、Q 600）だけ外れる。これが 1.27.2 の最初の run の失敗の形
        res = result_with('both')
        self.assertEqual(D.y_error_strict([(r[0], r[1]) for r in D.TABLE], res, 'Tout', mode='constant', extrapolation='last2'), 8.0)
        self.assertEqual(D.y_error_strict([(r[0], r[2]) for r in D.TABLE], res, 'Q', mode='constant', extrapolation='last2'), 600.0)

    def test_a_value_inside_an_interval_that_differs_from_the_table_fails(self):
        for t_bad, col, value in ((5400.0, 'Tout', 10.0), (9000.0, 'Q', 0.0), (16200.0, 'Tout', 6.0)):
            res = result_with('pair')
            i = res['time'].index(t_bad)
            res[col][i] = value
            e = errors(res)
            self.assertGreaterEqual(e[0 if col == 'Tout' else 1], 4.0, (t_bad, col))

    def test_a_value_near_a_node_that_matches_neither_side_fails(self):
        for col in ('Tout', 'Q'):
            res = result_with('both')
            i = next(j for j, t in enumerate(res['time']) if abs(t - 14400.0) < 1e-6)
            res[col][i] += 3.0
            self.assertGreaterEqual(errors(res)[0 if col == 'Tout' else 1], 2.9, col)

    def test_the_other_side_is_accepted_only_at_a_node_that_jumps_and_only_within_the_tolerance(self):
        # 3 h は Tout が 8 のまま（跳ばない）: 近くの行が 0 なら誤り
        res = result_with('pair')
        res['time'].append(10800.0 + EPS)
        res['Tout'].append(0.0)
        res['Q'].append(0.0)
        self.assertGreaterEqual(errors(res)[0], 7.9)
        # 4 h は跳ぶ。NODE_TOL を超えて離れた行（0.01 s 後）が左の値のままなら誤り
        res = result_with('pair')
        res['time'].append(14400.0 + 0.01)
        res['Tout'].append(8.0)
        res['Q'].append(0.0)
        self.assertGreaterEqual(errors(res)[0], 7.9)
        self.assertLess(D.NODE_TOL, 0.01)

    def test_linear_is_not_weakened(self):
        # 線形は節点で連続なので、節点の近くの行も表の値（傾きつき）と合わなければならない
        res = result_with('pair', mode='linear')
        self.assertLessEqual(max(errors(res, 'linear')), 1e-9)
        res = result_with('pair', mode='linear')
        i = next(j for j, t in enumerate(res['time']) if t == 3600.0)
        res['time'].insert(i + 1, 3600.0 + 0.5)
        res['Tout'].insert(i + 1, 4.0)           # 節点の値のまま（傾き 6/3600 K/s の 0.5 s 分を無視）
        res['Q'].insert(i + 1, 600.0)
        self.assertGreater(errors(res, 'linear')[0], 1e-4)

    def test_periodic_and_jump_tables_accept_either_side_at_their_nodes(self):
        rows = D.JUMP_ROWS
        t = [(r[0], r[1]) for r in rows]
        res = {'time': [], 'Tout': [], 'Q': [], 'T': []}
        for s in (0.0, 1800.0, 3600.0, 3600.0 + EPS, 3600.0 - EPS, 7200.0, 10800.0 - EPS, 10800.0 + EPS, 18000.0):
            res['time'].append(s)
            res['Tout'].append(D.table_y(t, s, side='right') if s > 3600.0 - 1 else D.table_y(t, s, side='left'))
            res['Q'].append(D.table_y([(r[0], r[2]) for r in rows], s, side='left' if abs(s - 10800.0) < 1 and s < 10800.0 else 'right'))
            res['T'].append(10.0)
        self.assertLessEqual(max(D.y_errors('jump', res)), 1e-9)


class NodeReport(unittest.TestCase):
    def test_one_line_per_node_with_the_rows_around_it(self):
        lines = D.node_lines('constant', result_with('early_right'))
        self.assertEqual(len(lines), 6)       # 0 h から 5 h
        by = {l.split()[1]: l for l in lines}
        self.assertIn('3600', by)
        line = by['3600']
        self.assertIn('rows within', line)
        self.assertIn('Tout', line)
        self.assertIn('Q', line)
        # 節点の直前・直後の行の時刻と値が出る
        self.assertIn('before', line)
        self.assertIn('after', line)

    def test_the_report_counts_rows_at_and_near_the_node(self):
        pair = D.node_lines('constant', result_with('pair'))
        one = D.node_lines('constant', result_with('one_left'))
        get = lambda lines: next(l for l in lines if l.split()[1] == '3600')
        self.assertIn('exact 2', get(pair))
        self.assertIn('exact 1', get(one))


class NotebookChecks(unittest.TestCase):
    def setUp(self):
        out = redirect_stdout(io.StringIO())
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)

    def wrapped(self, variant):
        base = fake_factory()

        def fake(share, model, stop, intervals, mods='', fmt='csv', inputs=(), flags=''):
            r = base(share, model, stop, intervals, mods=mods, fmt=fmt, inputs=inputs, flags=flags)
            if model == 'TableRoom' and 'ConstantSegments' in mods:
                res = result_with(variant)
                res['T'] = D.room_exact(D.TABLE, res['time'], mode='constant', T0=10.0, t_end=stop)      # T は厳密解（時刻ごと）
                r['result'] = res
            return r
        return fake

    def test_the_required_checks_pass_for_every_order_of_the_node_rows(self):
        for variant in ('pair', 'one_left', 'early_right', 'late_left', 'both', 'plus_pair'):
            with mock.patch.object(dd, '_data_run', self.wrapped(variant)):
                bad = dd.failures(dd.data_live_tables())
            self.assertEqual(bad, [], variant)

    def test_a_wrong_value_inside_an_interval_still_fails_the_required_check(self):
        inner = self.wrapped('both')

        def fake(*a, **k):
            r = inner(*a, **k)
            if k.get('mods') and 'ConstantSegments' in k['mods']:
                i = r['result']['time'].index(5400.0)
                r['result']['Tout'][i] = 10.0
            return r
        with mock.patch.object(dd, '_data_run', fake):
            bad = dd.failures(dd.data_live_tables())
        self.assertTrue(any('TableRoom(constant)' in c.name and 'Tout' in c.name for c in bad))

    def test_the_node_rows_are_written_to_the_diag_output(self):
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch.object(dd, '_data_run', self.wrapped('both')):
            dd.data_live_tables()
        text = buf.getvalue()
        self.assertEqual(sum(1 for l in text.splitlines() if l.startswith('LANG-DIAG|TableRoom(constant)|node ')), 6)


class RequiredQuantities(unittest.TestCase):
    def test_only_quantities_that_do_not_depend_on_the_version_are_required(self):
        # 1.27.2 の最初の run で違った量（csv の列の数、mat の変数の数とバイト数、事象の種類）は必須にしない。必須は式と変数の数・T の厳密解との最大誤差・Tout と Q の表との最大差だけ
        out = redirect_stdout(io.StringIO())
        out.__enter__()
        self.addCleanup(out.__exit__, None, None, None)
        with mock.patch.object(dd, '_data_run', fake_factory()):
            checks = dd.data_live_all()
        required = [c for c in checks if c.tol != 0.0 or c.name.endswith('の式の数') or c.name.endswith('の変数の数')]
        self.assertGreater(len(required), 15)
        for c in required:
            self.assertTrue(any(w in c.name for w in ('の式の数', 'の変数の数', '厳密解との最大誤差', '表との最大差')), c.name)
            for w in ('列', 'バイト', '事象', 'events', 'columns'):
                self.assertNotIn(w, c.name.replace('全部の行。跳びのある節点', ''), c.name)


def csv_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


class RunFacts(unittest.TestCase):
    """What the pages say about run 52545461330 (omc 1.27.2) is what its log has: the copy of the LANG-DIAG lines, and the ledger of the runs."""

    def test_the_ledger_has_the_run_as_a_failure_with_the_one_job(self):
        runs = {r['run']: r for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        r = runs[RUN]
        self.assertEqual((r['conclusion'], r['branch'], r['sha'], r['jobs'], r['jobs_not_success']), ('failure', 'main', '3d0281e', '15', 'openmodelica:failure;precice:skipped'))
        jobs = [j for j in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if j['run'] == RUN]
        self.assertEqual(len(jobs), 15)
        self.assertEqual([j['job'] for j in jobs if j['conclusion'] != 'success'], ['openmodelica', 'precice'])
        self.assertIn('S053', next(j for j in jobs if j['job'] == 'openmodelica')['first_step_not_success'])

    def test_the_copy_is_the_lines_of_the_data_notebook_only_and_has_no_private_text(self):
        rows = csv_rows(CI)
        labels = {r['model'] for r in rows}
        self.assertEqual(len(labels), 21)
        self.assertTrue(all(l.startswith(('ResultRoom', 'ThermoWhen', 'TableRoom')) for l in labels))
        for r in rows:
            self.assertFalse(re.search(r'/home/|/runner|runner@|@users\.noreply|/Users/', r['text']), r)
            self.assertLessEqual(len(r['text']), 325)
        self.assertIn('omc OpenModelica 1.27.2', ci_lines('ResultRoom')[0])

    def test_l17_table_is_the_copy(self):
        self.assertIn('| `ResultRoom` の csv の列 | 8（`der(Tcopy)`・`der(Tneg)` あり） | 6（別名の微分なし） |', T7)
        self.assertEqual(len(ci_lines('ResultRoom')[1].split(': ')[1].split(', ')), 6)          # columns: time, T, der(T), Qloss, Tcopy, Tneg
        self.assertNotIn('der(Tcopy)', ci_lines('ResultRoom')[1])
        self.assertEqual((ci_number('ResultRoom(mat)', r'bytes: (\d+)'), ci_number('ResultRoom(mat)', r'variables: (\d+)')), (1903, 12))
        self.assertEqual((ci_number('ThermoWhen(mat)', r'bytes: (\d+)'), ci_number('ThermoWhen(mat)', r'variables: (\d+)')), (12575, 12))
        for needle in ('1903 バイト・12 変数', '12575 バイト・12 変数', '2.2e-16・3.6e-16'):
            self.assertIn(needle, T7)
        self.assertEqual((ci_number('ResultRoom(csv)', r'rows: (\d+)'), ci_number('ResultRoom(csv)', r'appear twice: (\d+)')), (22, 1))
        self.assertEqual((ci_number('ThermoWhen(csv)', r'rows: (\d+)'), ci_number('ThermoWhen(csv)', r'appear twice: (\d+)')), (232, 16))
        self.assertIn('Tneg:2,-2', next(t for t in ci_lines('ResultRoom(mat)') if t.startswith('dataInfo')))
        self.assertEqual([f'{ci_number(l, r"difference vs csv: ([0-9.e-]+)"):.1e}' for l in ('ResultRoom(mat)', 'ThermoWhen(mat)')], ['2.2e-16', '3.6e-16'])

    def test_l17_table_hand_side_is_the_record(self):
        files = {r['model']: r for r in csv_rows(DATA / 'files.csv')}
        self.assertEqual((files['ResultRoom']['equations'], files['ResultRoom']['variables']), ('4', '4'))
        self.assertEqual((len((DATA / 'ResultRoom.mat').read_bytes()), len((DATA / 'ThermoWhen.mat').read_bytes())), (2063, 12539))
        self.assertIn('| `ResultRoom` の mat | 2063 バイト・14 変数 | 1903 バイト・12 変数 |', T7)
        self.assertIn('| `ThermoWhen` の mat | 12539 バイト・12 変数 | 12575 バイト・12 変数 |', T7)

    def test_l211_event_counts_are_the_copy_and_the_record(self):
        stats = {}
        for r in csv_rows(CI):
            m = re.match(r'stats: (\d+) state events, (\d+) time events', r['text'])
            if m and r['model'].startswith('TableRoom('):
                stats[r['model']] = (int(m.group(1)), int(m.group(2)))
        sm = 'smoothness=Modelica.Blocks.Types.Smoothness.'
        self.assertEqual(stats[f'TableRoom({sm}ConstantSegments)'], (4, 0))
        self.assertEqual(stats['TableRoom(tableOnFile=true,tableName="tab",fileName="tout_q.txt")'], (4, 0))
        self.assertEqual(stats['TableRoom(extrapolation=Modelica.Blocks.Types.Extrapolation.Periodic)'], (7, 0))
        self.assertEqual(stats[f'TableRoom({sm}ContinuousDerivative)'], (0, 0))
        # 28800 s の既定の外挿は label が TableRoom で、stats の行が 2 つ（線形 18000 s と 28800 s）
        both = [(int(m.group(1)), int(m.group(2))) for r in csv_rows(CI) if r['model'] == 'TableRoom' for m in [re.match(r'stats: (\d+) state events, (\d+) time events', r['text'])] if m]
        self.assertEqual(both, [(4, 0), (5, 0)])
        tables = {r['key']: r for r in csv_rows(DATA / 'tables.csv')}
        self.assertEqual([(tables[k]['time_events'], tables[k]['state_events']) for k in ('linear', 'constant', 'file_txt', 'last2', 'periodic')],
                         [('4', '0'), ('4', '0'), ('4', '0'), ('5', '0'), ('7', '0')])
        self.assertIn('状態事象 4 回・時間事象 0 回と数えました', T11)
        self.assertIn('既定の外挿で 28800 s まで動かすと 5 回、周期は 7 回', T11)

    def test_l211_the_failed_check_and_the_rule_are_the_record(self):
        for needle in ('8 と 600', 'run 52545461330', '52555870175', '【未確認】です', '1e-3 s 以内', '左の値と右の値のどちらとも'):
            self.assertIn(needle, T11)
        nodes = {(r['key'], r['column']): r for r in csv_rows(DATA / 'node_rows.csv')}
        self.assertEqual([(nodes[('constant', c)]['jumping_nodes'], nodes[('constant', c)]['rows_within_node_tol'], nodes[('constant', c)]['rows_at_the_node_time']) for c in ('Tout', 'Q')],
                         [('4', '8', '8'), ('3', '6', '6')])
        self.assertEqual([nodes[('constant', c)]['max_offset_s_of_the_others'] for c in ('Tout', 'Q')], ['0', '0'])
        self.assertIn('1.27.2 で `Tout` 11 行・`Q` 8 行、手元で 8 行・6 行（186 行のうち）', T11)
        tables = {r['key']: r for r in csv_rows(DATA / 'tables.csv')}
        self.assertEqual(tables['constant']['rows'], '186')
        # 跳びの大きさ: Tout の最大の跳び 8、Q の最大の跳び 600
        d = D.TABLE
        self.assertEqual((max(abs(a[1] - b[1]) for a, b in zip(d, d[1:])), max(abs(a[2] - b[2]) for a, b in zip(d, d[1:]))), (8, 600))
        # 線形・ファイル・外挿の読み方には、跳びのある節点が無い（弱めていない）
        for key in ('linear', 'file_txt', 'last2'):
            self.assertEqual([nodes[(key, c)]['jumping_nodes'] for c in ('Tout', 'Q')], ['0', '0'])

    def test_s285_the_cause_is_the_lines_of_run_52555870175(self):
        runs = {r['run']: r for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        for run, sha, concl in (('52548849513', '4b58cc9', 'failure'), ('52555870175', '04fa9fb', 'success')):
            self.assertEqual((runs[run]['conclusion'], runs[run]['branch'], runs[run]['sha'], runs[run]['jobs']), (concl, 'main', sha, '15'), run)
        self.assertEqual(runs['52555870175']['jobs_not_success'], '')
        rows = csv_rows(CI2)
        node = [r for r in rows if r['model'] == 'TableRoom(constant)' and r['text'].startswith('node ')]
        self.assertEqual(len(node), 6)
        self.assertEqual(len(rows), 10)
        offsets = []
        for r in node:
            t = r['text']
            exact = int(re.search(r'exact (\d+)', t).group(1))
            pts = re.findall(r'\+([0-9.e+-]+) s: Tout=(\S+) Q=(\S+)', t)
            self.assertEqual(sum(1 for p in pts if float(p[0]) == 0.0), exact, t)
            late = [p for p in pts if float(p[0]) > 0.0]
            node_time = float(t.split()[1])
            if node_time in (3600.0, 7200.0, 10800.0, 14400.0):
                self.assertEqual((exact, len(late)), (1, 2), t)
                # 事象の行は 2 行で同じ時刻（左の値、右の値の順）。左の値は節点の時刻そのものの行の値と同じ
                self.assertEqual(late[0][0], late[1][0], t)
                self.assertEqual(late[0][1:], pts[0][1:], t)
                self.assertNotEqual(late[1][1:], late[0][1:], t)
                offsets.append(float(late[0][0]))
            elif node_time == 18000.0:
                self.assertEqual((exact, len(late)), (2, 0), t)
        self.assertEqual((min(offsets), max(offsets)), (8.185e-11, 1.892e-10))
        for needle in ('約 1e-10 s 後（+8.2e-11〜+1.9e-10 s）に 2 行、左の値・右の値の順で書きます', '次の run（52555870175）', 'なぜ 1.27.2 が節点を状態事象として探すのかは【未確認】です'):
            self.assertIn(needle, T11, needle)
        self.assertIn('run 52555870175', T7)
        self.assertIn('1e-10 s 後に 2 行', T7)
        judged = {r['model']: r['text'] for r in rows if r['text'].startswith('rows judged')}
        self.assertEqual(judged['TableRoom(constant)'], 'rows judged by the node rule: Tout 11 rows near 4 jumping nodes, Q 8 rows near 3 jumping nodes')
        for k in ('TableRoom(linear)', 'TableRoom(file_txt)', 'TableRoom(last2)'):
            self.assertIn('Tout 0 rows near 0 jumping nodes, Q 0 rows near 0 jumping nodes', judged[k])

    def test_s285_the_stand_in_of_that_order_reproduces_the_old_failure(self):
        # この並び（節点の時刻に左の値の行、約 1e-10 s 後に左・右）を、節点の許容なしで比べると、8 と 600 になる。許容つきの照合は通る
        res = result_with('plus_pair')
        self.assertEqual(D.y_error_strict([(r[0], r[1]) for r in D.TABLE], res, 'Tout', mode='constant', extrapolation='last2'), 8.0)
        self.assertEqual(D.y_error_strict([(r[0], r[2]) for r in D.TABLE], res, 'Q', mode='constant', extrapolation='last2'), 600.0)
        self.assertLessEqual(max(errors(res)), 1e-9)
        self.assertLess(1.892e-10, D.NODE_TOL)

    def test_the_node_lines_are_in_the_record_of_the_data_notebook_text(self):
        text = (ROOT / 'src/marimo/_dd_language.py').read_text(encoding='utf-8')
        self.assertIn('DIO.node_lines(key, res)', text)


if __name__ == '__main__':
    unittest.main()
