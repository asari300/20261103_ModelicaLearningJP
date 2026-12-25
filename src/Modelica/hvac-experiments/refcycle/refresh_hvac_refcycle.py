#!/usr/bin/env python3
"""手元の omc で Modelica.Media.R134a.R134a_ph（MSL 4.1.0）の関数を実行し、結果の表を data/hvac-refcycle-omc/ に書き直す（S221、hvac L1-5・L2-8・L3-4）。

使い方（リポジトリ直下、omc が PATH にあること）: .venv/bin/python src/Modelica/hvac-experiments/refcycle/refresh_hvac_refcycle.py
- omc を呼ぶのはこのスクリプトだけ。図と照合（src/Python/figures/fig_hvac_refcycle.py）は書いた CSV を読むだけで、omc を呼ばない
- 実行の前に idle CPU 40 % 以上・利用可能メモリ 2000 MB 以上を待つ（60 秒おき、最大 15 回。満たさなければ実行しない）
- モデルは一時フォルダで simulate し、書き終えたら一時フォルダを消す。コミットするのは data/hvac-refcycle-omc/ の CSV・messages.txt・provenance.json
- omc の版と MSL の版は omc に尋ねて provenance.json に書く（教材と CI の固定は 1.27.2。手元はそれより新しい開発版のことがある）
- messages.txt は omc の記録から、ファイルの絶対パスを MSL の名前に直したもの。直したあとに /home/ が残れば止まる
"""
import csv
import datetime
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / 'src/Modelica/hvac-experiments/refcycle/RefCycleProbe.mo'
OUT = ROOT / 'data/hvac-refcycle-omc'
SWEEPS = {   # model -> (time が整数の行だけ残す列)
    'Sat': ['time', 'T', 'p_sat', 'T_back', 'h_l', 'h_v', 's_l', 's_v', 'd_l', 'd_v', 'h_l_eos', 'h_v_eos', 's_l_eos', 's_v_eos'],
    'Cases': ['time', 'cs.g', 'cs.Te', 'cs.Tc', 'cs.dTsh', 'cs.dTsc', 'cs.eta', 'c.pe', 'c.pc', 'c.h1', 'c.s1', 'c.T1', 'c.d1', 'c.hl_e', 'c.hv_e',
              'c.h2s', 'c.T2s', 'c.ds_bis', 'c.h2s_msl', 'c.ds_msl', 'c.h2s_tight', 'c.ds_tight', 'c.h2', 'c.T2', 'c.h3', 'c.T3', 'c.h4', 'c.x4',
              'q_evap', 'w_comp', 'q_cond', 'cop_cool', 'cop_heat'],
    'Edges': ['time', 'e.kind', 'e.a', 'e.b', 'value'],
    'NistRows': ['time', 'p', 'Tsat', 'h_l', 'h_v', 's_l', 's_v'],
}
FILES = {'Sat': 'saturation.csv', 'Cases': 'cases.csv', 'Edges': 'edges.csv', 'NistRows': 'nist_check.csv'}


def idle_and_memory():
    def read():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:]]
        return f[3] + f[4], sum(f)
    i0, t0 = read()
    time.sleep(1.0)
    i1, t1 = read()
    avail = next(int(line.split()[1]) // 1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    return 100.0 * (i1 - i0) / max(1, t1 - t0), avail


def guard():
    for attempt in range(15):
        idle, avail = idle_and_memory()
        if idle >= 40.0 and avail >= 2000:
            return
        print(f'waiting (idle {idle:.0f} %, available {avail} MB), attempt {attempt + 1}/15', flush=True)
        time.sleep(60)
    raise SystemExit('not run (CPU / memory)')


def read_integer_times(path, columns):
    """time が整数の行だけ（イベントで増える行を除く）。同じ時刻は最初の 1 行。"""
    seen, out = set(), []
    with Path(path).open(newline='') as f:
        for r in csv.DictReader(f):
            t = float(r['time'])
            if abs(t - round(t)) < 1e-9 and round(t) not in seen:
                seen.add(round(t))
                out.append([f'{float(r[c]):.12g}' if c != 'time' else str(round(t)) for c in columns])
    return out


def clean(text, tmp):
    text = text.replace(str(tmp), '<tmp>')
    text = re.sub(r'\[[^\]\n]*?/([A-Za-z0-9]+\.mo:\d+:\d+-\d+:\d+):writable\]', r'[\1]', text)
    text = re.sub(r'\n\s*simulationOptions = .*', '', text)
    text = re.sub(r'\n\s*time(Frontend|Backend|SimCode|Templates|Compile|Simulation|Total) = .*', '', text)
    if '/home/' in text:
        raise SystemExit('a home path is left in the omc log:\n' + '\n'.join(l for l in text.splitlines() if '/home/' in l)[:1500])
    return text


def main():
    omc = shutil.which('omc')
    if not omc:
        raise SystemExit('omc is not on the PATH')
    guard()
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix='refcycle-omc-'))
    try:
        lines = ['loadModel(Modelica, {"4.1.0"}); getErrorString();', f'loadFile("{SRC}"); getErrorString();', f'cd("{tmp}");',
                 'print("OMC_VERSION " + getVersion() + "\\n");', 'print("MSL_VERSION " + getVersion(Modelica) + "\\n");']
        for m in ('Sat', 'Cases', 'Edges', 'NistRows', 'NearSat', 'TwoPhase'):
            lines.append(f'print("--- {m}\\n"); res := simulate(RefCycleProbe.{m}, outputFormat="csv", fileNamePrefix="{m}"); print(res.messages); print(getErrorString());')
        # スクリプトから関数を直接呼ぶ（omc のインタプリタ）。コンパイルした模型の中では通る呼び出し
        lines.append('print("--- ScriptCall: specificEnthalpy(setState_pTX(1e5 Pa, 300 K)) called from the omc script\\n");')
        lines.append('Modelica.Media.R134a.R134a_ph.specificEnthalpy(Modelica.Media.R134a.R134a_ph.setState_pTX(1.0e5, 300.0, fill(0, 0))); getErrorString();')
        mos = tmp / 'run.mos'
        mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=1800)
        log = done.stdout + done.stderr
        version = next(l.split(' ', 1)[1] for l in log.splitlines() if l.startswith('OMC_VERSION '))
        msl = next(l.split(' ', 1)[1] for l in log.splitlines() if l.startswith('MSL_VERSION '))
        for m, cols in SWEEPS.items():
            path = tmp / f'{m}_res.csv'
            if not path.is_file():
                raise SystemExit(f'no result for {m}\n{log[-3000:]}')
            rows = read_integer_times(path, cols)
            with (OUT / FILES[m]).open('w', newline='') as f:
                w = csv.writer(f, lineterminator='\n')
                w.writerow(cols)
                w.writerows(rows)
        (OUT / 'messages.txt').write_text(clean(log, tmp), encoding='utf-8')
        prov = {'omc': version, 'msl': msl, 'date': datetime.date.today().isoformat(), 'command': '.venv/bin/python src/Modelica/hvac-experiments/refcycle/refresh_hvac_refcycle.py',
                'models': {m: f'RefCycleProbe.{m}' for m in ('Sat', 'Cases', 'Edges', 'NistRows', 'NearSat', 'TwoPhase')}, 'medium': 'Modelica.Media.R134a.R134a_ph',
                'ci_version_not_run': '1.27.2 (not run)', 'note': 'local run, not CI'}
        (OUT / 'provenance.json').write_text(json.dumps(prov, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
        print(json.dumps(prov, indent=2, ensure_ascii=False))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
