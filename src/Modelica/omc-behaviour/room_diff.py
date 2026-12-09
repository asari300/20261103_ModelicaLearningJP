#!/usr/bin/env python3
"""S116 項目 5: data/cache/omc-behaviour/Room_*_res.csv を、10 章の厳密解（fig_room_control）と比べて表にする。

使い方（リポジトリの根）: python3 src/Modelica/omc-behaviour/room_diff.py
各行: 実行名、行数、切替の数、omc と厳密解の差の最大とその時刻、最後の切替の時刻の差（omc - 厳密）。
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/figures'))
import fig_room_control as room  # noqa: E402

CACHE = ROOT / 'data/cache/omc-behaviour'


def main():
    segs = room.segments()
    exact_events = [s[2] for s in segs[:-1]]   # 厳密解の切替の時刻
    print('run, rows, switches, max |omc - exact| [K], at t [s], last switch omc - exact [s]')
    for path in sorted(CACHE.glob('Room_*_res.csv')):
        with path.open(newline='') as f:
            rows = list(csv.DictReader(f))
        t = [float(r['time']) for r in rows]
        T = [float(r['T']) for r in rows]
        h = [r['heater'] for r in rows]
        diff = [abs(a - room.at(segs, x)[0]) for x, a in zip(t, T)]
        i = max(range(len(diff)), key=diff.__getitem__)
        events = [t[k + 1] for k in range(len(h) - 1) if h[k] != h[k + 1]]
        lag = f'{events[-1] - exact_events[len(events) - 1]:+.3f}' if len(events) <= len(exact_events) and events else 'n/a'
        print(f'{path.name[5:-8]}, {len(rows)}, {len(events)}, {diff[i]:.4g}, {t[i]:.1f}, {lag}')


if __name__ == '__main__':
    main()
