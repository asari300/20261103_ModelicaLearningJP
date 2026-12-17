# ADR-0010 Notebook での学習は、章の外の付録 A に置く（OMNotebook・Jupyter（Julia）・marimo）

- 状態: Accepted（2026-12-17、S162。所有者の判断「依存を足す」を受けた）

## 背景

所有者は 2026-12-16 に「Notebook での学習は付録や発展に置く（OMNotebook、marimo、Jupyter（Julia））」と指示した。S121 の調査（`doc/research/browser-notebook-2026-12-16.md`）は、36 章を変えない付録 A「Notebook で学ぶ」を勧め、新しい依存を入れるかどうかを所有者の判断待ちにしていた。2026-12-17 に所有者が「依存を足す」と判断した。marimo はすでに 49 本ある（S162 の時点。S166・S167 で 62 本になった。`src/marimo/`、`requirements-marimo.txt`、CI の `marimo` ジョブ）。残りの OMNotebook と Jupyter（Julia）を足す。

## 決定

1. **置き場は `book/appendix/notebooks/`**（章の外。入口 `index.md`、`omnotebook.md`、`jupyter.md`、`marimo.md` の 4 ページ。各 2500〜4000 字、敬体、掘り下げ資料の型に準ずる）。36 章の番号・字数の上限・章の型の検査（`tests/test_book_shape.py`）・スライドの対象に入らない（`book/deep-dive/`・`book/start/` の前例）。
2. **サイトに載せる**。`site/src/content.config.ts` に `appendix` のコレクションを足し、`/appendix/notebooks/…` に出す（ページ 1 つ `site/src/pages/appendix/[...slug].astro` と、`book-links.mjs` の規則 1 つ。`tests/test_site_build.py` に 1 件）。正本は Markdown のまま。
3. **コードの置き場**: `src/Jupyter/`（`Project.toml`・`Manifest.toml`・`.ipynb` 2 本）、`src/OMNotebook/rc_heat.onb`、`requirements-jupyter.txt`（Python 3.12 の `.venv-jupyter` 用。既存の requirements は変えない）、`scripts/notebook_check.py`。題材は RC（05 章）と熱容量（08 章）で、数字は `data/` の CSV と章の記録と照合する。
4. **足した依存は最小**。Julia は IJulia 1.34.5 だけ（Julia 1.13.2 は `mise.toml` の版。標準ライブラリだけで書く。Manifest は 48 項、空の depot で 186 MB、入れる時間 5 分 41 秒。事前コンパイルのタスク 1 の手元の測定）。Python は nbclient 0.11.0 ほか 17 パッケージを `==` で固定（13 MB）。`OrdinaryDiffEqTsit5` は足さない（測った費用は +112 MB・+68 項・+2 分 42 秒で、2 本の題材に必要がない）。Pluto・OMJulia・ModelingToolkit・OMPython・JupyterLab・notebook の画面は足さない。画面は読み手が入れる（`notebook` 7.7.0 は 90 パッケージ・194 MB と測った）。
5. **`.ipynb` は出力を消してコミットする**。出力には絶対パス・時刻・版が入りうる（公開リポジトリでは漏れ）うえ、差分が大きくなる。core の試験が、出力が空・`execution_count` が null・ホームの絶対パスを含まないことを見る。`.onb` も `Output` を空でコミットする。
6. **検査を 2 つに分ける**。(a) core（`tests/test_notebook_appendix.py`。依存なし）: ページの形と出典、`.ipynb` の形、metadata の照合値（`mljp.expect`）が CSV・章の本文と一致すること、Julia の環境と mise の版の一致、Python の固定、`.onb` の形と `model` の文が `package.mo` と一致すること。(b) 実行（`scripts/notebook_check.py`。手元だけ）: Julia のカーネルで全セルを実行して `CHECK` 行を照合し、`.onb` の入力セルを `omc --interactive=zmq` に送って値を照合する。
7. **CI にはジョブを足さない（既定。所有者の判断待ち）**。条件は「入れる時間が 5 分以内、取得が版固定でキャッシュできる」だった。Manifest のとおりに `Pkg.instantiate` で空の depot へ入れる時間は 4 分 20 秒（事前コンパイルのタスク 1、手元。`Pkg.add` で作る初回は 5 分 41 秒）で、版は Manifest で固定でき、depot は `actions/cache` の鍵に `Manifest.toml` の hash を使える。S168 の再測定は 5 分 22 秒（同じ手元、レジストリの取得を含む）で、5 分に収まるかは測るたびに変わる。runner での時間は未測定。それでも足さなかったのは、ジョブ 15 → 16 の波及が、本文の字数の上限がある 01・02 章と演習 02、図解 `ch02-environment-split`（Excalidraw の SVG の作り直しは外部の取得が要る）、marimo のノート（ch02）、`tests/test_ch02_environment.py`・`src/Python/examples/env_inventory.py`、CLAUDE.md 3 節、README、`slides/` の再生成に及び、この付録の範囲（章に触らない）を超えるため。足すときの形は 解説書の「次回」に書いた。`.github/workflows/ci.yml` は変えない。
8. **区分を分ける**。OMNotebook の GUI でのセルの評価は未実行。確かめたのは、画面を出さない起動（15 秒）と、同じセルの文を omc の対話 API に送った値である。

## 結果

- S168 の監査で、`.onb` の形を OMNotebook のパーサの規則に合わせた（直下の `GroupCell` は 1 つ、入力セルは `GraphCell`）。S162 の `.onb` は直下に `GroupCell` が 3 つあり、最初の 1 つしか読まれないはずだった。
- 付録は 4 ページ、`src/Jupyter` のノート 2 本（照合 25 項目）、`.onb` 1 本（入力セル 10、照合 4）。
- 実行の検査は手元で全体 6.4 秒（Julia のカーネル 2 本）と 2.3 秒（omc）。CI では回らないので、腐ったときは core の静的な試験（記録との一致、`model` の文の一致）が先に落ちる。実行の腐りは、手元で `notebook_check.py` を回さないと見つからない。
- 弱点: IJulia が Conda.jl で Jupyter を入れるのは `IJulia.notebook()` を呼んだとき（S168 が IJulia 1.34.5 の `deps/build.jl` と手元の `Pkg.build` で訂正。`Pkg.add`・`Pkg.instantiate` では入れない）。`JUPYTER` を決めるのは、あとで `notebook()` を呼んでも Conda に流れないための備えで、手順に書いた。画面（JupyterLab・notebook）と GUI の OMNotebook は検査していない。
- 所有者の判断待ち（既定つき）: (1) `jupyter` ジョブを CI に足すか（既定: 足さない）、(2) `OrdinaryDiffEqTsit5` を足して「実務の道具」の節を書くか（既定: 足さない）、(3) 画面の `notebook` を固定するか（既定: 固定しない）。
