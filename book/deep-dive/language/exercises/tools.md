# 確かめる問い（Modelica 言語と道具の掘り下げ資料）tools

[Modelica 言語と道具の掘り下げ資料](../index.md) の道具の持ち分のうち、書いたページ [L3-5 ライブラリの規約](../l3-5-library-conventions.md)・[L3-7 OMEdit の使い方](../l3-7-omedit.md)・[L2-13 性能の測り方](../l2-13-performance.md) を読んだあとに、手を動かして確かめる問いです。1 ページに 3 問、全部で 9 問あります。本文だけで解けるように作りました。

数値の出どころ: L3-5・L3-7 の「実行」の問いは `src/Python/language/tools.py` の関数を `cd src/Python/language && python3 -c 'import tools; print(...)'` の形で呼びます。新しい依存は要らず、すぐ終わります。MSL も omc も OMEdit も使いません。数えた値は `data/language-tools/` の記録（手元の MSL 4.1.0 の写しと、手引き 1.27 の取得時の本文を数えたもの）から読みます。解答の数字は、試験 `tests/test_language_tools.py` が記録と関数でやり直して照合します。L2-13 の問いは `src/Python/language/performance.py` の関数と `data/language-performance/runs.csv`（手元の omc 1.28.0-dev.beta.2 で測った時間の記録。1.27.2 では未実行）を読み、解答は `tests/test_language_performance.py` が照合します。時間は測り直すと変わるので、問いは記録の値を使います。

問いの種類は手計算・実行・誤りです。解答は末尾にまとめました。先に自分で答えてから見てください。

## L3-5 ライブラリの規約

### 問 L3-5-1（手計算）

MSL 4.1.0 の変換スクリプトの行頭の呼び出しは、`convertClass` が 173、`convertElement` が 101、`convertModifiers` が 29、`convertMessage` が 21 である（`data/language-tools/conversion.csv`）。(a) 合計を求めよ。(b) クラスの改名・移動の規則（`convertClass`）が占める割合を、小数第 3 位まで求めよ。(c) 自動で直せずに通知だけを出す規則（`convertMessage`）の割合も求めよ。

ヒント: 割合は個数を合計で割ります。

### 問 L3-5-2（実行）

`ModelicaLearningJP` の `package.mo` のクラスは `RC`・`SpringMass`・`HeatCapacity`・`RoomControl`・`FluidCircuit`・`RCComponents`・`SpringMassComponents`・`HeatCapacityComponents` の順である。`tools.order_verdict(order, classes)` に、`order` として (a) 同じ順、(b) 逆の順、(c) `RC` を 1 行抜いたものを渡し、それぞれの返り値を読め。(d) 仕様 13.4.1 は、(b) と (c) をどう扱うと書くか。

ヒント: `classes` は上の 8 つの名前の並びです。逆の順は `classes[::-1]` で作れます。

### 問 L3-5-3（誤り）

「`ModelicaLearningJP` は、MSL の約束を全部守っている。クラス名は全部大文字で始まるし、`package.order` もある」という記述を直せ。`data/language-tools/own_library.csv` の `symbol_v`・`version`・`blank_lines` の行を読み、守らない約束を 3 つ挙げよ。

ヒント: 「守る」の行が 5 つあっても、「守らない」の行が 7 つあります。

## L3-7 OMEdit の使い方

### 問 L3-7-1（手計算）

手引きは、OMEdit の実行を 3 段（翻訳・コンパイル・実行）に分ける。(a) Variables Browser でパラメータの値を変えて再実行するとき、やり直す段は何段か。(b) `Evaluate all parameters` を入れた場合、パラメータを変えるのに必要なことを、手引きは何と書くか。(c) 3 段の数は `data/language-tools/omedit_counts.csv` のどの行か。

ヒント: 手引きは、翻訳とコンパイルを省いて実行だけを繰り返すと書きます。`Evaluate all parameters` の項は、「再コンパイルが要る」と書きます。

### 問 L3-7-2（実行）

`tools.read_rows('omedit_counts.csv')` を呼び、(a) perspective の数と、ドッキングできるブラウザの数を答えよ。(b) 4 つの perspective のうち、手引きが「成功した実行のあとで自動で開く」と書くものと、「algorithmic debugger つきで実行したときに開く」と書くものを答えよ。

ヒント: (b) は [L3-7](../l3-7-omedit.md) の「画面の作り」にあります。

### 問 L3-7-3（誤り）

「手引きによれば、OMEdit の図で部品を動かすと、`Placement` の注記が書き換わる。この教材の `RCComponents` を図で開けば、並びがそのまま出る」という記述を直せ。`data/language-tools/own_library.csv` の `diagram` の行を読み、(a) `connect`・`Placement`・`Line` の数、(b) 手引きの OMEdit の章に、図の操作が書き換える注記の記述があるか、を答えよ。

ヒント: 仕様が決めるのは注記の形です。どの操作が書き換えるかは、手引きの記述を読みます。

## L2-13 性能の測り方

### 問 L2-13-1（手計算）

`runs.csv` の `size` の行（3 回ずつ）の中央値は、N = 10 で全体 0.6668 s・C のコンパイル 0.6330 s、N = 800 で全体 3.910 s・C のコンパイル 2.914 s である。(a) 全体の比（N = 800 / N = 10）を小数第 1 位まで求めよ。(b) C のコンパイルが全体に占める割合を、2 つの N で整数 % で求めよ。(c) N の比（80 倍）と (a) を比べ、一言で述べよ。

ヒント: 割合は部分を全体で割ります。

### 問 L2-13-2（実行）

`cd src/Python/language && python3 -c 'import performance as P; r = P.read_runs(); print(P.repeats(r, group="size", N="200")["timeSimulation"]); print([x["timeSimulation"] for x in P.runs_of(r, group="size", N="200")])'` を実行せよ。(a) 実行の時間 `timeSimulation` の中央値と開きを答えよ。(b) 3 つの値から中央値を手で求め、(a) と合うことを確かめよ。(c) 開きは 3 つの値のどの量から作る値か。

ヒント: 開きは（最大 − 最小）を中央値で割った値です。

### 問 L2-13-3（誤り）

「N = 200 の壁を N = 800 にすると仕事が 4 倍になるので、全体の時間も実行の時間も 4 倍になる」という記述を直せ。`size` の中央値から、(a) 全体の時間、(b) 実行の時間 `timeSimulation`、(c) 刻みの数 `steps` の、N = 800 と N = 200 の比を求めよ。

ヒント: 3 つとも、N = 800 の値を N = 200 の値で割ります。

## 解答

### 答 L3-5-1

(a) 173 + 101 + 29 + 21 = 324。(b) 173 / 324 = 0.534。(c) 21 / 324 = 0.065。クラスの改名・移動が半分余りを占め、自動で直せない規則は 6.5% である。

### 答 L3-5-2

(a) 「同じ順（定まる）」。(b) 「集合は同じで順序が違う（定まるが、package.mo の相対順と違う）」。(c) 「載せ方が合わない（順序は道具ごと。警告が出てよい）」。(d) (c) のように中身が子と合わないと、順は道具しだいで、警告を出してよいと書く。クラスを `package.order` にも載せ、相対順を `package.mo` と同じにするのが約束で、(b) はその約束と違う。

### 答 L3-5-3

「守る」は 5 行、「守らない」は 7 行である。守らない約束の例は、(1) 記号の表: `V` は体積で電圧は `v` だが、`RC` は `V` を電圧に使う。(2) `version` と `versionDate`: 2 つのトップクラスのどちらも持たない（0 / 2）。(3) クラスの間の空行: 7 個の継ぎ目のうち 6 個にしかない。ほかに、`UsersGuide`・`Examples` が無い、説明の文字列が足りない、パラメータの 17 個すべてが既定値を持つ、説明が小文字で始まる、がある。直した文は「クラス名と `package.order` は守るが、守らない約束が 7 つある」。

### 答 L3-7-1

(a) 1 段。実行だけをやり直し、翻訳とコンパイルは省く。(b) 再コンパイルが要る、と書く。やり直す段の数は手引きに無い【未確認】。(c) `simulation_phases` の行で、値は 3。

### 答 L3-7-2

(a) perspective は 4、ブラウザは 4。(b) 成功した実行のあとで自動で開くのは Plotting、algorithmic debugger つきで実行したときに開くのは Debugging。

### 答 L3-7-3

(a) `connect` は 12 個、`Placement` は 0 個、`Line` は 0 個。手で書いた `connect` だけで、図の注記は無い。(b) 手引きの章には、図の操作が書き換える注記の記述が無い（【未確認】）。直した文は「仕様は、部品の置き場を `Placement`、接続線を `connect` 文の `Line` で持つと決める。どの操作が書き換えるかは手引きの章に無く、`RCComponents` の図がどう出るかは確かめていない」。

### 答 L2-13-1

(a) 3.910 / 0.6668 = 5.9 倍。(b) 0.6330 / 0.6668 = 95%（N = 10）、2.914 / 3.910 = 75%（N = 800）。(c) N は 80 倍だが全体は 5.9 倍にとどまる。N が小さいと C のコンパイルの固定の分が大半で、N が大きいほどその割合は下がる。

### 答 L2-13-2

(a) 中央値は 0.0543 s、開きは 0.071（7%）。(b) 3 つの値は 0.05313・0.05701・0.05430 s（表示は 4 桁）で、並べた真ん中の 0.05430 s が中央値で、(a) と合う。(c) 最大 0.05701 と最小 0.05313 の差 0.00388 を中央値 0.0543 で割った値で、中央値以外は最大と最小を使う。

### 答 L2-13-3

(a) 3.910 / 1.307 = 3.0 倍。(b) 0.4585 / 0.05430 = 8.4 倍。(c) 1038 / 889 = 1.17 倍（約 1.2 倍）。直した文は「N を 4 倍にしたとき、全体は 3.0 倍、実行は 8.4 倍、刻みは 1.2 倍で、段ごとに伸び方が違う」。実行が 4 倍を超えるのは、刻みの数だけでは説明できない（理由は L2-13 で【未確認】）。
