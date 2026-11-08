#!/usr/bin/env python3
"""run_field.py が回した連成（solid-slab の OpenFOAM + 0D の熱容量）の結果を、物理として言えることだけで確かめる（S015）。

使い方: python3 check_coupling.py <run_field.py のケース>   # coupling.jsonl と各時刻の T・wallHeatFlux を読む
符号の規約は S005: wallHeatFlux の正は CFD（固体）への流入。0D に入る熱は power = −Σ q A（cold 面 1 m²）。

確かめること（すべて単位は SI、V = 1 m³、A = 1 m²）:
1. 固体のエネルギー収支: ρ c V ΔT̄ = Δt (q_hot + q_cold) A を区間ごとに足したもの。q は区間の終わりの wallHeatFlux（hot と cold の面）。
   陰的オイラーの差分は面の熱流束をこの同じ値で解いているので、ソルバの許容差の範囲で成り立つ。判定は累積のずれ
   max_k |Σ(蓄熱) − Σ(流入)| が、hot の面から入った全エネルギーの BALANCE_TOL 以下であること（区間ごとの残差は表示のみ）。
2. 0D の収支: C (T0D − 300) = Σ external_energy_j、各区間の cfd_energy_j = −external_energy_j、
   power_w が wallHeatFlux ファイルから自分で計算した −q_cold A と一致する（adapter の読み取りの独立な確認）。
3. 全体の収支: ρ c V ΔT̄ + C ΔT0D = Σ Δt q_hot A（外から入るのは hot の面だけ）。
4. 向き: hot 面から入る熱は正、cold 面の熱は固体から出る向き（q_cold ≤ 0）、0D の温度は 300 K から 310 K の間で単調に上がる。
5. 独立な 1 次元モデル（check.fv_step）に同じ連成（cold 面の温度 = 前の区間の 0D の温度）をさせた結果と、
   固体の温度と 0D の温度が一致する。
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'Python' / 'openfoam'))
import check  # noqa: E402
from field_adapter import parse, values  # noqa: E402

SOLVER_FLUX_TOL = 1e-3   # W/m²。cold 面の熱流束が「出る向き」からこれ以上はずれたら符号の誤り（ソルバの許容差 1e-6 に由来する雑音を見込む）
BALANCE_TOL = 1e-3       # 収支の相対誤差。累積のずれ / hot の面から入った全エネルギー
MODEL_TOL = 1e-3         # K。独立なモデルとの差


def numbers(tokens):
    """['uniform', '5'] や ['nonuniform', 'List<scalar>', '3', '(', 'a', 'b', 'c', ')'] から数を取り出す。"""
    if tokens[0] == 'uniform':
        return [float(tokens[1])]
    if tokens[0] == 'nonuniform':
        return [float(v) for v in tokens[4:-1]]
    raise ValueError(f'unsupported field value: {tokens[:3]}')


def read_step(case, time_s):
    folder = Path(case) / format(time_s, '.12g')
    t_root = parse((folder / 'T').read_text())
    # 次の区間の foamRun が開始時刻の wallHeatFlux を書き直すので、run_field.py が交換の直前に写したものを読む
    q_root = parse((folder / 'wallHeatFlux.at_exchange').read_text())
    temp = numbers(values(t_root, 'internalField'))
    q = {p: numbers(values(q_root['boundaryField'][p], 'value')) for p in ('hot', 'cold')}
    for p, v in q.items():
        if len(v) != 1:
            raise ValueError(f'patch {p}: expected one face, got {len(v)}')
    return temp, q['hot'][0], q['cold'][0]


def analyse(case):
    rows = [json.loads(line) for line in (Path(case) / 'coupling.jsonl').read_text().splitlines() if line.strip()]
    if not rows:
        raise ValueError('coupling.jsonl is empty')
    dt, cap, area = rows[0]['dt_s'], rows[0]['capacity_j_k'], rows[0]['area_m2']
    rc = check.RHO * check.CP  # J/(m³ K)
    mean_prev, t0d_prev = check.T_COLD, check.T_COLD
    model_temp, model_t0d = [check.T_COLD] * check.N, check.T_COLD
    res = {'steps': len(rows), 'balance': 0.0, 'balance_scale': 0.0, 'hot_in': 0.0, 'ext': 0.0, 'qcold_max': -1e300,
           'qhot_min': 1e300, 'mono': True, 'power_diff': 0.0, 'cfd_diff': 0.0, 'model_slab': 0.0, 'model_0d': 0.0, 'q_hot_total': 0.0}
    mean0 = mean_prev
    cum_store = cum_flux = 0.0
    res['drift'] = 0.0
    res['worst'] = []
    for k, row in enumerate(rows, 1):
        if abs(row['time_s'] - k * dt) > 1e-9 or row['step'] != k:
            raise ValueError(f'row {k}: unexpected step/time {row["step"]}/{row["time_s"]}')
        temp, q_hot, q_cold = read_step(case, row['time_s'])
        if len(temp) != check.N:
            raise ValueError(f'step {k}: {len(temp)} cells')
        mean = sum(temp) / len(temp)
        d_store = rc * (mean - mean_prev)
        d_flux = dt * (q_hot + q_cold) * area
        res['balance'] = max(res['balance'], abs(d_store - d_flux))
        cum_store += d_store
        cum_flux += d_flux
        res['drift'] = max(res['drift'], abs(cum_store - cum_flux))
        res['worst'].append((abs(d_store - d_flux), k))
        res['balance_scale'] = max(res['balance_scale'], abs(d_store), abs(d_flux))
        res['hot_in'] += dt * q_hot * area
        res['qcold_max'] = max(res['qcold_max'], q_cold)
        res['qhot_min'] = min(res['qhot_min'], q_hot)
        res['mono'] = res['mono'] and row['temperature_k'] >= t0d_prev - 1e-9
        power = -q_cold * area
        res['power_diff'] = max(res['power_diff'], abs(row['power_w'] - power))
        res['cfd_diff'] = max(res['cfd_diff'], abs(row['cfd_energy_j'] + row['external_energy_j']))
        res['ext'] += row['external_energy_j']
        # 独立な連成モデル: 区間の間、cold 面の温度は前の区間の 0D の温度で固定
        model_temp = check.fv_step(model_temp, dt, check.T_HOT, model_t0d)
        q_in = check.K * (model_t0d - model_temp[-1]) / (0.5 / check.N)  # 固体への流入 W/m²
        model_t0d += -q_in * area * dt / cap
        res['model_slab'] = max(res['model_slab'], max(abs(a - b) for a, b in zip(temp, model_temp)))
        res['model_0d'] = max(res['model_0d'], abs(row['temperature_k'] - model_t0d))
        mean_prev, t0d_prev = mean, row['temperature_k']
    res['t0d_end'] = t0d_prev
    res['d_total'] = rc * (mean_prev - mean0) + cap * (t0d_prev - check.T_COLD)
    res['zero_d_gap'] = abs(cap * (t0d_prev - check.T_COLD) - res['ext'])
    return res


def verdict(res):
    msgs = []
    drift_rel = res['drift'] / abs(res['hot_in']) if res['hot_in'] else float('inf')
    if drift_rel > BALANCE_TOL:
        msgs.append(f'slab energy balance: cumulative drift {res["drift"]:.4g} J is {drift_rel:.3g} of the hot-wall energy > {BALANCE_TOL}')
    total_rel = abs(res['d_total'] - res['hot_in']) / abs(res['hot_in']) if res['hot_in'] else float('inf')
    if total_rel > BALANCE_TOL:
        msgs.append(f'global energy balance: relative {total_rel:.3g} > {BALANCE_TOL}')
    # 0D の収支は桁落ちの床（300 K 付近の倍精度 5.7e-14 K × C ≒ 6e-9 J）を見込んで、相対 1e-9 + 絶対 1e-6 J
    if res['zero_d_gap'] > 1e-9 * abs(res['ext']) + 1e-6:
        msgs.append(f'0D energy balance: gap {res["zero_d_gap"]:.3g} J for {res["ext"]:.3g} J exchanged')
    if res['power_diff'] > 1e-9:
        msgs.append(f'adapter power differs from -q_cold*A by {res["power_diff"]:.3g} W')
    if res['cfd_diff'] > 1e-9 * max(1.0, abs(res['ext'])):
        msgs.append('cfd_energy_j is not -external_energy_j')
    if res['qhot_min'] < 0:
        msgs.append(f'heat flows out through the hot wall (min q_hot {res["qhot_min"]:.3g} W/m2)')
    if res['qcold_max'] > SOLVER_FLUX_TOL:
        msgs.append(f'heat flows into the slab through the cold wall (max q_cold {res["qcold_max"]:.3g} W/m2)')
    if not res['mono']:
        msgs.append('0D temperature decreased')
    if not (check.T_COLD <= res['t0d_end'] <= check.T_HOT):
        msgs.append(f'0D temperature {res["t0d_end"]:.4f} K outside [{check.T_COLD}, {check.T_HOT}]')
    if res['model_slab'] > MODEL_TOL or res['model_0d'] > MODEL_TOL:
        msgs.append(f'differs from the independent 1D coupled model: slab {res["model_slab"]:.3g} K, 0D {res["model_0d"]:.3g} K > {MODEL_TOL} K')
    return msgs


def main(case):
    res = analyse(case)
    rel = res['balance'] / res['balance_scale'] if res['balance_scale'] else 0.0
    print(f'steps={res["steps"]} T0D_end={res["t0d_end"]:.6f} K 0D_energy={res["ext"]:.6g} J hot_wall_energy={res["hot_in"]:.6g} J')
    worst = ', '.join(f'step {k}: {r:.3g} J' for r, k in sorted(res['worst'], reverse=True)[:3])
    print(f'slab balance: max cumulative drift {res["drift"]:.4g} J ({res["drift"] / abs(res["hot_in"]):.3g} of the hot-wall energy); max step residual {res["balance"]:.4g} J (relative {rel:.3g}); worst: {worst}')
    print(f'global: {res["d_total"]:.6g} J stored (slab + 0D) vs {res["hot_in"]:.6g} J through the hot wall')
    print(f'0D balance gap {res["zero_d_gap"]:.3g} J; power vs -q_cold*A {res["power_diff"]:.3g} W; q_hot min {res["qhot_min"]:.4g}, q_cold max {res["qcold_max"]:.4g} W/m2')
    print(f'independent 1D coupled model: slab {res["model_slab"]:.3g} K, 0D {res["model_0d"]:.3g} K')
    msgs = verdict(res)
    for m in msgs:
        print('FAIL:', m)
    return 1 if msgs else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
