# 演習20 FMIとFMUの中身：modelDescription.xml の読み方と、Model Exchange・Co-Simulation の違い

特に断らない限り、対象は C 製の熱 FMU の [modelDescription.xml](../../src/C/thermal-fmu/modelDescription.xml)（FMI 2.0 の Co-Simulation）。数値は `src/Python/figures/fig_fmu_anatomy.py` の出力と `data/fmu-anatomy/` に合わせてある。XML と `build.py` を読むだけで、FMU のビルドも実行もしない。

## 問題1 変数の内訳

`python3 src/Python/figures/fig_fmu_anatomy.py` を実行し、`variables.csv` から、変数の数と、`causality` ごとの数を答えよ。`initial="exact"` を持つ変数の名前も挙げよ。

## 問題2 単位と時定数

`UnitDefinitions` の `BaseUnit` の指数から、`C` の単位 J/K を `G` の単位 W/K で割った単位を求めよ。start の値から、その量はいくつか。

## 問題3 能力の宣言

`CoSimulation` 要素の任意の属性は 10 個ある。この FMU が宣言しているのはいくつで、既定のままの属性はいくつか。`canGetAndSetFMUstate` が false だと、25 章の master は何ができなくなるか。

## 問題4 1 刻みの呼び出し

FMI 2.0.5 の疑似コードで、Model Exchange（陽 Euler、イベント無し）の 1 刻みと、Co-Simulation の 1 つの FMU の 1 通信刻みの呼び出し数を答えよ。疑似コードのループ 1 周にある `fmi2…` の呼び出しを、入力の設定と出力の取得も含めて 1 回ずつ数える。違いは、積分をどちらが行うことから生じるか。

## 問題5 結果の区分

次を「手元で実行（ソースの読み取り）」「CI で実行（既存の記録）」「過去の手元の記録」「未実行」に分けよ。

(a) 熱 FMU の変数が 5 個であること。
(b) 公式の Feedthrough FMU を Rust から動かして `t=1 output=2` になること。
(c) 熱 FMU の `fmpy validate` が `No problems found` になること。
(d) FMI 3.0 の FMU を読み込むこと。

## 問題6 誤りを探す

FMI 2.0 の FMU の説明に、次の 3 つが書かれていた。誤りを見つけて直せ。

(a) 「Linux の共有ライブラリは `binaries/x86_64-linux/` に置く」
(b) 「インスタンス化には `instantiationToken` を渡す」
(c) 「Co-Simulation では、使う側が `fmi2GetDerivatives` で導関数を受け取って積分する」

## 発展問題 直接の依存

熱 FMU の `ModelStructure` では出力 `T` の `dependencies` が空である。これを `dependencies="1 2"`（`TEnv` と `Q` に依存）に書き換えたとすると、何が変わるか。25 章の代数ループとの関係を述べよ。

### ヒント

1: CSV の `causality` の列を数える。`initial` の列が空でないものを探す。
2: 指数の差を取る。s の指数が 1 で、ほかが 0 になる。
3: 任意の属性の数から、宣言された数を引く。状態の保存と復元が要る場面を 25 章で思い出す。
4: 疑似コードの 1 刻みの呼び出しを数える。導関数から次の状態を作る式を、誰が計算しているか。
5: 実行した場所と、記録を引いただけかを分ける。
6: 版ごとの違いの表（「FMI 2 と FMI 3 の違い」の節）に戻る。
発展: `dependencies` に入力が挙がる出力は、同じ通信点の入力に直接依存する。

### 解答と評価基準

1. 変数は 5 個。入力 2（`TEnv`、`Q`）、出力 1（`T`）、パラメータ 2（`C`、`G`）。`initial="exact"` は `T`・`C`・`G`。入力に `initial` は書けない。評価基準: `variables.csv` の列から数え、入力に `initial` が無い理由を述べている。
2. J/K の指数は `kg^1 m^2 s^-2 K^-1`、W/K は `kg^1 m^2 s^-3 K^-1`。差は `s^1` で、単位は s。`C` は 1000、`G` は 10 なので 100 s。評価基準: 指数の引き算で s になることを示している。
3. 宣言は `canHandleVariableCommunicationStepSize="true"` の 1 つで、既定のままは 9 個。状態を保存・復元できないので、刻みのやり直し（反復による代数ループの解法）ができない。評価基準: 10 − 1 = 9 を出し、25 章の「状態の保存と復元」と結びつけている。
4. ME は 7 回、CS は 1 つの FMU に 3 回。ME は使う側が `x = x + h*der` を計算し、CS は `fmi2DoStep` の中で FMU のソルバが積分する。評価基準: 積分する側の違いで説明している。7 は陽 Euler の例の値だと添えている。
5. (a) 手元で実行（ソースの読み取り）。(b) CI で実行（既存の記録。run 42457703276、S009）。(c) 過去の手元の記録（2026-11-06。今回は動かしていない）。(d) 未実行。評価基準: 記録の run と日付を添え、仕様の読み取りを FMU の実行と書いていない。
6. (a) FMI 2.0 は `binaries/linux64/`。`x86_64-linux` は 3.0 の名前。(b) FMI 2.0 は `guid`。`instantiationToken` は 3.0。(c) 導関数を受け取って積分するのは Model Exchange。CS では FMU が積分する。評価基準: 3 つとも版または方式の取り違えとして直している。

発展の解答。`T` が入力に直接依存する出力になり、同じ通信点で出力が入力に依存する。2 つの FMU を互いの出力と入力でつなぐと、25 章の代数ループが起こりうる。今の `dependencies=""` はその形を宣言のうえで除いている。評価基準: 「空のリストはどの既知の変数にも依存しない」という定めを使い、代数ループを直接の依存と結びつけている。
