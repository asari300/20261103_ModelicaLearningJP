#!/usr/bin/env python3
"""手元の omc で、章の外の資料の「原因は切り分けていません」のうち実行で切り分けられるものを実行し、data/open-causes-2026-12/ の CSV に書く（S178）。

使い方（リポジトリ直下）: python3 src/Modelica/open-causes-2026-12/refresh_open_causes_2026_12.py [euler ...]
- omc を呼ぶのはこのスクリプトだけ。図・照合（src/Python/figures/fig_open_causes_2026_12.py）は書いた CSV から作り、omc を要らない
- 作業用のビルド物とログは一時フォルダに置き、終わりに消す。実行時間は CSV に入れない
- 既存の補助関数（refresh_solver_om.py）を呼ぶだけで、既存の関数も CSV も変えない
1. euler_steps.csv: RoomControl の euler・rungekutta の「steps taken」が、実際の積分の回数の 100 倍以上になる理由（L3-1）。
   LOG_SOLVER の「call solver from」の行を数えた主ループの回数 J と、LOG_EVENTS の「event at time」の行の時点までの回数 j_k から、
   統計の値が sum(j_k) + J になることを確かめる
"""
import csv
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Modelica/solver-experiments'))
import refresh_solver_om as som  # noqa: E402

OUT = ROOT / 'data/open-causes-2026-12'
INTERVALS = (50, 500, 5000)
EULER_METHODS = ('euler', 'rungekutta')


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r.get(c, '') for c in columns] for r in rows)


def parse_steps_log(log):
    """(主ループの積分の呼び出し J, 状態イベント k 個目の時点までの呼び出し j_k の合計, イベントの数, 統計の steps, f_calls)。"""
    calls = sum_at_events = events = 0
    for line in log.splitlines():
        if 'call solver from' in line:
            calls += 1
        elif 'event at time' in line:
            events += 1
            sum_at_events += calls
    steps = int(re.search(r'(\d+) steps taken', log).group(1))
    f_calls = int(re.search(r'(\d+) calls of functionODE', log).group(1))
    return calls, sum_at_events, events, steps, f_calls


def euler_part(omc, tmp):
    folder = Path(tmp) / 'euler'
    folder.mkdir()
    mos = folder / 'build.mos'
    mos.write_text(som.build_mos(folder, ('RoomControl',)), encoding='utf-8')
    som.omc_run(omc, mos, folder)
    exe = folder / som.FULL['RoomControl']
    if not exe.is_file():
        raise SystemExit('build failed: RoomControl')
    rows = []
    for method in EULER_METHODS:
        for n in INTERVALS:
            xml = som.init_with_intervals(folder, 'RoomControl', n)
            done = subprocess.run([str(exe), f'-s={method}', f'-f={xml}', '-lv=LOG_SOLVER,LOG_EVENTS,LOG_STATS', f'-r={folder / "r.csv"}', '-outputFormat=csv'],
                                  cwd=folder, capture_output=True, text=True, timeout=som.TIMEOUT)
            log = done.stdout + done.stderr
            calls, sum_at_events, events, steps, f_calls = parse_steps_log(log)
            rows.append({'method': method, 'intervals': n, 'main_loop_calls': calls, 'state_events': events, 'reported_steps': steps, 'reported_f_calls': f_calls,
                         'sum_of_calls_at_events': sum_at_events, 'predicted_steps': sum_at_events + calls})
            print('euler', rows[-1])
            (folder / 'r.csv').unlink(missing_ok=True)
    write_csv('euler_steps.csv', ('method', 'intervals', 'main_loop_calls', 'state_events', 'reported_steps', 'reported_f_calls', 'sum_of_calls_at_events', 'predicted_steps'), rows)


def main():
    omc = shutil.which('omc')
    if omc is None:
        print('omc not found', file=sys.stderr)
        return 1
    version = subprocess.run([omc, '--version'], capture_output=True, text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    with tempfile.TemporaryDirectory() as tmp:
        if not only or 'euler' in only:
            euler_part(omc, tmp)
    prov = {'omc': version, 'msl': som.MSL, 'date': datetime.date.today().isoformat(),
            'command': 'python3 src/Modelica/open-causes-2026-12/refresh_open_causes_2026_12.py',
            'timing': 'wall times are not stored (they change from run to run)'}
    (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print(f'wrote data/open-causes-2026-12 ({version})')
    return 0


if __name__ == '__main__':
    sys.exit(main())
