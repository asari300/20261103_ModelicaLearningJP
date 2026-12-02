# 24 SSPの構造とパラメータ：ZIP のツリーと、部品のつなぎ方

## 学習目標・前提・時間

- SSP の ZIP に入るファイルの役割（`.ssd`・`.ssv`・`.ssm`・`resources/`）を言える。
- `.ssd` から、部品・コネクタ・接続の数を数えられる。
- 検査が確かめることと、確かめないことを分けて言える。

前提は [20 FMIとFMUの中身](20-fmi.md)。呼び出しの順は [22](22-python-fmu.md)・[23](23-rust.md)。時間は 45 分。次は [25 協調シミュレーションの master](25-cosimulation.md)。実設備には接続しない。

## 原理

SSP（System Structure and Parameterization）は、複数の部品（主に FMU）のつなぎ方とパラメータを、道具に依らずに運ぶ規格で、FMI の延長にある [253]。FMU は 1 つのモデルの入れ物、SSP は FMU をいくつ、どうつなぐかの記述である。

つなぎ方は `.ssd`、パラメータの値は `.ssv`、値の名前の対応づけは `.ssm` に、XML で書く。これらと FMU を 1 つの ZIP にしたものが `.ssp` である。

## ZIP の構造のツリー

SSP 2.0 は ZIP に次を求める [250]。

- ルートの `SystemStructure.ssd`（MUST）。別名の `.ssd` を足して変種にしてもよい。
- `resources/` に FMU・`.ssv`・`.ssm` を置いてよい（MAY）。`extra/` と `documentation/` も MAY で、ほかの接頭辞は予約。

`build_ssp.py` が書く `.ssp` のエントリは 4 つ（`build_ssp.py:15`）。FMU を除く 3 つがリポジトリにある。

```text
two.ssp
├─ SystemStructure.ssd      1212 B   src/Python/ssp/
└─ resources/
   ├─ Feedthrough.fmu       リポジトリに無い（取得して SHA-256 を照合する）
   ├─ parameters.ssv         298 B   src/Python/ssp/resources/
   └─ mapping.ssm            249 B   src/Python/ssp/resources/
```

FMU は公式の参照 FMU で、`scripts/fetch_reference_fmu.py` が SHA-256 を固定して取得する。エントリが過不足なく 4 つでなければ検査は落ちる（`build_ssp.py:22`）。

## .ssd・.ssv・.ssm の中身

`SystemStructure.ssd` は、System の中に Component（部品。`source` で FMU を指す）と Connections を持つ [251]。コネクタの名前は FMU の変数の名前と一致させるが、接続に使う分だけあればよい。Connection の `start`・`end` は向きでなく、データの向きはコネクタの kind（input・output）が決める。

ParameterBinding が `.ssv` を、その中の ParameterMapping が `.ssm` を指す。`.ssm` の `source` が `.ssv` の名前、`target` が部品の変数の名前で、書かない値は適用されない [252]。この例は `first` だけに、`gainSetting`（2.0）を FMU の固定パラメータ `Float64_fixed_parameter` へ写す。信号のゲインではない。

## 数値例 1: .ssd の要素を数える

`SystemStructure.ssd`（19 行）を標準ライブラリの XML で数えると、System 1、Component 2、Connector 2、Connection 1、ParameterBinding 1。2 つの部品は同じ FMU を指し、`first` の出力を `second` の入力につなぐ（`SystemStructure.ssd:5`、`SystemStructure.ssd:17`）。

コネクタが 2 つなのは、接続の両端だけを宣言したからで、FMU の変数 15 個（手元で `two.ssp` を作って数えた）の残りは宣言していない。区分は実行した（手元、図のモジュール）。ZIP も FMU も開いていない。

## 数値例 2: CI の記録

CI の `fmi` ジョブは `--ssp` の 5 件を実行して合格した（run 46887221268、`SSP: PASS=5 FAIL=0 SKIP=0`）。内訳は作って検査する 1 件、`Real` を `Integer` に書き換えると拒否する 1 件、単位の 3 件（`unit="1"` の一致は通す、K と s の接続は拒否、単位の無いコネクタに K と書くと拒否）。出力の `SSP references verified; XSD not checked` は、XSD を見ていないことを示す。

## 検査が確かめること、確かめないこと

`validate()` の確認は 16 個で（`build_ssp.py:22` から `build_ssp.py:79`）、ZIP と XML を読むだけで FMU は呼ばない。

| 対象 | 確かめること | 件 |
| --- | --- | --- |
| ZIP | エントリが 4 つで過不足・重複が無い、危険なパスが無い | 2 |
| XML | 3 文書のルートと version 2.0 | 2 |
| FMU | FMI 2 の Co-Simulation | 1 |
| 部品 | 2 つ、FMU の参照、コネクタ（名前・kind・Real）、単位の文字列一致 | 4 |
| 接続 | 存在、両端、両端の単位 | 3 |
| パラメータ | binding が 1 つ、mapping の参照、空でない、target が FMU の parameter | 4 |

確かめないこと。

- SSP をつないで実行すること。SSP を読み込んで連成を動かす道具は、このリポジトリで使っておらず未実行。
- 一般の SSP。部品は 2 つ、FMU は 1 つ（`build_ssp.py:40`）で、start を output、end を input に固定する（`build_ssp.py:62`）。仕様より厳しい。
- 単位の次元の等価と換算。文字列の一致だけ（`build_ssp.py:52`、`build_ssp.py:65`）。
- XSD。`--xsd` を付けたときだけ動く（`build_ssp.py:80`）。CI は付けない。

## 構成図

```mermaid
flowchart LR
  SSD["SystemStructure.ssd"] -->|"source"| FMU["resources/Feedthrough.fmu"]
  SSD -->|"ParameterBinding"| SSV["resources/parameters.ssv"]
  SSD -->|"ParameterMapping"| SSM["resources/mapping.ssm"]
  SSD -->|"Connection"| CON["first の出力 から second の入力"]
```

矢印は `.ssd` が何を指すかで、実行の流れではない。

## 実行

```bash
python3 src/Python/figures/fig_ssp_tree.py
python3 scripts/fetch_reference_fmu.py
python3 src/Python/ssp/build_ssp.py data/cache/fmi-ssp/two.ssp
.venv/bin/python src/Python/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/two.ssp
```

1 本目は図と CSV を作る。2 本目は参照 FMU と公式 XSD を取得し（ネットワーク）、3 本目は `.ssp` を作って検査し、4 本目は XSD も見る（lxml が要る）。

## 期待結果と図の読み方

![SSP の ZIP のツリーと、SystemStructure.ssd が 2 つの部品をつなぐ様子](../../data/ssp-tree/ssp_tree.svg)

左は ZIP のエントリ 4 つで、赤の破線の FMU だけリポジトリに無い。右は `.ssd` で、接続が 1 本、binding は `first` にだけある。数は `data/ssp-tree/ssd_elements.csv`。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| 図と、要素・確認の数 | 実行した（手元、標準ライブラリ） | 図のモジュール（S087） |
| SSP の構造の検査 5 件 | CI で実行 | run 46887221268 の `fmi` ジョブ |
| XSD つきの検査 | 実行した（手元、`SSP 2.0 XSD valid`）。CI は未実行 | 作業記録 |
| SSP を読む実行器、連成の実行 | 未実行 | 道具を使っていない |

## よくある誤りと切り分け

- `unexpected, missing, or duplicate archive entries`: ZIP のルートか名前が違う（`resources/` の付け忘れ、フォルダごとの圧縮）。確認: `python3 -m zipfile -l two.ssp`。
- `connector unit does not match FMU`: 単位が FMU の宣言と違う。FMU に単位が無ければコネクタにも書かない。確認: `modelDescription.xml` の `unit`。
- `invalid mapped parameter`: `.ssm` の `source` が `.ssv` に無いか、`target` が parameter でない。

## 演習

[演習 24](../exercises/24-ssp.md) の 5 問と発展 1 問。

図解は [ch24-ssp-zip-structure.html](../figures/explainers/ch24-ssp-zip-structure.html)。ノートは `src/marimo/ch24_ssp_tree.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- `.ssp` は ZIP で、ルートの `SystemStructure.ssd` が部品とつなぎ方、`resources/` が FMU とパラメータを持つ。
- この例はエントリ 4 つ、部品 2、コネクタ 2、接続 1。検査の 16 の確認は構造で、実行しない。
- 構造の検査は CI で実行。SSP を実行する道具は未実行。

次は [25 協調シミュレーションの master](25-cosimulation.md)。

## 制約と出典

- 確認日: 2026-12-02 UTC。SSP 2.0 と、この例（FMI 2 の Co-Simulation、Real）だけ。
- 【未確認】: `.ssv` の章は冒頭しか読んでいない。
- [250] <https://github.com/modelica/ssp-standard/blob/v2.0/docs/3___packaging.adoc>
- [251] <https://github.com/modelica/ssp-standard/blob/v2.0/docs/5___ssd.adoc>
- [252] <https://github.com/modelica/ssp-standard/blob/v2.0/docs/7___ssm.adoc>
- [253] <https://github.com/modelica/ssp-standard/blob/v2.0/docs/1___overview.adoc>

[//]: # (chapter-type: v2)
