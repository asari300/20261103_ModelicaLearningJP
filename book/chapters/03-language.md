# Modelicaの文法と方程式

## 目標と前提
40分。01〜02章を終え、宣言と方程式を読み分けます。型、定数、単位の役割を説明できることが目標です。

## modelとpackage
`model` は物理モデルをまとめ、`package` は関連する定義をまとめます。[1] [package.mo](../../src/Modelica/ModelicaLearningJP/package.mo)にはRCなど複数のmodelがあります。

## 変数とparameter
`parameter Real R(unit="Ohm")=1;` は抵抗Rの設定値です。`Real v(unit="V")` は電圧で、時間と共に変わります。単位属性は読み違いの防止に役立ちますが、実行前に数値と単位を確認します。

## 方程式は代入ではない
`C*der(v)=(V-v)/R;` は左右が等しいという関係です。`der(v)` は電圧vの時間微分、CはF、RはΩ、Vは入力電圧です。式の両辺は電流Aになります。

```mermaid
flowchart LR
  V[入力電圧 V] --> R[抵抗 R]
  R --> C[容量 C]
  C --> v[電圧 v]
```

電流を通じて電圧が変化する関係を概念的に表します。

## equationとalgorithm
`equation` 節は関係式を表します。`algorithm` 節は代入を順番に並べる手続きです。[1] 同じ数学的意味にできても、記述方法を混ぜて因果方向を勝手に決めないことが大切です。

## 初期値
`start=0, fixed=true` は初期化時にvを0 Vに固定する指定です。初期条件が過不足だと初期化に失敗したり意図しない結果になるため、未知数と条件を確認します。

## 実行と期待結果
`python3 src/Python/examples/basics.py` は同じRC方程式を数値比較し、t=0で0、長時間後に1へ近づくCSVを出力します。[コード](../../src/Python/examples/basics.py)。Modelica版の実行は別途OpenModelicaが必要です。収録packageの8モデルはCI（OpenModelica 1.27.2、S012）で実行しています。

## エラーと演習
型名やセミコロンを間違えたときは最初の構文エラー行から直します。[演習03](../exercises/03.md)で単位を確かめましょう。解答例は演習にあります。

## 版と出典
確認日 2026-11-05 UTC。説明はModelica 3.6仕様に基づきますが、ツール別の対応範囲は別確認です。[1] [Modelica Language Specification 3.6](https://specification.modelica.org/maint/3.6/)。

### class・model・packageとalgorithmの具体例
`class` は一般のクラス、`model` は物理モデル向けの制約付きクラス、`package` は型やモデルの名前空間です。以下は文法を読むための独立例で、収録packageのクラスではなく実行未確認です。

```modelica
package LanguageExample
  function twice
    input Real x;
    output Real y;
  algorithm
    y := 2*x;
  end twice;
  model Example
    parameter Real gain=2;
    Real x(start=1, fixed=true);
    Real y;
  equation
    der(x)=-gain*x;
    y=twice(x);
  end Example;
end LanguageExample;
```

`:=` はalgorithm内の順序付き代入、`=` はequationの等式です。xを無次元、時間を秒とするとgainは1/s、yも無次元です。`parameter Real gain(unit="1/s")=2;` と単位を明示できます。`class` を使っても `model` の代わりに何でも書けるという意味ではなく、制約と用途を仕様で確認します。[言語仕様: クラス](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（2026-11-05 UTC参照）。
