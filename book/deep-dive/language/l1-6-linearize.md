# L1-6 linearize と状態空間の入口（手で書いた A・B・C・D と合わせる）

- 段: L1（もう少し詳しく）
- 前提: [28 制御](../../chapters/28-controls.md)の一室と PID（`28-controls.md:1` の題。同じ室を使う）、[03 文法と方程式](../../chapters/03-language.md)の `input`・`output`（`03-language.md:29` の表と `03-language.md:55` の例）
- 読む時間: 約 35 分
- ここで分かること:
  - `input`・`output` を付けたモデルを omc の `linearize` に掛けると、`der(x) = A x + B u`、`y = C x + D u` の 4 つの行列が出ること。1 室・2 室・PID で閉じた形で、手で書いた行列と合うこと
  - 状態の並びは宣言の順でなく名前の順になった。行列を読むときは、ファイルの `x_<名前>` の行で対応を取る
  - 非線形のモデルは、線形化する点で A が変わること。入力と出力を付けないと、エラーにならずに空の行列が出ること

## 題材: 28 章の一室を、入力と出力のある系にする

28 章の室は `C dT/dt = G (Tout - T) + Qmax u` です（C = 1e6 J/K、G = 100 W/K、Qmax = 3000 W、u は 0〜1 の暖房の出力比）。ここでは、T を外気との差（K）に置き換え、`C dT/dt = Qmax u - G T` と書きます。外気の項が消えるので、線形化の結果が行列だけで書けます。入力 `u`、出力 `y = T` を `input`・`output` で宣言したのが `LinRoom1` です。

線形系は、状態 `x`（ここでは T）、入力 `u`、出力 `y` の間を `der(x) = A x + B u`、`y = C x + D u` で書きます。この室は `A = -G/C = -1e-4`、`B = Qmax/C = 3e-3`、`C = 1`、`D = 0` です。omc の `linearize` は、手引きでは、記号の線形化の行列を持つモデルを作る関数です [1227]。`linearize(LinRoom1, stopTime = 0)` を呼ぶと、実行のあと、その時刻で線形化して `linearized_model.mo` を作業フォルダに書きました。メッセージに `Linearization will be performed at point of time: 0.000000` と出ます。時刻は `stopTime` でした。

## 2 室: 状態の並びは名前の順

居間と寝室を壁でつなぎ、居間に暖房を置いたのが `LinRoom2` です。状態は `Tliving`、`Tbedroom` の順に宣言しましたが、omc のファイルは `Tbedroom` が `x[1]`、`Tliving` が `x[2]` で、出力の `C` は `[1, 0]` でした。名前の順です。手で書く A も、この順に合わせます。

状態の名前の対応は、ファイルの `Real 'x_Tbedroom' = x[1];` の行に書いてあります。OMPython や OMMatlab からは、状態・入力・出力の名前を返す関数でも読めます [1252]。行列だけを取り出して、並びを確かめずに使うと、居間と寝室を取り違えます。

## PID を式で書いて閉じる

MSL の PID を使うと、行列の各要素を手で確かめられません。そこで、PID を数本の式で書きました。誤差 `e = r - T`、`u = Kp e + Ki xI + Kd (e - xf)/Tf`、`der(xI) = e`、`Tf der(xf) = e - xf` です。入力は設定値 `r`、出力は `y = T` です。積分の状態 `xI` と、微分のフィルタの状態 `xf` が増え、状態は P で 1 個、PI で 2 個、PID で 3 個になります。

ゲインは 28 章と同じ Kp = 0.2 1/K、Ki = 2e-4 1/(K s) で、PID の Kd = 100 s/K、Tf = 100 s は、この教材で選んだ値です。手で書いた行列は、`g = G/C`、`b = Qmax/C` として、P が `A = -(g + b Kp)`、PI が `A = [[-(g + b Kp), b Ki], [-1, 0]]`、`B = [b Kp; 1]` です。PID の A の 1 行目は `-(g + b (Kp + Kd/Tf))`、`b Ki`、`-b Kd/Tf` です。

| モデル | 状態（omc の並び） | 式・変数 | A の最大の差 | A の主な要素（手計算） |
| --- | --- | --- | --- | --- |
| `LinRoom1` | T | 3 | 8.9e-13 | -1e-4 |
| `LinRoom2` | Tbedroom、Tliving | 4 | 1.8e-12 | [[-5.2e-4, 4e-4], [2e-4, -3e-4]] |
| `LinLoopP` | T | 4 | 1.3e-12 | -7e-4 |
| `LinLoopPI` | T、xI | 6 | 3.1e-10 | [[-7e-4, 6e-7], [-1, 0]] |
| `LinLoopPID` | T、xI、xf | 7 | 3.1e-10 | 1 行目 [-3.7e-3, 6e-7, -3e-3] |

A・B・C・D は、5 つのモデルで、手で書いた行列と、要素ごとの相対差が 9.3e-6 以内で合いました。

## 既定の線形化は、誤差を持つ

手元の omc の既定の行列には、1e-5 程度の誤差がありました（数値微分に見えますが、方式は確かめていません）。`LinLoopPID` の A の 1 行目は `-0.003699999986778255` で、手計算の `-0.0037` と相対 3.6e-9 ずれ、6e-7 の要素は `5.9999445e-07` で相対 9.2e-6 ずれました。旗 `--generateSymbolicLinearization` を付けると、同じ要素は `-0.0037`、`6e-07` になり、手計算との相対差は 1.8e-16 でした。手引きの 1.27 は、この旗の既定を偽と書きます [1215]。極を求める L2-10 の計算は、この誤差の幅（1e-5 程度）で足ります。

## 非線形のモデルは、線形化する点で A が変わる

L2-9 の放射の室（`C dT/dt = u - Gr (T^4 - Tout^4) - Gc (T - Tout)`）に、暖房の入力 `u` と開始温度 `T0` を付けたのが `LinRad` です。`A = -(4 Gr T^3 + Gc)/C` は温度で変わります。

| 場合 | 線形化した点の T（K） | A（omc） | A（手計算） |
| --- | --- | --- | --- |
| T0 = 300、0 s | 300 | -5.65e-5 | -5.65e-5 |
| T0 = 350、0 s | 350 | -8.825e-5 | -8.825e-5 |
| T0 = 350、20000 s | 313.3468 | -6.4033e-5 | -6.4033e-5 |

3 行目は、350 K から実行して 20000 s の点で線形化したものです。同じ T0 = 350 でも、0 s と 20000 s で A は 1.38 倍（-8.825e-5 と -6.4033e-5）違います。線形化した A は、その点の近くだけで使えます。

## 入力と出力を付けないと

`LinNoIO` は、`LinRoom1` の `u` と `y` を普通の変数に替えました。検査は通り（式 3・変数 3）、`linearize` もファイルを書きましたが、`m = 0`、`p = 0` で、`B`・`C`・`D` は `zeros` の空の行列でした。A だけは `-1e-4` のままです。警告はありません。線形化したい量には、`input`・`output` を付けます。

## よくある誤り

- 「行列の並びは宣言の順」: 2 室では名前の順でした。状態の名前の行を読む。
- 「`linearize` の結果は式から決まる正確な値」: 手元の既定は、要素に 1e-5 程度の誤差が出ました。
- 「線形化した A は、運転点によらず同じ」: 非線形のモデルでは、点で変わります（上の表）。
- 「`input` を付けなくても、入力として扱われる」: `m = 0` の行列になり、エラーも出ません。
- 「`linearize` は時刻 0 で線形化する」: `stopTime` の時刻でした。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/analysis/`](../../../src/Modelica/language-experiments/analysis/LinRoom1.mo)、記録は [`data/language-analysis/`](../../../data/language-analysis/counts.csv)（手元の omc 1.28.0-dev.beta.2）です。**1.27.2 では未実行**です。main に入ったあとの CI の実行で、式と変数の数と、状態の時間応答の厳密な量との差だけを必須で照合します。`linearize` が書くファイルの有無・状態の並び・行列の値は、起きたことを記録するだけで、落としません（手引きの 1.27 は `--linearizationDumpLanguage` の既定を `none` と書くため、この旗を明示して呼びます [1215]）。ノートは `src/marimo/dd_language_analysis.py` です。

```bash
python3 src/Modelica/language-experiments/analysis/refresh_language_analysis.py
.venv/bin/python -m unittest tests.test_language_analysis
```

1 本目は手元の omc で記録を書き直し、2 本目は記録と本文の数字を照合します（omc は動かしません）。

## もっと深く

- 行列から極と伝達関数を求める: [L2-10](l2-10-poles-tf.md)
- 放射の室の初期化: [L2-9](l2-9-init-failures.md)
- PID の調整を時間応答で評価する: [28 章](../../chapters/28-controls.md)
- 確かめる問い: [exercises/analysis.md](exercises/analysis.md)

## 出典

- 確認日: 2026-12-29。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は未実行。
- [1227] [OpenModelica 利用者の手引き 1.27 の Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html)（確認日 2026-12-29。`linearize` の項の説明と引数を読んだ）。
- [1215] [OpenModelica 利用者の手引き 1.27: OpenModelica Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-29。`--generateSymbolicLinearization`・`--linearizationDumpLanguage` の項を読んだ）。
- [1252] [OpenModelica 利用者の手引き 1.27 の OMPython・OMMatlab の節](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/ommatlab.html)（確認日 2026-12-29。Linearization の項の `linearize()`、`getLinearStates`・`getLinearInputs`・`getLinearOutputs` を読んだ）。
- 【未確認】1.27.2 での新しいモデルの結果と、`linearize` が書くファイルの形・既定が数値か記号か。`linearize` が `stopTime` で線形化することの、手引きの記述（手引きの該当の項は時刻を書いていなかった。手元で確かめた形）。
