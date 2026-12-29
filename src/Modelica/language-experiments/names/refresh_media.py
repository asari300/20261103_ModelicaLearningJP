#!/usr/bin/env python3
"""手元の omc で MediaLab.mo（L2-6 媒体の構造と選び方）のモデルを 1 つずつ動かし、記録を data/language-names/media/ に書く（S288）。

使い方（リポジトリ直下。omc の回数に上限があるので、1 回に 1 モデルずつ）:
  .venv/bin/python src/Modelica/language-experiments/names/refresh_media.py --only WaterConstant   # omc を 1 回（結果は data/cache/s288/media-<名前>.json）
  .venv/bin/python src/Modelica/language-experiments/names/refresh_media.py --assemble            # omc を呼ばない。キャッシュから記録の CSV・JSON を作る
- 名前: WaterConstant・GlycolTable・AirIdeal・WaterIF97（4 つの媒体）、WaterConstantFn（BaseProperties なし）、NoRedeclare・WrongXSize・OutOfRange（壊した形）
- 実行の前に idle CPU 40 %・利用可能メモリ 3000 MB・omc が動いていないことを待つ（最大 15 回）。omc は 1 つずつ
- 経過時間（秒）は、この機械のこの時点だけの観察（ほかの負荷で変わる）
"""
import csv
import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import media as MD  # noqa: E402
import omc_run as O  # noqa: E402

OUT = MD.DATA
CACHE = ROOT / 'data/cache/s288'
CLASSES = {**MD.MODELS, 'WaterConstantFn': MD.FN_MODEL, **MD.BROKEN}


def idle_and_memory():
    def cpu():
        f = [int(x) for x in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        return f[3] + f[4], sum(f)
    i0, t0 = cpu()
    time.sleep(1.0)
    i1, t1 = cpu()
    avail = next(int(l.split()[1]) // 1024 for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable'))
    return 100.0 * (i1 - i0) / max(1, t1 - t0), avail


OMC_PROCESSES = 9      # the omc runs that made the record: the 8 models once, and WrongXSize a second time to keep the last row of its result (S288)


def guard(name):
    for attempt in range(15):
        idle, avail = idle_and_memory()
        busy = subprocess.run(['pgrep', '-x', 'omc'], capture_output=True).returncode == 0
        if idle >= 40.0 and avail >= 3000 and not busy:
            return
        print(f'{name}: waiting (idle {idle:.0f} %, available {avail} MB, omc running {busy}), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit(f'{name}: not run (CPU / memory / omc)')


def run_one(key):
    model = CLASSES[key]
    guard(key)
    t0 = time.time()
    r = O.run_language_model(MD.SHARE, model, stop_time=MD.STOP if key not in MD.BROKEN or key == 'NoRedeclare' else 1.0, tolerance=MD.TOLERANCE,
                             intervals=MD.INTERVALS if key not in MD.BROKEN or key == 'NoRedeclare' else 10, method='dassl')
    seconds = time.time() - t0
    res = r['result']
    entry = {'key': key, 'model': model, 'omc': r['omc'], 'seconds': round(seconds, 1), 'check_text': r['check_text'], 'check': r['check'], 'diag': r['diag'],
             'ok': r['ok'], 'has_result': res is not None, 'stages': r['stages'], 'sim_messages': r['sim_messages'], 'omc_stdout_tail': '\n'.join(r['omc_stdout'].splitlines()[-30:]),
             'build_log': r['build_log'], 'date': datetime.date.today().isoformat()}
    if res is not None:
        entry['rows'], entry['columns'], entry['column_names'] = len(res['time']), len(res), list(res)
        entry['last_row'] = {k: v[-1] for k, v in res.items()}
        if key in MD.MODELS or key == 'WaterConstantFn':
            entry['points'] = MD.read_points(res)
            names = ('h', 'T') if key == 'WaterConstantFn' else ('medium.h', 'medium.T')
            entry['heat'] = MD.heat_errors(key, res, *names)
            entry['final'] = {n: res[n][-1] for n in (*names, 'd' if key == 'WaterConstantFn' else 'medium.d')}
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / f'media-{key}.json').write_text(json.dumps(entry, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'{key}: omc {r["omc"]}, {seconds:.1f} s, ok {r["ok"]}, result {res is not None}, equations {r["check"]["equations"]}, variables {r["check"]["variables"]}')


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def assemble():
    entries = {k: json.loads((CACHE / f'media-{k}.json').read_text(encoding='utf-8')) for k in CLASSES if (CACHE / f'media-{k}.json').is_file()}
    missing = [k for k in CLASSES if k not in entries]
    points, heat, counts = [], [], []
    for key, e in entries.items():
        c = e['check']
        counts.append([key, e['omc'], c['equations'], c['variables'], e['seconds'], e.get('rows', ''), e.get('columns', ''), e['has_result']])
        if key in MD.MODELS:
            for pt, vals in e['points'].items():
                p, T = MD.point_of(key, pt)
                want = MD.expected_point(key, p, T)
                for q in MD.QUANTITIES:
                    if q in want:
                        points.append([key, pt, g(p), g(T), q, g(vals[q]), g(want[q]), f'{abs(vals[q] - want[q]) / abs(want[q]):.3e}', f'{MD.rtol_of(key, q):.0e}'])
            if key == 'AirIdeal':
                dh = e['points']['c']['h'] - e['points']['a']['h']
                want = MD.air_dh(300.0, MD.T2[key])
                points.append([key, 'c-a', '3e+06', g(MD.T2[key]), 'h(c)-h(a)', g(dh), g(want), f'{abs(dh - want) / abs(want):.3e}', f'{MD.RTOL_CONSTANT:.0e}'])
        if key in MD.MODELS or key == 'WaterConstantFn':
            h = e['heat']
            heat.append([key, g(h['h0']), g(h['h_error']), g(h.get('T_error', float('nan'))) if 'T_error' in h else '', *[g(v) for v in e['final'].values()]])
    write_csv('points.csv', ['model', 'probe', 'p_Pa', 'T_K', 'quantity', 'omc', 'reference', 'relative_difference', 'tolerance_relative'], points)
    pressure = [[k, q, g(e['points']['a'][q]), g(e['points']['b'][q]), f"{(e['points']['b'][q] - e['points']['a'][q]) / e['points']['a'][q]:.6e}"]
                for k, e in entries.items() if k in MD.MODELS for q in MD.QUANTITIES]
    write_csv('pressure.csv', ['model', 'quantity', 'at_3MPa', 'at_80MPa', 'relative_change'], pressure)      # what a rise from 3 MPa to 80 MPa at 300 K changes
    write_csv('heat.csv', ['model', 'h0', 'max_h_error_all_rows', 'max_T_error_all_rows', 'final_h', 'final_T', 'final_d'], heat)
    write_csv('counts.csv', ['model', 'omc', 'equations', 'variables', 'seconds', 'rows', 'columns', 'has_result'], counts)
    diag = {k: {'check_text': e['check_text'], 'diag': e['diag'], 'ok': e['ok'], 'has_result': e['has_result'], 'last_row': e.get('last_row'), 'stages': {s: t for s, t in e['stages'].items() if t},
                'sim_messages': e['sim_messages'], 'build_log': e['build_log']} for k, e in entries.items() if k in MD.BROKEN or k == 'WaterConstantFn'}
    (OUT / 'diag.json').write_text(json.dumps(diag, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    gap_rho, gap_cp = MD.glycol_node_gap()
    omcs = sorted({e['omc'] for e in entries.values()})
    prov = {'omc': omcs, 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
            'command': ['python3 src/Modelica/language-experiments/names/refresh_media.py --only <name>   (one omc run each)', 'python3 src/Modelica/language-experiments/names/refresh_media.py --assemble'],
            'models': 'src/Modelica/language-experiments/names/MediaLab.mo; one package in one file, run by a dotted class name (MediaLab.Examples.WaterConstant) with omc_run.run_language_model',
            'explicit_run': {'method': 'dassl', 'stop_time_s': MD.STOP, 'tolerance': MD.TOLERANCE, 'intervals': MD.INTERVALS,
                             'note': 'the broken forms WrongXSize and OutOfRange use stop time 1 s and 10 intervals (their experiment annotation)'},
            'seconds': 'wall-clock seconds of one run_language_model call (check, translation, compilation and run) on this machine at that moment; it changes with the load of the machine',
            'reference_values': 'WaterConstant: constants of the library (cp_const 4184, d_const 995.586, T0 273.15); WaterIF97: IAPWS R7-97(2012) Revised Release, Table 5 (region 1); '
                                'AirIdeal: d = p/(R_s T) with R_s = 8.314510/0.0289651159 and the NASA coefficients of Air; GlycolTable: the degree-2 least-squares polynomial of the tables (normal equations)',
            'glycol_table_gap': {'max_density_gap_kg_m3': round(gap_rho, 6), 'max_cp_gap_J_kgK': round(gap_cp, 6), 'note': 'distance of the fitted polynomial from the 9 table nodes'},
            'not_run_with': 'omc 1.27.2 (the version the book and CI pin). To be confirmed by the openmodelica job of CI after the merge into main (the run number is written in the work log by the parent)',
            'models_in_this_record': sorted(entries), 'models_not_run': missing, 'omc_processes': OMC_PROCESSES}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('assembled', sorted(entries), 'missing', missing)


if __name__ == '__main__':
    if '--assemble' in sys.argv:
        assemble()
    elif '--only' in sys.argv:
        run_one(sys.argv[sys.argv.index('--only') + 1])
    else:
        raise SystemExit(__doc__)
