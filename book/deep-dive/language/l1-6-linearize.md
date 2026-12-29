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

線形系は状態 `x`（ここでは T）、入力 `u`、出力 `y` の間を `der(x) = A x + B u`、`y = C x + D u` で書きます。この室は `A = -G/C = -1e-4`、`B = Qmax/C = 3e-3`、`C = 1`、`D = 0` です。omc の `linearize` は、手引きでは記号の線形化の行列を持つモデルを作る関数です [1227]。`linearize(LinRoom1, stopTime = 0)` を呼ぶと、実行のあと、その時刻で線形化して `linearized_model.mo` を作業フォルダに書きました。手元の omc はメッセージに `Linearization will be performed at point of time: 0.000000` と出しました。時刻は `stopTime` でした。

## 2 室: 状態の並びは名前の順

居間と寝室を壁でつなぎ、居間に暖房を置いたのが `LinRoom2` です。状態は `Tliving`、`Tbedroom` の順に宣言しましたが、omc のファイルは `Tbedroom` が `x[1]`、`Tliving` が `x[2]` で、出力の `C` は `[1, 0]` でした。名前の順です。大文字が小文字の前で、配列は添字の数の順でした。手で書く A もこの順に合わせます。

状態の名前の対応はファイルの `Real 'x_Tbedroom' = x[1];` の行に書いてあります。OMMatlab には、状態・入力・出力の名前を返す関数もあります [1252]。行列だけを取り出して、並びを確かめずに使うと、居間と寝室を取り違えます。

## PID を式で書いて閉じる

MSL の PID を使うと、行列の各要素を手で確かめられません。そこで、PID を数本の式で書きました。誤差 `e = r - T`、`u = Kp e + Ki xI + Kd (e - xf)/Tf`、`der(xI) = e`、`Tf der(xf) = e - xf` です。入力は設定値 `r`、出力は `y = T` です。積分の状態 `xI` と、微分のフィルタの状態 `xf` が増え、状態は P で 1 個、PI で 2 個、PID で 3 個になります。

ゲインは 28 章と同じ Kp = 0.2 1/K、Ki = 2e-4 1/(K s) で、PID の Kd = 100 s/K、Tf = 100 s はこの教材で選んだ値です。手で書いた行列は、`g = G/C`、`b = Qmax/C` として、P が `A = -(g + b Kp)`、PI が `A = [[-(g + b Kp), b Ki], [-1, 0]]`、`B = [b Kp; 1]` です。PID の A の 1 行目は `-(g + b (Kp + Kd/Tf))`、`b Ki`、`-b Kd/Tf` です。

| モデル | 状態（omc の並び） | 式・変数 | A の最大の差 | A の主な要素（手計算） |
| --- | --- | --- | --- | --- |
| `LinRoom1` | T | 3 | 8.9e-13 | -1e-4 |
| `LinRoom2` | Tbedroom、Tliving | 4 | 1.8e-12 | [[-5.2e-4, 4e-4], [2e-4, -3e-4]] |
| `LinLoopP` | T | 4 | 1.3e-12 | -7e-4 |
| `LinLoopPI` | T、xI | 6 | 3.1e-10 | [[-7e-4, 6e-7], [-1, 0]] |
| `LinLoopPID` | T、xI、xf | 7 | 3.1e-10 | 1 行目 [-3.7e-3, 6e-7, -3e-3] |

A・B・C・D は 5 つのモデルで、手で書いた行列と、要素ごとの相対差が 9.3e-6 以内で合いました。

## 既定の線形化は、誤差を持つ

既定の行列は、表の 5 モデルで手計算と相対 1.9e-9 から 9.25e-6 ずれました。最大は `LinLoopPID` の 6e-7 の要素（`5.9999445e-07`）で、絶対差は 5.5e-12 です。旗 `--generateSymbolicLinearization` を付けると、同じ要素は `-0.0037`、`6e-07` になり、手計算との相対差は 1.8e-16 でした。手引きの 1.27 はこの旗の既定を偽と書きます [1215]。

既定の線形化は数値微分で、手引きに刻みの旗 `-deltaXLinearize`（既定 `sqrt(DBL_EPSILON*2e1)`）があります [1340]。既定の値を明示しても同じ行列でした。刻みを 1e-3 にすると 6e-7 の要素の相対差は 1.1e-9、1e-10 では 4.7e-3 でした。式は線形なので打ち切りの誤差ではありませんが、原因は確かめていません。L2-10 の極の計算は、この誤差（相対 1e-5 以内）で足ります。

## 非線形のモデルは、線形化する点で A が変わる

L2-9 の放射の室（`C dT/dt = u - Gr (T^4 - Tout^4) - Gc (T - Tout)`）に、暖房の入力 `u` と開始温度 `T0` を付けたのが `LinRad` です。`A = -(4 Gr T^3 + Gc)/C` は温度で変わります。

| 場合 | 線形化した点の T（K） | A（omc） | A（手計算） |
| --- | --- | --- | --- |
| T0 = 300、0 s | 300 | -5.65e-5 | -5.65e-5 |
| T0 = 350、0 s | 350 | -8.825e-5 | -8.825e-5 |
| T0 = 350、20000 s | 313.3468 | -6.4033e-5 | -6.4033e-5 |

3 行目は 350 K から実行して 20000 s の点で線形化したものです。同じ T0 = 350 でも、0 s と 20000 s で A は 1.38 倍（-8.825e-5 と -6.4033e-5）違います。線形化した A はその点の近くだけで使えます。

## 入力と出力を付けないと

`LinNoIO` は、`LinRoom1` の `u` と `y` を普通の変数に替えました。検査は通り（式 3・変数 3）、`linearize` もファイルを書きましたが、`m = 0`、`p = 0` で、`B`・`C`・`D` は `zeros` の空の行列でした。A だけは `-1e-4` のままです。警告はありません。線形化したい量には、`input`・`output` を付けます。

## CI の omc 1.27.2 でも同じ形でした

CI は omc 1.27.2 です。同じ 7 モデルの `LANG-DIAG` の 107 行を、手元の同じノートの出力と 1 行ずつ比べました（run は出典の節）。同じ行が 84 行、違う行が 23 行でした。

- 同じ: 状態・入力・出力の数と名前、線形化した点（`LinRad` を 20000 s で線形化した点は 313.3467873206858 K で、1.27.2 も `stopTime` の時刻）、`LinNoIO` の `m = 0`・`p = 0`、A の 2 つ（下の表）を除く全部の要素の全部の桁です。手計算との最大の相対差も同じで、`LinLoopPID` が 9.25e-6、記号の線形化が 1.8e-16 でした。
- 結果は 8 回の実行とも 102 行でした。
- 違った 23 行のうち 20 行は言い方（版の行と検査の文）で、3 行は次の表です。

| 項目 | 手元の 1.28.0-dev.beta.2 | 1.27.2 |
| --- | --- | --- |
| `LinRoom2` の A の 2 行 2 列 | `-0.0003000000005988919` | `-0.0002999999973449848` |
| `LinRad`（T0 = 350、20000 s）の A | `-6.403268672579176e-05` | `-6.403268834756969e-05` |
| `LinNoIO` の結果の列 | `time, T, der(T), u, der(y), y` | `time, T, der(T), u, y` |

A の違いは相対で 1.1e-8 と 2.5e-8 で、既定の線形化の誤差（最大 9.25e-6）より小さい値です。理由は確かめていません。許容の中で通ることと、値が同じことは別です。

## よくある誤り

- 「行列の並びは宣言の順」: 2 室では名前の順でした。状態の名前の行を読む。
- 「`linearize` の結果は式から決まる正確な値」: 手元の既定は、小さな要素に相対 1e-5 近い誤差が出ました。
- 「線形化した A は、運転点によらず同じ」: 非線形のモデルでは、点で変わります（上の表）。
- 「`input` を付けなくても、入力として扱われる」: `m = 0` の行列になり、エラーも出ません。
- 「`linearize` は時刻 0 で線形化する」: `stopTime` の時刻でした。渡さないと experiment の StopTime で、手引きの既定 1.0 ではありません。

## 数値例（この教材で実行したもの）

モデルは [`src/Modelica/language-experiments/analysis/`](../../../src/Modelica/language-experiments/analysis/LinRoom1.mo)、記録は [`data/language-analysis/`](../../../data/language-analysis/counts.csv)（手元の 1.28.0-dev.beta.2）です。CI は、式と変数の数、時間応答の厳密な量との差に加え、1.27.2 と手元で同じだった量を必須で照合します。状態・入力・出力の数と名前の並び、手計算の行列との相対差（許容 1e-4。最悪は 9.25e-6）、記号の線形化（許容 1e-12）、放射の部屋の A と B です。最後の桁と言い方は、記録するだけで落としません。手引きの 1.27 は `--linearizationDumpLanguage` の既定を `none` と書きますが、手元は旗なしでも書きました。1.27.2 は未確認なので旗を明示します [1215]。ノートは `src/marimo/dd_language_analysis.py` です。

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

- 確認日: 2026-12-29（S289 の監査で 2026-12-30 に再確認）。omc 1.28.0-dev.beta.2 で実行（手元）。1.27.2 は CI の run 52532929014（main 0c38c2c、15 ジョブすべて success）の `openmodelica` ジョブのログで確かめた（ログを自分で保存して読んだ）。写しは `data/language-ci-1272/diag_run52532929014.csv`。結果の行数は run 52568212029（main 2116fd2、15 ジョブすべて success）のログで確かめた。写しは `data/language-ci-1272/diag_run52568212029.csv`（`rows:` の 8 行が増えた以外は前の写しと同じ）。
- [1227] [OpenModelica 利用者の手引き 1.27 の Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html)（確認日 2026-12-30。`linearize` の項の説明と引数を読んだ。引数 `stopTime` の既定は 1.0 と書いてある）。
- [1215] [OpenModelica 利用者の手引き 1.27: OpenModelica Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-29。`--generateSymbolicLinearization`・`--linearizationDumpLanguage` の項を読んだ）。
- [1252] [OpenModelica 利用者の手引き 1.27 の OMMatlab の節](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/ommatlab.html)（確認日 2026-12-30。この頁は OMMatlab の説明で、OMPython の語は無かった。Linearization の項の `linearize()`、`getLinearStates`・`getLinearInputs`・`getLinearOutputs` を読んだ）。
- [1340] [OpenModelica 利用者の手引き 1.27: Simulation Runtime Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-30。`-l`、`-deltaXLinearize` の項を読んだ。後者は「線形化の数値微分に使う x の刻み」で、既定は `sqrt(DBL_EPSILON*2e1)`）。
- 【未確認】1.27.2 の既定の線形化が数値か記号か（誤差の大きさは手元と同じだったが、方式は確かめていない。手元の誤差が `-deltaXLinearize` の刻みで変わることは手元の 1.28.0-dev で確かめ、手引きの 1.27 の記述と合わせたが、1.27.2 では動かしていない）。手引きの `linearize` の項は線形化の時刻を書いていない（手元と 1.27.2 の線形化した点で確かめた形。`stopTime` を渡さないときに experiment の StopTime を使うことは手元の 1.28.0-dev だけで確かめた）。`--linearizationDumpLanguage` を付けないときの 1.27.2 の動き（手元の 1.28.0-dev は旗なしでもファイルを書いた）。1.27.2 の `Linearization will be performed at point of time` の文（ログに出ていない）。A の 2 つの要素の値が版で違う理由。
