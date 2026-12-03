# 章の型（v2）と書き方

- 正本: [book.md](book.md) の 4 節・5 節。この文書は、章を書き直すときの作業用の写し
- 対象: 第 1〜3 波で厚くする章。**マーカーを置いた章だけ**が `tests/test_book_shape.py` の検査を受ける
- 数字は [book.md](book.md) の 2 節と同じ数え方。推測は【推測】と書く

## 1. 章の骨格

見出しは `##` だけを使う（`###` はスライドにならず、直前の枚が長くなる）。目安は 11〜14 枚、1 枚 100〜900 字。

| # | H2（先頭の語） | 分量 | 書くこと |
| --- | --- | --- | --- |
| 1 | 学習目標・前提・時間 | 150〜250 字 | 測れる動詞の目標 2〜3 個、前提の章へのリンク、時間（分）、次の章へのリンク |
| 2 | 原理 | 400〜700 字 | 概念を 4〜6 文。変数表（記号・意味・単位）。式はコード書式か平文 |
| 3 | 式の導出と単位の確認 | 300〜600 字 | 保存則から式まで番号つき。各項が同じ次元（例 W）になる確認 |
| 4 | 数値例 | 300〜600 字 | 与える値 → 手計算 → 結果 → 妥当性。**同じ値を図のモジュールが出す** |
| 5 | 構成図 | mermaid 1 つ以上＋説明 100〜200 字 | 章固有の図。汎用の定型図にしない |
| 6 | 実行 | コマンド 1〜3 本 | リポジトリ直下から動く。`tests/test_book_commands.py` が実在を見る |
| 7 | 期待結果と図の読み方 | 図 1〜2＋200〜400 字 | `![説明](../../data/<topic>/<name>.svg)`、軸・単位・合格の目安、結果の区分 |
| 8 | よくある誤りと切り分け | 200〜400 字 | 症状 → 原因 → 確かめるコマンドを 3 件前後 |
| 9 | 演習 | 100〜200 字 | 演習ファイルへのリンクと問の題名の一覧 |
| 10 | まとめと次の章 | 100〜200 字 | 3 点のまとめ、前後の章へのリンク |
| 11 | 制約と出典 | 可変 | 確認日、版、【未確認】の一覧、`[n] URL（確認日）` |

章の最後は Sources ではなく「制約と出典」。`book/chapters/` には章だけを置き、ファイル名は `NN-<slug>.md` のまま変えない。

## 2. 雛形

``````markdown
# 10 建物の熱

## 学習目標・前提・時間

- 目標: 1R1C の式を立て、時定数と定常点を計算できる。
- 前提: [05](05-numerics.md) の常微分方程式、[08](08-basic-models.md) の熱容量。
- 時間: 90 分。次は [11](11-buildings.md)。

## 原理

（4〜6 文）

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| C | 熱容量 | J/K |

## 式の導出と単位の確認

1. 室内の熱収支を書く。
2. 各項が W であることを確かめる。

## 数値例

（与える値 → 手計算 → 結果 → 妥当性）

## 構成図

```mermaid
flowchart LR
  Out[外気] -->|G| Room[室内]
  Heat[加熱] --> Room
```

## 実行

```bash
python3 src/Python/figures/fig_room_control.py
```

## 期待結果と図の読み方

![室内温度と加熱の状態](../../data/room-control/room_control.svg)

（何を見る図か、軸と単位、合格の目安。結果の区分も書く）

## よくある誤りと切り分け

- 症状: 温度が下がり続ける。原因: 流入の符号。確認: `...`。

## 演習

[演習 10](../exercises/10.md) の「時定数」「定常点」「周期」「QMax」「単位の誤り」。

## まとめと次の章

（3 点）

## 制約と出典

- 確認日: 2026-11-26
- 版: Modelica 4.1.0、MSL 4.1.0
- [1] https://example.org/ （確認日 2026-11-26 UTC）
``````

## 3. 数値と図の約束

本文の数値は、`src/Python/figures/fig_<topic>.py` の出力か CI の記録だけから書く。

- モジュールは `TOPIC`、`CHAPTERS`、`build(out_dir) -> dict`、`CLAIMS(values) -> list[str]` を持つ。
- CI から転記した値は `RECORDED = [(文字列, 記録の path, run ID)]` に置く。本文には run ID か S 番号を添える。
- `python3 scripts/build_figures.py` で `data/<topic>/` を作り、`--check` でバイト一致を確かめる。
- SVG は `svgplot.py` の `line_chart`・`step_chart`・`bar_chart`・`scatter_chart` で作る。文字は ASCII、色と線種を併用する。
- 図の説明は本文に書き、`![説明](...)` の alt にも何の図かを書く。
- Python の別実装を OpenModelica・FMU・CFD の成功と書かない。「実行した」「合成 fixture」「loopback」「未実行」を分ける。

## 3.5 ノートブックと図解（S053 から、章ごとに 1 本と 1 枚）

- `src/marimo/chNN_<slug>.py`: スライド 6 枚前後、解説へのリンク、図、対話（スライダー 1〜2 個）、`.mo` の実行（ボタン。omc が無ければ「未実行」と記録済みの値）、演習へのリンク。型は [src/marimo/README.md](../../src/marimo/README.md)。数値と図は図のモジュールを import して呼び、作り直さない。
- `book/figures/explainers/chNN-<slug>.src.html` と、`mise run explainers:build` が作る `chNN-<slug>.html`: 仕組みの図解 1 枚（visual-explainer のレンダラ。自己完結、日本語、ライトとダーク、外部 URL なし）。新しい数値を作らない。HTML は手で直さず、ソースを直して作り直す（S054）。
- `chNN-<slug>.excalidraw` と、`mise run explainers:excalidraw` が書き出す `chNN-<slug>-diagram.svg`: 仕組みを 1 枚で示す Excalidraw の図。図解 HTML とノートブックが SVG を 1 か所ずつ参照する。
- 章の「演習」の節に、両方への相対リンクを 1 行置く（`../figures/explainers/chNN-<slug>.html` と `src/marimo/chNN_<slug>.py`）。

## 4. 置いてはいけないもの

- 生の HTML、`<br/>`（26 章の既存使用を除く）、`style=`、外部 CDN
- LaTeX（スライドに数式の描画が無い）。式は `C*der(T)=...` のようなコード書式か平文
- 定型文: 「矢印は情報・エネルギーまたは作業の関係を示す」「期待結果は境界条件と版を記した」「入力と出力の対応を保つため」「根拠と単位を説明できたかを評価する」「ヒント：上の境界と式に戻り」
- 手で書いた SVG の座標・数値。図は必ずコードから作る
- 他の章の見出しへの `#` リンク。他の章へはファイル名だけで張る

## 5. マーカーと検査

書き直した章の末尾（最後の空行の前）に、次の 1 行を置く。Markdown のリンク参照定義なので画面には出ない。

```text
[//]: # (chapter-type: v2)
```

`tests/test_book_shape.py` は、この行がある章だけを次で検査する。

- H2 が 11 以上、mermaid が 1 以上
- 「学習目標」「数値例」「実行」「期待結果」「演習」「制約と出典」で始まる H2 がある
- 最後の H2 が「制約と出典」
- `![` の参照先が実在する
- 定型文が無い
- 対応する演習ファイルの問が 4 以上

マーカーは `build_slides.py` と `validate_repository.py` の出力を変えない（試験が実際に比べている）。

## 6. 書き終えたときの検査

リポジトリ直下で実行する。件数は出力から読み、作業記録に書く。

```bash
python3 -m unittest tests.test_book_figures tests.test_book_shape tests.test_book_commands -v
python3 scripts/build_figures.py --check
python3 scripts/validate_repository.py
python3 scripts/build_slides.py --source book/chapters --output /var/tmp/slides-check
python3 ~/.agents/skills/yomiyasu/scripts/yomiyasu_lint.py book/chapters/<file>.md
```

- H2 が 11〜14 か、1 枚が 900 字を超えていないか
- 演習の問が 4 以上（重み A は 5 以上）
- ノートブックと図解 HTML を作り、手元で 1 回スクリプトとして実行した（CPU 使用率が 60% 以下のとき）。それ以外の検査は CI
- 用語・出典・【未確認】を `doc/plan/book-handoff/P<N>.md` に残したか
