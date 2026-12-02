"""章ごとの marimo ノートブックが共有する小さな部品（S053）。

marimo を import しない。ノートブックは `import _common as common` で読む。
- 図のモジュール（src/Python/figures）と verify_results.py を import できるようにする
- 図のモジュールの定数を一時的に差し替えて build() を一時フォルダへ呼ぶ（対話用）
- omc を、ボタンを押したときだけ、一時フォルダで動かす
"""
import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _sub in ('src/Python/figures', 'src/Modelica'):
    if str(ROOT / _sub) not in sys.path:
        sys.path.insert(0, str(ROOT / _sub))

from verify_results import load as load_csv  # noqa: E402  (結果 CSV の読み方は CI の照合と同じ)

# CI の openmodelica ジョブだけが 1 を入れる。omc が無い・値が合わないときに、表示ではなく失敗にする
STRICT = os.environ.get('MODELICALEARNING_STRICT_OMC') == '1'


@contextlib.contextmanager
def patched(module, **values):
    """module の定数を with の間だけ差し替える。図のモジュールの関数は定数を呼ぶ時点で読む。"""
    old = {k: getattr(module, k) for k in values}
    for k, v in values.items():
        setattr(module, k, v)
    try:
        yield
    finally:
        for k, v in old.items():
            setattr(module, k, v)


def rebuild(module, **values):
    """module.build() を一時フォルダへ呼ぶ。返り値は (values, {ファイル名: 中身})。リポジトリは書き換えない。"""
    with tempfile.TemporaryDirectory() as tmp, patched(module, **values):
        out = module.build(Path(tmp))
        files = {p.name: p.read_text(encoding='utf-8') for p in Path(tmp).iterdir()}
    return out, files


def omc_path():
    return shutil.which('omc')


def run_modelica(model, stop_time):
    """ModelicaLearningJP.<model> を omc で stop_time 秒実行し、結果の列を {名前: [値]} で返す。

    一時フォルダで動かし、終わったら消す。omc が無ければ FileNotFoundError（未実行）。
    omc が失敗した（終了コードが 0 でない、`resultFile = ""`、結果が stop_time に届かない）ときは RuntimeError（失敗）。
    """
    omc = omc_path()
    if omc is None:
        raise FileNotFoundError('omc')
    package = ROOT / 'src/Modelica/ModelicaLearningJP/package.mo'
    with tempfile.TemporaryDirectory() as tmp:
        mos = Path(tmp) / 'run.mos'
        mos.write_text(
            'loadModel(Modelica, {"4.0.0"}); getErrorString();\n'
            f'loadFile("{package}"); getErrorString();\n'
            f'cd("{tmp}");\n'
            f'simulate(ModelicaLearningJP.{model}, stopTime={stop_time}, outputFormat="csv", '
            f'fileNamePrefix="{model}"); getErrorString();\n', encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=600)
        log = (done.stdout + done.stderr)[-1500:]
        # omc は assert で途中停止しても終了コード 0 を返し、結果 CSV を途中まで残す（resultFile = "" になる）。S095
        if not (Path(tmp) / f'{model}_res.csv').is_file():
            raise RuntimeError(f'omc は {model} の結果を出さなかった:\n' + log)
        if done.returncode != 0 or 'resultFile = ""' in done.stdout:
            raise RuntimeError(f'omc の {model} は失敗した（終了コード {done.returncode}）:\n' + log)
        res = load_csv(tmp, model)
        if res['time'][-1] < stop_time * (1 - 1e-6):
            raise RuntimeError(f'omc の {model} は t = {res["time"][-1]} で止まった（要求は {stop_time}）:\n' + log)
        return res


def explainer_html(name):
    """book/figures/explainers/<name>.html を返す。iframe に渡すと相対パスが開けないので、SVG の <img src> は data: URI にする（S054）。"""
    import base64
    import re
    folder = ROOT / 'book/figures/explainers'

    def inline(m):
        data = base64.b64encode((folder / m.group(1)).read_bytes()).decode('ascii')
        return f'src="data:image/svg+xml;base64,{data}"'

    return re.sub(r'src="([A-Za-z0-9_-]+\.svg)"', inline, (folder / f'{name}.html').read_text(encoding='utf-8'))
