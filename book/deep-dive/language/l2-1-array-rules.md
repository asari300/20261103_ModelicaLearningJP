# L2-1 配列の規則と条件付き宣言

- 段: L2（規則と、壊れ方・直し方）
- 前提: [L1-1 配列と for 方程式](l1-1-arrays-for.md)（配列の宣言・`size`・`for` 方程式・式と変数の数の数え方）
- 読む時間: 約 30 分
- ここで分かること:
  - 配列の大きさが決まる規則（parameter の式・`:` の推論）と、大きさを決めるパラメータが実行のときに変えられないこと
  - スライス（`T[2:N-1]`・`tab[:, 1]`・`end`）で `for` を配列方程式に書き換えるとき、式の数がどう数えられるか
  - `if` 方程式の枝の式の数が、条件が parameter のときだけ違ってよいこと。条件付きの部品を足すと式と変数が何本増えるか、壊れたときの診断

## 配列の大きさが決まる規則

`Real T[N]` の `N` は parameter か constant の式でなければなりません [1158]。大きさを `:` にすると、束縛の式（`= {1.4, 0.8, 0.12}` など）から決まります。ほかの式や algorithm からは決まりません [1154]。`SizeInferred` は `parameter Real a[:] = {1.4, 0.8, 0.12}`、`parameter Integer n = size(a, 1)`、`Real b[n] = 2 * a` と書き、`b` の合計は 4.64 で、`a` の和 2.32 の 2 倍でした。

大きさが変数のとき、`Integer n = 3; Real a[n];` は検査で止まります。診断は `Dimensions must be parameter or constant expression (in n).` です（`BrokenVarSize`）。

大きさを決めるパラメータは、翻訳のときに値が要ります。この教材では `N` を、派生クラス（`model W = WallSlice(N = 16);`）で変えました。実行のときの `-override=N=16` は、手元の omc では警告になり、結果は 8 セルのままでした。警告は `It is not possible to override the following quantity: N` と `It seems to be structural, final, protected or evaluated or has a non-constant binding.` です。大きさに関わらない `Tleft` の `-override=Tleft=2` は効きました。式が線形なので、全部の行・全部のセルで `T` は元の 2 倍になり、差は 2.6e-9 K でした。

## スライスで for を配列方程式に書く

`WallSlice` は、L1-1 の `WallDirect` の内側の `for` を、スライスの配列方程式 1 本に替えます。

```modelica
C * der(T[1]) = 2 * G * (Tleft - T[1]) + G * (T[2] - T[1]);
C * der(T[2:N - 1]) = G * (T[1:N - 2] - T[2:N - 1]) + G * (T[3:N] - T[2:N - 1]);
C * der(T[N]) = G * (T[N - 1] - T[N]) + 2 * G * (Tright - T[N]);
```

配列方程式は要素ごとのスカラー方程式に展開されます。内側の式は N - 2 本で、全部で 1 + (N - 2) + 1 = N 本です。checkModel は、N = 2、4、8、16 のすべてで式 N・変数 N を数えました。`WallDirect` との最大差は、N = 8 と 16 で、全部の行・全部のセルで 0 K でした。

添字の数が次元の数より少ないと、後ろの添字は `:` と読まれます [1154]。`SliceProbe` は 3 × 2 の表 `tab`（層の k と ρ）を持ち、`tab[:, 1]` が k の 3 つ組、`tab[2, :]` が 2 行目で、`sum(tab[:, 1])` は 2.32、`sum(tab[2:3, 1])` は 0.92 でした。`end` は、その次元の大きさです [1154]。`tab[2:end, 1]` は `tab[2:3, 1]` と同じで、`tab[end, 2]` は 500 でした（`SliceEnd`）。

大きさの合わないスライスは検査で止まります。`BrokenSliceSize` は、右辺を `T[1:N - 1]` と書いた（左辺は `T[2:N - 1]`）モデルで、診断は `Cannot resolve type of expression ...` と、`The operands have types Real[7], Real[6].` でした。N = 8 で、7 個と 6 個の差は 1 です。診断は添字を展開した式を出します。型の `Real[7]` と `Real[6]` の個数を比べます。

## if 方程式の枝の式の数

仕様は、`if` 方程式の条件が parameter の式だけではないとき、全部の枝で式の数が同じでなければならないと定めます [1155]。条件が parameter の式だけなら、選ばれない枝は使われず、式の数は違ってよいことになります。

`WallIfN` は、L1-1 で書けなかった N = 1 を、`if N == 1 then` の枝で書きます。N = 1 の枝は 1 本、それ以外の枝は端の 2 本と `for` で N 本で、枝の式の数が違います。N = 1、2、4、8 で、式・変数の数は N・N でした。選ばれない枝は `T[2]` を読みますが、N = 1 でも検査は通りました。N = 1 は、1 つのセルが両面から 2G で結ばれる式で、厳密解 `0.5 (1 - exp(-4 G t / C))` との最大誤差は 1.6e-10 K でした。N = 8 の `WallDirect` との最大差は 0 K です。

条件が時間で変わると、枝の式の数は同じでなければなりません。`BrokenIfVarying` は、`x > 0.5` の枝に式 2 本、else に 1 本を書きました。手元の omc は checkModel を「式 2・変数 2」で通し、実行のときに `Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).` で止めました。「枝の数が違う」とは言わず、警告は変数 `x` を名指しし、式 1 が解く先として `y` を挙げます。

## 条件付き宣言

部品の宣言に `if` を付けると、条件が偽のとき、その部品と接続が消えます [1158]。条件は parameter の式です。`CondLoad` は、熱容量・熱コンダクタンス・外気温の部品に、`FixedQ gain if withGain;` の熱源を足したモデルです。

```modelica
FixedQ gain if withGain;
equation
  connect(gain.p, room.p);
```

`withGain = false` で式・変数は 9・9、`true` で 11・11 で、2 つ増えました。増えた分の内訳は `gain` の式 1 本と、接続の点に足す温度の等式 1 本です。室温は 0 K から、`Ts + Qs/G` に指数で近づきます。外気 10 K・500 W・50 W/K で、熱源なしは 10 K、ありは 20 K です。厳密解との最大誤差は、なしが 4.8e-9 K、ありが 9.6e-9 K でした（許容 1e-7 K）。

![熱源の有無による室温。点は omc、線は厳密解](../../../data/language-arrays-records-fig/l21_cond.svg)

条件付きの部品は、修飾と接続にしか使えません [1158]。`BrokenCondRef` は、`Real Qshow = gain.p.Q;` を足しました。`withGain = true` では 12・12 で通り、`false` で初めて止まり、診断は `'gain.p.Q' refers to a component with a false condition.` でした。仕様は条件の真偽によらず違法と書くので、`true` で通ったことは正しさの証拠になりません。

| モデル | 何を壊したか | 診断の鍵の文（1.28.0-dev.beta.2） |
| --- | --- | --- |
| BrokenVarSize | 配列の大きさが変数 | `Dimensions must be parameter or constant expression (in n).` |
| BrokenSliceSize | 配列方程式の両辺の大きさが違う | `The operands have types Real[7], Real[6].` |
| BrokenIfVarying | 時間で変わる条件で枝の式の数が違う | `Too few equations, under-determined system. The model has 1 equation(s) and 2 variable(s).` |
| BrokenCondRef | 条件付き部品を式で読む | `'gain.p.Q' refers to a component with a false condition.`（`withGain = false` のとき） |

1.27.2 でも鍵の語は同じで、`BrokenSliceSize` は末尾に `in component <NO_COMPONENT>` が付きます。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/arrays/`](../../../src/Modelica/language-experiments/arrays/WallSlice.mo)、記録は [`data/language-arrays/`](../../../data/language-arrays/l21_counts.csv)（`l21_*.csv`、`l21_diag.json`、`provenance_s255.json`）です。omc は 1.28.0-dev.beta.2（手元）で、method は `dassl` を明示しました。**CI の 1.27.2（run 52441958705）でも、照合は通りました。** CI はノート `src/marimo/dd_language_arrays.py` の omc のセルで、式と変数の数・厳密解との最大誤差・スライスの値を照合し、壊したモデルは「結果が出ない」だけを見ます。

```bash
python3 src/Modelica/language-experiments/arrays/refresh_arrays_l12_l21.py
.venv/bin/python src/Python/figures/fig_language_arrays_l12.py
.venv/bin/python -m unittest tests.test_language_arrays_l12_l21
```

## よくある誤り

- 「`N` は実行のときに変えられる」: 配列の大きさを決める `N` は、翻訳のときに決まります（`-override` は警告で、結果は元の大きさ）。変えるのは派生クラスの修飾。
- 「スライスの両辺は個数が合えばよい」: `T[2:N - 1]` は N - 2 個で、右辺の `T[1:N - 1]` は N - 1 個です。範囲の両端を引き算で確かめます。
- 「`if` 方程式の枝は、いつでも式の数が違ってよい」: 条件が parameter の式だけのときです。時間で変わる条件は同じ数にします。
- 「`true` で通ったので、条件付き部品を式で読んでよい」: `false` で壊れます。

## もっと深く

- 配列を返す関数・`input Real x[:]`: L2-2（準備中）
- 式の過不足の読み方と直し方: L2-8（準備中）
- 壁の分割と収束: [L1-1](l1-1-arrays-for.md)・[hvac L2-12](../hvac/l2-12-wall-finite-difference.md)
- 確かめる問い: [exercises/arrays.md](exercises/arrays.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52441958705（main の 335b9c6）の `openmodelica` ジョブ。診断の文面の写しは `data/language-ci-1272/diag_run52441958705.csv`（出どころは同じフォルダの `provenance.md`）。式と変数の数は、WallSlice（N = 2・8）、WallIfN（N = 1・4・8）、CondLoad（9・11）、SliceProbe（11）、SizeInferred（4）、SliceEnd（5）、BrokenCondRef（false で 10）、BrokenIfVarying（2）で 1.28.0-dev と同じ。値が合ったのは、壁と CondLoad の厳密解、`WallDirect` との最大差、SliceProbe の `sCol`・`sTail`・`nRows`・`nCols`、SizeInferred の `b[1]`・`b[3]`・`total`。結果の csv に `col`・`row`・`tail`（スライスそのもの）と SliceEnd の全部の列は無く、値は確かめられていない。表を束縛した変数のうち、式で計算した変数（`sum(...)`・`2 * a`）は出て、パラメータの要素・スライスにそのまま等しい変数は出ない、という見え方だった。原因（別名の除去か、出力の絞りか）は【未確認】。
- [1154] [Modelica Language Specification 3.6 の第 10 章 Arrays](https://specification.modelica.org/maint/3.6/arrays.html)（確認日 2026-12-29。10.1 の配列の宣言（`:` の大きさの決まり方）、10.5 の添字と `:`、10.5.2 の `end` を読んだ）。
- [1155] [Modelica Language Specification 3.6 の第 8 章 Equations](https://specification.modelica.org/maint/3.6/equations.html)（確認日 2026-12-29。8.3.4 の if 方程式（parameter でない条件では各枝の式の数が同じ）を読んだ）。
- [1158] [Modelica Language Specification 3.6 の第 4 章 Classes, Predefined Types, and Declarations](https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html)（確認日 2026-12-29。4.4.2 の配列の大きさ（parameter の式）と、4.4.5 の条件付き部品の宣言を読んだ。章の他の節は読んでいない）。
- 厳密解（単一セルと熱源つきの室の指数）は、このページの導出と実験で、出典に結び付けていない。
- 【未確認】`-override` が構造的なパラメータを受け付けない規則の出典（OpenModelica の手引き）。`-override` の 2 つの実行は 1.27.2 では動かしていない。if 方程式の枝の数の違反を omc が直接指摘しない理由。
