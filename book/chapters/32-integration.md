# FMU・制御・通信の分離：シミュレーション時刻と壁時計、信号の鮮度

## 学習目標・前提・時間

- 閉ループを熱 FMU・変換・PID に分け、境界ごとの受け渡し（K、℃、0〜1、W）を書ける。
- 記録した閉ループ（360 行、10 s 刻み）から、シミュレーション時刻が `doStep` でだけ進むことと、壁時計との違いを数字で示せる。
- 測定の年齢が 10 s を超えると PID が 0 W を返す条件を、遅れた刻みの例で説明し、結果の区分（記録の再読み・合成の条件・未実行）を書き分けられる。

前提は [28 PID・オンオフ・1 ステップ MPC](28-controls.md) の PID の `age` と安全出力、[20 FMIとFMUの境界](20-fmi.md)、[22 PythonによるFMU実行](22-python-fmu.md)。時間は 45 分。同じ熱 FMU の 1 刻みを陽 Euler と比べる数値は [36 章](36-integrated-hvac.md)の数値例 6 にあり、ここでは繰り返さない。この章は 36 章の閉ループを、FMU・制御・通信の側から読み直す。実設備には接続しない。

## 原理と用語

統合とは、道具をつなぐ前に、何が時間を進め、何が値を運び、何が止めるかを分けること。この章の閉ループは 3 つの部品でできている。

- 熱 FMU（プラント）: 外気 TEnv（K）と熱入力 Q（W）を受け、室温 T（K）を返す。時刻は呼び出し側が与える。
- 変換と PID: T を ℃ に直して PID に渡し、0〜1 の出力に 100 W を掛ける。測定が古い・範囲外なら 0 を返す。
- 通信: 実機の値を運ぶ層（29〜31 章）。この章では loopback とモックだけで、記録の閉ループには入っていない。

部品どうしは単位・範囲・時刻の取り決め（契約）だけでつなぐ。PID は FMU の式を知らず、FMU は PID の中身を知らない。そのため PID は記録した温度だけで再実行でき（数値例 1）、FMU は別の制御器とも組める。

時計は 3 つある。

| 時計 | 誰が進めるか | この章の値 |
| --- | --- | --- |
| シミュレーション時刻 | 呼び出し側。FMI 2 の `fmi2DoStep` は、呼び出し側が通信点を決め、刻みは 0 より大きく、各刻みの終わりまで正確に進める [62] | 0〜3600 s、10 s 刻み、360 回 |
| 壁時計 | OS。Python の `time.monotonic()` は戻らず、2 回の差だけが意味を持つ [63] | 記録の実行では測っていない |
| 信号の年齢 | 測定を取った時刻と、使う時刻の差 | PID は 0〜10 s だけ受け付ける |

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| T、TEnv | 室温、外気温 | K |
| Q | 熱入力 | W |
| C、G | 熱容量 1000、熱コンダクタンス 10 | J/K、W/K |
| dt | 通信の刻み | s |
| u | PID の出力（Kp = 0.2、Ki = 0.0005、Kd = 0） | 無次元（0〜1） |
| age | 測定の年齢 | s |

## 式の導出と単位の確認

1. 熱 FMU の式は `C dT/dt = G (TEnv - T) + Q`。保持した入力で厳密に進める更新は `T_next = T + (TEnv + Q/G - T)(1 - exp(-G dt/C))` で、`G dt/C = 10×10/1000 = 0.1` は (W/K × s) ÷ (J/K) で無次元（[手順・式](../../src/C/thermal-fmu/README.md)）。
2. 温度の変換は `T[℃] = T[K] - 273.15`。温度の差は K と ℃で同じ数値。
3. 指令は `u = Kp e + Ki ∫e dt`、`e = 目標 - 測定`（K）。Kp は 1/K、Ki は 1/(K s) なので u は無次元。熱入力は `Q = 100 W × u`。
4. シミュレーション時刻は `t_next = t + dt`。`ThermalFMU.step` は、`time` が直前の通信点と違う、`dt` が 0 以下、`time + dt` が停止時刻を超える、のどれかで `ValueError`。
5. 壁時計への追従は `learning.wait_until`。予定の時刻 `start + シミュレーション時刻` より早ければ待ち、遅れていれば待たずに遅れ（lag）を返す。
6. `PID.step` は `0 <= age <= 10`、測定と目標が -50〜100 ℃のときだけ計算し、外れると 0 を返す。

## 数値例 1: 1 刻みの変換と指令

記録の最初の行。FMU の室温は 291.15 K、目標は 295.15 K。

- ℃ に直すと 18.0 ℃ と 22.0 ℃で、`e = 4.0` K。
- P 項は `0.2×4.0 = 0.8`、I 項は `0.0005×(4.0×10) = 0.02`。u は 0.82。
- 熱入力は `100×0.82 = 82.0` W で、CSV の `power_W` の最初の値と同じ。

記録の 360 行すべてで、PID を記録した温度だけで再実行し電力と比べた。最大の差は 0e+00 W（完全に一致）。PID は FMU を知らなくても動くので、制御と FMU は別々に試験できる。最後の行の電力は 99.02 W で、上限 100 W の手前。区分は記録の再読みと、PID の Python の計算（手元で実行）。FMU は今回実行していない。

## 数値例 2: シミュレーション時刻は doStep で進む

記録は 360 行で、`time_s` は 0 から 3590 まで 10 s ずつ増え、3600 s を 360 刻みで進む。どの行の `next_temperature_K` も次の行の `temperature_K` と同じ値。時刻は、呼び出し側が `doStep` を 1 回呼ぶごとにだけ 10 s 進み、計算にかかった時間とは無関係。

最後の刻みは 3590 s から始まり、3590 + 10 = 3600 s で停止時刻に達する。もう 1 回呼ぶと `time + dt > stop` で `ValueError`。同じ時刻をもう一度呼んでも、直前の通信点と合わないので `ValueError`（FMU は刻みの巻き戻しに対応しない）。

区分は記録した CSV の再読み。FMU は今回実行していない。

## 数値例 3: 壁時計に合わせると、遅れが信号の年齢になる

記録は待ちを入れずに走らせたので、3600 s の計算に 1 時間はかかっていない。壁時計に合わせて刻みを予定どおりに始めるなら、0 s から 3590 s まで 10 s ごとに始めることになり、全体で 3600 s（1 時間）かかる。

実行が遅れたときの影響を、`learning.wait_until` に偽の時計を与えて調べた。条件は仮定で、測定ではない。測定は予定の時刻に取り、実行が lag 秒遅れたなら、年齢は lag 秒とする。

- 1 回の停止: 200 s の刻みが 25 s かかり、ほかは 0 s とする。次の刻みから遅れは 15、5、0 s。15 s は年齢の上限 10 s を超えるので、その 1 刻みだけ PID は 0 W を返す。
- 遅い計算: 10 s の刻みごとに 12 s かかるとする。遅れは 1 刻みごとに 2 s 増え、60 s の刻みで 12 s になって上限を超える。600 s では 120 s 遅れ、360 刻み全体では 12×360 秒、つまり 1.2 時間かかる。遅れは取り戻せない。

年齢が 10 s の測定は受け付けて 82.0 W を返し、11 s の測定は 0.0 W（同じ 291.15 K での PID の出力）。区分は合成の条件の Python の計算（手元で実行）で、実際の OS の遅れの測定ではない。

## 構成図

```mermaid
flowchart LR
  Clock["時刻の担当: doStep を呼ぶ側"] -->|"t と dt"| FMU["熱 FMU: C 1000 J/K、G 10 W/K"]
  FMU -->|"T（K）"| Conv["K から ℃ への変換"]
  Conv -->|"T（℃）と age"| PID["PID: Kp 0.2、Ki 0.0005"]
  PID -->|"u（0 から 1）"| Scale["100 W を掛ける"]
  Scale -->|"Q（W）"| FMU
  Wall["壁時計: monotonic"] -.->|"待つ、遅れ lag"| Clock
  PID -->|"age が 10 s 超なら 0"| Safe["安全側の 0 W"]
```

時刻を進めるのは左上の呼び出し側だけで、FMU も PID も時計を持たない。実線は値の流れ、点線は壁時計との同期で、記録の実行には入っていない。変換の枠が単位（K と ℃）を、PID の枠が年齢と範囲の検査を受け持つ。

## 実行

```bash
python3 src/Python/figures/fig_integration_clock.py
python3 -m unittest tests.test_controls_learning tests.test_controls_extended -v
.venv-integration/bin/python src/C/thermal-fmu/build.py
.venv-integration/bin/python src/Python/controls/thermal_closed_loop.py data/cache/thermal-native/ThermalNative.fmu /var/tmp/thermal-native
```

1 本目は `data/integration-clock/` に CSV と SVG を作り、記録との一致（360 行、10 s 刻み、PID の再実行）を確かめる。2 本目は `wait_until` と PID の試験。3・4 本目は C 製の熱 FMU を作って閉ループを回す（FMPy が要る。仮想環境は `requirements-fmi.txt`）。結果の区分は、1・2 本目は手元で実行、3・4 本目は今回未実行で、CI の `fmi` ジョブが同じ試験を回す。実行の記録は 2026-11-06 の `final_K=293.051902 energy_J=354647.194924 max_power_W=99.954053`（[検証記録](../../doc/reports/thermal-closed-loop-validation.md)）。

## 期待結果と図の読み方

![熱 FMU と PID の 3600 s の室温。291.15 K から上がり、293.05 K 付近で平らになる](../../data/thermal-native/thermal_closed_loop.svg)

SVG は幅 600 px。横軸は 40 px（0 s）から 560 px（3600 s）で、1 刻み（10 s）が 1.44 px。縦軸は 1 K が 5 px で、目盛りの数字は無い。曲線は 360 点で、各点は刻みの始めの温度。最後の点は 3590 s（x = 558.56 px）で、3600 s の位置（560 px）には点が無い。この時点で曲線は平らなので、始めの値と刻みの終わりの値の差は 1e-6 K 未満で、見た目は変わらない。

始点 291.15 K から終点 293.051902 K まで 1.901902 K 上がり、縦で約 9.51 px。軸の数字が無いので、値は CSV から読む。平らになるのは 100 W の上限の定常（293.15 K）の 0.098 K 手前で条件つき積分が止まるためで、目標 295.15 K には届かない（理由は 36 章の数値例 6）。区分は記録の表示で、今回の FMU の実行ではない。

![壁時計に合わせた実行の遅れ。青は 1 回の 25 s の停止、赤は 10 s の刻みに 12 s かかる場合で、破線が年齢の上限 10 s](../../data/integration-clock/clock_lag.svg)

横軸はシミュレーション時刻（0〜600 s）、縦軸は予定からの遅れ（s）。青は 210 s で 15 s、220 s で 5 s に上がって 230 s で 0 に戻る（ほかは軸に重なる）。赤は 2 s ずつ上がり、破線の 10 s を 60 s の刻み（12 s）で超え、600 s で 120 s。区分は合成の条件の計算。

## よくある誤りと切り分け

- K のまま PID に渡して熱が出ない: 295.15 を ℃ と読むと範囲（-50〜100 ℃）の外で、PID は黙って 0.0 W を返す。確認: `PID.step(295.15, 291.15, 10)` の戻り値。単位は境界で変換する。
- 同じ時刻に `doStep` を 2 回呼ぶ（再送、やり直し）: `ValueError`。確認: `tests/test_thermal_native_fmi.py` の stale clock の試験。
- 古い測定を前回値で埋める: 年齢が増え続け、10 s を超えると 0 W になる。確認: `age` を渡しているか。値を黙って埋めない。
- OpenModelica 生成の FMU の初期温度が合わない: 状態 `T` の start は FMU から設定できず、パラメータ `T0` を使う（S016）。確認: [ThermalPlant](../../src/Modelica/ThermalPlant/ThermalPlant.mo)。
- 公式 Feedthrough FMU の成功を設備 FMU の成功とする: Feedthrough は入力をそのまま返す参照用で、設備ではない。

## 実 FMU・生成 FMU・loopback の区分

| 対象 | 区分 | 根拠 |
| --- | --- | --- |
| C 製熱 FMU と PID の閉ループ（3600 s） | 記録済み（2026-11-06 に実行）。今回は未実行 | [検証記録](../../doc/reports/thermal-closed-loop-validation.md) |
| OpenModelica 生成の FMU（`ThermalPlant`）の閉ループ | CI で実行（OpenModelica 1.27.2、S016、run 42460560782）。C 製との最大の差は陽的オイラー版 0.0239 K、CVODE 版 0.0127 K。CVODE 版の差は入力を切り替えた刻みで一度だけ入り、1.27.2 では入力の変化で CVODE が初期化し直されないことが原因（手元の実験。制約の節） | `doc/reports/STATUS.md` |
| 公式 Feedthrough FMU と MockPlant（`fmu_bridge.py`） | 実行した。`FMU=18.0 C output=1.0 mock_plant=19.0 C`。設備 FMU ではない | [検証記録](../../doc/reports/controls-cfd-validation.md) |
| FC03 の読み値から FMU の変数へ（`adapters.py`） | loopback とモック。Feedthrough は単位属性が未指定で、℃は試験上の仮定 | `tests/test_modbus_fmu_integration.py` |
| 実機の BACnet・KNX・Modbus、HIL、実時間の保証 | 未実行 | |

`omc` は FMU を作る側（`cd src/Modelica/ThermalPlant && omc export.mos`）で、手元でも書き出せた。`omc: command not found` は未導入を示すだけで、モデルの誤りではない。

## 演習

[演習 32](../exercises/32-integration.md) の「単位の変換」「1 刻みの指令」「時刻と壁時計」「遅れと年齢」「区分の読み分け」「誤りの指摘」と、発展問題「境界の設計」の 7 問。

仕組みの図解は [ch32-integration-clock.html](../figures/explainers/ch32-integration-clock.html)。スライド・スライダーをまとめたノートは `src/marimo/ch32_integration_clock.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 閉ループは熱 FMU・変換・PID に分かれ、単位（K と ℃、0〜1 と W）と時刻と年齢の取り決めでつながる。PID は記録の温度だけで再実行でき、360 行で電力が一致した。
- シミュレーション時刻は `doStep` でだけ進み、3600 s は 360 刻み。壁時計に合わせると、遅れた実行は信号の年齢になり、10 s を超えると PID は 0 W を返す。
- 結果の区分: 閉ループは記録の再読み、遅れは合成の条件、OpenModelica 生成 FMU は CI、実機と HIL は未実行。

室の熱収支と 3 方式の比較は [36 総合：一室とヒートポンプの離散熱収支、熱抵抗の掃引、3 方式の比較](36-integrated-hvac.md)、PID の詳細は [28 章](28-controls.md)、通信の側は [29 Modbus TCPとレジスタ](29-modbus.md)。

## 制約と出典

- 確認日: 2026-12-02。
- 理想化: 熱 FMU は 1 点の熱容量の 1R1C で、外気 283.15 K と目標 295.15 K は固定。遅れの例の費用（25 s、12 s）は仮定で、測定ではない。
- 数値は `data/thermal-native/thermal_closed_loop.csv`（2026-11-06 の記録、読むだけ）と `src/Python/figures/fig_integration_clock.py` の計算（手元で実行）。
- 未実行: 今回の FMU のビルドと閉ループ、実際の壁時計での実行、実機、HIL、実時間の期限の保証。
- 手元の実験（2026-12-17）: FMU の同梱ソースを毎回初期化し直す形に書き換えると、差は 0.01272 K から 0.0005831 K に下がった（掘り下げ L3-9）。最新版は【未確認】。FMI 2 の仕様の他の節（`fmi2DoStep` の返す状態など）は読んでいない。
- [62] [FMI 2.0.5 の Co-Simulation API（`fmi2DoStep`）](https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-02 UTC。通信点は呼び出し側が決め、刻みは 0 より大きく、`fmi2DoStep` は各刻みの終わりまで正確に進める。ファイルの本文を取得して確認。この節に壁時計の語は無い）。
- [63] [time — Time access and conversions（Python 3 文書）](https://docs.python.org/3/library/time.html)（確認日 2026-12-02 UTC。`time.monotonic()` は戻らない時計で、システム時計の更新に影響されず、基準点は未定義で、2 回の差だけが有効。要約モデル経由）。

[//]: # (chapter-type: v2)
