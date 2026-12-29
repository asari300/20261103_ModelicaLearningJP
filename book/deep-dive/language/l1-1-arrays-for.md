# L1-1 配列と for 方程式

- 段: L1（もう少し詳しく）
- 前提: [03 文法と方程式](../../chapters/03-language.md)の `equation` と `algorithm`（`03-language.md:55`）と、式と未知数の数え方。03 章は配列・`for` を扱わない（`03-language.md:174`）。[10 建物の熱と室温制御](../../chapters/10-building-thermal.md)の 1 つの熱容量 `C*der(T)=G*(Tout-T)+Q`。微積分の初歩
- 読む時間: 約 25 分
- ここで分かること:
  - 配列の宣言・`size`・`fill`・`sum`・範囲（`1:N-1`）の読み方と、1 から数える添字の約束
  - `for` 方程式が式を何本に増やすか。壁を N 個のセルに分けたとき、式と変数の数が N でどう増えるか。端のセルの書き方で数がどう変わるか
  - 式の過不足・添字の範囲外のとき、omc の診断のどこを読めば原因に着くか

## 配列の宣言と、1 から始まる添字

`parameter Integer N = 8;` と書き、`Real T[N];` と宣言すると、`T` は N 個の要素を持つ配列です。添字は 1 から N までで、下限は 1 です [1154]。`size(T, 1)` は 1 次元目の要素数、`fill(0.5, N)` は N 個の 0.5、`sum(z)` は要素の和、`{i for i in 1:N}` は 1 から N までの配列です。

範囲 `1:N-1` は `1:(N-1)` と読みます。範囲を作る演算子は加減算より優先順位が低いからです [1156]。N = 5 のとき、要素は 1 から 4 までの 4 個です（`size(1:N - 1, 1)` が 4、最後の要素が 4）。`(1:N) .- 1` は 0 から N - 1 までの N 個の配列で、最初の要素（添字 1）は 0 です。`-` は同じ大きさの配列どうしの引き算で、スカラーを引くには要素ごとの `.-` を使います [1154]。`(1:N) - 1` と書くと、omc は式の型を決められないと返し、モデルを検査できません（下の表）。

## for 方程式は添字ごとに式を 1 本増やす

`for` 方程式は範囲の値ごとに 1 本のスカラー方程式に展開されます。範囲は parameter の式でなければならず、ループの変数に代入はできません [1155]。`algorithm` の `for` 文は範囲に parameter の制限がなく、代入を順に実行します [1157]。

`ArrayOps` は、同じ積 `w[i]*v[i]` を 2 通りに書きます。`equation` の `for` で `z[i]` を、`algorithm` の `for` で `y[i]` と累計 `dotLoop` を求め、`dotSum = sum(z)` と比べます。N = 5 では `dotLoop` と `dotSum` はどちらも 7.5 でした。checkModel が数えた式は 12 本です。`equation` 側の 6 本（`z` の 5 本と `dotSum`）を引くと、`algorithm` の節は、代入する `y` の 5 個と `dotLoop` で 6 本分と読めます。この読みは数の突き合わせで、仕様の根拠は出典の節です。

## 壁を N 個のセルに分ける

厚さ 0.2 m のコンクリート（熱伝導率 1.4 W/(m·K)、密度 2240 kg/m³、比熱 840 J/(kg·K)）の壁を考えます。物性は [hvac L2-12](../hvac/l2-12-wall-finite-difference.md) と同じです。左の面を 1 K、右の面を 0 K に保ち、壁の中は 0 K から始めます。N 個のセルの中心の温度を `T[1..N]` とします。セルの熱容量 `C = ρ c Δx`、隣の中心の間の熱コンダクタンス `G = k/Δx` として、内側のセルの式は 10 章の式を 2 方向に並べた形です。

```modelica
C * der(T[1]) = 2 * G * (Tleft - T[1]) + G * (T[2] - T[1]);
for i in 2:N - 1 loop
  C * der(T[i]) = G * (T[i - 1] - T[i]) + G * (T[i + 1] - T[i]);
end for;
C * der(T[N]) = G * (T[N - 1] - T[N]) + 2 * G * (Tright - T[N]);
```

端のセルは面までの距離が半分なので、コンダクタンスは `2*G` です。これが `WallDirect` で、端のセルを `for` の外に 2 本、内側を `for` で N - 2 本書きます。式は N 本、変数 `T[i]` は N 個です。もう 1 つの `WallFaceFlux` は面を通る熱流 `q[1..N+1]` も未知数にします（`q[1]`・`q[N+1]` は面の式、`for i in 2:N` が内側の面、`for i in 1:N` がセルの収支）。式は 2N + 1 本、変数も 2N + 1 個です。手元の omc（1.28.0-dev.beta.2）の checkModel が数えた式の数は、どの N でも予想と一致しました。

| N | WallDirect の式・変数 | WallFaceFlux の式・変数 |
| --- | --- | --- |
| 2 | 2・2 | 5・5 |
| 4 | 4・4 | 9・9 |
| 8 | 8・8 | 17・17 |
| 16 | 16・16 | 33・33 |
| 32 | 32・32 | 65・65 |

端を別に書く `WallDirect` は N = 1 では書けません。`i = 1` の式が `T[2]` を読むので、検査は添字の範囲外で止まりました（下の表）。

## 厳密に決まる量と比べる

実験の注釈は `StopTime = 7200`、`Tolerance = 1e-10`、`Interval = 60` で、実行の method は `dassl` を明示しました。手元の版は method を渡さないと `cvode` を選びます（実行のログ）。1.27.2 の既定は `dassl` で、これは別の記録（ソルバーの L3-1）によります。

比べる相手は 3 つあります。(1) 定常の直線。`initial equation` の `for` で `der(T[i]) = 0` と置くと、初期値が定常解になります。N = 32 でも直線との最大誤差は 2.5e-14 K でした。(2) N 個の式（常微分方程式）の厳密解。セル中心の式の固有ベクトルは `sin(nπx/L)` で、固有値は `-(4α/Δx²) sin²(nπ/(2N))` と書けるので、omc との最大差が測れます。最大差は 8.2e-11〜8.1e-10 K で、ソルバーの誤差です。(3) 熱伝導方程式の連続の解析解（フーリエ級数）。これとの最大誤差がセルに分けたことによる空間の誤差です。3600 s から 7200 s までの全部の行・全部のセルで測りました。

| N | 連続の解析解との最大誤差（K） | N を 2 倍にした次数 |
| --- | --- | --- |
| 2 | 1.23e-1 | |
| 4 | 2.86e-2 | 2.10 |
| 8 | 7.79e-3 | 1.88 |
| 16 | 1.91e-3 | 2.03 |
| 32 | 4.74e-4 | 2.01 |

N を 2 倍にすると誤差は約 1/4 になり、次数は 2 に近い値でした。ソルバーの差はどの N でも空間の誤差より 5 桁以上小さい値です。2 通りの書き方（N = 8）の結果の最大差は 2.4e-15 K で、式の数が違っても同じ壁を表しています。

![セル数 N に対する最大誤差。傾き -2 の点線に沿って下がる](../../../data/language-arrays-fig/l11_error.svg)

![7200 s のセルの温度。N = 4 と 8 の点が連続の解析解の曲線の周りにある](../../../data/language-arrays-fig/l11_profile.svg)

## 壊した例を読む

どれも結果が出ません。手元の omc の診断の文です（パスは置き換えました）。

| モデル | 何を壊したか | 式・変数 | 診断の鍵の文（1.28.0-dev.beta.2） |
| --- | --- | --- | --- |
| BrokenIndexOverrun | `for i in 2:N` の内側に `T[i + 1]` | 数える前に止まる | `Subscript '9' for dimension 1 (size = 8) of T is out of bounds.` |
| BrokenMissingEq | `for i in 2:N - 2` | 7・8 | `Too few equations, under-determined system. The model has 7 equation(s) and 8 variable(s).` |
| BrokenExtraEq | `T[N] = Tright` を足した | 9・8 | `Too many equations, over-determined system. The model has 9 equation(s) and 8 variable(s).` |
| BrokenRangeMinus | `(1:N) - 1` | 数える前に止まる | `Cannot resolve type of expression (1:N) - 1. The operands have types Integer[N], Integer.` |
| WallDirect（N = 1） | 端のセルを別に書く形 | 数える前に止まる | `Subscript '2' for dimension 1 (size = 1) of T is out of bounds.` |

まず式と変数の数の差を見ます。7 本と 8 個なら 1 本足りません。次に、`for` の範囲と端の式を数えます。`BrokenMissingEq` では、omc は `Variable T[1] does not have any remaining equation` と書きますが、式が無いのは `T[N-1]`（範囲が `2:N - 2` で `T[7]` に届きません）です。診断が名指しする変数は、足りない式の持ち主とは限りません。`BrokenIndexOverrun` の 9 は N + 1 で、範囲の上端に着きます。

診断の文面は版で違います。1.28.0-dev.beta.2 の checkModel は `The model is globally balanced with N equation(s) and variable(s).` と書き、1.27.2 は `Class X has N equation(s) and N variable(s).` と書きます。鍵の語は 2 つの版で同じです（[L1-5](l1-5-read-diagnostics.md)）。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/arrays/`](../../../src/Modelica/language-experiments/arrays/WallDirect.mo)、記録は [`data/language-arrays/`](../../../data/language-arrays/errors.csv)（`provenance.json` に版と実行の条件）です。omc は 1.28.0-dev.beta.2（手元）で実行しました。**CI の 1.27.2（run 52441958705）でも、照合は通りました。** CI はノート `src/marimo/dd_language_arrays.py` の omc のセルを、記録でなく、厳密に決まる量（式と変数の数、定常の直線、N 個の式の厳密解との差）と照合します。許容は `Tolerance` の 1000 倍（1e-7 K）です。

```bash
python3 src/Modelica/language-experiments/arrays/refresh_language_arrays.py
.venv/bin/python src/Python/figures/fig_language_arrays.py
.venv/bin/python -m unittest tests.test_language_arrays
```

1 本目は手元の omc で記録を書き直し、2 本目は図を描き、3 本目は記録と本文の数字・診断の鍵の語を照合します（omc は動かしません）。

## よくある誤り

- 「`1:N-1` は 0 から N - 1 まで」: 範囲は加減算より優先順位が低く、`1:(N-1)` の N - 1 個です（RangeProbe で `size` が 4、最後の要素が 4）。
- 「`(1:N) - 1` で 0 始まりの添字が作れる」: 配列からスカラーを引く `-` は書けません。`.-` を使います。
- 「`for` を 1 つ書けば端も含まれる」: `2:N - 1` は内側だけです。端の式は別に書きます。
- 「診断が名指しした変数に式を足す」: 足りないのは別の変数の式でした。式の数の差と `for` の範囲から探します。

## もっと深く

- 配列の大きさの規則・スライス・条件付き宣言: L2-1（準備中）
- 式の過不足と構造的特異の直し方: L2-8（準備中）
- 壁の周期的な応答と RC の分割の収束: [hvac L2-12](../hvac/l2-12-wall-finite-difference.md)
- 確かめる問い: [exercises/arrays.md](exercises/arrays.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52441958705（main の 335b9c6）の `openmodelica` ジョブで実行した。その診断の文面の写しは `data/language-ci-1272/diag_run52441958705.csv`（出どころは同じフォルダの `provenance.md`）。
- [1154] [Modelica Language Specification 3.6 の第 10 章 Arrays](https://specification.modelica.org/maint/3.6/arrays.html)（確認日 2026-12-26。10.1 と 10.1.1（添字の下限 1）、10.3.1 の `size`、10.6.2 の加減算と要素ごとの `.-` の節を読んだ。章全体は読んでいない）。
- [1155] [Modelica Language Specification 3.6 の第 8 章 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-26。8.3.2 の for 方程式（範囲は parameter の式、ループの変数への代入の禁止）の節を読んだ）。
- [1156] [Modelica Language Specification 3.6 の第 3 章 Operators and Expressions](https://specification.modelica.org/maint/3.6/operators-and-expressions.html)（確認日 2026-12-29。3.2 の演算子の優先順位の表（範囲演算子が加減算より低い）を読んだ。3.2 は、後置の添字 `[]` は成分の参照にしか付けられず、括弧で囲んだ式には付けられないとも書く。RangeProbe の元の形の `(1:N - 1)[N - 1]` は仕様の外の書き方で、omc が受け付けている）。
- [1157] [Modelica Language Specification 3.6 の第 11 章 Statements and Algorithm Sections](https://specification.modelica.org/maint/3.6/statements-and-algorithm-sections.html)（確認日 2026-12-29。11.2.2 の for 文（範囲に parameter の制限が無いこと）と、11.1.2 の algorithm の節を読んだ。11.1.2 は「左辺の変数が N 個の節は N 次元のベクトル方程式として並べ替えに入る」と書く。y のような配列の要素を 1 つずつ数えるのは、4.7 の「配列をスカラーに展開して数える」と checkModel の 12 本から読んだもので、11.1.2 に明記は無い）。
- 厳密解（フーリエ級数と、セル中心の式の固有値）は、このページの導出と実験で、出典に結び付けていない。
- 1.27.2 のコード生成の不具合: `size((1:N) .- 1, 1)`（配列の式に直接 `size` を掛ける）は、checkModel は通るが、生成された C が宣言の無い関数 `add_alloc_integer_array_scalar` を呼び、clang が `call to undeclared function` で止まる（RangeSizeB と RangeProbeOriginal、run 52441958705）。`size(1:N - 1, 1)`・`(1:N - 1)[N - 1]`・`((1:N) .- 1)[1]` を 1 本ずつ書いたモデルは通った（RangeSizeA・RangeSubscriptLast・RangeSubscriptFirst）。元の RangeProbe（run 51850642662 でビルドに失敗）の原因は、この `size((1:N) .- 1, 1)` の 1 本。今の RangeProbe は配列の変数に入れてから読む形で、1.27.2 でも結果が出た。1.28.0-dev.beta.2 では 6 モデルすべて結果が出る。
- 1.27.2 の checkModel は、式の数が合わない BrokenMissingEq（7・8）と BrokenExtraEq（9・8）も `completed successfully` と数だけを返し、止めるのは実行の段の `Too few equations` と `Too many equations` です。数・位置・鍵の文は 1.28.0-dev と同じです。
- 【未確認】OpenModelica の手引きの診断の節。1.27.2 の文面を作る omc の版の内部（`size` の不具合の修正の有無）。
