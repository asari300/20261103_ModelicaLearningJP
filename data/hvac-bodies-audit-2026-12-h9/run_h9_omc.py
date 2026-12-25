#!/usr/bin/env python3
"""S242 の監査（記号 h9）で手元の omc を回す記録の作成。氷蓄熱槽（IceCycle）を 60 秒刻みで回し直し、SOC_start = 0 の起動の対照を 1 つ足す。

使い方: .venv/bin/python data/hvac-bodies-audit-2026-12-h9/run_h9_omc.py
- 試験はこのスクリプトを呼ばず、書き出した ice_checks.csv だけを読む（omc を試験から呼ばない）
- 資源の守りは src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py と同じ（guard・ulimit -v 6 GB・timeout）。一時フォルダで回し、終わったら消す
- 手元の omc 1.28.0-dev.beta.2、Buildings 12.1.2、Modelica 4.1.0。1.27.2 では未実行
"""
import csv
import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
spec = importlib.util.spec_from_file_location('refresh', ROOT / 'src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import plant as PL    # noqa: E402

VARIANT = '''within ;
package H9Ice "S242 audit: two start-up controls of the ice tank (SOC_start = 0)"
  model IceDelayed "SOC_start = 0, the glycol is warm (TDis) for the first hour and then cold (TCha) for tCha seconds"
    extends PlantExperiments.IceCycle(SOC_start = 0, TIn(y = if time < 3600 then TDis elseif time < 3600 + tCha then TCha else TDis));
  end IceDelayed;
end H9Ice;
'''


def column(rows, name):
    return [float(r[name]) for r in rows]


def main():
    R.guard('omc')
    omc_version = subprocess.run(['omc', '--version'], capture_output=True, text=True).stdout.strip()
    tmp = Path(tempfile.mkdtemp(prefix='h9_ice_'))
    try:
        (tmp / 'H9Ice.mo').write_text(VARIANT, encoding='utf-8')
        mos = tmp / 'build.mos'
        mos.write_text('\n'.join([
            'loadModel(Modelica, {"4.1.0"}); getErrorString();', 'loadModel(Buildings, {"12.1.2"}); getErrorString();', f'loadFile("{R.MO}"); getErrorString();',
            f'loadFile("{tmp / "H9Ice.mo"}"); getErrorString();', f'cd("{tmp}");',
            'buildModel(PlantExperiments.IceCycle, stopTime=86400, numberOfIntervals=1440, tolerance=1e-6, outputFormat="csv"); getErrorString();',
            'buildModel(H9Ice.IceDelayed, stopTime=90000, numberOfIntervals=1500, tolerance=1e-6, outputFormat="csv"); getErrorString();']) + '\n', encoding='utf-8')
        R.run(['omc', str(mos)], tmp)
        for name in ('PlantExperiments.IceCycle', 'H9Ice.IceDelayed'):
            if not (tmp / name).is_file():
                raise SystemExit(f'build failed (or not run: resource): {name}')
        out = []
        base, log = R.sim(tmp, 'IceCycle', 'ice60')
        t, soc, q = column(base, 'time'), column(base, 'tan.SOC'), column(base, 'tan.Q_flow')
        j = min(range(len(q)), key=lambda i: q[i])
        k = next(i for i in range(len(t)) if t[i] > 43200 and soc[i] < 1e-6)
        out += [('omc', omc_version), ('output_interval_s', '60'), ('ice_soc_max', f'{max(soc):.4f}'), ('ice_soc_at_43200s', f'{soc[t.index(43200.0)]:.4f}'),
                ('ice_q_min_W', f'{q[j]:.1f}'), ('ice_q_min_at_s', f'{t[j]:.0f}'), ('ice_first_row_below_1e-6_s', f'{t[k]:.0f}'),
                ('ice_first_row_below_1e-6_h', f'{t[k] / 3600.0:.2f}'), ('ice_q_first_W', f'{q[0]:.1f}')]
        # the Python curve against every 60 s row after the first hour where the heat flow is above 500 W (not a stride)
        tin, ttk = column(base, 'TIn.y'), column(base, 'tan.T')
        cand = [i for i in range(len(t)) if t[i] > 3600 and abs(q[i]) > 500.0]
        py_q = {i: PL.ice_q(soc[i], tin[i] - 273.15, ttk[i] - 273.15, 1.0, 1000.0) for i in cand}
        rel = [abs(py_q[i] - q[i]) / abs(q[i]) for i in cand]
        with open(HERE / 'ice_curve_differences.csv', 'w', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(('time_s', 'Q_flow_omc_W', 'Q_flow_python_W', 'relative_difference', 'SOC', 'TIn_C', 'T_tank_C'))
            w.writerows((f'{t[i]:.0f}', f'{q[i]:.1f}', f'{py_q[i]:.1f}', f'{abs(py_q[i] - q[i]) / abs(q[i]):.2e}', f'{soc[i]:.5f}', f'{tin[i] - 273.15:.2f}', f'{ttk[i] - 273.15:.3f}')
                        for i in cand if abs(py_q[i] - q[i]) / abs(q[i]) > 1e-6)
        rest = [abs(py_q[i] - q[i]) / abs(q[i]) for i in cand if t[i] != 43200.0]
        out += [('ice_curve_rows_compared', str(len(rel))), ('ice_curve_max_relative_difference_all_rows', f'{max(rel):.1e}'),
                ('ice_curve_max_relative_difference_without_the_switching_instant', f'{max(rest):.1e}'), ('ice_curve_rows_over_1e-6', str(sum(1 for r in rel if r > 1e-6)))]
        trace = [(f'{t[i]:.0f}', f'{q[i]:.1f}', f'{float(base[i]["tan.T"]) - 273.15:.3f}', f'{soc[i]:.5f}') for i in range(len(t)) if 43200 <= t[i] <= 46800 and (t[i] - 43200) % 300 == 0 or 43200 <= t[i] <= 43500]
        with open(HERE / 'ice_discharge_start.csv', 'w', newline='') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(('time_s', 'tan_Q_flow_W', 'tan_T_outlet_C', 'tan_SOC'))
            w.writerows(trace)
        solver = next((ln for ln in log.splitlines() if 'solver:' in ln), '')
        out.append(('ice_solver_line', solver.strip(' |')))
        cmd = [str(tmp / 'H9Ice.IceDelayed'), f'-r={tmp / "ice_delayed.csv"}', '-outputFormat=csv', '-lv=LOG_STATS,LOG_ASSERT']
        rc, log2 = R.run(cmd, tmp)
        rows = R.read_result(tmp / 'ice_delayed.csv')
        t2, soc2, q2 = column(rows, 'time'), column(rows, 'tan.SOC'), column(rows, 'tan.Q_flow')
        first = next((t2[i] for i in range(len(t2)) if soc2[i] > 1e-6), None)
        out += [('delayed_soc_max', f'{max(soc2):.4f}'), ('delayed_first_soc_above_1e-6_s', 'none' if first is None else f'{first:.0f}'),
                ('delayed_q_max_W', f'{max(q2):.1f}'), ('delayed_finished', str('The simulation finished successfully' in log2))]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(HERE / 'ice_checks.csv', 'w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(('quantity', 'value'))
        w.writerows(out)
    print('written', HERE / 'ice_checks.csv')


if __name__ == '__main__':
    main()
