"""Modelica 言語と道具 tools の L2-13（性能の測り方）の試験（S291）。標準ライブラリだけ、通信しない、omc を呼ばない、時間を測らない。

- 記録（data/language-performance/、手元の omc 1.28.0-dev.beta.2。1.27.2 では未実行）の中の、版・機械に依らない関係だけを見る:
  段の時間の和が全体以下、式の数は N に等しい（N の一次式）、許容を締めると刻みが増える、結果の行は区間 + 2、csv は mat より大きい、
  同じ設定の繰り返しで刻みは同じ、-O0 は C のコンパイルを短くする、プロファイルの割合と塊
- 時間そのものは「記録に在る・正・有限」まで。ページの時間の値は、記録の中央値から作り直して照合する（記録を直せば落ちる）
- ページの地の文の主張（5.4）を 1 つずつ。演習の解答の数字
- performance.py の読み手（parse_times・parse_stats・median_and_spread・written_wall）と、静かな機械の条件（refresh_performance.quiet）
omc を動かすのは src/Modelica/language-experiments/tools/refresh_performance.py だけ。
"""
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/tools'))
sys.path.insert(0, str(ROOT / 'tests'))
import performance as P  # noqa: E402
import refresh_performance as R  # noqa: E402
import test_deep_dive_shape as S  # noqa: E402

DATA = ROOT / 'data/language-performance'
PAGE = ROOT / 'book/deep-dive/language/l2-13-performance.md'
EX = ROOT / 'book/deep-dive/language/exercises/tools.md'
TEXT, TEX = PAGE.read_text(encoding='utf-8'), EX.read_text(encoding='utf-8')
ROWS = P.read_runs()
PROV = json.loads((DATA / 'provenance.json').read_text(encoding='utf-8'))
CPU = json.loads((DATA / 'cpu.json').read_text(encoding='utf-8'))
PROFILE = json.loads((DATA / 'profile/run_prof.json').read_text(encoding='utf-8'))
PROFILE_XML = (DATA / 'profile/run_prof.xml').read_text(encoding='utf-8')
SIZES = (10, 50, 200, 800)
W200 = dict(N='200', method='dassl', tolerance='1e-10', intervals='120', format='csv')


def f(row, key):
    return float(row[key])


def one(**where):
    sel = P.runs_of(ROWS, **where)
    assert len(sel) == 1, (where, len(sel))
    return sel[0]


def sized(n):
    return P.repeats(ROWS, group='size', N=str(n))


def s3(x):
    """3 significant digits, trailing zeros kept (1.10), no trailing point (458)."""
    return f'{x:#.3g}'.rstrip('.')


def ms(x):
    return s3(x * 1000)


def table_rows(text, header):
    """The rows (cells) of the markdown table whose header line starts with `header`."""
    lines = text.splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith(header))
    out = []
    for l in lines[start + 2:]:
        if not l.startswith('|'):
            break
        out.append([c.strip() for c in l.strip().strip('|').split(' | ')])
    return out


class Reader(unittest.TestCase):
    def test_the_seven_times_are_read_from_the_record_that_simulate_prints(self):
        text = '''record SimulationResult
    resultFile = "x_res.mat",
    timeFrontend = 0.002769866,
    timeBackend = 6.56584e-4,
    timeSimCode = 2.30253e-4,
    timeTemplates = 0.001184717,
    timeCompile = 0.178600277,
    timeSimulation = 0.011593412,
    timeTotal = 0.19510205600000002
end SimulationResult;'''      # the example of the Scripting API chapter of the Users Guide
        times = P.parse_times(text)
        self.assertEqual(list(times), list(P.TIMES))
        self.assertAlmostEqual(times['timeBackend'], 6.56584e-4)
        self.assertLessEqual(P.stage_sum(times), times['timeTotal'])
        self.assertEqual(P.parse_times('nothing here')['timeTotal'], None)

    def test_the_statistics_of_log_stats_are_read(self):
        text = '''|                 | |       | | |    0.0365611s [100.0%] total
|                 | |       | | |    0.0308328s [ 84.3%] solver (excl. callbacks)
|                 | |       | | |     0 state events
|                 | |       | | |   889 steps taken
|                 | |       | | |  1009 calls of functionODE
|                 | |       | | |    41 evaluations of jacobian
|                 | |       | | |     2 error test failures
|                 | |       | | | 0.000639877s time of jacobian evaluation'''
        s = P.parse_stats(text)
        self.assertEqual((s['steps'], s['f_calls'], s['jac_evals'], s['error_test_failures'], s['state_events']), (889, 1009, 41, 2, 0))
        self.assertAlmostEqual(s['exe_total'], 0.0365611)
        self.assertAlmostEqual(s['solver_s'], 0.0308328)
        self.assertAlmostEqual(s['jac_time'], 0.000639877)
        self.assertEqual(P.parse_stats('')['steps'], None)

    def test_median_and_spread(self):
        self.assertEqual(P.median_and_spread([3.0, 1.0, 2.0]), (2.0, 1.0))
        self.assertEqual(P.median_and_spread([5.0, 5.0, 5.0]), (5.0, 0.0))
        m, s = P.median_and_spread([0.05313, 0.0570066, 0.054299])
        self.assertAlmostEqual(m, 0.054299)
        self.assertAlmostEqual(s, (0.0570066 - 0.05313) / 0.054299)

    def test_the_written_wall_is_the_generated_text_and_has_no_for_loop(self):
        text = (ROOT / 'src/Modelica/language-experiments/tools/WallWritten.mo').read_text(encoding='utf-8')
        self.assertEqual(text, P.written_wall())
        self.assertNotRegex(text.split('\nequation\n', 1)[1], r'\bfor\b')           # the description says `no for loop`; the equations have none
        eqs = re.findall(r'^  C \* der\(T\[(\d+)\]\)', text, re.M)
        self.assertEqual([int(i) for i in eqs], list(range(1, P.WALL_N + 1)))
        self.assertIn(f'Real T[{P.WALL_N}]', text)
        direct = (ROOT / 'src/Modelica/language-experiments/arrays/WallDirect.mo').read_text(encoding='utf-8')
        self.assertIn('C * der(T[i]) = G * (T[i - 1] - T[i]) + G * (T[i + 1] - T[i]);', direct)         # the cell equation of WallDirect, with the index written out below
        self.assertIn('C * der(T[100]) = G * (T[99] - T[100]) + G * (T[101] - T[100]);', text)

    def test_the_bar_is_at_least_one_block_for_a_positive_value(self):
        self.assertEqual(P.bar(1.0, 1.0, 10), '█' * 10)
        self.assertEqual(P.bar(0.001, 1.0, 10), '█')
        self.assertEqual(P.bar(0.0, 1.0), '')

    def test_the_quiet_condition_is_the_one_the_page_states(self):
        ok = {'idle': 70.0, 'load': 2.0, 'avail': 3000, 'busy': []}
        self.assertTrue(R.quiet(ok))
        for key, bad in (('idle', 69.9), ('load', 2.01), ('avail', 2999), ('busy', ['core'])):
            self.assertFalse(R.quiet({**ok, key: bad}), key)
        for words in ('idle 70% 以上', 'load average 2 以下', '空き 3000 MB 以上'):
            self.assertIn(words, TEXT)


class Record(unittest.TestCase):
    def test_every_run_is_there_and_ok_and_the_times_are_positive_and_finite(self):
        self.assertEqual(len(ROWS), PROV['runs'])
        self.assertEqual([int(r['seq']) for r in ROWS], list(range(1, len(ROWS) + 1)))
        for r in ROWS:
            self.assertEqual(r['ok'], '1', r['seq'])
            for k in P.TIMES:
                self.assertTrue(math.isfinite(f(r, k)) and f(r, k) > 0, (r['seq'], k))
        self.assertEqual({r['omc'] for r in ROWS}, {'v1.28.0-dev.beta.2+cmake'})

    def test_the_stages_add_up_to_no_more_than_the_total_in_every_run(self):
        for r in ROWS:
            times = {k: f(r, k) for k in P.TIMES}
            self.assertLessEqual(P.stage_sum(times), times['timeTotal'] + 1e-9, r['seq'])

    def test_the_number_of_equations_is_n_and_grows_in_a_straight_line(self):
        eq = {n: int(one(group='size', N=str(n), rep='1')['equations']) for n in SIZES}
        self.assertEqual(eq, {n: n for n in SIZES})
        for r in ROWS:
            if r['equations']:
                self.assertEqual(r['equations'], r['variables'])
        self.assertEqual({(eq[b] - eq[a]) / (b - a) for a, b in zip(SIZES, SIZES[1:])}, {1.0})

    def test_each_size_has_three_repeats_and_the_steps_do_not_change_between_them(self):
        for n in SIZES:
            sel = P.runs_of(ROWS, group='size', N=str(n))
            self.assertEqual([r['rep'] for r in sel], ['1', '2', '3'])
        keys = ('group', 'model', 'N', 'method', 'tolerance', 'intervals', 'format', 'flags', 'cflags')
        for r in ROWS:
            sel = P.runs_of(ROWS, **{k: r[k] for k in keys})
            self.assertEqual(len({(x['steps'], x['f_calls']) for x in sel}), 1, r['seq'])

    def test_more_layers_mean_more_steps_and_right_hand_side_calls_in_the_four_sizes(self):
        steps = [sized(n)['steps'][0] for n in SIZES]
        calls = [sized(n)['f_calls'][0] for n in SIZES]
        self.assertEqual(steps, sorted(set(steps)))
        self.assertEqual(calls, sorted(set(calls)))
        for n in SIZES:
            self.assertGreaterEqual(sized(n)['f_calls'][0], sized(n)['steps'][0])

    def test_a_tighter_tolerance_gives_more_steps_for_both_methods(self):
        tight = {'dassl': one(group='form', model='WallDirect', rep='1'), 'ida': one(group='method', method='ida', tolerance='1e-10')}
        for method, t in tight.items():
            loose = one(group='method', method=method, tolerance='1e-06')
            self.assertGreater(int(t['steps']), int(loose['steps']), method)
            self.assertGreater(int(t['f_calls']), int(loose['f_calls']), method)

    def test_the_rows_of_the_result_are_the_intervals_plus_two_and_the_steps_do_not_follow_the_output(self):
        for r in ROWS:
            if r['rows']:
                self.assertEqual(int(r['rows']), int(r['intervals']) + 2, r['seq'])
        steps = {r['steps'] for r in ROWS if r['N'] == '200' and r['method'] == 'dassl' and r['tolerance'] == '1e-10'}
        self.assertEqual(len(steps), 1)           # 889 for every format, every number of intervals, every way of writing and every C flag

    def test_csv_is_larger_than_mat_and_its_time_is_the_output(self):
        csv120, mat120 = one(group='form', model='WallDirect', rep='1'), one(group='format', format='mat', intervals='120')
        csv6000, mat6000 = one(group='format', format='csv', intervals='6000'), one(group='format', format='mat', intervals='6000')
        self.assertGreater(int(csv120['result_bytes']), int(mat120['result_bytes']))
        self.assertGreater(int(csv6000['result_bytes']), int(mat6000['result_bytes']))
        self.assertGreater(f(csv6000, 'timeSimulation'), f(mat6000, 'timeSimulation'))
        self.assertGreater(1 - f(csv6000, 'solver_s') / f(csv6000, 'exe_total'), 0.9)           # most of the csv run of 6000 intervals is the output, not the solver
        self.assertLess(1 - f(mat6000, 'solver_s') / f(mat6000, 'exe_total'), 0.6)

    def test_the_c_flag_o0_shortens_the_compile_and_leaves_the_run_in_the_same_range(self):
        fast, default = P.runs_of(ROWS, group='cflags', cflags='-O0'), P.runs_of(ROWS, group='cflags', cflags='(omc の既定)')
        self.assertEqual((len(fast), len(default)), (2, 2))
        self.assertLess(max(f(r, 'timeCompile') for r in fast), min(f(r, 'timeCompile') for r in default))

        def span(rs):
            v = [f(r, 'timeSimulation') for r in rs]
            return min(v), max(v)
        self.assertLessEqual(max(span(fast)[0], span(default)[0]), min(span(fast)[1], span(default)[1]))       # the two ranges overlap

    def test_the_three_ways_of_writing_have_overlapping_total_ranges_and_the_same_counts(self):
        ranges = []
        for model in ('WallDirect', 'WallSlice', 'WallWritten'):
            sel = P.runs_of(ROWS, group='form', model=model)
            self.assertEqual(len(sel), 3, model)
            ranges.append((min(f(r, 'timeTotal') for r in sel), max(f(r, 'timeTotal') for r in sel)))
            self.assertEqual({(r['steps'], r['f_calls'], r['jac_evals'], r['equations']) for r in sel}, {('889', '1009', '41', '200')}, model)
        self.assertLessEqual(max(r[0] for r in ranges), min(r[1] for r in ranges))

    def test_the_first_repeat_was_the_slowest_in_only_one_size(self):
        slowest = []
        for n in SIZES:
            sel = P.runs_of(ROWS, group='size', N=str(n))
            slowest.append(f(sel[0], 'timeTotal') == max(f(r, 'timeTotal') for r in sel))
        self.assertEqual(sum(slowest), 1)

    def test_every_run_was_made_on_a_quiet_machine_and_the_provenance_says_so(self):
        self.assertEqual({r['load_state'] for r in ROWS}, {'静か'})
        for r in ROWS:
            self.assertGreaterEqual(f(r, 'idle'), 70.0)
            self.assertLessEqual(f(r, 'load1'), 2.0)
            self.assertGreaterEqual(int(r['avail_mb']), 3000)
        self.assertEqual(PROV['load_state'], {'静か': len(ROWS)})
        self.assertEqual(PROV['runs_by_group'], {g: len(P.runs_of(ROWS, group=g)) for g in PROV['runs_by_group']})
        self.assertIn('1.27.2', PROV['not_run_with'])
        calls = PROV['omc_calls']
        self.assertEqual(calls['model runs in all'], len(ROWS) + 3)
        self.assertEqual(calls['all, counting the short calls too'], len(ROWS) + 3 + 5 + 1)

    def test_the_record_holds_no_absolute_path_or_login(self):
        for p in (*DATA.glob('*'), *(DATA / 'profile').glob('*')):
            if p.is_file():
                body = p.read_text(encoding='utf-8')
                for word in ('/home/', '/tmp/', 'mermaid', '@'):
                    self.assertNotIn(word, body, f'{p.name}: {word}')

    def test_cpu_time_column_matches_the_total_of_the_log_stats_of_the_same_run(self):
        self.assertEqual(CPU['columns_with_dollar'], ['$cpuTime'])
        row = one(group='cpu')
        self.assertAlmostEqual(CPU['cpuTime_last'], f(row, 'exe_total'), delta=1e-3 * f(row, 'exe_total'))
        self.assertEqual((CPU['rows'], CPU['columns']), (122, 402))       # time, 200 T, 200 der(T), $cpuTime

    def test_the_profile_adds_up_and_names_the_nonlinear_block_by_its_variable(self):
        parts = [PROFILE[k] for k in ('overheadTime', 'preinitTime', 'initTime', 'eventTime', 'outputTime')]
        steps = PROFILE['totalTime'] - sum(parts)
        self.assertAlmostEqual(PROFILE['outputTime'] / PROFILE['totalTime'], 0.513, places=3)
        self.assertAlmostEqual(steps / PROFILE['totalTime'], 0.346, places=3)
        self.assertAlmostEqual(PROFILE['initTime'] / PROFILE['totalTime'], 0.095, places=3)
        blocks = {b['id']: b for b in PROFILE['profileBlocks']}
        self.assertEqual(sorted(blocks), [0, 153])
        self.assertEqual((blocks[153]['ncall'], blocks[0]['ncall']), (2382, 8))
        self.assertAlmostEqual(blocks[153]['time'] / PROFILE['totalTime'], 0.067, places=3)
        self.assertEqual(PROFILE['method'], 'dassl')
        var = re.search(r'<equation id="eq153">\s*<refs>\s*<ref refid="(var\d+)"', PROFILE_XML).group(1)           # equation 153 is tied to the variable Ts, the other block to none
        self.assertRegex(PROFILE_XML, rf'<variable id="{var}" name="Ts"')
        self.assertRegex(PROFILE_XML, r'<equation id="eq0">\s*<refs>\s*</refs>')

    def test_the_profile_run_is_the_wall_with_one_nonlinear_unknown(self):
        row = one(group='profile_files')
        self.assertEqual((row['model'], row['N']), ('WallLoop', '50'))
        text = (ROOT / 'src/Modelica/language-experiments/tools/WallLoop.mo').read_text(encoding='utf-8')
        self.assertIn('Tair ^ 4 - Ts ^ 4', text)
        self.assertEqual(len(re.findall(r'^  Real Ts', text, re.M)), 1)


class Page(unittest.TestCase):
    def test_shape_and_length(self):
        self.assertEqual(S.check_page(PAGE, S.reference_urls()), [])
        self.assertLessEqual(S.prose_chars(TEXT), 4000)
        self.assertGreaterEqual(S.prose_chars(TEXT), 2500)
        self.assertNotIn('"', TEXT.splitlines()[0])

    def test_says_not_run_on_1_272_and_why_ci_does_not_time_it(self):
        self.assertIn('**1.27.2 では未実行**', TEXT)
        self.assertIn('1.27.2 は未実行', TEXT)
        self.assertIn('ランナーの速さがばらつくので、CI は時間を照合せず', TEXT)
        self.assertIn('v1.27.2 の文書', TEXT)           # the manual's own example is not a run of ours

    def test_the_size_table_is_the_median_of_the_record(self):
        rows = table_rows(TEXT, '| N | 刻み |')
        self.assertEqual(len(rows), 4)
        for row, n in zip(rows, SIZES):
            m = sized(n)
            self.assertEqual(row, [str(n), f"{m['steps'][0]:.0f}", f"{m['f_calls'][0]:.0f}", ms(m['timeFrontend'][0]), ms(m['timeBackend'][0]),
                                   s3(m['timeCompile'][0]), ms(m['timeSimulation'][0]), s3(m['timeTotal'][0])], n)

    def test_the_figure_values_are_in_the_page(self):
        import fig_language_performance as F
        for claim in F.CLAIMS({'total_10': sized(10)['timeTotal'][0], 'total_800': sized(800)['timeTotal'][0]}):
            self.assertIn(claim, TEXT)

    def test_the_ratios_the_text_states(self):
        a, b = sized(10), sized(800)
        self.assertEqual(f"{b['timeTotal'][0] / a['timeTotal'][0]:.1f}", '5.9')
        self.assertIn('N が 80 倍で全体は 5.9 倍', TEXT)
        self.assertEqual(round(a['timeCompile'][0] / a['timeTotal'][0] * 100), 95)
        self.assertEqual(round(b['timeCompile'][0] / b['timeTotal'][0] * 100), 75)
        self.assertIn('95%（N = 10）から 75%（N = 800）', TEXT)
        self.assertEqual(round(b['timeBackend'][0] / a['timeBackend'][0]), 48)
        self.assertEqual((f"{b['steps'][0] / a['steps'][0]:.1f}", f"{b['f_calls'][0] / a['f_calls'][0]:.1f}", round(b['timeSimulation'][0] / a['timeSimulation'][0])), ('2.7', '2.8', 33))
        self.assertIn('刻みは 2.7 倍、右辺の呼び出しは 2.8 倍なのに、実行の時間は 33 倍', TEXT)
        self.assertEqual(round(b['jac_evals'][0]), 45)
        self.assertEqual(ms(b['jac_time'][0]), '5.23')
        self.assertEqual(f"{b['solver_s'][0] * 1000:.0f}", '384')
        self.assertIn('ヤコビアンの評価は 45 回で 5.2 ms、ソルバー自身（コールバックを除く）が 384 ms', TEXT)

    def test_the_gap_between_the_run_time_and_the_run_body_is_ten_to_sixty_six_ms(self):
        gaps = [(sized(n)['timeSimulation'][0] - sized(n)['exe_total'][0]) * 1000 for n in SIZES]
        self.assertEqual((round(min(gaps)), round(max(gaps))), (10, 66))
        self.assertIn('10〜66 ms', TEXT)

    def test_the_n_200_table_is_the_median_of_the_record(self):
        rows = {r[0]: r for r in table_rows(TEXT, '| 設定 | 回数 |')}
        self.assertEqual(len(rows), 11)

        def cells(label, **where):
            m = P.repeats(ROWS, **where)
            return [label, str(len(P.runs_of(ROWS, **where))), f"{m['steps'][0]:.0f}", ms(m['timeSimulation'][0]), s3(m['timeCompile'][0]), s3(m['timeTotal'][0])]
        w = W200
        expected = [
            cells('`for`（`WallDirect`）', group='form', model='WallDirect', **w),
            cells('配列の切り出し（`WallSlice`）', group='form', model='WallSlice', **w),
            cells('200 本を書き下す（`WallWritten`）', group='form', model='WallWritten', **w),
            cells('許容 1e-6（`dassl`）', group='method', **{**w, 'tolerance': '1e-06'}),
            cells('`ida`・許容 1e-10', group='method', **{**w, 'method': 'ida'}),
            cells('`ida`・許容 1e-6', group='method', **{**w, 'method': 'ida', 'tolerance': '1e-06'}),
            cells('出力 6000 区間、csv', group='format', **{**w, 'intervals': '6000'}),
            cells('出力 6000 区間、mat', group='format', **{**w, 'intervals': '6000', 'format': 'mat'}),
            cells('出力 120 区間、mat', group='format', **{**w, 'format': 'mat'}),
            cells('`-O0`', group='cflags', cflags='-O0'),
            cells('既定の旗', group='cflags', cflags='(omc の既定)'),
        ]
        for want in expected:
            self.assertEqual(rows[want[0]], want, want[0])

    def test_the_claims_about_ways_of_writing_tolerance_and_output(self):
        self.assertIn('式 200・変数 200、刻み 889・右辺 1009 回で同じ', TEXT)
        self.assertEqual((s3(sized(200)['timeTotal'][0]), s3(sized(200)['timeCompile'][0])), ('1.31', '1.10'))
        self.assertIn('別の時間帯で、C のコンパイルが 1 割短い（1.10 s）', TEXT)
        later = P.repeats(ROWS, group='form', model='WallDirect')['timeCompile'][0]
        self.assertGreater(later / sized(200)['timeCompile'][0], 1.05)       # the earlier stretch compiled faster
        self.assertEqual((one(group='method', method='dassl', tolerance='1e-06')['steps'], one(group='method', method='ida', tolerance='1e-06')['steps'],
                          one(group='method', method='ida', tolerance='1e-10')['steps']), ('198', '199', '920'))
        self.assertIn('刻みは 889 から 198 に減りました（`ida` も 920 から 199）', TEXT)
        csv6000 = one(group='format', format='csv', intervals='6000')
        self.assertEqual((ms(f(csv6000, 'exe_total')), f"{f(csv6000, 'solver_s') * 1000:.0f}"), ('707', '43'))
        self.assertIn('実行体の total 707 ms のうちソルバーが 43 ms', TEXT)
        self.assertEqual((round(int(csv6000['result_bytes']) / 1e6), round(int(one(group='format', format='mat', intervals='6000')['result_bytes']) / 1e6)), (50, 19))
        self.assertIn('csv が 50 MB、mat が 19 MB', TEXT)
        self.assertIn('1.26 s から 0.578 s', TEXT)

    def test_the_profile_numbers_the_text_states(self):
        self.assertIn('結果ファイルの作成が 51.3%、初期化が 9.5%、残り（時間刻みなど）が 34.6%', TEXT)
        self.assertIn('番号 153 は 2382 回呼ばれて 0.451 ms（6.7%）', TEXT)
        self.assertEqual(f"{PROFILE['profileBlocks'][1]['time'] * 1000:.3f}", '0.451')
        base = P.repeats(ROWS, group='form', model='WallDirect')['timeSimulation'][0]
        prof = f(one(group='profile'), 'timeSimulation')
        self.assertEqual((ms(prof), ms(base), f'{(prof / base - 1) * 100:.0f}'), ('74.5', '58.9', '27'))
        self.assertIn('74.5 ms で、旗なしの 58.9 ms より 27% 長く', TEXT)

    def test_the_spreads_the_text_states(self):
        total = [sized(n)['timeTotal'][1] for n in SIZES]
        self.assertEqual((round(min(total) * 100), round(max(total) * 100)), (3, 19))
        fe = [sized(n)['timeFrontend'][1] for n in SIZES]
        self.assertEqual((round(min(fe) * 100), round(max(fe) * 100)), (28, 59))
        self.assertIn('全体の開きは 3〜19%、フロントエンドは 28〜59%', TEXT)
        self.assertIn('記録の 34 行は全部「静か」', TEXT)
        self.assertEqual(len(ROWS), 34)

    def test_wrong_scaling_example_and_the_exercise_answers(self):
        a, b = sized(200), sized(800)
        self.assertEqual((f"{b['timeTotal'][0] / a['timeTotal'][0]:.1f}", f"{b['timeSimulation'][0] / a['timeSimulation'][0]:.1f}", f"{b['steps'][0] / a['steps'][0]:.2f}"), ('3.0', '8.4', '1.17'))
        self.assertIn('全体は 3.0 倍、実行は 8.4 倍でした', TEXT)
        for words in ('3.910 / 1.307 = 3.0 倍', '0.4585 / 0.05430 = 8.4 倍', '1038 / 889 = 1.17 倍'):
            self.assertIn(words, TEX)
        n10, n800 = sized(10), sized(800)
        self.assertEqual((f"{n10['timeTotal'][0]:.4g}", f"{n10['timeCompile'][0]:.4g}", f"{n800['timeTotal'][0]:.4g}", f"{n800['timeCompile'][0]:.4g}"), ('0.6668', '0.633', '3.91', '2.914'))
        self.assertEqual((f"{n800['timeTotal'][0] / n10['timeTotal'][0]:.1f}", round(n10['timeCompile'][0] / n10['timeTotal'][0] * 100), round(n800['timeCompile'][0] / n800['timeTotal'][0] * 100)), ('5.9', 95, 75))
        for words in ('3.910 / 0.6668 = 5.9 倍', '0.6330 / 0.6668 = 95%', '2.914 / 3.910 = 75%'):
            self.assertIn(words, TEX)
        vals = [f(r, 'timeSimulation') for r in P.runs_of(ROWS, group='size', N='200')]
        self.assertEqual(['%.5f' % v for v in vals], ['0.05313', '0.05701', '0.05430'])
        m, s = P.median_and_spread(vals)
        self.assertEqual((f'{m:.4f}', f'{s:.3f}'), ('0.0543', '0.071'))
        self.assertEqual(f'{max(vals) - min(vals):.5f}', '0.00388')
        for words in ('0.05313・0.05701・0.05430 s', '中央値は 0.0543 s、開きは 0.071（7%）', '0.00388'):
            self.assertIn(words, TEX)
        self.assertEqual(len(re.findall(r'^### 問 L2-13-\d', TEX, re.M)), 3)
        self.assertEqual(len(re.findall(r'^### 答 L2-13-\d', TEX, re.M)), 3)

    def test_the_ci_example_is_what_the_s276_record_says(self):
        note = (ROOT / 'doc/sessions/S276-ci-openmodelica-timeout/解説書.md').read_text(encoding='utf-8')
        for words in ('52509959547', '52511427736', '826 s', '1141 s', 'r = 1.43'):
            self.assertIn(words, note)
        for run in ('52509959547', '52511427736'):
            self.assertIn(run, TEXT)
        self.assertIn('826 s と 1141 s 以上', TEXT)
        self.assertIn('比は 1.43', TEXT)
        jobs = (ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv').read_text(encoding='utf-8')
        self.assertIn('52509959547,openmodelica,162452965597,cancelled', jobs)

    def test_the_sources_are_in_the_ledger_and_the_references(self):
        ledger = json.loads((ROOT / 'doc/research/sources-book.json').read_text(encoding='utf-8'))
        item = next(i for i in ledger['sources'] if i['id'] == 1350)
        self.assertEqual((item['read_level'], item['url']), ('body', 'https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/profiler.html'))
        self.assertEqual(S.reference_urls()[1350], item['url'])
        for n in (310, 1217, 1350):
            self.assertIn(f'[{n}]', TEXT)

    def test_the_page_never_uses_a_time_as_a_check(self):
        self.assertIn('時間を照合せず', TEXT)


class Notebook(unittest.TestCase):
    def test_the_notebook_reads_the_record_and_never_calls_omc(self):
        text = (ROOT / 'src/marimo/dd_language_tools.py').read_text(encoding='utf-8')
        self.assertIn('l2-13-performance.md', text)
        self.assertIn('PF.read_runs()', text)
        self.assertGreaterEqual(len(re.findall(r'mo\.ui\.dropdown\(', text)), 3 + 3)        # the three of the earlier pages and the three of this one
        for word in ('subprocess', 'omc_run', 'run_button', 'dd.STRICT', '_dd_language', 'omc_path', 'refresh_performance'):
            self.assertNotIn(word, text)
        self.assertIn('assert all(_checks.values())', text)

    def test_the_equation_counts_the_notebook_checks_are_a_straight_line(self):
        sizes = sorted({int(r['N']) for r in P.runs_of(ROWS, group='size')})
        eq = {n: int(P.runs_of(ROWS, group='size', N=str(n))[0]['equations']) for n in sizes}
        self.assertEqual(len({(eq[b] - eq[a]) / (b - a) for a, b in zip(sizes, sizes[1:])}), 1)

    def test_every_setting_of_the_record_has_a_label_the_notebook_can_list(self):
        d = P.distinct(ROWS)
        by_label = {}
        for label, where in d.values():
            by_label.setdefault(label, []).append({k: v for k, v in where.items() if k != 'group'})
        for label, wheres in by_label.items():
            self.assertTrue(all(w == wheres[0] for w in wheres), label)        # one label never stands for two different settings
        for label, where in d.values():
            self.assertTrue(P.runs_of(ROWS, **where), label)


if __name__ == '__main__':
    unittest.main()
