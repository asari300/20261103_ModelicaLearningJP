#!/usr/bin/env python3
"""run.py が回した連成（OpenFOAM の固体スラブ + 熱 FMU、preCICE の OpenFOAM adapter）を、物理として言えることで確かめる（S020）。

使い方: python3 check.py <run.py の作業フォルダ>   # room.csv と solid/<時刻>/T を読む
データの向き: Room が室温 T [K] を書き、Solid（interface 面、1 m2）が Heat-Flux [W/m2]（固体から出る向きが正）を書く。
室は 1 m2 を通る熱として W で読む（Q = Heat-Flux × 1 m2）。serial-explicit なので、各窓で Room が先に進み
（前の窓の Heat-Flux で Q を保持）、Solid はその窓の終わりの室温を interface の固定温度にして進む。

確かめること（SI。k = 200 W/(m K)、ρ c = 2700 × 900 J/(m3 K)、V = 1 m3、A = 1 m2、20 セル、窓 10 s）:
1. データの受け渡し: room.csv の Q（時刻 t + Δt）が、OpenFOAM の T（時刻 t）から自分で計算した Heat-Flux
   k (T_最後のセル − T_interface) / (Δx/2) と一致する（adapter の書いた値が、室の入力にそのまま届いている）。
2. 室の収支: 各窓で T_n = T_(n-1) + (T_env + Q/G − T_(n-1)) (1 − exp(−G Δt / C))（熱 FMU の解析的な更新。FMU 側の確認）。
3. 固体の収支: ρ c V ΔT̄ = Δt (q_hot − q_out) A を窓ごとに足したずれが、hot 壁から入った全エネルギーの BALANCE_TOL 以下。
   q_hot = k (T_hot − T_最初のセル) / (Δx/2)、q_out は 1 の Heat-Flux。
4. 向き: 室温は単調に上がり、定常の解析値 T = (k T_hot + G T_env)/(k + G)（L = 1 m、A = 1 m2）を超えない。
5. 独立な 1 次元の連成モデル（solid-slab/check.py の fv_step）に同じ順序の連成をさせた結果と、室温と固体の温度が一致する。
"""
import csv
import importlib.util
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'src/Python/openfoam'))
from field_adapter import parse, values  # noqa: E402

# solid-slab/check.py（fv_step と物性）。同じ名前の check.py なので、パスを指定して読む
_spec = importlib.util.spec_from_file_location('solid_slab_check', ROOT / 'src/OpenFOAM/solid-slab/check.py')
slab = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(slab)

K, RC, N = slab.K, slab.RHO * slab.CP, slab.N
T_HOT, T_SLAB0 = slab.T_HOT, 300.0
C, G, T_ENV, T_ROOM0 = 100000.0, 10.0, 293.15, 293.15
DT, HALF = 10.0, 0.5 / slab.N
BALANCE_TOL = 1e-3
MODEL_TOL = 1e-3   # K
DATA_TOL = 1e-6    # 相対
FMU_TOL = 1e-8     # K
STEADY = (K * T_HOT + G * T_ENV) / (K + G)


def numbers(tokens):
    if tokens[0] == 'uniform':
        return [float(tokens[1])]
    if tokens[0] == 'nonuniform':
        return [float(v) for v in tokens[4:-1]]
    raise ValueError(f'unsupported field value: {tokens[:3]}')


def read_t(case, time_s):
    root = parse((Path(case) / 'solid' / format(time_s, '.12g') / 'T').read_text())
    cells = numbers(values(root, 'internalField'))
    wall = numbers(values(root['boundaryField']['interface'], 'value'))
    if len(cells) != N or len(wall) != 1:
        raise ValueError(f'{time_s}: {len(cells)} cells, {len(wall)} interface values')
    return cells, wall[0]


def read_room(case):
    with (Path(case) / 'room.csv').open(newline='') as f:
        rows = [(float(r['time']), float(r['Q']), float(r['T'])) for r in csv.DictReader(f)]
    seen, out = set(), []
    for t, q, temp in rows:  # 最後の行は重複して書かれる（実測）。時刻で 1 本にする
        if t not in seen:
            seen.add(t)
            out.append((t, q, temp))
    return out


def analyse(case, windows=None):
    room = read_room(case)
    windows = windows or round(room[-1][0] / DT)
    if [t for t, _, _ in room] != [i * DT for i in range(windows + 1)]:
        raise ValueError('room.csv does not have one row per window')
    res = {'windows': windows, 'data': 0.0, 'fmu': 0.0, 'model_room': 0.0, 'model_slab': 0.0, 'drift': 0.0,
           'hot_in': 0.0, 'worst': [], 'mono': True, 'over': 0.0, 'q_last': 0.0}
    model_slab, model_room, model_q = [T_SLAB0] * N, T_ROOM0, 0.0
    prev_cells, cum_store, cum_flux, q_prev_file = [T_SLAB0] * N, 0.0, 0.0, None
    for n in range(1, windows + 1):
        t = n * DT
        cells, wall = read_t(case, t)
        q_out = K * (cells[-1] - wall) / HALF                      # 固体から出る Heat-Flux（W/m2）
        q_hot = K * (T_HOT - cells[0]) / HALF                      # hot 壁から固体へ（W/m2）
        # 1. 受け渡し: 次の窓で室が読む Q
        if n < windows:
            q_room = room[n + 1][1]
            res['data'] = max(res['data'], abs(q_room - q_out) / max(abs(q_out), 1.0))
        # 2. 室の更新（Q は前の窓の Heat-Flux で保持）
        q_used = room[n][1]
        expected = room[n - 1][2] + (T_ENV + q_used / G - room[n - 1][2]) * (1 - math.exp(-G * DT / C))
        res['fmu'] = max(res['fmu'], abs(room[n][2] - expected))
        # 3. 固体の収支
        d_store = RC * (sum(cells) - sum(prev_cells)) / N
        d_flux = DT * (q_hot - q_out)
        cum_store += d_store
        cum_flux += d_flux
        res['drift'] = max(res['drift'], abs(cum_store - cum_flux))
        res['worst'].append((abs(d_store - d_flux), n))
        res['hot_in'] += DT * q_hot
        prev_cells = cells
        # 4. 向き
        res['mono'] = res['mono'] and room[n][2] >= room[n - 1][2] - 1e-9
        res['over'] = max(res['over'], room[n][2] - STEADY)
        # 5. 独立モデル（Room が先、Solid はその窓の終わりの室温を interface に使う）
        model_room = model_room + (T_ENV + model_q / G - model_room) * (1 - math.exp(-G * DT / C))
        model_slab = slab.fv_step(model_slab, DT, T_HOT, model_room)
        model_q = K * (model_slab[-1] - model_room) / HALF
        res['model_room'] = max(res['model_room'], abs(room[n][2] - model_room))
        res['model_slab'] = max(res['model_slab'], max(abs(a - b) for a, b in zip(cells, model_slab)))
    res['t_end'] = room[windows][2]
    res['q_end'] = room[windows][1]
    return res


def verdict(res):
    msgs = []
    drift_rel = res['drift'] / abs(res['hot_in']) if res['hot_in'] else float('inf')
    if drift_rel > BALANCE_TOL:
        msgs.append(f'slab energy balance: cumulative drift {res["drift"]:.4g} J is {drift_rel:.3g} of the hot-wall energy > {BALANCE_TOL}')
    if res['data'] > DATA_TOL:
        msgs.append(f'Heat-Flux read by the room differs from the one computed from the OpenFOAM T by {res["data"]:.3g} (relative) > {DATA_TOL}')
    if res['fmu'] > FMU_TOL:
        msgs.append(f'room temperature differs from the analytic FMU update by {res["fmu"]:.3g} K > {FMU_TOL} K')
    if not res['mono']:
        msgs.append('room temperature decreased')
    if res['over'] > 0:
        msgs.append(f'room temperature exceeds the steady state {STEADY:.4f} K by {res["over"]:.3g} K')
    if res['model_room'] > MODEL_TOL or res['model_slab'] > MODEL_TOL:
        msgs.append(f'differs from the independent 1D coupled model: room {res["model_room"]:.3g} K, slab {res["model_slab"]:.3g} K > {MODEL_TOL} K')
    return msgs


def main(case):
    res = analyse(case)
    worst = ', '.join(f'window {n}: {r:.3g} J' for r, n in sorted(res['worst'], reverse=True)[:3])
    print(f'windows={res["windows"]} T_room_end={res["t_end"]:.6f} K (steady {STEADY:.6f} K) Heat-Flux_end={res["q_end"]:.4f} W/m2')
    print(f'slab balance: cumulative drift {res["drift"]:.4g} J ({res["drift"] / abs(res["hot_in"]):.3g} of the hot-wall energy {res["hot_in"]:.6g} J); worst: {worst}')
    print(f'data transfer (Heat-Flux, relative): {res["data"]:.3g}; room vs analytic FMU update: {res["fmu"]:.3g} K')
    print(f'independent 1D coupled model: room {res["model_room"]:.3g} K, slab {res["model_slab"]:.3g} K')
    msgs = verdict(res)
    for m in msgs:
        print('FAIL:', m)
    return 1 if msgs else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
