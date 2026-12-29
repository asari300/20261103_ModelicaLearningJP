#!/usr/bin/env python3
"""手元の omc で analysis の例を実行し、記録を data/language-analysis/ に書く（S275、language L1-6・L2-10）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/analysis/refresh_language_analysis.py
- omc を呼ぶのは omc_run.run_language_model だけ。実行の前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 実行の method・tolerance・区間数はモデルの experiment 注釈と同じ値。`linearize` は、実行のあとに同じ作業フォルダで呼ぶ（linearize_at）
- 書くのは counts.csv・matrices.csv・response.csv・rad.csv・sweep.csv・poles.csv・linearize.json・diag.json・provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
"""
import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import analysis as AN  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402  guard() を使う（実行はしない）

OUT = ROOT / 'data/language-analysis'
SHARE = 'analysis'
STOP, INTERVAL, TOL = AN.STOP, AN.INTERVAL, AN.TOLERANCE
INTERVALS = int(round(STOP / INTERVAL))
HAND = {'LinRoom1': AN.room1_hand, 'LinRoom2': AN.room2_hand, 'LinLoopP': lambda: AN.loop_hand('P'), 'LinLoopPI': lambda: AN.loop_hand('PI'), 'LinLoopPID': lambda: AN.loop_hand('PID')}
CASES = ('LinRoom1', 'LinRoom2', 'LinLoopP', 'LinLoopPI', 'LinLoopPID')
GAINS = (0.05, 0.5, 1.0)                       # LinLoopP と LinLoopPI の Kp の掃引（既定の 0.2 は CASES で動かす）
RAD_CASES = (('T0=300', 0.0), ('T0=350', 0.0), ('T0=350', STOP))


def run(model, mods='', simulate=True, at=0.0, options=''):
    R.guard(model + mods)
    return O.run_language_model(SHARE, model, mods=mods, stop_time=STOP, tolerance=TOL, intervals=INTERVALS, method='dassl', simulate=simulate, linearize_at=at, options=f'{AN.DUMP_FLAG} {options}'.strip())


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def wide(m):
    """行列の最大の要素の大きさ（0 のとき 1）。"""
    return max([abs(x) for row in m for x in row] + [1e-300])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    counts, matrices, response, rad, sweep, poles = [], [], [], [], [], []
    lin, diag = {}, {}

    def record(key, r, hand=None, mods=''):
        c = r['check']
        ss = AN.parse_linearized(r['linearized']) if r.get('linearized') else None
        counts.append([key, c['equations'], c['variables'], r['ok'], r['result'] is not None, ss['n'] if ss else '', ss['m'] if ss else '', ss['p'] if ss else '',
                       ' '.join(ss['states']) if ss else '', ' '.join(ss['inputs']) if ss else '', ' '.join(ss['outputs']) if ss else ''])
        if ss:
            lin[key] = {k: ss[k] for k in ('n', 'm', 'p', 'x0', 'u0', 'A', 'B', 'C', 'D', 'states', 'inputs', 'outputs')}
        if ss and hand:
            for name in 'ABCD':
                matrices.append([key, name, g(AN.max_abs_diff(ss[name], hand[name])), g(wide(hand[name]))])
        return ss

    # 1. 部屋と閉ループ: 線形化と、実行の結果（状態の時間応答）
    for m in CASES:
        r = run(m)
        hand = HAND[m]()
        ss = record(m, r, hand)
        res = r['result']
        col = hand['states'][0] if m != 'LinRoom2' else 'Tbedroom'
        gain = 0.5 if m in ('LinRoom1', 'LinRoom2') else 1.0         # 部屋は u(start = 0.5) のまま、閉ループは r(start = 1) のまま
        times = res['time']
        y_hand = AN.step_of(hand, times, gain)
        y_omc = AN.step_of(ss, times, gain)
        response.append([m, col, g(max(abs(v - e) for v, e in zip(res[col], y_hand))), g(max(abs(v - e) for v, e in zip(res[col], y_omc))), g(res[col][-1]), g(y_hand[-1]), len(times)])
        # 固有値: omc の A から、手元の行列から
        pe = AN.eigenvalues(ss['A'])
        ph = AN.eigenvalues(hand['A'])
        for i, (a, b) in enumerate(zip(pe, ph)):
            poles.append([m, i, g(a.real), g(a.imag), g(b.real), g(b.imag), g(abs(a - b))])
        if m in ('LinRoom1', 'LinRoom2', 'LinLoopPID'):
            diag[m] = {'omc': r['omc'], 'check_text': r['check_text'], 'diag': r['diag'], 'lin_time_message': re.findall(r'Linearization will be performed at point of time: [\d.]+', r['omc_stdout']),
                       'file_created_message': bool(re.search(r'Linear model is created at', r['omc_stdout']))}
        if m == 'LinRoom2':
            diag[m]['linearized_model_mo'] = r['linearized']

    # 2. 数値の線形化と記号の線形化（LinLoopPID）
    r = run('LinLoopPID', options='--generateSymbolicLinearization', simulate=False)
    ss = record('LinLoopPID+symbolic', r, HAND['LinLoopPID']())
    base = lin['LinLoopPID']

    # 3. 入力も出力も無いモデル
    r = run('LinNoIO')
    record('LinNoIO', r)
    diag['LinNoIO'] = {'omc': r['omc'], 'check_text': r['check_text'], 'diag': r['diag'], 'linearized_model_mo': r['linearized'], 'has_result': r['result'] is not None}

    # 4. P と PI のゲインの掃引（線形化だけ）
    for kind, model in (('P', 'LinLoopP'), ('PI', 'LinLoopPI')):
        for kp in GAINS:
            r = run(model, mods=f'Kp={kp}', simulate=False)
            hand = AN.loop_hand(kind, kp=kp)
            ss = record(f'{model}(Kp={kp})', r, hand)
            pe = AN.eigenvalues(ss['A'])
            ph = AN.eigenvalues(hand['A'])
            sweep.append([model, kp, g(AN.max_abs_diff(ss['A'], hand['A'])), ' '.join(f'{p.real:.6e}{p.imag:+.6e}j' for p in pe), ' '.join(f'{p.real:.6e}{p.imag:+.6e}j' for p in ph),
                          g(max(abs(a - b) for a, b in zip(pe, ph)))])

    # 5. 放射の部屋: 線形化する点で A が変わる
    for mods, at in RAD_CASES:
        r = run('LinRad', mods=mods, at=at)
        ss = record(f'LinRad({mods})@{at:g}', r)
        t0 = float(mods.split('=')[1])
        res = r['result']
        ref = AN.rad_series(res['time'], t0)
        t_lin = ss['x0'][0]
        t_ref = AN.rad_series([at], t0)[0]
        rad.append([mods, g(at), g(t_lin), g(t_ref), g(ss['A'][0][0]), g(AN.rad_a(t_lin)), g(ss['B'][0][0]), g(AN.RAD_B), g(max(abs(v - e) for v, e in zip(res['T'], ref)))])

    write_csv('counts.csv', ['case', 'equations', 'variables', 'ok', 'has_result', 'n_states', 'n_inputs', 'n_outputs', 'states', 'inputs', 'outputs'], counts)
    write_csv('matrices.csv', ['case', 'matrix', 'max_abs_diff_vs_hand', 'max_abs_element_of_hand'], matrices)
    write_csv('response.csv', ['model', 'column', 'max_error_vs_tf_of_hand_matrices', 'max_error_vs_tf_of_omc_matrices', 'last_value', 'last_value_tf_hand', 'rows'], response)
    write_csv('rad.csv', ['mods', 'linearized_at', 'T_at_linearization_omc', 'T_reference', 'A_omc', 'A_hand_at_omc_T', 'B_omc', 'B_hand', 'max_T_error_all_rows'], rad)
    write_csv('sweep.csv', ['model', 'Kp', 'max_abs_diff_A_vs_hand', 'poles_from_omc_A', 'poles_from_hand_A', 'max_pole_diff'], sweep)
    write_csv('poles.csv', ['model', 'index', 'omc_re', 'omc_im', 'hand_re', 'hand_im', 'abs_diff'], poles)
    (OUT / 'linearize.json').write_text(json.dumps(lin, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    diag['LinLoopPID']['symbolic_A'] = lin['LinLoopPID+symbolic']['A']
    diag['LinLoopPID']['numeric_A'] = base['A']
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    prov = {
        'omc': O.omc_version(), 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/analysis/refresh_language_analysis.py',
        'models': 'src/Modelica/language-experiments/analysis/*.mo',
        'explicit_run': {'method': 'dassl', 'note': 'tolerance 1e-10, stop time 20000 s and 100 intervals are the experiment annotation of each model; linearize is called after simulate in the same omc process (linearize_at)'},
        'linearize': 'linearize(<model>, stopTime=<time>) simulates to that time and writes linearized_model.mo in the working folder (every run passes --linearizationDumpLanguage=modelica; the default matrices carry errors of about 1e-5 relative, which looks like a numerical Jacobian but was not checked; --generateSymbolicLinearization gives entries exact to rounding)',
        'run_with_1272': 'omc 1.27.2 (the version the book and CI pin) ran these models in the openmodelica job of CI run 52532929014 (main 0c38c2c): the lines are copied to data/language-ci-1272/diag_run52532929014.csv. Since S283 the quantities that were the same as here (dimensions, names, matrices against the hand matrices, the radiation room slope) are required in CI; the rest is only printed (LANG-DIAG)',
        'dassl_warning': 'this version warns that dassl is deprecated (use ida); the run still works',
    }
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
