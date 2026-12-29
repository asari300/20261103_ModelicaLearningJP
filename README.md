# ModelicaLearningJP

[![ci](https://github.com/asari300/20261103_ModelicaLearningJP/actions/workflows/ci.yml/badge.svg)](https://github.com/asari300/20261103_ModelicaLearningJP/actions/workflows/ci.yml)

建築設備・熱流体・冷凍空調を主軸に、ModelicaからFMI/SSP、Python/Rust、連成計算と制御まで学ぶ日本語教材。**新規再作成であり、過去のファイル・コミットを復元したものではない。** 論理名はModelicaLearningJP、GitHub名は `20261103_ModelicaLearningJP`。

**English summary.** A Japanese-language course on Modelica, FMI/SSP, co-simulation and control for building services, thermo-fluids and refrigeration/air-conditioning. The repository holds 36 chapters (`book/`), 489 generated HTML slides (`slides/`), exercises, and small runnable examples in Python, Rust, C, Modelica, OpenFOAM and five more languages under `src/<language>/`. Outside the chapters it also holds four deep-dive reference sets (35 pages on ODE/DAE solvers, 40 on optimization, sweeps and identification, 39 on the physics of building HVAC equipment; the last one was audited page by page, and its omc results were run locally on 1.28.0-dev.beta.2 and not on the 1.27.2 that CI pins; and 28 on the Modelica language and tools, whose omc results are also from 1.28.0-dev.beta.2), a browser entry page, an appendix on notebooks (OMNotebook, Jupyter with Julia, marimo), 86 marimo notebooks, and a static Astro site built from the Markdown (not published). Checks run in GitHub Actions (15 jobs). Real tools were run only where this README says so: the FMI 2 reference FMU, an OpenFOAM Foundation 12 solid slab, a preCICE coupling (also an OpenFOAM v2606 slab coupled to a thermal FMU through the preCICE OpenFOAM adapter, built from source) OpenModelica 1.27.2 (the 8 Modelica models, a Modelica-generated FMU, and the Modelica Buildings library example SimpleHouse, v12.1.0) and the Rumoca compiler CLI (v0.10.4, a small model checked against its analytic solution) run in CI; no real equipment, real ESP32 board or real BACnet/KNX/Modbus device is involved, and communication examples are loopback only. It is **not** a system that can be connected to real building equipment. The repository is licensed under Apache-2.0 (see `LICENSE`; the owner decided this on 2026-11-08); third-party files keep their own licenses (see `THIRD_PARTY_NOTICES.md`, ADR-0005).

> 日本語36章・生成済みHTML・演習・実装例を直接閲覧できます。ローカルで検証した範囲と、依存不足・未実装の範囲は下の「検証済みの範囲」と [STATUS](doc/reports/STATUS.md) / [検証報告](doc/reports/validation.md) に分けて記載しています。**実設備に接続できる完成システムではありません。** Modelica/CFDの実行結果をPythonやモックの成功で代用しません。

## 直接読む

- [日本語36章の目次](book/index.md)（章の外の入口も、ここから読める）
- 章の外: [ソルバーの掘り下げ資料](book/deep-dive/solvers/index.md)（35ページ）・[最適化・スイープ・同定の掘り下げ資料](book/deep-dive/optimization/index.md)（40ページ）・[インストール無しで動かす入口](book/start/browser.md)・[付録 A Notebook で学ぶ](book/appendix/notebooks/index.md)（4ページ）。型は [掘り下げ資料とは](book/deep-dive/README.md)
- 掘り下げ資料は全部で 4 つ（4 つ目は次の項目。計画の 28 ページをすべて書いた）。3 つ目の [熱流体・設備の物理の掘り下げ資料](book/deep-dive/hvac/index.md)（39 ページ。L1 9・L2 18・L3 12。S215 の骨格から S243 までで、計画の 39 ページをすべて書いた。[ADR-0011](doc/adr/0011-hvac-deep-dive-series.md)）。確かめる問い 16 本（117 問）。監査は 9 回で確認済みの指摘 191 件（書き手と別のワーカーが、失敗する試験か再計算で再現してから直した。未対応は 1 件）。omc の結果は手元の 1.28.0-dev.beta.2 で、教材と CI が固定する 1.27.2 では未実行
- 掘り下げ資料の 4 つ目: [Modelica 言語と道具の掘り下げ資料](book/deep-dive/language/index.md)（計画 28 ページ、書いたページ 28。L1 7・L2 13・L3 8。S248 の骨格のあと、S249 で L1-1「配列と for 方程式」、S255 で L1-2「record・enumeration・型の別名」と L2-1「配列の規則と条件付き宣言」を書き、omc のセルを持つノート `dd_language_arrays.py` に節を足した。S256 で L1-5 と L2-8 を書き、S257 で L2-3「名前の解決と import」と L2-4「inner・outer と置換の落とし穴」を書き、ノート `dd_language_names.py` を足した。S260 で L1-3「離散事象の書き方」と L2-7「不連続の滑らかな置き換え」（ノート `dd_language_events.py`）を書いた。S263 で L2-2「関数の規則」を書き、`dd_language_arrays.py` に節を足した。S266 で L1-4「annotation の読み方」と L2-5「単位と displayUnit」（ノート `dd_language_units.py`）を書いた。S270 で L2-9「初期化の失敗を読む」と L3-2「診断のフラグと版ごとの文面」を書き、ノート `dd_language_diag.py` に節を足した（新しい 5 モデルは 1.27.2 で未実行）。S272 で L3-1「状態機械」（`when`・`StateGraph`・仕様 17 章を同じサーモスタットで書き比べる。ノート `dd_language_events.py` に節）を書いた。S273 で L3-4「Documentation 注釈」を書き、`dd_language_units.py` に節を足した（新しい 3 モデルは 1.27.2 で未実行）。S275 で L1-6「linearize と状態空間の入口」・L2-10「極・固有値・伝達関数」（omc の `linearize` の A・B・C・D と手計算の照合、極と伝達関数と標準ライブラリだけのステップ応答。ノート `dd_language_analysis.py`）と、S280 で L1-7「結果ファイルの読み方と作図」（csv と MATv4 の `.mat` を標準ライブラリだけで読む）と L2-11「時系列を入力にする」（`CombiTimeTable` の補間・外挿・ファイル）を書き、ノート `dd_language_data.py` を足した（モデルと `.mat` の読み手は 1.27.2 で未実行）。S282 で L3-5「ライブラリの規約」・L3-7「OMEdit の使い方」（読むだけのページ。MSL 4.1.0 の写しを数えた記録と、手引き 1.27 を読んだ記録。GUI も omc も動かしていない。ノート `dd_language_tools.py`）を書いた。S285 で L3-3「外部関数」（`Include` に C を書く形・引数と配列の対応・ExternalObject・壊した 3 つの止まる段。手元の omc で実行。CI の 1.27.2 は S288 で run 52575472434 を読み、7 モデルとも動いた。ノートは `dd_language_data.py` に節を足した）を書いた。S286 で L3-8「Blocks と Complex の部品選び」（`Hysteresis`・`OnOffController`・`Limiter`・`Complex` を式で書いた形と比べた。ノート `dd_language_events.py` に節を足した）を書いた。S288 で L2-6「媒体の構造と選び方」（`Medium` の中身と、物性一定の水・表の不圧縮液・理想気体・IF97 の水を同じ加熱で読み比べた。ノート `dd_language_names.py` に節を足した。手元の omc で実行、1.27.2 は未実行）を書いた。S291 で L2-13「性能の測り方」（`simulate` の 7 つの時間・壁の大きさ・書き方・許容・出力・C の旗ごとの時間と、プロファイラの読み方。手元の omc 1.28.0-dev.beta.2 で 34 回測り、1.27.2 では未実行。ノート `dd_language_tools.py` に節を足した）を書き、28 ページがそろった。[ADR-0013](doc/adr/0013-language-deep-dive-series.md)、状態は「採用（既定で進めた。所有者の確認待ち）」）
- 確かめる問い（解答つき）: ソルバーの掘り下げ資料の [L1](book/deep-dive/solvers/exercises/l1.md)・[L2](book/deep-dive/solvers/exercises/l2.md)・[L3](book/deep-dive/solvers/exercises/l3.md)。最適化・スイープ・同定の資料にも同じ形の問い: [L1](book/deep-dive/optimization/exercises/l1.md)・[L2](book/deep-dive/optimization/exercises/l2.md)・[L3](book/deep-dive/optimization/exercises/l3.md)。熱流体・設備の物理の資料の問いは [入口](book/deep-dive/hvac/index.md)の表から 16 本に降りる
- [HTMLスライド入口](slides/index.html)
- [ライブラリ比較表](catalog/libraries.md) / [機械可読カタログ](catalog/libraries.json) / [互換性の注意](catalog/compatibility.md)
- [用語集](book/glossary.md) / [一次情報](book/references.md)
- [引き継ぎ](HANDOFF.md) / [全ファイル案内](FILES.md) / [計画と進捗](doc/plan/rebuild.md) / [設計判断（ADR）](doc/adr/) / [貢献方法](CONTRIBUTING.md) / [過去のVM移行手順](doc/setup/hostinger.md)

GitHubのファイル画面でMarkdownとコードを直接閲覧できる。HTMLはダウンロードしたファイルをブラウザで開くか、下記のローカルサーバで表示する。GitHubの通常のHTMLファイル画面はスライド実行環境ではない。ZIPは必須ではない。

## リポジトリの構成

[ADR-0001](doc/adr/0001-directory-layout.md) の構成（同じ所有者の GlobeMode に合わせた）。実際の中身は [FILES.md](FILES.md)。

| 場所 | 中身 |
| --- | --- |
| `book/` | 教材の本文。`chapters/`（36章）、`exercises/`（演習と解答）、`glossary.md`、`references.md`。章の外に、`deep-dive/{solvers,optimization}/`（掘り下げ資料。35 ページと 40 ページ、型は `deep-dive/README.md`、S123・S127）と、3 つ目の `deep-dive/hvac/`（熱流体・設備の物理。39 ページ、S215〜S243）、4 つ目の `deep-dive/language/`（Modelica 言語と道具。28 ページ、S248〜S291）、`start/browser.md`（インストール無しで RC を動かす入口、S126）、`appendix/notebooks/`（付録 A: OMNotebook・Jupyter（Julia）・marimo、4 ページ、S162） |
| `site/` | `book/` の Markdown を直接読む Astro の静的サイト（S120）。正本は `book/` で、章の文章は写さない。`site/dist` は生成物 |
| `cards/` | 章ごとの復習カード（`cards/<章>.yaml`。穴埋めと 4 択）。根拠は `cards/evidence/<章>.json` に見出しと原文の抜き書きで持ち、章が直ると `tests/test_cards.py` が落ちて見直しに気づける（S268） |
| `slides/` | `scripts/build_slides.py` が `book/chapters/` から生成する章別HTML（489枚）と共通CSS/JS/Mermaid。手で直さない |
| `src/<言語>/` | コード。`Python/{examples,controls,openfoam,ssp,precice}`、`Rust/{fmi-feedthrough,esp32-modbus}`、`C/{thermal-fmu,thermal-fmu-nif}`、`Modelica/`、`OpenFOAM/{solid-slab,fixtures}`、`{Julia,Zig,Go,Elixir,Gleam}/`（RCオイラーの例と、5言語から熱FMUを呼ぶ例。Elixir・Gleam は C の NIF 経由）、`Jupyter/`（Julia の `.ipynb` 2 本）、`OMNotebook/`（`.onb` 1 本）、`marimo/`（章のノート 36 本と掘り下げ資料のノート 50 本、合わせて 86 本） |
| `catalog/` `data/` `tests/` | ライブラリカタログ、合成データ（CSV/SVG）、試験（`tests/validation_groups.json` で群に分類） |
| `scripts/` `handoff/` | 生成・検証・引き継ぎのスクリプトと、移行用のmanifest。`marimo_browser_check.py`（marimo のノートをブラウザで動かす）と `notebook_check.py`（Jupyter・OMNotebook の検査）は手元だけで、CI では回さない |
| `requirements-*.txt` | 任意の群の固定依存。`-fmi`（FMI・SSP）、`-browser`（スライドの UI）、`-marimo`、`-jupyter`（付録 A、Python 3.12 の `.venv-jupyter`）、`-optlibs`（最適化の L3-6 の Python ライブラリ。使い捨ての venv に入れる。mise・CI・試験は使わない）。core は `scripts/requirements-slides.txt`、通信は `src/Python/controls/requirements-protocols.txt` |
| `doc/` | 開発文書。`plan/`（計画と進捗）、`adr/`（設計判断）、`sessions/`（セッションごとのスライドと解説書）、`audit/`（監査報告。2026-12-17 の掘り下げ資料・付録の 5 本を含む）、`research/`、`reports/`（検証報告。日付つきは当時の記録。上流へ知らせる候補は `2026-12-17-upstream-candidates.md`）、`setup/` |
| `log/` | `work/`（作業記録、1セッション1枚）、`sessions/`、`review/` |
| `.claude/` `.github/` `mise.toml` | エージェント用のスキルとフック、CI、道具の版（`mise.lock`） |

## 始め方

道具の版は `mise.toml`（`mise.lock` で固定、[ADR-0003](doc/adr/0003-toolchain-and-ci.md)）。リポジトリの根で実行する。

```sh
mise trust && mise install --locked   # uv・Rust・Julia・Zig・Go・BEAM（Erlang・Elixir・Gleam）・Node の 9 つ（mise.toml）。要るものだけ入れてもよい
mise run setup                        # core の .venv（markdown-it-py など固定の依存）
mise run check                        # core の試験・リポジトリの静的検査・伏せ字の規則（CI の `core` の 4 step のうち 3。残りは `docs:check`）
```

| タスク | 内容 |
| --- | --- |
| `mise run check` | core の全試験（件数は出力の `CORE: PASS=` を見る。2026-11-19 の S044・S045 の統合時は122件、2026-11-26 の S048 は124件・S049 は137件）、`validate_repository.py`、伏せ字の規則 |
| `mise run lang:test` | 5言語の例を `data/basics/basics.csv` と、5言語から呼ぶ熱FMU（Elixir・Gleam は NIF）を解析解と照合 |
| `mise run rust:test` | `esp32-modbus` のホスト試験とESP32-C3(`riscv32imc`)のno_stdビルド、`fmi-feedthrough` のモック試験 |
| `mise run fmi:test` | 参照FMUの取得、FMI・SSPの群、Rustの実FMU試験（初回はFMPyなどを入れる） |
| `mise run docs:check` | セッションのスライドとリンクの検査、Playwrightでの表示 |
| `mise run browser:test` | スライドの UI の試験（Chromium、Python 3.12 の `.venv-browser`。CI の `browser` ジョブと同じ） |
| `mise run marimo:check` | `src/marimo` のノートブックを `marimo check` にかけ、スクリプトとして実行する（Python 3.12 の `.venv-marimo`。CI の `marimo` ジョブと同じ。omc は動かさない） |
| `mise run site:build` / `site:check` | `site/`（Astro の静的サイト）を `npm ci` で入れて `site/dist` に作り（`site:build`）、36章・掘り下げ資料・付録・入口のページ・H1・内部リンク・外部の読み込み 0 を検査する（`site:check`。CI の `site` ジョブと同じ。公開はしない。S120） |
| `mise run explainers:build` | `book/figures/explainers/*.src.html` を Node のレンダラで `*.html` に作り直す。外部への通信なし |
| `mise run explainers:check` | 図解を作り直して描画を検査し（Chromium、playwright-core）、コミット済みの HTML とバイト照合する。手元だけで CI には無い |
| `mise run explainers:excalidraw` | `*.excalidraw` を SVG に書き出す（`.venv-browser` の Playwright。手元の作業時だけ esm.sh へ通信する） |

mise を使わないときは `sh scripts/setup.sh` の後に `PYTHON=.venv/bin/python sh scripts/validate_all.sh`。Python例だけ試すなら標準ライブラリで足りる。

```sh
python3 src/Python/examples/basics.py
python3 -m http.server 8000 --bind 127.0.0.1   # http://127.0.0.1:8000/slides/index.html
```

`basics.py` はPython標準ライブラリだけでRC回路のEuler解と解析解を比較し、`data/basics/basics.csv` と `basics.svg` を生成する。これはModelicaシミュレータの実行ではない。初期設定では最大電圧誤差約0.00371 Vとなる。作業の進め方（worktree、`/start-session`、`/finish-session`）は [CLAUDE.md](CLAUDE.md) と [HANDOFF.md](HANDOFF.md)。

### HTMLの利用範囲

生成済みHTML、CSS、JS、Mermaidはローカルファイルを使用する。本文・ページ移動・図はネット接続を必要としない。`file://` のクリップボードAPIはブラウザの許可に依存するため、コピー不可時は表示される選択範囲をCtrl+C/⌘Cでコピーする。HTTP配信ではlocalhostなどのセキュアコンテキストを推奨する。印刷はブラウザの印刷機能で全ページを対象にする。

## CI（GitHub Actions）

`.github/workflows/ci.yml`。`main` への push と手動実行で回る（PRは使わない）。15ジョブ（S053 で `marimo` を、S107 で `ibpsa-aixlib` を、S120 で `site` を足した。`site` を足す前の 14ジョブすべて成功を確かめた最新の run は 48414584544（main 99fec15、S116 のマージ、2026-12-09 21:55 UTC。`ibpsa-aixlib` は IBPSA・AixLib・Chemical・PowerSystems の例を実行して成功）で、最初の 14/14 成功は run 47007480352（main f9d8fc2、S107 のマージ、2026-12-03。IBPSA・AixLib の例）。その後の run 48416949005（main 69c378a、S117 のマージ、2026-12-09 22:08 UTC 開始）は、`precice` ジョブが開始されず（1〜6 回目の試行。step なし、3 s 前後で failure）、ほかの 13 ジョブは成功した。7 回目の 2026-12-16 は `precice` が始まり、download-artifact で `modelica-fmus` が見つからず失敗した（期限切れかは【未確認】）。この run の `ibpsa-aixlib` は 1 分 25 秒で、IBPSA 343 式、AixLib 816、Chemical 264、PowerSystems 208、OMChemSim 347、VirtualFCS 253 の各例の検査（`equations_variables`）と物理の照合がすべて通った）。以下の 13ジョブの記録は S107 の前のもの。13ジョブすべて成功を確かめた最新の run は 46907461132（main e217ff0、S083 のマージ、2026-12-02。13/13 成功）で、その前は run 46904892717（main 09010c1、S082 のマージ、13/13 成功）。12ジョブのときに全ジョブ成功を確かめた最後の run は 44459563568（main e3d7e9e、S045 のマージ、2026-11-19。1 回目の試行で 12ジョブすべて成功。この run では `openfoam` と `precice` で 1 回目の取得が時間切れになり、S043 の apt のミラーの切り替えが実際に動いて 2 回目で通った）。その前の run 44458511976（main 222c1d4、S044 のマージ）も 1 回目の試行で 12ジョブすべて成功した。同じ日の先の 4 回の run は、取得に関わる止まりで全ジョブ成功にならなかった: 44449999172（S030、10ジョブ成功、`openfoam` と `precice` がインストールで止まり取り消し）、44451724135（S031〜S037、11ジョブ成功、`precice` が apt の取得の停止で cancelled）、44454478529（S041、11ジョブ成功、`openfoam` が遅い Ubuntu のミラーで時間切れ）、44457222808（S042・S043、2 回の試行とも 11ジョブ成功、`precice-openfoam` が `dl.openfoam.com` のスクリプトの取得で HTML を受け取り（`curl -f` は成功。HTTP の状態はログに出ない）failure。原因【未確認】）。確かめられていないこと: S044 の取り直し・HTML の診断の出力（HTML が返らなかった）。S043 のミラーの切り替えは run 44459563568 で動いた（run 44458511976 では速いミラーでやり直しが起きなかった）。その前の全ジョブ成功は run 42474954787（main、S029、2026-11-08）。その前の確認は run 42466555449（feature/s025、12ジョブすべて成功、2026-11-08。1 回目の試行は github.com の 504 で fmi と precice が落ち、`gh run rerun --failed` の 2 回目で全成功）。それまでの10ジョブは run 42465100400（feature/s020）、9ジョブは run 42462334376（feature/s021）、8ジョブは run 42459071712（feature/s012）、7ジョブは run 42458773915（main a7f5f05）。

| ジョブ | 内容 |
| --- | --- |
| `core` | `scripts/setup.sh`、伏せ字の規則、core の試験、`validate_repository.py`、セッションのスライドとリンク。`timeout-minutes` は 30（S169。実行時間が 2.9 分から 9.3 分に伸びたため） |
| `lang` | Julia・Zig・Go・Elixir・Gleam の例を `basics.csv` と照合し、5言語から C 製の熱FMUを呼ぶ（Elixir・Gleam は C の NIF、BEAM は `erlef/setup-beam`） |
| `rust` | `esp32-modbus` の試験と no_std ビルド、`fmi-feedthrough` のモック試験と実FMUの試験（参照FMUは版とSHA-256を固定して取得） |
| `fmi` | FMI群（公式Feedthrough FMU、`cc` で作る熱FMU、PID閉ループ）とSSP群（参照FMU、公式XSD） |
| `protocols` | BACnet（BACpypes3）とKNX（XKNX）の127.0.0.1限定UDP loopback。Python 3.12 |
| `precice` | libprecice 3.4.1（公式deb、SHA-256固定）で、熱FMUとヒーターを連成して解析値と比べる。Room を C 製と、`openmodelica` ジョブが作る Modelica 由来の FMU（既定・CVODE）の 3 通りで回す（S018） |
| `precice-openfoam` | OpenFOAM v2606（ESI、openfoam.com の apt）に preCICE の OpenFOAM adapter v1.4.0 をソースからビルドし、固体スラブ（`laplacianFoam`）と熱FMUを連成して、収支・独立モデルと比べる（S020、`src/OpenFOAM/precice-slab/`） |
| `openfoam` | OpenFOAM Foundation 12（`openfoam12=20250206`）で `solid-slab` を解き、解析解と独立の1次元モデルと比べる。`run_field.py` でCFDと0Dの連成を回し、格子と刻みの収束を見る（S015） |
| `openmodelica` | OpenModelica 1.27.2（公式apt）で8モデルを `checkModel`・`simulate` し、解析解・方程式版と比べる。`ThermalPlant` から CS FMU を作り FMPy で動かす（`src/Modelica/verify.mos`） |
| `buildings` | 外部ライブラリ Buildings v12.1.0（commit を固定。`uses` は MSL 4.0.0 で、読み込まれるのは 4.1.0）の `Buildings.Examples.SimpleHouse` を OpenModelica 1.27.2 で検査・1 日実行し、室温の範囲・暖房のヒステリシス・壁のエネルギー収支などを確かめる（S025、`src/Modelica/external/`） |
| `ibpsa-aixlib` | IBPSA（commit 7d578c0）の `Fluid.FixedResistances.Examples.PlugFlowPipe`（1000 s、輸送遅れが rho A L / m_flow と 2 s 以内で一致）と AixLib v3.0.1 の `ThermalZones.ReducedOrder.Examples.SimpleRoomOneElement`（1 年、部屋のエネルギー収支）を OpenModelica 1.27.2 で検査・実行し、物理として言えることを確かめる（S107、`src/Modelica/external/`）。同じジョブが Chemical v2.0.0 の `Examples.HeatingOfWater`、PowerSystems v2.0.0 の `Examples.Introductory.Units`（S111）、OMChemSim（`master` の commit 2645129）の `Simulator.Examples.Heater.HeaterSimulation`、VirtualFCS v3.0.1 の `Examples.ElectrochemicalComponents.CycleBatteryCell`（S117）も回す。IBPSA・AixLib は run 47007480352、Chemical・PowerSystems は run 48304977822（どちらも 14/14 成功）、6 例とも run 48416949005 のジョブで成功。ClaRa は手元だけで CI には無い（TILMedia のバイナリの扱いが所有者の判断待ち） |
| `rumoca` | Rumoca v0.10.4 の CLI（Linux x86_64、SHA-256 固定）で `Decay.mo` を solve IR にして解き、解析解と比べる（S025、`src/Modelica/rumoca/`） |
| `browser` | スライドの UI（`tests/browser_ui.py`、Playwright 1.64.1 の Chromium、Noto CJK）。移動・目次・コピー代替・印刷・図の寸法・Mermaid の構文 |
| `marimo` | `src/marimo/` の章のノート 36 本と掘り下げ資料のノート 50 本（合わせて 86 本）を `marimo check` にかけ、スクリプトとして実行する（S053。omc は動かさない。ブラウザで部品を動かす確認は手元だけ）。`openmodelica` ジョブの最後の step が、同じノートブックの omc のセルを動かして記録した値と照合する |
| `site` | `site/`（Astro）を `npm ci` で入れて `book/` の Markdown から静的サイトを作り、36章・掘り下げ資料・付録・入口のページ・H1・内部リンク切れ 0・外部の読み込み 0・絶対パスなしを検査する（S120。Node は `mise.toml` の版。公開・deploy・artifact はしない） |

ブラウザの試験（Playwright、8件。`tests/browser_ui.py` の `def test_` を 2026-12-23 に数えた。S021 は 7件）は `browser` ジョブ（S021）。

## 検証済みの範囲

区分は**実行した**（手元またはCIで実際に動かした。実FMU・実CFD・実連成ライブラリを含む）、**合成fixture**（人工データで検査）、**loopback**（自分の機械の中だけの通信）、**未実行**。出典は作業記録 `log/work/`、計画 [doc/plan/rebuild.md](doc/plan/rebuild.md)、CIのrun ID。数字は2026-11-08のもの。

| 区分 | 対象 | 結果と出典 |
| --- | --- | --- |
| 実行した | core の試験 | S013 の時点で48件合格・FAIL 0・SKIP 0（`mise run check`）。その後の S014〜S029 で増え、2026-11-19（S044・S045 の統合時）の `mise run check` は core 122件合格・FAIL 0・SKIP 0（S043 の統合時は118件、S041 の統合時は113件、S034 開始時は収集で90件。S032〜S043 が試験を足した。現在の件数は `mise run check` の出力を見る）。FMI 9・SSP 5・protocols 8 と Rust・lang は main a7f5f05 のマージ後に親が手元で確認（S005 作業記録の前後表も参照） |
| 実行した（CI） | 12ジョブ | run 42466555449（feature/s025）で、2 回目の試行（`gh run rerun --failed`。1 回目は github.com の 504 で fmi と precice が落ちた）にすべて成功。それまでの 10ジョブは run 42465100400、9ジョブは run 42462334376、8ジョブは run 42459071712、7ジョブは run 42458773915（main a7f5f05）も全成功 |
| 実行した（CI） | 外部 Modelica ライブラリ Buildings v12.1.0 の `Buildings.Examples.SimpleHouse`（OpenModelica 1.27.2、S025） | run 42466555449: checkModel 成功。室温 19.84〜22.00 ℃（外気 −12.3〜−1.1 ℃）、暖房は 20〜22 ℃のヒステリシスどおり、壁の C ΔT 1.403e7 J とポートの熱流の積分 1.405e7 J が一致、放熱器 5.10e7 J と加熱器 5.17e7 J。実行時間は run 42465933711（S025 の最初の run で、物理の検査は落ちたが omc の step は成功）で 12 秒（`time` の real 12.12 s、コンパイル 3.4 s、積分 0.12 s）。run 42466555449 の real は 16.3 s、6 つの run の real は 11.7〜21.6 s。1 日だけで、実建物の性能や付属の参照結果との比較ではない |
| 実行した（CI） | Rumoca v0.10.4 の CLI で `Decay.mo`（S025） | run 42466555449: solve IR は状態 1・パラメータ 1、解析解 exp(−0.1 t) との最大差 1.9e-7（既定の許容差）。ソースからのビルド、大きなライブラリ（MSL）は未実行 |
| 実行した（CI） | preCICE の OpenFOAM adapter（v1.4.0、ESI の OpenFOAM v2606）で、固体スラブと熱FMUを連成（S020） | run 42463173336: 2000窓を完走、室温 308.944657 K（定常値 309.197619 K の 0.25 K 手前）。独立した1次元の連成モデルとの差は室温 9.9e-12 K・固体 5.1e-10 K、固体のエネルギー収支のずれは 4.8e-11（相対）。adapter は Foundation 12 の apt では、ビルドに要るヘッダが無くて止まる（run 42463390822、ADR-0004）。複数面の並び順は未確認 |
| 実行した（CI） | 公式 Feedthrough FMU（FMI 2 CS）を Python（FMPy）と Rust（FFI）で | Rust の実FMU試験が `t=1 output=2`（S009、`rust` ジョブ）。FMI 9・SSP 5（参照FMUと構造の検査。公式XSDの検証は別コマンド `build_ssp.py --validate --xsd`） |
| 実行した | `cc` で作るC製1R1C熱FMU＋PID閉ループ | FMPyのvalidateで問題なし、開ループは解析解と一致、閉ループ3600 sで 293.051902 K / 354647.194924 J（[STATUS](doc/reports/STATUS.md)）。OpenModelica生成FMUではない |
| 実行した（CI） | preCICE の連成（熱FMUを `fmiprecice`、比例ヒーターを `pyprecice`、serial-explicit） | run 42457940336: 362行、T_end 297.316666667 K、解析的な定常値との差 5.68e-14 K。Modelica 由来の FMU（既定のオイラー版と CVODE 版）を Room にしても同じく 5.68e-14 K（S018、run 42461793763。TEnv は設定で 293.15 K を明示）。手元には preCICE を入れていない |
| 実行した（CI） | OpenFOAM Foundation 12 の `solid-slab`（実CFD） | run 42458286935: 100 s で解析解（級数）との差 0.1124 K、1次元モデルとの差 4.9e-4 K、定常で 0.001 K |
| 実行した（CI） | `solid-slab` の格子と刻みの収束（S015） | run 42460522590（feature ブランチ）: 刻み 0.0125 s で 20/40/80 セルの解析解との差 0.098342/0.024771/0.0063351 K、比 3.970・3.910（2次の4）。40セルで刻み 1→0.125 s、解の差の比 2.002・2.001（陰的オイラーの1次） |
| 実行した（CI） | CFD（OpenFOAM 12）と0Dの連成: `run_field.py` + `field_adapter.py`（S015） | run 42460522590: 10 s ごと300区間で hot 壁からの 1.35799e7 J に対し蓄熱の合計 1.35798e7 J（累積のずれ 9.7e-6）、0D は 302.793333 K まで単調に上昇、独立した1次元モデルとの差は固体 7.5e-5 K・0D 1.9e-5 K。複数面の並び順は未確認 |
| 実行した | 5言語（Julia・Zig・Go・Elixir・Gleam）のRCオイラー | 各251行、`basics.csv` の `rc_numeric` との最大差 0.0（S007。CI の `lang`）。Julia・Go・Zig から C 製の熱 FMU の共有ライブラリを直接呼び（Julia は `ccall`、Go は cgo の `dlopen`、Zig は直接リンク）、60 刻みとも解析解と 1e-9 K 以内（S023、run 42463518569）。Elixir・Gleam からも C の NIF 経由で同じ（S024） |
| 実行した | ESP32 の Modbus RTU 読み取り専用スレーブの中核（Rust、no_std） | ホストで単体試験 7件、ESP32-C3 の target でビルド（S008。CI の `rust`）。**実機（基板・RS-485）では未実行** |
| 実行した（CI） | ブラウザ表示（Playwright 1.64.1 / Chromium） | 7件合格（S005 は手元、S021 から CI の `browser` ジョブ、run 42462334376）。36図の寸法・印刷・移動。実プリンタ・実モバイル・OS clipboard は未確認 |
| loopback | Modbus TCP FC03、BACnet ReadProperty（BACpypes3 0.0.110）、KNX tunnelling（XKNX 3.15.0） | 127.0.0.1 限定。BACnet は空きポートをOSに選ばせる（S005）。WriteProperty のwire検証・完全なXKNX clientは未検証 |
| 実行した（手元） | 熱流体・設備の物理の掘り下げ資料（`book/deep-dive/hvac/`）の数値（S216〜S243） | 標準ライブラリだけの Python の実験 16 本（`src/Python/hvac/`、結果は `data/hvac-*/`）と、omc で実行した記録 10 本（`data/hvac-*-omc/`。10 本とも `provenance.json` の `omc` が手元の 1.28.0-dev.beta.2 で、1.27.2 は未実行と書いてある。ライブラリの版は各記録とページに書いた）。**教材と CI が固定する omc 1.27.2 では未実行**で、CI はこの記録を再実行せず、Python の試験だけを回す。ページの数値を守る試験は `tests/test_hvac_*.py`（監査ごとの `test_hvac_bodies_h1`〜`h9` を含む） |
| 実行した（手元） | marimo のノートのブラウザでの確認、付録 A の Jupyter・OMNotebook の検査 | `scripts/marimo_browser_check.py` で章のノート 36 本（omc を動かすボタン 4 つを除く部品 80、S154）と掘り下げ資料のノートを実ブラウザで動かした（S153・S166・S167）。`scripts/notebook_check.py` は Jupyter の 2 本の全セルを実行し、OMNotebook は同じ文を omc に送って照合した（S162・S168）。CI では回していない。**OMNotebook の GUI でのセルの評価は未実行** |
| 合成fixture | OpenFOAM の ASCII field adapter の単体試験 | CFD内向き正・時刻は終了時刻の規約（S005）。合成fieldで符号・保存則・不正入力を検査（実CFDの出力での連成は上の行） |
| 合成fixture | 総合例（1R1C室＋固定COP、3制御方式）、パラメータ掃引、SSPの構造 | 合成入力。実機の性能や冷媒サイクルの計算ではない。SSPは構造/XSD検証で、SSP実行器は未実行 |
| 実行した（CI） | OpenModelica / MSL 4.1.0 | OpenModelica 1.27.2 で `checkModel` 8件成功。RC・減衰ばね・熱容量と解析解の差は 2.7e-6 / 1.2e-5 / 3.6e-4、MSL部品版と方程式版の差は 0 / 6e-16 / 4e-4、RoomControl は 292.650〜293.650 K で切替127回、FluidCircuit は 14.6 kg/s。Modelica生成の CS FMU は通信刻みの陽的オイラー法で進み（漸化式と 5.68e-14 K で一致）、刻み 10 s で解析解と 0.96 K、1 s で 0.0924 K（run 42459071712）。`--fmiFlags=s:cvode` で作ると刻み 10 s でも 5.79e-4 K（S014、run 42459651986）。Modelica 由来の FMU でも同じ PID 閉ループを CI で回した（S016、run 42460560782）。既定（陽的オイラー）版は手元のオイラー法の閉ループと一致（差 0 K、C 製との差 0.0239 K）、CVODE 版は C 製と 0.0127 K（入力を切り替えた刻みで一度だけ −0.042 K の差が入り、その後は植物の応答（1 刻みで 0.903 倍）で減る。切り替える前は 3e-4 K 以下（S017、run 42460846215）。入力の変化で積分器を初期化し直していないためと推定【未確認】） |
| 未実行 | OpenFOAM の連成の残り | 複数面のパッチでの面の並び順、Foundation 12 をソースから入れての adapter のビルド、制御との結合、メッシュのより細かい収束 |
| 未実行 | FlowDesigner・MuJoCo・Isaac Sim/Lab | 保留または今は採らない（[ADR-0002](doc/adr/0002-external-integrations.md)） |
| 未実行 | 実設備・実機通信 | 実設備への書込みは禁止。ESP32の実機、BACnet/KNXの実機は未実行 |
| 未実行 | BOPTEST、Spawn、HIL、Buildings の `SimpleHouse` 以外のクラスと年間の計算、Buildings・IBPSA・AixLib・Chemical・PowerSystems・OMChemSim・VirtualFCS 以外の外部ライブラリ（ClaRa は手元だけで、CI では未実行）、Rumoca での大きなモデル | 版を固定した追試が残る |

## 未完了・次に進める作業

要求全体は未完了。優先する順に、[HANDOFF](HANDOFF.md) の「残作業」と計画の表を参照する。

1. OpenFOAM: 複数面のパッチでの面の並び順、Foundation 12 をソースから入れての adapter のビルド、制御との結合（自前の adapter と実CFDの連成と格子・刻みの収束は S015、preCICE の OpenFOAM adapter（ESI v2606）の連成は S020 で済み）。
2. ESP32 の実機確認（ユーザーが基板を用意してから）。BACnet WriteProperty・完全なXKNX clientの検証。
3. 特許原公報・IDE年表・個別互換性の調査。章・演習の推敲は2026-11-19の S030 で行った。書き手に確かめたい点が残る（[解説書](doc/sessions/S030-yomiyasu-book/解説書.md) の「次回」）。
4. 監査（[doc/audit/2026-11-08-ponytail-audit.md](doc/audit/2026-11-08-ponytail-audit.md)）の残りは小さな指摘（SVG 凡例の固定座標）だけ。PID の統合は S028、熱FMUの変数番号は S016 で済んだ。
5. CVODE 版の閉ループの 0.0127 K の原因の確定。差は、入力を切り替えた刻みで一度だけ −0.042 K の差が入り、その後は植物の応答（1 刻みで 0.903 倍）で減る。切り替える前は 3e-4 K 以下（S017、run 42460846215）。入力の変化で積分器を初期化し直していないためと推定【未確認】。

## ここまでの作業

- 2026-11-06〜08: 教材の保存（36章、384枚、演習、カタログ、Python/Rust/C/Modelica/SSP/制御/通信の例）。履歴は [STATUS](doc/reports/STATUS.md) と日付つきの検証報告。
- 2026-11-08: GlobeMode流の再構築（S001〜S029）。詳細は [計画と進捗](doc/plan/rebuild.md)、1セッションごとの文書は [doc/sessions/](doc/sessions/README.md)。S001 計画と全体監査 → S002 `docs/` を `book/` に改名 → S003 エージェント用のスキルとフック → S004 `src/<言語>/` へ移動 → S005 監査の修正 → S006 外部ツール連携の調査（ADR-0002） → S007 5言語・mise・CI（ADR-0003） → S008 ESP32 → S009 CIの拡張 → S010 preCICE → S011 OpenFOAMの実CFD → S012 OpenModelica。S013〜S029 は計画の表を参照。
- 2026-11-19: S030。yomiyasu による章・演習・入口の文書の推敲（記録は [doc/yomiyasu/](doc/yomiyasu/README.md)）。
- 2026-11-19: S031〜S037。全体監査（S031、[報告](doc/audit/2026-11-19-ponytail-audit.md)、13件）と、その指摘の修正（S032 伏せ字の穴、S033 OpenFOAM の検査の NaN・待ち、S034 本文のコマンドと件数、S035 CI の timeout・pipefail・鍵の指紋、S036 試験の後始末と check_docs）、統合（S037）。直していないのは、履歴の作者メールとログイン名（指摘 2）と `.claude/settings.json` の許可（指摘 6）で、所有者の判断待ち（[計画](doc/plan/rebuild.md) の 0 節）。
- 2026-11-19: S038〜S041。S038 セッション記録の伏せ字に機械の名前と利用者の追加語、S039 設計判断と現状報告の推敲、S040 今日のコードのレビュー、S041 レビューの残りの修正（伏せ字の遅さ・引用符内の空白、`check_docs.py` の href、CI の apt 取得を切ってやり直す）と統合。CI の結果は [計画](doc/plan/rebuild.md) の進捗表（`precice` が apt 取得の停止で cancelled、その手当ては CI で未確認）。
- 2026-11-19: S042。S030・S039 で残した「書き手に確かめたい点」のうち、事実で確かめられた 9 件を直した（演習 13 など書き手の判断は残した）。[解説書](doc/sessions/S042-book-open-points/解説書.md)。
- 2026-11-19: S043。S041 の push 後の run 44454478529 で `openfoam` だけ failure（遅い Ubuntu のミラーで取得が3回とも時間切れ）。やり直しの前に取得元のミラーを替える形にした（`openfoam` は5回、`timeout-minutes` 40）。CI では未実行。[解説書](doc/sessions/S043-apt-mirror-fallback/解説書.md)。
- 2026-11-19: S044。S042・S043 の push 後の run 44457222808 で `precice-openfoam` だけ failure（`dl.openfoam.com` のスクリプトの取得で HTML を受け取り、root の bash に流した）。取得したファイルの先頭が `#!` と確かめてから実行し、違えば 3 回まで取り直し、それでも違えば HTTP の状態と先頭 20 行をログに出して落とす形にした（再実行でも同じ失敗で、原因【未確認】。取り直しで直るとは限らず、次の run のログで中身を見て判断する）。CI では未実行。[解説書](doc/sessions/S044-esi-script-check/解説書.md)。
- 2026-11-19: S045。今日の締め。S044 を含む run 44458511976 で 12 ジョブすべて成功したことを、計画・README・STATUS・作業記録に書いた。S030〜S045 の表、CI の 5 回の run、所有者の判断待ち 6 件、次回の候補を [解説書](doc/sessions/S045-day-wrap/解説書.md) に 1 枚にまとめた。コードは変えていない。
- 2026-11-19: S046。午後のユーザーの判断（コミットの作者メールを noreply に、`Bash(/usr/bin/python3 -I -)` を不許可に、監査・レビューの既定を Sonnet / high に）を CLAUDE.md・`/finish-session`・計画・[ADR-0006](doc/adr/0006-subagent-defaults-author-email-python-allow.md) に反映した。run 44459563568 は 12 ジョブすべて成功し、S043 のミラーの切り替えが実際に動いた。履歴の個人のメールは書き換えていない。コードは変えていない。
- 2026-11-19: S047。本編（`book/`）の作業計画を [doc/plan/book.md](doc/plan/book.md) に書いた（36 章の棚卸し、章の型、作業パッケージと波）。本文は変えていない。第 1 波は未着手。
- 2026-11-26: S048。全体監査。`validate_repository.py` がコミットしない `log/local/` を読んで手元の `mise run check` が 13 件で落ちていたのを直し、セッションの 3 点セット（スライド・解説書・索引）を検査に足した（core 122→124 件）。47 セッションの保存を確認。[解説書](doc/sessions/S048-audit-pass/解説書.md)。
- 2026-11-26: S049。本編の骨格（P0）。SVG を標準ライブラリで作る `svgplot.py`、図を生成して `data/` とバイト比較する `build_figures.py`、本文の数値とコードを結ぶ `CLAIMS`・`RECORDED` の試験、章の型をマーカー式で見る試験を足した（core 124→137 件）。[解説書](doc/sessions/S049-book-p0/解説書.md)。
- 2026-11-26: S050。本編 P1。10 章を章の型（11 の H2）に組み直し、イベント間を解析解で解く `fig_room_control.py` と図 3 枚・CSV を足した。CI の 127 回・292.650〜293.650 K と一致し、演習 10 を 5 問にした（core は 137 件のまま）。[解説書](doc/sessions/S050-book-p1/解説書.md)。
- 2026-11-26〜12-17: S051〜S169。本編の 36 章の組み直し（S055〜S093）、章の外の資料（ソルバーの掘り下げ 35 ページ、最適化の掘り下げ 40 ページ、インストール無しの入口、付録 A）、marimo のノート 62 本、Astro のサイト（S120）、`core` ジョブの制限時間 30 分（S169）。経過は [計画と進捗](doc/plan/rebuild.md) の進捗表と [doc/sessions/](doc/sessions/README.md)、監査は [doc/audit/](doc/audit/)。
- 2026-12-23: S171。この README・FILES・HANDOFF・計画・STATUS の数字と抜けを実物に合わせた（古い数字の洗い出しと照合の試験、[解説書](doc/sessions/S171-entry-docs-stale-sweep/解説書.md)）。
- 2026-12-25〜26: S215〜S246。掘り下げ資料の 3 つ目（熱流体・設備の物理、39 ページ）を、骨格（S215）、9 回に分けた執筆（S216〜S238）と独立の監査（S219〜S242）、marimo のノート（S241）、ページをまたぐ整合の点検（S243）で仕上げた。S246 で入口の文書とサイトの導線を実物の数に合わせた（[解説書](doc/sessions/S246-hvac-entry-docs/解説書.md)）。
- リポジトリは 2026-11-08 から public。正本のブランチは `main`。

## 再生成と任意の検証

スライドとカタログは `book/` と `catalog/` から生成する（`mise run setup` の後）。

```sh
.venv/bin/python scripts/build_slides.py      # 36章489枚。slides/chapters/ は手で直さない
.venv/bin/python scripts/build_catalog.py build
.venv/bin/python scripts/validate_repository.py
```

要求した試験がskipになったときは成功と扱わない。素の `unittest discover` は任意の試験も列挙するため、依存がないとskipを含む。FMI/SSP、protocols、Rustの実FMUは次のとおり（`mise run fmi:test` が最初の3行をまとめる）。

```sh
.venv/bin/python -m pip install -r requirements-fmi.txt
.venv/bin/python scripts/fetch_reference_fmu.py
REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv/bin/python scripts/validate_all.py --fmi --ssp
REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked -- --ignored
python3.12 -m venv .venv-protocols && .venv-protocols/bin/pip install -r scripts/requirements-slides.txt -r src/Python/controls/requirements-protocols.txt
.venv-protocols/bin/python scripts/validate_all.py --protocols
```

C製熱FMUは `.venv/bin/python src/C/thermal-fmu/build.py`、閉ループは `src/Python/controls/thermal_closed_loop.py data/cache/thermal-native/ThermalNative.fmu data/thermal-native`。SSPの成功は構造/XSD検証であり、対応実行器によるシステムシミュレーションではない。preCICE と OpenFOAM は手元に入れておらず、CIの `precice`・`openfoam` ジョブで実行する（手順は [src/Python/precice/README.md](src/Python/precice/README.md)、[src/OpenFOAM/solid-slab/README.md](src/OpenFOAM/solid-slab/README.md)）。

## 総合演習・移行

```sh
python3 src/Python/examples/hvac_capstone.py data/hvac
python3 src/Python/examples/parameter_sweep.py data/hvac/sweep.csv
python3 scripts/handoff.py verify
```

総合例は合成外気・負荷と1R1C室、固定COPのヒートポンプ近似で制御を比較し、CSV/SVGを出す。[36章](book/chapters/36-integrated-hvac.md)に変数・単位・評価基準・限界を記載。実機性能マップや冷媒サイクルの計算ではない。

[全ファイル案内](FILES.md)からコード・XML・データ・移行ファイルへ直接たどれる。manifestは編集後に古くなるため、再生成・復元方法は [HANDOFF](HANDOFF.md) に従う。

## 安全・配布条件

実設備への書込みは禁止。通信例はモック/ループバックが対象で、安全認証された制御器ではない。FMUはネイティブコードを実行し得るため、出所・ハッシュ・OS/ABIを確認し隔離した環境で扱う。公開資料や特許公報を読めることは実施許諾ではない。

## ライセンス

このリポジトリの所有者が書いたもの（本文、コード、スライド、文書、設定、合成データ）は **Apache License 2.0**（[LICENSE](LICENSE)）。2026-11-08 に所有者が決めた（[ADR-0005](doc/adr/0005-license-apache-2.md)）。第三者のもの（Mermaid の MIT、OpenFOAM 由来のケース設定の GPL-3.0-or-later、FMI のヘッダの BSD-2-Clause、preCICE のチュートリアルに倣った構成の LGPL-3.0 など）は元のライセンスのままで、[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) に分けて書いた。GPL のファイルを含むことの扱いなど、まだ判断していない点は ADR-0005 に【未確認】として残した。法的な判断ではない。
