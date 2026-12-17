# 付録 A-2 Jupyter（Julia）で RC と熱容量を解く

- 前提: [付録 A の入口](index.md)と、[05 章](../../chapters/05-numerics.md)の RC、[08 章](../../chapters/08-basic-models.md)の熱容量。Julia の文法は要りません（標準ライブラリだけの `src/Julia/rc_euler.jl` が読める程度）
- 読む時間: 約 30 分
- ここで分かること:
  - `.ipynb`・カーネル・IJulia の関係と、版を固定する置き場
  - 標準ライブラリだけで RC と熱容量を解き、章と記録の数字に合わせる方法
  - 入れる時間と容量、出力をコミットしない理由

## ノート・カーネル・IJulia

Jupyter のノートは `.ipynb` という JSON のファイルです。セルは本文（markdown）かコードで、コードセルは `outputs`（出力）と `execution_count`（実行の通し番号。整数か null）を持ちます。nbformat 4.5 以降はすべてのセルに `id`（文字列）があります [876]。

コードを実行するのは、画面とは別のプロセスの「カーネル」です。どの言語のカーネルをどう起動するかは、kernelspec という小さなディレクトリの `kernel.json`（起動の引数 `argv` など）に書かれます。kernelspec は標準の置き場のほか、環境変数 `JUPYTER_PATH` の場所からも探されます [878]。

IJulia は Julia のカーネルで、MIT ライセンスです [881]。この教材が固定した版は 1.34.5（2026-12-03）です [873][874]。`Pkg.add("IJulia")` は kernelspec を入れるだけで、画面（Jupyter Notebook）は入れません。kernelspec の置き場は `JUPYTER_DATA_DIR` で変えられ（既定はホームの `.local/share/jupyter/kernels/julia-1.13`。環境の外に書く点に注意）、既存の Jupyter は環境変数 `JUPYTER` に実行ファイルを渡して指します [875]。IJulia が Conda.jl で Miniconda の Python と Jupyter を入れるのは、`IJulia.notebook()` を呼んで、聞かれたときに許したときです [873]。`Pkg.add` や `Pkg.instantiate` の途中（IJulia の build）では入れません。IJulia 1.34.5 の `deps/build.jl` は、`JUPYTER` が無ければ Linux では `jupyter` を PATH から探し、見つからなければ警告を出すだけで、kernelspec は入れます [885]。手元で `JUPYTER` を決めず PATH にも `jupyter` が無い状態の `Pkg.build("IJulia")` を回すと、警告 `JUPYTER=jupyter not found in PATH` が出て、kernelspec は入り、depot は増えませんでした（実行した、手元）。この教材は、あとで `notebook()` を呼んでも Conda に流れないように、`JUPYTER` に `.venv-jupyter` の実行ファイルを渡して入れます。

既定の kernelspec は Julia に `--project=@.` を渡します [875]。カーネルの作業ディレクトリがノートのある場所なら、`src/Jupyter` のノートは、そこにある `Project.toml` の環境で動きます。`notebook_check.py` は、nbclient（ノートをコードから実行する Jupyter のライブラリ）[877] に作業ディレクトリを指定し、起動の引数に `--project=src/Jupyter` を書いた一時の kernelspec で動かします。画面（Jupyter Notebook のサーバー）を `src/Jupyter` で起動し、ノートを開くのと同じ API でカーネル「Julia 1.13」を起動すると、カーネルの作業ディレクトリは `src/Jupyter` でした（実行した、手元。ブラウザの画面そのものは未実行）。IJulia が入れた kernelspec で全セルを実行する試しも、作業ディレクトリを `src/Jupyter` にして通りました（18 行の `CHECK`）。

## このリポジトリの構成

| ファイル | 役割 |
| --- | --- |
| `src/Jupyter/Project.toml` | 直接の依存は IJulia だけ |
| `src/Jupyter/Manifest.toml` | 間接の依存を含む正確な版（48 項。`julia_version = "1.13.2"`） |
| `src/Jupyter/rc_euler.ipynb` | RC（05 章）。Euler と解析解、刻みの表、omc との比較 |
| `src/Jupyter/heat_capacity.ipynb` | 熱容量（08 章）。刻み・熱収支・omc との比較 |
| `requirements-jupyter.txt` | Python 側（nbclient ほか 17 パッケージ、すべて `==`） |
| `scripts/notebook_check.py` | 全セルを実行して数字を照合する |

Julia 本体は `mise.toml` の 1.13.2 で、mise が入れます（手順の 1 行目）。Project と Manifest は `Pkg.instantiate` で同じ環境を作り直すための記録です [879][880]。微分方程式のパッケージは足していません。2 本とも標準ライブラリ（`Printf` だけ）で書き、CSV は 6 行の関数で読みます。`OrdinaryDiffEqTsit5` を足した場合の費用は下の「数値例」に測りました。

画面は、この教材が固定していません。読み手が `notebook` や JupyterLab を自分で入れます。確認として、`notebook` 7.7.0 を空の環境に入れると 90 パッケージ・194 MB でした（入れただけで、画面は開いていません）。

## 手順

```bash
mise install julia uv                                     # Julia 1.13.2 と uv（mise.toml の版）。リポジトリの直下で実行する
uv venv -p 3.12 .venv-jupyter
uv pip install -p .venv-jupyter/bin/python -r requirements-jupyter.txt
JUPYTER=$PWD/.venv-jupyter/bin/jupyter mise exec -- julia --project=src/Jupyter -e 'using Pkg; Pkg.instantiate()'
mise exec -- .venv-jupyter/bin/python scripts/notebook_check.py jupyter
```

`mise activate` を済ませたシェルでは `julia` と `uv` がそのまま使えます（そうでなければ各行の前に `mise exec --` を付けます）。以降の 4 行もリポジトリの直下で実行します。2 行目の `uv venv` の代わりに `python3.12 -m venv` でも構いません（3 行目の `uv pip` は要ります）。画面で開くときは、`uv pip install -p .venv-jupyter/bin/python notebook` のあと、`.venv-jupyter/bin/jupyter notebook src/Jupyter` で、カーネルに「Julia 1.13」を選びます（画面の操作は未実行）。上のセルから順に実行します。

## 出力を消してコミットする理由

`.ipynb` は出力（実行した結果）を中に持ちます。出力には実行した場所の絶対パス、時刻、版が入ることがあり、公開リポジトリでは漏れになります。差分も、数字が 1 つ変わっただけで大きくなります。そこでこの教材は出力を空にし、`execution_count` を null にしてコミットします。結果はこのページと `notebook_check.py` の実行で見ます。core の試験が「出力が空」「ホームの絶対パスを含まない」を確かめます。

## 照合のしくみ

各ノートの最後のセルは `CHECK 名前 = 値` の行を出します。ノートの metadata（`mljp.expect`）には、期待する値と、その出どころ（CSV の列と行、または章の本文の文字）が書いてあります。core の試験は、期待する値が出どころの記録と一致することを、Julia を動かさずに確かめます。`notebook_check.py` は、カーネルを起動して全セルを実行し、出力の値と期待する値を比べます。

## 数値例（この教材で実行したもの）

手元（2026-12-17、Julia 1.13.2、IJulia 1.34.5）で、2 本の全セルを実行しました。区分は「実行した（手元、ヘッドレス）」で、CI では回していません。

| ノート | 数字 | 一致した相手 |
| --- | --- | --- |
| `rc_euler` | Euler（0.02 s）の 251 点が `rc_numeric` と全点一致、t = 5 s は 0.9935950031112052 | `data/basics/basics.csv` |
| 同上 | 最大誤差 0.00370976 V、刻みごとの最大誤差と次数（1.031 → 1.001） | `data/numerics/euler_error_vs_dt.csv` の 7 行 |
| 同上 | omc の最大誤差 2.72e-6 V（2026-12-09 の CSV から計算） | 05 章の記録、`data/modelica-results/RC.csv` |
| `heat_capacity` | 最大誤差 1.83947e-4 K（0.01 s）、3.67883e-5 K（0.002 s） | `data/numerics/spring_heat_max_error.csv` |
| 同上 | omc の最大誤差 3.58e-4 K（2026-12-09 の CSV から計算）は Euler（0.002 s）の 9.7 倍 | 08 章の記録 |
| 同上 | 熱収支の差 2.49e-9 J（流入と蓄熱） | 丸め誤差の桁 |

照合は 2 本で 25 項目（`rc_euler` 18、`heat_capacity` 7）すべて一致しました。全セルの実行は 1 本あたり 3〜5 秒、`notebook_check.py jupyter` は全体で 6.4 秒でした（depot が温まっているとき）。S168 の再実行では 4.4 秒と 5.5 秒で、カーネルの起動を含めて約 15 秒でした。

入れる費用の測定は次のとおりです。いずれも手元（WSL）で 1 回、事前コンパイルのタスクを 1 に制限した値です。

| 内容 | 時間 | 容量 |
| --- | --- | --- |
| 空の depot に、Manifest のとおり `Pkg.instantiate` で入れる（手順の 4 行目。取得、ビルド、事前コンパイル）。空の venv に requirements から入れた環境で、2 本の全セルの実行まで通った | 4 分 20 秒（S162）、5 分 22 秒（S168 の再測定。General レジストリの取得を含む） | depot 185 MB（S168 は 186 MB。コンパイル済み 164 MB、レジストリ 8 MB、パッケージ 7 MB） |
| 初めて `Pkg.add("IJulia")` で Project と Manifest を作る（レジストリの取得と解決を含む） | 5 分 41 秒 | depot 186 MB |
| Python 側（17 パッケージ、`uv`） | 1 秒未満（キャッシュ済み） | `.venv-jupyter` 13 MB |
| 参考: `OrdinaryDiffEqTsit5` を足す（入れていない） | さらに 2 分 42 秒 | +112 MB、Manifest が 48 から 116 項 |

CI には載せていません。空の depot から Manifest のとおりに入れる時間は 4 分 20 秒と 5 分 22 秒で、5 分に収まるかどうかは測るたびに変わります。ジョブを 1 つ足すと、章・演習・図解に書かれた「15 ジョブ」の数字と、その図解の作り直しが広がります。足すかどうかは所有者の判断を待ちます（[ADR-0010](../../../doc/adr/0010-notebook-appendix.md)）。CI の runner での時間は測っていません。

## よくある誤り

- 誤り: `JUPYTER` を決めずに `IJulia.notebook()` を呼ぶ。確認: 聞かれたときに許すと、IJulia が Conda で Python と Jupyter を入れます [873]。`Pkg.add`・`Pkg.instantiate` だけでは入りません [885]。
- 誤り: `src/Jupyter` の外でノートを開く。確認: 最初のセルが `data/basics/basics.csv` の有無を調べ、なければ止まります。
- 誤り: Euler の結果が omc と違うことを、どちらかの誤りと読む。確認: 方法と刻みが違うので、数字は一致しません。差の大きさは 05 章と 08 章の主題です。
- 誤り: 出力つきの `.ipynb` をコミットする。確認: 出力に絶対パスが入っていないか、先に見ます。

## もっと深く

- [OMNotebook で RC と熱容量を動かす](omnotebook.md)
- [marimo のノートブック](marimo.md)
- [ソルバーの掘り下げ資料](../../deep-dive/solvers/index.md)（Euler を超える方法）

## 出典

- 確認日: 2026-12-17。
- [873] [IJulia.jl の README](https://raw.githubusercontent.com/JuliaLang/IJulia.jl/master/README.md)（確認日 2026-12-17。kernelspec、Conda.jl による Jupyter の導入。本文を取得）
- [874] [GitHub API: JuliaLang/IJulia.jl の最新の release](https://api.github.com/repos/JuliaLang/IJulia.jl/releases/latest)（確認日 2026-12-17。v1.34.5、2026-12-03。本文を取得）
- [875] [IJulia のインストール（マニュアル）](https://ijulia.org/stable/manual/installation/)（確認日 2026-12-17。`JUPYTER_DATA_DIR`、`ENV["JUPYTER"]`、`--project=@.`。本文を取得）
- [876] [nbformat: The Notebook file format](https://nbformat.readthedocs.io/en/latest/format_description.html)（確認日 2026-12-17。`execution_count`、4.5 のセルの `id`。本文を取得）
- [877] [nbclient: Executing notebooks](https://nbclient.readthedocs.io/en/latest/client.html)（確認日 2026-12-17。ノートをコードから実行するライブラリ。目次と見出しを確認、API の細部は読んでいない。一部）
- [878] [jupyter_client: Kernel specs](https://jupyter-client.readthedocs.io/en/latest/kernels.html)（確認日 2026-12-17。`kernel.json`、`argv`、`JUPYTER_PATH`。本文を取得）
- [879] [Pkg.jl: Project.toml and Manifest.toml](https://pkgdocs.julialang.org/v1/toml-files/)（確認日 2026-12-17。Manifest は同じ環境を作り直す記録。本文を取得）
- [880] [Pkg.jl: Working with Environments](https://pkgdocs.julialang.org/v1/environments/)（確認日 2026-12-17。`instantiate`。本文を取得）
- [885] [IJulia.jl v1.34.5 の `deps/build.jl`](https://raw.githubusercontent.com/JuliaLang/IJulia.jl/v1.34.5/deps/build.jl)（確認日 2026-12-17。`JUPYTER` の扱い、kernelspec の導入。本文を取得し、手元の depot の同じファイルと一致を確かめた）
- [881] [GitHub API: JuliaLang/IJulia.jl](https://api.github.com/repos/JuliaLang/IJulia.jl)（確認日 2026-12-17。`license.spdx_id: MIT`、`archived: false`。本文を取得）
- 手元の測定: `notebook_check.py jupyter`（6.4 秒）、空の depot への `Pkg.add`（5 分 41 秒）と `Pkg.instantiate`（4 分 20 秒、再測定 5 分 22 秒）、`OrdinaryDiffEqTsit5` の追加（2 分 42 秒）、`notebook` 7.7.0 の導入（90 パッケージ、194 MB。S168 の再測定は 90 パッケージで、`.venv-jupyter` 全体が 203 MB）。
- 【未確認】ブラウザの画面（Jupyter Notebook・JupyterLab）でノートを開いて操作したときの見え方。GitHub の runner での導入時間。
