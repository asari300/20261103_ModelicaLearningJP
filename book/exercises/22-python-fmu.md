[//]: # (chapter-type: v2)
# 演習22 PythonによるFMU実行：modelDescriptionを読み、入力を書いて doStep を呼ぶ

特に断らない限り、公式 Feedthrough FMU は入力 u(t) = t（0、1、2 s の 3 点を線形補間）で、FMPy が刻み 0.004 s、2 s まで動かした記録を使う（`data/fmi/feedthrough_result.csv`）。熱 FMU は C 製（`src/C/thermal-fmu/`）で、TEnv の `start` は 293.15 K、Q は 0 W、C = 1000 J/K、G = 10 W/K。数値は `src/Python/figures/fig_fmu_io.py` の出力に合わせてある。この演習では FMU を動かさず、記録を読む。

## 問題1 1 刻みの遅れ

Feedthrough の出力 y は入力 u をそのまま返す。FMPy は時刻 t の入力を設定してから `doStep` で次の通信点に進み、そこで出力を記録する。

(a) 記録は何行か。`doStep` は何回呼ばれたか。
(b) t = 0.012 s の行の出力 y はいくつか。t = 0.004 s の行は。
(c) 終点 t = 2 s の出力と、入力との差を答えよ。

## 問題2 start を読む

C 製の熱 FMU の `modelDescription.xml` には TEnv（K）と Q（W）が `causality="input"`、T が `output`、C と G が `parameter`（`variability="fixed"`）とある。

(a) 呼び出し側が毎刻み書くのはどの変数か。初期化の前に設定して以後は変えないのはどれか。
(b) 100 W を意図して Q を書き忘れた。TEnv は 293.15 K を書いた。十分に時間が経った室温は、書いた場合に比べて何 K 低いか。

## 問題3 TEnv の書き忘れ

preCICE の例では、定常の室温が `(G TEnv + K Tset)/(G + K)` になる。G = 10 W/K、K = 50 W/K、Tset = 298.15 K。Modelica 由来の FMU の TEnv を書かないと 0 K のまま動く。このときの定常の室温と、TEnv = 293.15 K の場合との差を求めよ。

## 問題4 呼び出しの順序

次の 7 つを、FMI 2 の呼び出し順に並べよ。そのうち、熱 FMU の C と G を `setReal` で設定してよいのは、どの呼び出しの間か。

`terminate`、`doStep`、`enterInitializationMode`、`instantiate`、`freeInstance`、`exitInitializationMode`、`setupExperiment`

## 問題5 入力時刻の検査

`fmu_run.py` に、時刻が逆順の入力表を渡すとどうなるか。FMU は動くか。

## 問題6 高水準と低水準

次の 3 つについて、`simulate_fmu` と `FMU2Slave` のどちらが向くか答えよ。

(a) 一定の外気温と加熱量を 600 s 与え、室温の応答を見る。
(b) 室温を PID に渡し、その出力を次の刻みの加熱量にする。
(c) 外気温の時系列の CSV を与え、刻み 10 s と 1 s の結果を比べる。

## 問題7 結果の区分

次を「実行した（手元）」「CI で実行（既存の記録）」「未実行」に分けよ。

(a) Feedthrough の出力が t = 0.008 s で 0.004 であること。
(b) TEnv を書かない FMU の preCICE の連成が 248.458 K で終わったこと。
(c) 図のモジュールが XML から TEnv の `start` 293.15 を読むこと。
(d) 手元で FMPy を使い、ThermalPlant の FMU を動かして最大差を測ること。

## 発展問題 単位

C 製の熱 FMU の T は K、Feedthrough は単位が未指定である。ある呼び出し側が FMU の出力を ℃ だと決め打ちして PID に渡した。何が起き、機械はそれに気づけるか。気づける FMU と気づけない FMU の違いを答えよ。

### ヒント

1: 501 行は 500 刻みの終わりの点と、始めの 1 点。y(t + h) = u(t)。
2: (a) 入力は `causality`、固定は `variability`。(b) 定常は `TEnv + Q/G`。
3: TEnv = 0 を式に入れる。
4: setupExperiment は instantiate の後、enterInitializationMode の前。
5: 呼ぶ前の検査。
6: 入力が出力から決まるか、先に表にできるか。
7: 手元で動かしたか、記録を引くか、まだ動かしていないか。
発展: XML に `unit` があるか。

### 解答と評価基準

1. (a) 501 行、`doStep` は 500 回。(b) t = 0.012 s は 0.008、t = 0.004 s は 0（入力 u(0) = 0 を使った最初の刻み）。(c) t = 2 s の出力は 1.996。入力は 2 なので差は 0.004、1 刻み分。評価基準: y(t + h) = u(t) の順序で説明している。
2. (a) 毎刻み書くのは TEnv と Q。C と G は初期化の前に設定し、以後は固定。(b) 書き忘れた Q は start の 0 W で、定常は `293.15 + 0/10 = 293.15` K。100 W なら `293.15 + 100/10 = 303.15` K。10 K 低い。評価基準: `start` が使われることと、`TEnv + Q/G` の単位（K と W/K）を示している。
3. `(10 × 0 + 50 × 298.15)/60 = 248.458333` K。TEnv = 293.15 K なら 297.316667 K で、差は 48.9 K。これは記録（run 42461476413 の 248.458 K）と同じ。評価基準: 書かない入力が 0 K で進んだと述べている。
4. `instantiate`、`setupExperiment`、`enterInitializationMode`、`exitInitializationMode`、`doStep`（刻みごとに繰り返す）、`terminate`、`freeInstance`。C と G の `setReal` は `instantiate` の後、`enterInitializationMode` の前（この教材の `thermal_closed_loop.py` では `setupExperiment` の前）。入力の `setReal` は初期化の後、`doStep` の前。評価基準: `setupExperiment` の位置と、パラメータを初期化前に設定することを述べている。
5. 呼び出しの前に `ValueError` で拒否し、FMU は動かさず、結果も作らない（時刻が 2 点未満、有限でない、単調増加でない場合も同じ）。評価基準: 入力の検査が `simulate_fmu` の前にあることを答えている。
6. (a) `simulate_fmu`（一定入力の表）。(b) `FMU2Slave`（入力が出力に依存し、表を先に作れない）。(c) `simulate_fmu`（時系列の表と `output_interval` を変える）。評価基準: 閉ループは自分でループを書くと答えている。
7. (a) CI で実行（既存の記録。run 46887221268 の `fmi` ジョブと `data/fmi/`）。(b) CI で実行（既存の記録、run 42461476413）。(c) 実行した（手元、Python の標準ライブラリ。FMU は動かさない）。(d) 未実行（FMPy を手元の環境に入れていない。CI の `openmodelica` ジョブの記録は刻み 10 s で 0.96 K）。評価基準: 手元と CI の値を混ぜず、run の ID を添えている。

発展の解答。PID は ℃ を期待するので、K の値を渡すと範囲（-50〜100 ℃）の外になり、0 W を返す（32 章）。熱 FMU は XML の `unit` が K なので、呼び出し側が `unit` を読めば取り違えに気づける。Feedthrough は `unit` が無く、機械は気づけない。評価基準: 単位を XML で確かめ、境界で変換すると述べている。
