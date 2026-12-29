# 確かめる問い（Modelica 言語と道具の掘り下げ資料）tools

[Modelica 言語と道具の掘り下げ資料](../index.md) の道具の持ち分のうち、書いたページ [L3-5 ライブラリの規約](../l3-5-library-conventions.md)・[L3-7 OMEdit の使い方](../l3-7-omedit.md) を読んだあとに、手を動かして確かめる問いです。1 ページに 3 問、全部で 6 問あります。本文だけで解けるように作りました。

数値の出どころ: 「実行」の問いは `src/Python/language/tools.py` の関数を `cd src/Python/language && python3 -c 'import tools; print(...)'` の形で呼びます。新しい依存は要らず、すぐ終わります。MSL も omc も OMEdit も使いません。数えた値は `data/language-tools/` の記録（手元の MSL 4.1.0 の写しと、手引き 1.27 の取得時の本文を数えたもの）から読みます。解答の数字は、試験 `tests/test_language_tools.py` が記録と関数でやり直して照合します。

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
