# Modelicaの文法と方程式

## 学習目標・前提・時間

- クラスの種類と変数の接頭辞を、`package.mo` の宣言から読み分けられる。
- `equation` と `algorithm`、`start` と `fixed` の違いを説明できる。
- model の未知数と方程式を数え、同数であることを確かめられる。

前提は [01](01-learning-path.md) と [02](02-environment.md)。時間は 60 分。次は [04](04-acausal.md) です。

## 原理: クラスの種類と宣言の接頭辞

Modelica の定義はすべてクラスで、用途を絞った 7 つの種類があります [180]。[package.mo](../../src/Modelica/ModelicaLearningJP/package.mo) は 1 つの package に 8 つの model を並べたものです。

| 種類 | 役割 | 例 |
| --- | --- | --- |
| model | 方程式でふるまいを書く | `RC`（`package.mo`） |
| block | 入力と出力の向きを決めた model | `Modelica.Blocks`（06・07 章） |
| connector | 接続の端子。式を持たず変数だけ | `Modelica.Electrical.Analog.Interfaces.Pin` |
| package | 名前の入れ物 | `ModelicaLearningJP` |
| function | `algorithm` で値を返す | 下の `twice`（手元の omc で実行。`twice(3.0)` は 6.0） |
| record | 値の束 | この章では使わない |
| type | 型の別名。単位や範囲をまとめる | `Modelica.Units.SI.Temperature` |

| 接頭辞 | 意味 | 例 |
| --- | --- | --- |
| `parameter` | 初期化のときに値が決まり、実行中は変わらない [180] | `parameter Real R(unit="Ohm")=1;` |
| `constant` | 実行中も変わらない定数 [180] | この教材の model では使わない |
| `input` `output` | 外から受ける量、外へ出す量 | 06 章 |
| `flow` `stream` | コネクタの変数。名前だけ | `flow SI.Current i`（`Pin`）。04 章 |

接頭辞の無い `Real` は時間で変わる変数で、後で数える**未知数**です。

## 式の導出と単位の確認

`package.mo` の `RC` の全文です（実在のファイルから）。

```modelica
  model RC
    parameter Real R(unit="Ohm")=1;
    parameter Real C(unit="F")=1;
    parameter Real V(unit="V")=1;
    Real v(unit="V", start=0, fixed=true);
  equation
    C*der(v)=(V-v)/R;
    annotation(experiment(StopTime=5));
  end RC;
```

1. `C*der(v)=(V-v)/R;` は左右が等しいという関係で、代入ではありません。`der(v)` は v の時間微分です。
2. 左辺は F×V/s = C/s = A、右辺は V/Ω = A で、両辺とも A です。
3. 単位は `unit="V"` の属性か、`SI.HeatCapacity`（J/K）のような型で書きます。手元の MSL の `Units.mo` では、`Temperature` は単位 K・下限 0 の `Real` の型です。
4. `annotation(...)` は停止時刻（`experiment(StopTime=5)`）や使う MSL の版（`uses`）をツールに伝える欄で、式ではありません [307]。

## equation と algorithm

`equation` 節の式は順序のない同時に成り立つ関係です [181]。`algorithm` 節は `:=` の代入を書いた順に実行します [183]。次は説明用で、`package.mo` に無く、手元の omc で実行しました。

```modelica
function twice
  input Real x;
  output Real y;
algorithm
  y := 2*x;
end twice;
```

model の `equation` に `y=twice(x);` と書けば 1 本の方程式で、`twice` の中の代入は数えません。両者を混ぜて因果の向きを勝手に決めないことが大切です。

## 初期値: start・fixed・initial equation

`Real v(unit="V", start=0, fixed=true)` は、`fixed=true` で `start` の値が初期条件になります。付かない `start` は初期化の計算の目安で、`fixed` の既定は parameter が true、ほかは false です [181]。

`der` を付けた変数（状態）の数だけ初期条件が要り、`RC` は 1、`SpringMass` は 2 です。離散変数 `heater` には、`RoomControl` が `when` の `initial()` で最初の値を与えます。`initial equation` 節に式で書く方法もあり、この教材では使わず名前だけです。足りないと OpenModelica は警告を出して `start` の値を使い、多すぎて食い違うと初期化が失敗します。

## 未知数と方程式の数え方

次の 3 つで数えます。

1. 未知数は `parameter`・`constant`・`input` の付かない変数です。`der(v)` は v と別に数えません。
2. 方程式は `equation` 節の式を 1 本ずつ。`when` は中の代入ごとに 1 本です。
3. `connect` は接続集合（つながった端子の集まり）の大きさ k ごとに、電位の等号 k-1 本と `flow` の和 = 0 の 1 本を足します [182]。`Pin` は電位と流れを 1 つずつ持つので k 本です。

シミュレーションする model はフラット化した後で未知数と方程式が同数です [180]。

```mermaid
flowchart LR
  D[宣言] -->|parameter 以外の変数| U[未知数]
  E[equation 節] -->|1 本ずつ| N[方程式]
  C[connect] -->|接続集合ごとに k 本| N
  U --> Q{同数か}
  N --> Q
  Q -->|はい| OK[checkModel が通る]
  Q -->|いいえ| NG[式が足りない、または余る]
```

接続の式の中身は 04 章です。

## 数値例 1: 4 つのモデルを数える

`SpringMass` を数えます。m・k・d は `parameter` で数えません。未知数は x と v の 2 つ、方程式は `der(x)=v;` と `m*der(v)=-k*x-d*v;` の 2 本で、どちらも `fixed=true` です。`RoomControl` は、未知数が T と `heater`、方程式が `when` の中の `heater=...` と `C*der(T)=...` の 2 本です。

| モデル | 未知数 | 数 | 方程式の数 | 初期条件の数 |
| --- | --- | --- | --- | --- |
| RC | v | 1 | 1 | 1 |
| SpringMass | x, v | 2 | 2 | 2 |
| HeatCapacity | T | 1 | 1 | 1 |
| RoomControl | T, heater | 2 | 2 | 1 |

4 つとも同数です。CI の checkModel は `Class ModelicaLearningJP.RC has 1 equation(s) and 1 variable(s).` のように同じ数を印字しました（CI、run 46891730483）。表は `src/Modelica/model_counts.py` の出力で、`tests/test_modelica_model_counts.py` が一致を見ます。

## 数値例 2: connect が足す式

`RCComponents` は MSL の部品で RC 回路を作り、自分の変数と式は無く `connect` だけです（`package.mo` から）。

```modelica
    connect(source.p, resistor.p);
    connect(resistor.n, capacitor.p);
    connect(capacitor.n, source.n);
    connect(source.n, ground.p);
```

端子は 7 個、接続集合は 3 つで、大きさは 2（source.p と resistor.p）、2（resistor.n と capacitor.p）、3（capacitor.n と source.n と ground.p）です。足される式は 2+2+3 = 7 本（電位の等号 1+1+2 = 4、`flow` の和 3）で、端子の数と同じです。OpenModelica は全体を 23 の式と 23 の変数と数えます（CI、run 46891730483）。残りは部品の中の式で、内訳は [04](04-acausal.md) です。

## 実行

```bash
python3 src/Modelica/model_counts.py
python3 -m unittest tests.test_modelica_model_counts -v
omc src/Modelica/ModelicaLearningJP/check.mos
```

1 本目は各 model の数を表にし、2 本目は本文の表との一致を試験します。3 本目は OpenModelica が要り、`has N equation(s) and N variable(s)` を印字します。

## 期待結果と図の読み方

この章は数えるだけで、時間応答は 05・08 章の図です。例外は下の `RC`。

| 確かめること | 期待 | 区分 |
| --- | --- | --- |
| `model_counts.py` の 4 つの model | 未知数と方程式が 1/1、2/2、1/1、2/2 | 手元で実行（Python、正規表現） |
| `RCComponents` の接続集合と式 | `[2, 2, 3]` と 7 | 手元で実行（同上） |
| checkModel の印字 | 4 つとも同数、`RCComponents` は 23 と 23 | CI の既存の記録（run 46891730483）。手元の omc 1.27.2 でも 8 つの model で同じ（`data/modelica-results/counts.csv`） |

Python の一致は OpenModelica が通した証拠ではありません。

| `RC` と `RCComponents` の実行結果（手元の omc 1.27.2・MSL 4.1.0、2026-12-09） | 読み方 |
| --- | --- |
| ![RC と RCComponents の OpenModelica の結果](../../data/modelica-results/rc_omc.svg) | 3 本の線が重なります。解析解との最大差は 2.72e-6 V、`RCComponents` との差は 0 で、CI の 2.7e-6 と 0 に合います。 |

## よくある誤りと切り分け

- 症状: 式が 1 本足りない。原因: 宣言した変数に式が無い。確認: `Real` の宣言を数え、`equation` の式と対応づけます。
- 症状: 初期値が思った値にならない。原因: `start` だけで `fixed=true` が無い。確認: 状態の数と `fixed=true` の数を比べます。
- 症状: `equation` に `y := 2*x;` と書いて構文エラー。原因: `:=` は `algorithm` の代入。確認: 最初の構文エラーの行を見ます。

## 演習

[演習 03](../exercises/03.md) の「単位」「数える」「接続の式」「初期条件」「誤りの指摘」と発展問題の 6 問。

図解は [ch03-declaration-equation-count.html](../figures/explainers/ch03-declaration-equation-count.html)、ノートは `src/marimo/ch03_declaration_equation_count.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- model は宣言（未知数）と `equation`（方程式）でできていて、同数です。`RC` は 1 と 1、`SpringMass` は 2 と 2 です。
- `equation` は同時に成り立つ関係、`algorithm` は順に実行する代入です。状態の数だけ初期条件が要ります。
- `connect` は接続集合の大きさ k ごとに k 本の式を足します。`RCComponents` は 7 本です。

次は [04](04-acausal.md) です。

## 制約と出典

- 確認日: 2026-12-02。Python 3.12 で数えた（手元）。CI は OpenModelica 1.27.2。
- 範囲: 数え方は字面の規則で、配列・`for`・`if` 方程式・`initial equation` は扱いません。
- 12-03 までは「要求した 4.0.0 の代わりに 4.1.0 を使う」と印字された。`SI` の型は手元の 4.0.0+maint.om の `Units.mo` を読み、3 型は v4.1.0 と同一です。
- [51] [Modelica Language Specification 3.6](https://specification.modelica.org/maint/3.6/)（要旨、2026-12-02）。
- [180] [Classes, Predefined Types, and Declarations](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（2026-12-02 UTC。4.6 の特殊クラス、4.4 の parameter、4.7 の balanced。要約モデル経由）。
- [181] [Equations](https://specification.modelica.org/maint/3.6/equations.html)（同。8 章の式に順序が無いこと、8.6 の初期化）。
- [182] [Connectors and Connections](https://specification.modelica.org/maint/3.6/connectors-and-connections.html)（同。9.2 の接続の式）。
- [183] [Statements and Algorithm Sections](https://specification.modelica.org/maint/3.6/statements-and-algorithm-sections.html)（同。11 章の algorithm は書いた順に実行）。
- [307] 仕様 18.4・18.8（12-09。本文）。

[//]: # (chapter-type: v2)
