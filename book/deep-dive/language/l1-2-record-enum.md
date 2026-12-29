# L1-2 record・enumeration・型の別名

- 段: L1（もう少し詳しく）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の型の一覧（`03-language.md:22` は「record は使わない」、`type` は `SI.Temperature` の 1 行だけ）。[L1-1 配列と for 方程式](l1-1-arrays-for.md)の配列と `for`、式と変数の数の数え方。微積分の初歩（1 次の時定数）
- 読む時間: 約 25 分
- ここで分かること:
  - パラメータの束を `record` にして、表に並べて読む書き方。record の変数と record 方程式が、式と変数の数でどう数えられるか
  - 列挙型の宣言と、`Integer()`・順序・配列の添字としての使い方
  - `type` の別名に単位と `min` を付けるとき、`min` を omc がこの版では検査しないこと

## パラメータの束を record にする

03 章は record を「値の束」と 1 行で書くだけで、使いません。壁の層は熱伝導率・密度・比熱・厚さを 4 つ組で持ちます。層が 3 つなら 12 個のパラメータになり、取り違えやすくなります。`record` は名前つきの値の束です。仕様は record には public の要素だけを置けて、`equation` や `algorithm` の節は書けないと定めます [1158]。

```modelica
record Layer "Properties of one wall layer"
  parameter Conductivity k "Thermal conductivity";
  parameter Real rho(min = 0, unit = "kg/m3") "Density";
  parameter Real c(min = 0, unit = "J/(kg.K)") "Specific heat";
  parameter Real d(min = 0, unit = "m") = 0.1 "Thickness";
end Layer;
```

`Layer(k = 1.4, rho = 2240, c = 840)` と書くと、record の値が作れます。名前は record の宣言と同じで、既定値のある `d` は省けます。この生成の仕組み（仕様は暗黙の生成関数と呼ぶ）の詳細は、関数を扱う L2-2 で書きます。

## 列挙型で表の添字をつくる

`type Material = enumeration(Concrete, Brick, Wood);` は、3 つの値を持つ型です。列挙型は配列の添字に使え、宣言は `Real T[Material]`、読み出しは `lib[m]`、繰り返しは `for m in Material loop` と書きます [1154]、[1155]。添字は宣言した列挙型の値でなければなりません。

列挙型は整数ではありません。`Integer(Material.Brick)` は 2（宣言の順番）で、`Material(3)` は `Wood` です [1158]。値には宣言の順序があり、`m < Material.Wood` が書けます [1156]。`EnumProbe` は、`m = Brick` で `Integer(m)` が 2、`Integer(Material(3))` が 3、`m < Wood` が真、`m == Wood` が偽、`k[m]` が 0.8 になりました。

## 3 つの層を 1 つのモデルで書く

`LayerTable` は、`lib[Material]` に 3 つの `Layer` を並べ、層ごとに 1 つの節点（集中定数）として 1 本の式を `for m in Material loop` の中に書きます。

```modelica
parameter Layer lib[Material] = {Layer(k = 1.4, rho = 2240, c = 840), Layer(k = 0.8, rho = 1800, c = 840), Layer(k = 0.12, rho = 500, c = 1600)};
Real T[Material](each start = 0, each fixed = true);
equation
  for m in Material loop
    lib[m].rho * lib[m].c * lib[m].d * der(T[m]) = lib[m].k / lib[m].d * (Tout - T[m]);
  end for;
```

コンクリートの物性は L1-1 と同じです。外の温度が 0 から 1 K へ階段状に変わったとき、各層は `T = 1 - exp(-t/τ)`、`τ = ρ c d²/k` で上がります。τ はコンクリートが 13440 s、れんがが 18900 s、木が 66667 s で、木は 10 時間たっても 0.42 K までしか上がりません。

式の数は層の数の 3 本で、変数も 3 個です。record も列挙型も、式と変数の数を増やしません。record を使わず、スカラーのパラメータ 10 個（物性 9 個と厚さ）と式 3 本で書いた `LayerFlat` と比べると、全部の行・全部の層で最大差は 0 K でした。束ねても結果は変わりません。厳密解との最大誤差は、コンクリート 5.7e-10 K、れんが 1.4e-10 K、木 2.1e-12 K で、許容 1e-7 K より小さい値です。

![3 つの層の温度。点は omc、線は厳密解で、どの層でも重なる](../../../data/language-arrays-records-fig/l12_layers.svg)

## record の変数と record 方程式

record はパラメータだけでなく変数にも使えます。`Node` を `Real T; Real q;` の 2 要素の record とし、`Node a;` と宣言すると、未知数は 2 個です。仕様は式と変数の数を数えるとき、record と配列をスカラーに展開すると定めます [1158]。関数 `midpoint` が `Node` を返すとき、式 `a = midpoint(k, d, 20, 0)` は 1 行でも、スカラー 2 本に数えられます。checkModel は式 2・変数 2 を数え、結果は `a.T` が 10、`a.q` が 280 W/m² でした。厳密な値は、平均温度 (20 + 0)/2 = 10 と、熱流束 1.4/0.1 × 20 = 280 です。

## 型の別名と min

`type Conductivity = Real(final quantity = "ThermalConductivity", final unit = "W/(m.K)", min = 0);` は、`Real` に属性を付けた別名です。単位が式の中でどう検査されるかは L2-5 で扱います。ここで見るのは `min` です。仕様は、`Real` の型が `assert(min <= value and value <= max)` を含むと書きます [1158]。

`TypeMinViolated` は、`k = -1.4` を `Conductivity` に与えました。checkModel も実行も通り、診断は空で、`y = k` は -1.4 でした（omc 1.28.0-dev.beta.2）。`start = -1` に `min = 0` を付けた変数も、同じく通りました。この版では、`min` を検査の代わりにできません。値の制限は `assert` で書きます。1.27.2（CI の run 52441958705）でも検査と実行は通りましたが、`y` の列は無く、値は確かめられていません。

## operator record は名前まで

`operator record` は record に似ていて、中に `operator` クラスを置くと、`+`・`*`・`==`・構築子・`String` などの演算を、その型のために定義できます [1158]、[1159]。仕様の例は複素数 `Complex` です。この教材では書きません。複素数の部品は L3-8 に送ります。

## 壊した例を読む

どれも結果が出ません。手元の omc の診断の鍵の文です（パスは置き換えました）。

| モデル | 何を壊したか | 式・変数 | 診断の鍵の文（1.28.0-dev.beta.2） |
| --- | --- | --- | --- |
| BrokenRecordHalf | 2 要素の record 変数に、1 要素の式だけ | 1・2 | `Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).` |
| BrokenEnumIndex | 列挙型で添字づけた表を整数 `k[2]` で読む | 数える前に止まる | `Subscript '2' has type Integer, expected type enumeration Material(Concrete, Brick, Wood).` |
| BrokenEnumCompare | 列挙値と整数の比較 `mat == 2` | 数える前に止まる | `Cannot resolve type of expression mat == 2. The operands have types enumeration Material(Concrete, Brick, Wood), Integer.` |

`BrokenRecordHalf` は `Variable a.q does not have any remaining equation` も出し、足りない要素が `a.q` だと分かります。record 変数の式は要素の数だけ要ります。2 つ目と 3 つ目は、列挙型を整数の代わりに使えないという規則の裏返しです。列挙値を使うときは `Integer(m)` で整数にします。上の診断は、1.27.2（run 52441958705）でも鍵の語が同じです。`BrokenEnumCompare` だけ、文の末尾に `in component <NO_COMPONENT>` が付きます。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/arrays/`](../../../src/Modelica/language-experiments/arrays/LayerTable.mo)、記録は [`data/language-arrays/`](../../../data/language-arrays/l12_layers.csv)（`l12_*.csv` と `provenance_s255.json`）です。omc は 1.28.0-dev.beta.2（手元）で、method は `dassl` を明示し、`Tolerance = 1e-10` で実行しました。**CI の 1.27.2（run 52441958705）でも、照合は通りました。** CI はノート `src/marimo/dd_language_arrays.py` の omc のセルで、式と変数の数・厳密解との最大誤差（許容 1e-7 K）・`LayerFlat` との最大差を照合します。1.27.2 で値が合ったのは、`kSum` などの計算した変数と、層の温度です。`kSel`（`= k[m]`）と `y`（`= k`）は csv に列が無く、確かめられていません（原因は【未確認】）。

```bash
python3 src/Modelica/language-experiments/arrays/refresh_arrays_l12_l21.py
.venv/bin/python src/Python/figures/fig_language_arrays_l12.py
.venv/bin/python -m unittest tests.test_language_arrays_l12_l21
```

1 本目は手元の omc で記録を書き直し、2 本目は図を描き、3 本目は記録と本文の数字・診断の鍵の語を照合します（omc は動かしません）。

## よくある誤り

- 「record の要素 1 つに式 1 本あれば足りる」: record 変数は要素の数だけの未知数です。2 要素なら式は 2 本（record 方程式でも 2 本に数えます）。
- 「列挙型は整数のように使える」: 添字も比較も、同じ列挙型の値で書きます。整数が要るときは `Integer(m)`。
- 「`min = 0` を付けたから、負の値は弾かれる」: この版は弾きません（`TypeMinViolated`）。`assert` を書きます。
- 「record を使うと式が増える・減る」: 式と変数の数は、スカラーに展開した数のままです。

## もっと深く

- record の生成関数・関数の入出力に record を使う規則: L2-2（準備中）
- 配列の大きさの規則・スライス・条件付き宣言: [L2-1](l2-1-array-rules.md)
- 単位の検査と `displayUnit`: L2-5（準備中）
- 確かめる問い: [exercises/arrays.md](exercises/arrays.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52441958705（main の 335b9c6）の `openmodelica` ジョブ。診断の文面の写しは `data/language-ci-1272/diag_run52441958705.csv`（出どころは同じフォルダの `provenance.md`）。LayerTable・LayerFlat・NodeRecord の式と変数の数・値、EnumProbe の `idx`・`back`・`earlier`・`isWood`・`kSum` の値は合った。結果の csv に列が出た変数は、状態と `der`、`a.T`・`a.q`、式で計算した変数。列が無かったのは `kSel`（`= k[m]`）と `y`（`= k`）で、パラメータにそのまま等しい変数は 1.27.2 の csv に出ない、という見え方だった。原因（別名の除去か、出力の絞りか）は【未確認】。1.27.2 の checkModel は、BrokenRecordHalf（式 1・変数 2）も `completed successfully` と数だけを返し、止めるのは実行の段で、鍵の文は 1.28.0-dev と同じ。BrokenEnumCompare だけ、型の診断の末尾に ` in component <NO_COMPONENT>.` が付く。
- [1154] [Modelica Language Specification 3.6 の第 10 章 Arrays](https://specification.modelica.org/maint/3.6/arrays.html)（確認日 2026-12-29。10.5.1 の Boolean・列挙型の添字の節を読んだ）。
- [1155] [Modelica Language Specification 3.6 の第 8 章 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-29。8.3.2.1 の for 方程式の範囲に列挙型を使えること）。
- [1156] [Modelica Language Specification 3.6 の第 3 章 Operators and Expressions](https://specification.modelica.org/maint/3.6/operators-and-expressions.html)（確認日 2026-12-29。3.5 の関係演算子の節で、列挙型の値の順序が宣言の順であることを読んだ）。
- [1158] [Modelica Language Specification 3.6 の第 4 章 Classes, Predefined Types, and Declarations](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（確認日 2026-12-29。4.6 の record と operator record、4.7 の式と変数の数え方、4.8.1 の Real 型、4.8.5 の列挙型と 4.8.5.2・4.8.5.3 の整数との変換を読んだ。章の他の節は読んでいない）。
- [1159] [Modelica Language Specification 3.6 の第 14 章 Overloaded Operators](https://specification.modelica.org/maint/3.6/overloaded-operators.html)（確認日 2026-12-29。14.1 の概要と目次だけを読んだ。14.2 以降の規則は読んでいない）。
- 層の時定数と厳密解（`T = 1 - exp(-t/τ)`）は、このページの導出と実験で、出典に結び付けていない。
- 【未確認】record の暗黙の生成関数を定める 12.6 の節。`operator` の各規則（14.2 以降）。OpenModelica の手引きの record・列挙型の節。1.27.2 の `y` の値。
