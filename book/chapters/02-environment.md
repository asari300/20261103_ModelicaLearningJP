# 実行環境を整える

## 学習目標・前提・時間

- この教材を手元で動かすのに要るもの（Python の `.venv`、mise、任意で OpenModelica）を、設定ファイルから挙げられる。
- CI の 15 ジョブを、手元にタスクがあるものと、手元に入れないものに分けられる。
- 結果を「実行した」「合成 fixture」「loopback」「未実行」に分けて書ける。

前提は [01](01-learning-path.md) です。時間は 30 分。次は [03](03-language.md) です。

## 原理: 手元で動かすものと CI に任せるもの

読み手が自分で動かして確かめるものは手元に入れ、重い外部の道具は CI に任せる方針です。Python の例は標準ライブラリだけで動きます。スライドの生成と試験では `.venv` に固定の依存を入れ、Julia・Rust・Node などは mise が版を固定して入れます。OpenModelica は任意の道具です。OpenFOAM と preCICE は手元に入れません（ADR-0002・0004）。

道具の版は `mise.toml` に書き、`mise.lock` で固定します [220]。`mise.toml` の `[tasks.名前]` は `mise run 名前` で動きます [221]。Python は mise に書かず、`python3` が `.venv` を作ります。

## 準備の手順

先に動きだけ見たいなら、[ブラウザ版の入口](../start/browser.md)があります。

```bash
git clone <リポジトリの URL> ~/work/ModelicaLearningJP
cd ~/work/ModelicaLearningJP
mise trust && mise install --locked
mise run setup
```

`mise install --locked` は、`mise.lock` に無い版を解決しません [220]。`mise run setup` は `.venv` を作り、スライド生成の依存を入れます。`sh scripts/setup.sh` でも同じ `.venv` ができます。`mise run check` は core の試験で、CI の `core` 4 step の 3 つです（残りは `docs:check`）。

## 数値例 1: 道具の数と版の固定

`mise.toml` の `[tools]` は 9 つで、`mise.lock` が記録する名前も 9 つです（Julia は 2 項で、項は計 10）。8 つは版の数字で固定し、Rust だけ `stable`（チャンネルの名前）です。

| 道具 | 版 | 使う所 |
| --- | --- | --- |
| uv | 0.13.6 | Python 3.12 の別環境 |
| rust | stable | `src/Rust` |
| julia | 1.13.2 | RC の例 |
| zig | 0.17.0 | RC の例 |
| go | 1.27.2 | RC の例 |
| erlang | 27.3.4.19 | Elixir・Gleam |
| elixir | 1.18.3-otp-27 | RC の例 |
| gleam | 1.19.2 | RC の例 |
| node | 24.23.0 | 図解のレンダラ |

Python の依存は 4 つの要求ファイルに分かれ、`==` で固定した数は 2・1・19・24 です。

| ファイル | 固定した数 | 主な中身 |
| --- | --- | --- |
| `scripts/requirements-slides.txt` | 2 | `.venv`（スライド） |
| `requirements-browser.txt` | 1 | Playwright 1.64.1 |
| `requirements-fmi.txt` | 19 | FMPy 0.3.26 |
| `requirements-marimo.txt` | 24 | marimo 0.26.0 |

## 数値例 2: CI の 15 ジョブと手元の対応

`ci.yml` のジョブは 15 で、4 つに分けます。

| 分け方 | ジョブ | 数 |
| --- | --- | --- |
| 対応するタスクがある | core・lang・rust・fmi・browser・marimo・site | 7 |
| 別の `.venv` で動かせる | protocols | 1 |
| 外部の道具を別に入れる | openmodelica・buildings・ibpsa-aixlib・rumoca | 4 |
| 手元に入れない | precice・precice-openfoam・openfoam | 3 |

タスクは 13 あります。CI と対応する 7 つは `check`・`lang:test`・`rust:test`・`fmi:test`・`browser:test`・`marimo:check`・`site:check` で、残りは `setup`・`docs:check`、図解を作る `explainers:build`・`explainers:check`・`explainers:excalidraw`、サイトを作る `site:build` です。範囲は同じとは限りません。`check` は `core` の一部で、`rust:test` は `rust` の 5 step のうち 3 で、実 FMU の 2 step は `fmi:test` が回します。

## 構成図

```mermaid
flowchart LR
  T[mise.toml: 道具 9・タスク 13] --> L[mise.lock: 版を固定]
  T --> R[mise run: CI に対応する 7 タスク]
  R --> C[CI の 15 ジョブのうち 7]
  X[OpenModelica・OpenFOAM・preCICE] -.->|CI だけ| J[CI の残り 8 ジョブ]
```

実線は手元で動かせるもの、点線は手元に入れない道具です。手元にタスクがあるのは 7 ジョブで、残りの 8 ジョブは外部の道具の有無で分かれます。

## 実行

```bash
python3 src/Python/examples/env_inventory.py
mise tasks ls
command -v omc
```

1 本目は設定ファイルを読み、数値例の数を 3 行で表示します。2 本目は mise のタスクの一覧、3 本目は `omc` の場所です。

## 期待結果と図の読み方

この章に結果の図はありません。

| 確かめること | 期待 | 区分 |
| --- | --- | --- |
| 1 本目の出力 | 道具 9・lock 9（10 項）・タスク 13、ジョブ 15 は 7・1・4・3 | 手元で実行（Python、試験） |
| 3 本目 | パスなら導入済み、空なら未導入 | 読み手の機械で決まる |
| 13・14・15 ジョブの成功 | CI の記録（2026-12-02、run 46897821491、S081 の作業記録より。`ibpsa-aixlib` を足す前の 13 ジョブ。14 ジョブ全部の成功は run 47007480352（2026-12-03）と run 48414584544（2026-12-09）、`site` を足した 15 ジョブ全部の成功は run 51244138043（2026-12-23）で確かめた） | CI の記録 |

## OpenModelica と notebook の入れ方

OpenModelica は公式の手順で入れます [222]。Linux（Debian・Ubuntu）の手順は、署名の鍵と apt のソースの追加で、公式のページにあります。この教材が確かめた版は 1.27.2 で、CI は `omc=1.27.2-1` です。2026-12-02 のそのページは公式の版を 1.27.1 と示しますが、GitHub には 1.27.2 の正式リリース（2026-10-30）があります（[19](19-ide-history.md) の年表）。Windows と macOS の手順は書きません。IDE の OMEdit は [19](19-ide-history.md) に任せます。

開き方は [01](01-learning-path.md) にあります。依存の入れ方だけ書くと、`mise run marimo:check` が Python 3.12 の `.venv-marimo` を作り、`requirements-marimo.txt` の 24 を入れて、ノートを検査して実行します [223]。このタスクは `omc` を動かしません。

## 検証の約束

結果は 4 つに分けて書きます。「実行した」はその場で動かしたもの、「合成 fixture」は作った入力での試験、「loopback」は同じ機械の中の通信、「未実行」は動かしていないものです。Python の成功を、実 FMU・実 CFD・実機の成功の代わりにしません。この教材の通信の例は loopback だけで、実機は接続していません。OpenModelica の実行は CI の記録で、手元の `omc` の結果と区別して書きます。

## よくある誤りと切り分け

- 症状: `mise install --locked` が `bun@latest is not in the lockfile` で止まる。原因: mise の全体の設定にある道具も対象になり、この `mise.lock` に無い。確認: `mise config ls` で道具の出どころを見ます。この 9 つが入っていれば、教材の実行には響きません。
- 症状: `venv/ensurepip unavailable`。原因: `python3 -m venv` が使えない。確認: `python3 -m ensurepip --version`。管理者に venv の部品を頼みます。
- 症状: スライド生成が依存の不足で止まる。原因: `.venv` を使っていない。確認: `ls .venv/bin/python` と `mise run setup`。
- 症状: `omc: command not found`。原因: 未導入。扱い: Modelica は未実行として書きます。

## 演習

[演習 02](../exercises/02.md) の「数える」「分ける」「区分」「誤りの指摘」「手順」と発展問題。

図解は [ch02-environment-split.html](../figures/explainers/ch02-environment-split.html)、ノートは `src/marimo/ch02_environment_split.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 手元で動かすのは `.venv`・mise・任意の OpenModelica で、版は `mise.toml` と `mise.lock` が決めます。
- CI の 15 ジョブのうち 7 は対応するタスクが手元にあり、4 は外部の道具が要り、3 は手元に入れません。
- 結果は「実行した」「合成 fixture」「loopback」「未実行」に分けて書きます。

次は [03](03-language.md) です。

## 制約と出典

- 確認日: 2026-12-02。数は `mise.toml`・`mise.lock`・`ci.yml`・要求ファイルを読んだ値です。
- 版: CI は Ubuntu 24.04、Python 3.12、OpenModelica 1.27.2。
- 【未確認】: Windows・macOS で動くか。`mise.lock` に両方の取得先が載る道具はあるが、動作は確かめていません。
- [220] [mise.lock](https://mise.jdx.dev/dev-tools/mise-lock.html)（2026-12-02 UTC。`lockfile = true` と `install --locked`。要約モデル経由）。
- [221] [mise tasks](https://mise.jdx.dev/tasks/)（同。`[tasks.名前]` と `mise run`。要約モデル経由）。
- [222] [OpenModelica Linux](https://openmodelica.org/download/download-linux/)（同。apt の手順と版の表示。要約モデル経由）。
- [223] [marimo の導入](https://docs.marimo.io/getting_started/installation/)（同。pip・uv での導入と仮想環境。要約モデル経由）。

[//]: # (chapter-type: v2)
