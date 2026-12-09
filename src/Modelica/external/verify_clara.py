#!/usr/bin/env python3
"""ClaRa.StaticCycles.Check.TestStacy1（ClaRa 1.9.0 + TILMedia ClaRa 1.9.0、OpenModelica 1.27.2）の結果を、水蒸気サイクルとして言えることで確かめる（S117）。

使い方: python3 verify_clara.py <omc のログ> <結果のフォルダ（TestStacy1_res.csv と IF97_reference.csv がある）>
モデル: 再熱つきの静的な Rankine サイクル（ボイラ、高圧タービン、低圧タービン、復水器、給水ポンプの 5 部品。タービンとポンプの効率は 1 = 等エントロピー）。
  生蒸気 25.02 MPa・823 K、再熱蒸気 5.1 MPa・833 K、復水器 4 kPa、ボイラの圧力損失 89 bar（高圧側）と 5 bar（再熱側）、給水 417 kg/s。
基準は 14 章の熱と仕事の収支と、水の性質の独立な参照（MSL の IAPWS-IF97。verify-clara.mos が同じ状態の h を IF97_reference.csv に書く）から決めた。
閾値は下の定数で、手元の試し運転（2026-12-10）を見てから、理由が言える幅に置いた（通らなければ緩めずに原因を調べる）:
1. checkModel が成功し、式の数と変数の数が等しい。シミュレーションが 2 s まで進む。静的なサイクルなので、全変数が時間によらない。
2. 圧力は部品のパラメータの足し引きと一致（生蒸気 25.02 MPa、高圧タービン出口 5.1 + 0.5 = 5.6 MPa、ポンプ出口 25.02 + 8.9 = 33.92 MPa、復水器 4 kPa）。質量流量は閉じたループで 417 kg/s のまま。
3. 比エンタルピーは IF97 と一致: 生蒸気、再熱蒸気、等エントロピー膨張の出口（高圧・低圧）、復水器出口の飽和水は H_TOL_REL 以内。
   TILMedia の水はスプライン近似。観測した差は 1.3e-4 以下で、基準 5e-4 はその約 4 倍。給水ポンプの出口（34 MPa の圧縮水）は近似の差が大きく、観測は 1.7e-3、基準は 2.5e-3。
4. 第 1 法則（h の取り方からの恒等式なので、h の取り違えを見つける役。値の正しさは 3 と効率の比較が受け持つ）: 正味の仕事（タービンの仕事 - ポンプの仕事）= ボイラの吸熱 - 復水器の放熱。熱効率 eta = 正味の仕事 / 吸熱 は IF97 で組んだ値と ETA_TOL 以内で、0 より大きく、Carnot の効率 1 - T_復水 / T_最高 より小さい（第 2 法則）。
"""
import csv
import re
import sys
from pathlib import Path

M_FLOW = 417.0
P = {'LS': 25.02e6, 'RH': 5.1e6, 'HP_OUT': 5.6e6, 'PUMP_OUT': 33.92e6, 'COND': 4000.0}   # パラメータの足し引き: 5.1 + 0.5、25.02 + 8.9
T_MAX = 833.0                       # 再熱蒸気の温度（モデルの T_RS_nom）
H_TOL_REL = 5e-4
PUMP_TOL_REL = 2.5e-3
ETA_TOL = 5e-4
S = 'staCy.'
COLS = {'LS_h': S + 'turbine_HP.inlet.h', 'LS_p': S + 'turbine_HP.inlet.p',
        'HP_out_h': S + 'boiler.coldReheat.h', 'HP_out_p': S + 'turbine_HP.outlet.p',
        'RH_h': S + 'turbine_LP.inlet.h', 'RH_p': S + 'turbine_LP.inlet.p',
        'LP_out_h': S + 'condenser.inlet.h', 'LP_out_p': S + 'turbine_LP.outlet.p',
        'pump_in_h': S + 'pump_fw.inlet.h', 'pump_in_p': S + 'pump_fw.inlet.p',
        'pump_out_h': S + 'boiler.feedWater.h', 'pump_out_p': S + 'pump_fw.outlet.p',
        'm_boiler': S + 'boiler.liveSteam.m_flow', 'm_turb': S + 'turbine_HP.inlet.m_flow',
        'm_cond': S + 'condenser.inlet.m_flow', 'm_pump': S + 'pump_fw.inlet.m_flow'}


def load(folder):
    with (Path(folder) / 'TestStacy1_res.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    missing = [k for k in COLS.values() if k not in rows[0]]
    if missing:
        raise KeyError(f'missing columns: {missing}; have {list(rows[0])[:40]}')
    data = {'time': [float(r['time']) for r in rows]}
    data.update({k: [float(r[c]) for r in rows] for k, c in COLS.items()})
    with (Path(folder) / 'IF97_reference.csv').open(newline='') as f:
        data['ref'] = {r['name']: float(r['value']) for r in csv.DictReader(f)}
    return data


def rel(a, b):
    return abs(a - b) / abs(b)


def cycle(h):
    """h: LS, RH, HP_out, LP_out, pump_in, pump_out（J/kg）から、仕事・熱・効率（J/kg）。"""
    w_t = (h['LS'] - h['HP_out']) + (h['RH'] - h['LP_out'])
    w_p = h['pump_out'] - h['pump_in']
    q_in = (h['LS'] - h['pump_out']) + (h['RH'] - h['HP_out'])
    q_out = h['LP_out'] - h['pump_in']
    return {'w_turbine': w_t, 'w_pump': w_p, 'q_in': q_in, 'q_out': q_out, 'eta': (w_t - w_p) / q_in}


def check(log_text, data):
    problems, info = [], {}
    m = re.search(r'has (\d+) equation\(s\) and (\d+) variable\(s\)', log_text)
    if 'completed successfully' not in log_text or not m or m.group(1) != m.group(2):
        problems.append('checkModel did not complete successfully with equal equation and variable counts')
    else:
        info['equations_variables'] = (int(m.group(1)), int(m.group(2)))
    if 'The simulation finished successfully' not in log_text:
        problems.append('simulation did not finish successfully')
    t = data['time']
    info['final_time'] = t[-1]
    if abs(t[-1] - 2.0) > 1e-9:
        problems.append(f'simulation stopped at {t[-1]} s, not 2 s')
    if any(max(v) != min(v) for k, v in data.items() if k not in ('time', 'ref')):
        problems.append('a static cycle changes with time')
    d = {k: v[-1] for k, v in data.items() if k not in ('time', 'ref')}
    for k, expect in (('LS_p', P['LS']), ('RH_p', P['RH']), ('HP_out_p', P['HP_OUT']), ('pump_out_p', P['PUMP_OUT']), ('LP_out_p', P['COND']), ('pump_in_p', P['COND'])):
        if rel(d[k], expect) > 1e-9:
            problems.append(f'pressure {k} = {d[k]} Pa, expected {expect} Pa from the parameters')
    for k in ('m_boiler', 'm_turb', 'm_cond', 'm_pump'):
        if rel(d[k], M_FLOW) > 1e-9:
            problems.append(f'mass flow {k} = {d[k]} kg/s, expected {M_FLOW} kg/s in the closed loop')
    ref = data['ref']
    h_ref = {'LS': ref['h_LS'], 'RH': ref['h_RH'], 'HP_out': ref['h_HP_out_isentropic'], 'LP_out': ref['h_LP_out_isentropic'],
             'pump_in': ref['h_sat_liquid_4kPa'], 'pump_out': ref['h_pump_out_isentropic']}
    h = {k: d[k + '_h'] for k in h_ref}
    for k in h_ref:
        info['h_' + k + '_relative_difference_to_IF97'] = rel(h[k], h_ref[k])
        tol = PUMP_TOL_REL if k == 'pump_out' else H_TOL_REL
        if rel(h[k], h_ref[k]) > tol:
            problems.append(f'h_{k} = {h[k]:.1f} J/kg differs from IF97 {h_ref[k]:.1f} J/kg by {rel(h[k], h_ref[k]):.3g} (tolerance {tol})')
    c, c_ref = cycle(h), cycle(h_ref)
    info.update({'w_turbine_J_per_kg': c['w_turbine'], 'w_pump_J_per_kg': c['w_pump'], 'q_in_J_per_kg': c['q_in'], 'q_out_J_per_kg': c['q_out'],
                 'eta_model': c['eta'], 'eta_IF97': c_ref['eta'], 'net_power_MW': M_FLOW * (c['w_turbine'] - c['w_pump']) / 1e6})
    first_law = (c['w_turbine'] - c['w_pump']) - (c['q_in'] - c['q_out'])
    info['first_law_residual_J_per_kg'] = first_law
    if abs(first_law) > 1e-6 * c['q_in']:
        problems.append(f'first law: net work and (q_in - q_out) differ by {first_law} J/kg')
    if abs(c['eta'] - c_ref['eta']) > ETA_TOL:
        problems.append(f'thermal efficiency {c["eta"]:.5f} differs from the IF97 value {c_ref["eta"]:.5f} by more than {ETA_TOL}')
    carnot = 1 - ref['T_sat_4kPa'] / T_MAX
    info['eta_carnot_bound'] = carnot
    if not 0 < c['eta'] < carnot:
        problems.append(f'thermal efficiency {c["eta"]:.4f} is not between 0 and the Carnot bound {carnot:.4f}')
    return problems, info


def main(log_path, folder):
    problems, info = check(Path(log_path).read_text(), load(folder))
    for k, v in info.items():
        print(f'{k}: {v}')
    for p in problems:
        print('FAIL:', p)
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
