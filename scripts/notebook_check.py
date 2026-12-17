#!/usr/bin/env python3
"""S162: 付録 A の Notebook を実際に動かして、数字を記録と照合する。手元だけ。CI では回さない（doc/adr/0010-notebook-appendix.md）。

使い方（リポジトリの直下。.venv-jupyter は requirements-jupyter.txt、Julia の環境は src/Jupyter の Project.toml と Manifest.toml）:

    .venv-jupyter/bin/python scripts/notebook_check.py            # Jupyter（Julia）と OMNotebook の両方
    .venv-jupyter/bin/python scripts/notebook_check.py jupyter    # src/Jupyter/*.ipynb だけ
    .venv-jupyter/bin/python scripts/notebook_check.py onb        # src/OMNotebook/*.onb だけ

jupyter: julia --project=src/Jupyter -e 'using Pkg; Pkg.instantiate()' を先に済ませる。一時の kernelspec（Julia 1.13、このリポジトリの環境）を作り、
  nbclient で全セルを上から実行する。出力の `CHECK 名前 = 値` の行を、ノートの metadata.mljp.expect と照合する（真偽は文字、数は許容差 tol 以内）。
onb: OMNotebook の入力セルを、omc の対話 API（`omc --interactive=zmq`。OMPython が使う経路。OMNotebook が同じ経路かは【未確認】）に 1 つずつ送り、値を CSV と照合する。
  GUI の OMNotebook は動かさない（plot のセルは送らない）。omc は自分で起動し、PID を指定して止める。
core の試験（tests/test_notebook_appendix.py）は、このファイルの静的な関数だけを使い、nbclient も julia も omc も要らない。
"""
import csv
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JUPYTER_DIR = ROOT / 'src/Jupyter'
ONB_DIR = ROOT / 'src/OMNotebook'
PACKAGE_MO = ROOT / 'src/Modelica/ModelicaLearningJP/package.mo'
KERNEL = 'julia-1.13'      # IJulia が付ける名前（Julia の major.minor）。.ipynb の metadata と一時の kernelspec で同じにする
CHECK_LINE = re.compile(r'^CHECK (\S+) = (\S+)$', re.M)


# ---- 静的な関数（core の試験が使う） ----

def csv_cell(spec):
    """expect の source（csv）が指す表のセルの文字。row は 0 始まり（-1 は最後）、where は列と値の一致で行を選ぶ。"""
    with (ROOT / spec['csv']).open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    if 'where' in spec:
        rows = [r for r in rows if all(r[k] == v for k, v in spec['where'].items())]
        if len(rows) != 1:
            raise ValueError(f'{spec}: 行が {len(rows)} 件')
        return rows[0][spec['column']]
    return rows[spec['row']][spec['column']]


def source_matches(item):
    """expect の value が、source の指す記録（CSV のセル、または本文の文字）と同じか。source が無い項目は True（実行でだけ見る）。"""
    src = item.get('source')
    if src is None:
        return True
    if 'csv' in src:
        return float(csv_cell(src)) == float(item['value'])
    return src['contains'] in (ROOT / src['text']).read_text(encoding='utf-8')


def model_text(name):
    """package.mo の `model <name>` から `end <name>;` までを、字下げ 2 を外して返す。"""
    lines = PACKAGE_MO.read_text(encoding='utf-8').splitlines()
    start = lines.index(f'  model {name}')
    end = lines.index(f'  end {name};', start)
    return '\n'.join(l[2:] for l in lines[start:end + 1])


def onb_cells(path):
    """OMNotebook の入力セル（<Input> の文字）を、上から順に返す。"""
    return [c.text or '' for c in ET.parse(path).getroot().iter('Input')]


def compare(printed, item):
    """CHECK 行の値と expect の値を比べる。数なら許容差 tol（既定 0）以内、そうでなければ文字が同じ。"""
    try:
        return abs(float(printed) - float(item['value'])) <= float(item.get('tol', 0))
    except ValueError:
        return printed == item['value']


# onb の照合: 入力セルの文字 -> (期待する値を返す関数, 許容差)。期待値は記録（CSV）か解析式から取る
def _csv_last(path, column):
    with (ROOT / path).open(newline='', encoding='utf-8') as f:
        return float(list(csv.DictReader(f))[-1][column])


ONB_EXPECT = {
    'val(v, 5.0)': (lambda: _csv_last('data/modelica-results/RC.csv', 'v'), 1e-12),
    '1 - exp(-5.0)': (lambda: _csv_last('data/basics/basics.csv', 'rc_exact'), 1e-15),
    'val(T, 600.0)': (lambda: _csv_last('data/modelica-results/HeatCapacity.csv', 'T'), 1e-9),
    '293.15 - 10*exp(-6.0)': (lambda: 293.15 - 10 * math.exp(-6.0), 1e-12),
}


# ---- 実行（nbclient・julia・omc が要る） ----

def run_jupyter():
    import nbformat
    from nbclient import NotebookClient
    julia = shutil.which('julia')
    if julia is None:
        print('jupyter: julia が見つかりません（mise exec -- でもよい）', file=sys.stderr)
        return 1
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        spec = Path(tmp) / 'kernels' / KERNEL
        spec.mkdir(parents=True)
        (spec / 'kernel.json').write_text(json.dumps({
            'argv': [julia, '-i', '--color=no', f'--project={JUPYTER_DIR}', '-e', 'import IJulia; IJulia.run_kernel()', '{connection_file}'],
            'display_name': 'Julia 1.13', 'language': 'julia', 'interrupt_mode': 'signal'}), encoding='utf-8')
        os.environ['JUPYTER_PATH'] = tmp
        os.environ['JUPYTER_DATA_DIR'] = tmp
        for path in sorted(JUPYTER_DIR.glob('*.ipynb')):
            nb = nbformat.read(path, as_version=4)
            started = time.time()
            NotebookClient(nb, kernel_name=KERNEL, timeout=600, startup_timeout=300, resources={'metadata': {'path': str(path.parent)}}).execute()
            seconds = time.time() - started
            # 1 つのセルの標準出力は、カーネルが何度かに分けて送ることがある。セルの中は連結し、セルの間だけ改行する
            streams = '\n'.join(''.join(o.get('text', '') for o in c.outputs if o.output_type == 'stream') for c in nb.cells if c.cell_type == 'code')
            printed = dict(CHECK_LINE.findall(streams))
            expect = nb.metadata['mljp']['expect']
            bad = [f"{i['name']}: ノート {printed.get(i['name'])} / 記録 {i['value']}" for i in expect if i['name'] not in printed or not compare(printed[i['name']], i)]
            extra = sorted(set(printed) - {i['name'] for i in expect})
            leak = '/home/' in streams
            print(f'{path.name}: 全セル実行 {seconds:.1f} 秒、照合 {len(expect) - len(bad)}/{len(expect)}'
                  + (f'、不一致 {bad}' if bad else '') + (f'、expect に無い CHECK {extra}' if extra else '') + ('、出力に /home/' if leak else ''))
            failures += bool(bad or extra or leak)
    return int(bool(failures))


def run_onb():
    omc = shutil.which('omc')
    if omc is None:
        print('onb: omc が見つかりません', file=sys.stderr)
        return 1
    import zmq
    suffix = f's162{os.getpid()}'
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.Popen([omc, '--interactive=zmq', f'-z={suffix}'], cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                found = glob.glob(f'/tmp/openmodelica.*.port.{suffix}')
                if found:
                    break
                time.sleep(0.2)
            else:
                print('onb: omc の ZeroMQ のポートが現れません', file=sys.stderr)
                return 1
            sock = zmq.Context().socket(zmq.REQ)
            sock.setsockopt(zmq.RCVTIMEO, 180_000)   # omc が返さないとき、無限に待たず例外にする（finally で omc を止める）
            sock.connect(Path(found[0]).read_text(encoding='utf-8').strip())
            for path in sorted(ONB_DIR.glob('*.onb')):
                checked = 0
                for cell in onb_cells(path):
                    if 'plot(' in cell:        # GUI が要るので送らない
                        continue
                    sock.send_string(cell)
                    reply = sock.recv_string().strip()
                    if cell.startswith('model '):
                        ok = reply == '{' + cell.split()[1] + '}'
                    elif cell.startswith('simulate('):
                        ok = 'The simulation finished successfully' in reply
                    elif cell in ONB_EXPECT:
                        want, tol = ONB_EXPECT[cell]
                        ok = abs(float(reply) - want()) <= tol
                        checked += 1
                    else:
                        ok = False
                    print(f'  {path.name}: {cell.splitlines()[0][:32]:32} -> {reply[:24].splitlines()[0] if reply else ""}  {"一致" if ok else "不一致"}')
                    failures += not ok
                print(f'{path.name}: omc の対話 API で値の照合 {checked}/{len(ONB_EXPECT)}')
                failures += checked != len(ONB_EXPECT)
        finally:
            proc.terminate()
            proc.wait(timeout=30)
            for f in glob.glob(f'/tmp/openmodelica.*.port.{suffix}'):
                os.remove(f)
    return int(bool(failures))


if __name__ == '__main__':
    which = sys.argv[1:] or ['jupyter', 'onb']
    code = 0
    if 'jupyter' in which:
        code |= run_jupyter()
    if 'onb' in which:
        code |= run_onb()
    sys.exit(code)
