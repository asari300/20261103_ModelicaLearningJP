import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")

# no-mo: この章は道具と CI の分け方の章で、実行するモデルを持たない。OpenModelica の実行は CI の openmodelica ジョブが記録している。このノートは mise.toml・mise.lock・ci.yml・要求ファイルを読むだけで、何も入れず、ネットワークにも出ない


@app.cell(hide_code=True)
def _():
    import marimo as mo
    import _common as common
    import sys as _sys

    _sys.path.insert(0, str(common.ROOT / "src/Python/examples"))
    import env_inventory as inv

    return common, inv, mo


@app.cell(hide_code=True)
def _(inv):
    # 設定ファイルを読むだけで、書き換えない。数え方は src/Python/examples/env_inventory.py
    import re as _re

    tools = inv.tools()
    lock_text = inv.read("mise.lock")
    entries = inv.lock_entries()
    split = inv.job_split()
    _ci = inv.read(".github/workflows/ci.yml").split("\njobs:\n", 1)[1]
    _blocks = _re.split(r"(?m)^  ([a-z][a-z-]*):\s*$", _ci)
    job_info = {}
    for _name, _body in zip(_blocks[1::2], _blocks[2::2]):
        _timeout = _re.search(r"(?m)^    timeout-minutes: (\d+)", _body)
        _needs = _re.search(r"(?m)^    needs: (\S+)", _body)
        job_info[_name] = {"timeout": _timeout.group(1) if _timeout else "なし", "needs": _needs.group(1) if _needs else "なし"}
    return entries, job_info, lock_text, split, tools


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # 02 実行環境を整える

    本文: [02 実行環境を整える](../../book/chapters/02-environment.md)。演習: [演習 02](../../book/exercises/02.md)。

    学習目標

    - この教材を手元で動かすのに要るもの（Python の `.venv`、mise、任意で OpenModelica）を、設定ファイルから挙げられる。
    - CI の 15 ジョブを、手元にタスクがあるものと、手元に入れないものに分けられる。
    - 結果を「実行した」「合成 fixture」「loopback」「未実行」に分けて書ける。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 1: 問い

    読み手の機械で動かせるものと、動かさないものは、どこで分かれるか。

    **答えは設定ファイルに書いてある。** `mise.toml` が道具とタスクを、`.github/workflows/ci.yml` が CI のジョブを決める。
    """)
    return


@app.cell(hide_code=True)
def _(entries, mo, tools):
    mo.md(f"""
    ## スライド 2: 道具は {len(tools)} つ

    `mise.toml` の `[tools]` は {len(tools)} つ。`mise.lock` が記録する名前は {len(set(entries))} つで、項は {len(entries)}（Julia が 2 項）。

    Python は mise に書かない。`python3` が `.venv` を作り、CI は Python 3.12。
    """)
    return


@app.cell(hide_code=True)
def _(inv, mo):
    _n = inv.requirements()
    mo.md(f"""
    ## スライド 3: Python の依存は 4 つのファイル

    `==` で固定した数は、スライド生成が {_n['slides']}、ブラウザの試験が {_n['browser']}（と slides の {_n['slides']}）、FMI 群が {_n['fmi']}、marimo が {_n['marimo']}。

    FMI 群の `.venv` と、`.venv-marimo`・`.venv-browser` は、要るときに作る。
    """)
    return


@app.cell(hide_code=True)
def _(inv, mo, split):
    mo.md(f"""
    ## スライド 4: CI は {len(inv.ci_jobs())} ジョブ

    - 対応するタスクがある: {len(split['with_task'])}（{'・'.join(split['with_task'])}）
    - 別の `.venv` で動かせる: {len(split['other_venv'])}（{'・'.join(split['other_venv'])}）
    - 外部の道具を別に入れる: {len(split['own_tool'])}（{'・'.join(split['own_tool'])}）
    - 手元に入れない: {len(split['not_local'])}（{'・'.join(split['not_local'])}）
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 5: 手元に入れないもの

    OpenFOAM と preCICE は、手元に入れず CI で実行する（`doc/adr/0002-external-integrations.md`、`doc/adr/0004-precice-openfoam-esi.md`）。実行したと書けるのは、CI の記録があるものだけ。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## スライド 6: 結果の 4 つの区分

    「実行した」「合成 fixture」「loopback」「未実行」。Python の成功を、実 FMU・実 CFD・実機の成功の代わりにしない。
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 解説

    手順、数値例、よくある誤りは本文にある。ここでは繰り返さない。

    - 本文: [02 実行環境を整える](../../book/chapters/02-environment.md)
    - 図解（手元と CI の線引き、準備の手順）: [ch02-environment-split.html](../../book/figures/explainers/ch02-environment-split.html)
    - 数えるスクリプト: `src/Python/examples/env_inventory.py`（このノートも使う）
    - ノートと図解の開き方: [01 Modelicaの全体像と学習経路](../../book/chapters/01-learning-path.md)
    - 数値の図の例（Euler と解析解）: `src/Python/figures/fig_numerics.py`（05・08 章）

    手を動かす所は、下の「対話」。
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    mo.vstack([
        mo.md("## 図\n\n図解の HTML（`book/figures/explainers/ch02-environment-split.html`。最後の節に Excalidraw の図 `book/figures/explainers/ch02-environment-split-diagram.svg` が入る）。"),
        mo.iframe(common.explainer_html("ch02-environment-split"), height="640px"),
        mo.Html((common.ROOT / "book/figures/explainers/ch02-environment-split-diagram.svg").read_text(encoding="utf-8")),
    ])
    return


@app.cell(hide_code=True)
def _(inv, mo, tools):
    job_pick = mo.ui.dropdown(options=inv.ci_jobs(), value="core", label="CI のジョブ")
    tool_pick = mo.ui.dropdown(options=list(tools), value="uv", label="mise の道具")
    mo.vstack([mo.md("## 対話: ジョブと道具を選ぶ\n\nジョブを選ぶと、手元の対応と CI の設定が出る。道具を選ぶと、版と `mise.lock` の項が出る。設定ファイルを読むだけで、何も入れない。"), job_pick, tool_pick])
    return job_pick, tool_pick


@app.cell(hide_code=True)
def _(inv, job_info, job_pick, mo, split):
    _group = next(k for k, v in split.items() if job_pick.value in v)
    _label = {"with_task": "対応するタスクがある", "other_venv": "別の `.venv` で動かせる", "own_tool": "外部の道具を別に入れる", "not_local": "手元に入れない"}[_group]
    _task = inv.WITH_TASK.get(job_pick.value)
    _part = {"core": "（`core` の 4 step のうち 3。残りは `docs:check`）", "rust": "（`rust` の 5 step のうち 3。実 FMU の 2 step は `fmi:test`）"}.get(job_pick.value, "")
    _hand = f"`mise run {_task}`{_part}" if _task else {"other_venv": "`validate_all.py --protocols`（README の手順で `.venv-protocols` を作る）", "own_tool": "`omc` などを別に入れれば自分で動かせる（タスクは無い）", "not_local": "手元では動かさない（CI だけ）"}[_group]
    _i = job_info[job_pick.value]
    mo.md(f"""
    ### {job_pick.value}: {_label}

    | 手元の対応 | timeout-minutes | needs |
    | --- | --- | --- |
    | {_hand} | {_i['timeout']} | {_i['needs']} |
    """)
    return


@app.cell(hide_code=True)
def _(entries, lock_text, mo, tool_pick, tools):
    _name = tool_pick.value
    _platforms = lock_text.count(f'[tools.{_name}."platforms.')
    mo.md(f"""
    ### {_name} {tools[_name]}

    `mise.lock` の項は {entries.count(_name)}、取得先の記録（platforms）は {_platforms}。{'版の数字でなく、チャンネルの名前で指定している。' if not tools[_name][0].isdigit() else ''}
    """)
    return


@app.cell(hide_code=True)
def _(common, mo):
    import subprocess as _sp

    _omc = common.omc_path()
    if _omc is None:
        _msg = "`omc` は PATH に入っていない。Modelica は未実行として扱う。"
    else:
        _r = _sp.run([_omc, "--version"], capture_output=True, text=True, timeout=30)
        _msg = f"`omc --version` の表示: {(_r.stdout + _r.stderr).strip()}（版の表示だけで、モデルは動かさない）"
    mo.md(f"""
    ## `.mo` の実行: この章に実行できるモデルは無い

    この章は道具と CI の分け方の章で、実行するモデルを持たない。ボタンも置かない。次は、この機械の `omc` の有無を 1 回だけ調べた結果。

    {_msg}
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    ## 演習

    [演習 02](../../book/exercises/02.md): 数える / 分ける / 区分 / 誤りの指摘 / 手順 / 発展（自分の機械の数と比べる）。

    「分ける」は、上の対話でジョブを選んで確かめられる。
    """)
    return


if __name__ == "__main__":
    app.run()
