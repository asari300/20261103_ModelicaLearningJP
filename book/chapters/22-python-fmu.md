# 22 PythonによるFMU実行：modelDescriptionを読み、入力を書いて doStep を呼ぶ

## 学習目標・前提・時間

- `modelDescription.xml` から、変数の役割（入力・出力・パラメータ）と `start` を読み取れる。
- 生成から終了までの呼び出し順と、`fmi2DoStep` を刻みごとに呼ぶ流れを説明できる。
- 入力の書き忘れと、出力が 1 刻み遅れる現象を、記録の数値で説明できる。

前提は [20 FMIとFMUの境界](20-fmi.md) と [21 ModelicaからFMUを生成する](21-fmu-export.md)。時間は 50 分。次は [23 RustとFMUライフサイクル](23-rust.md)。信頼できない FMU は読み込まず、実設備には接続しない。

## 原理

手順は 5 段。(1) `modelDescription.xml` を読む。(2) インスタンスを作る。(3) 初期化する。(4) `fmi2DoStep` を通信刻みごとに呼び、入力を書いて出力を読む。(5) 終了して解放する [62][161]。時間を進めるのは呼び出し側で、刻みの中の積分は FMU が行う。

変数は役割（`causality`）で分かれる。`input` は呼び出し側が書き、`output` は読み、`fixed` の `parameter` は初期化の前に設定し以後は固定する。`input` に書かなければ FMU は `start` を使う [160]。C 製の熱 FMU の XML を標準ライブラリで読むと次のとおり。

| 変数 | 役割 | 単位 | `start` |
| --- | --- | --- | --- |
| TEnv | input | K | 293.15 |
| Q | input | W | 0 |
| T | output | K | 293.15 |
| C | parameter（fixed） | J/K | 1000 |
| G | parameter（fixed） | W/K | 10 |

OpenModelica 由来の FMU は `TEnv`・`Q` の `start` が 0.0 で、`.mo` の既定値 293.15 が入らない（[21 章](21-fmu-export.md)）。`start` は XML を読んで確かめる。

## 呼び出しの順序

```mermaid
flowchart LR
  R["読む: modelDescription.xml"] --> I["作る: instantiate"]
  I --> P["setReal: C, G, 初期値"]
  P --> S["setupExperiment, enterInitializationMode, exitInitializationMode"]
  S --> L["刻みごと: setReal 入力, doStep(t, h), getReal 出力"]
  L -->|"終了時刻まで繰り返す"| L
  L --> E["terminate, freeInstance"]
```

`setupExperiment` は `instantiate` の後、`enterInitializationMode` の前に呼ぶ [161]。入力は刻みの始めの時刻の値として設定し、`set` の直後に `doStep` を挟まず `get` を呼ぶことは認められない [62]。通信点と刻みの規則は [32 章](32-integration.md) と [25 章](25-cosimulation.md) にある。

## 数値例 1: 出力は 1 刻み遅れる

公式 Reference FMUs v0.0.42 の Feedthrough（FMI 2、CS）[164] は、入力 `Float64_continuous_input` をそのまま出力に返す。入力は u(t) = t（0、1、2 s の 3 点を線形補間）。FMPy 0.3.26 の `simulate_fmu` は刻み 0.004 s で 500 回 `doStep` を呼び、記録は 501 行になる。

FMPy は時刻 t の入力を設定し、`doStep` で次の通信点に進んで出力を記録する [162]。入力は刻みの間保持されるので、y(t + h) = u(t) = t になる。t = 0.008 s の出力は 0.004、t = 0.012 s は 0.008、終点の t = 2 s は 1.996 で、入力との最大の差は 1 刻み分の 0.004。刻みの終わりの値を先に設定する master なら遅れは変わる。区分は 2026-11-05 の記録の再読み。

## 数値例 2: 入力を書かないと start が使われる

preCICE の例（S010、S018）は、Room を FMU にして加熱量 Q だけを交換する。定常の室温は `(G TEnv + K Tset)/(G + K)`（G = 10 W/K、K = 50 W/K、Tset = 298.15 K）で、TEnv = 293.15 K なら 297.316667 K、0 K なら 248.458333 K。差は 48.9 K。

Modelica 由来の FMU に `TEnv` を設定しなかった最初の run（42461476413）は 248.458 K で終わり、TEnv = 0 K の値と一致した。`TEnv = 293.15` を足すと 297.316667 K、解析値との差は 5.68e-14 K（run 42461793763）。C 製の熱 FMU は `start` が 293.15 なので、書かなくても同じ。

Q の書き忘れも同じで、start の 0 W が使われ、定常 `TEnv + Q/G` は 293.15 K になり、100 W を書いた場合の 303.15 K より 10 K 低い。FMPy は信号表に無い入力ごとに `Warning: missing input for variable` を出すが止めない [162]。Feedthrough では 5 つの入力に出た（run 46887221268）。

## 実行

```bash
python3 src/Python/figures/fig_fmu_io.py
python3 -m unittest tests.test_book_figures -v
REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv/bin/python -m unittest tests.test_integration_fmu_runner -v
```

1 本目は `data/fmu-io/` に CSV と図を作り、XML の `start`、記録の 501 行と 1 刻みの遅れ、呼び出し順を assert で確かめる。3 本目は FMPy と参照 FMU が要り、手元では動かしていない。

## 期待結果と図の読み方

![Feedthrough FMU の入力と出力。入力 u(t) = t の直線に対し、FMPy が記録した出力の点は 1 刻み（0.004）下に並ぶ](../../data/fmu-io/fmu_io_delay.svg)

横軸は時刻（0〜0.04 s、10 刻み）、縦軸は無次元の値。線が入力、点が出力で、点は常に 1 刻み分だけ線の下にある。最初の 2 点は 0。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| 本章の図、XML の読み、呼び出し順の確認 | 手元で実行（Python の標準ライブラリ。FMU は動かさない） | 図のモジュール（2026-12-02、S077） |
| Feedthrough（実 FMU）を FMPy で 500 刻み | CI で実行（`fmi` ジョブ、FMI 群 9 件合格） | run 46887221268。値は `data/fmi/` の記録 |
| C 製の熱 FMU（開ループ、不正値の拒否、PID 閉ループ） | CI で実行（同じ `fmi` ジョブ） | 同上。閉ループ 293.051902 K |
| OpenModelica 由来の FMU を FMPy で | CI で実行（`openmodelica` ジョブ。刻み 10 s で解析解と 0.96 K） | run 46887221268（S012 の run 42459071712 と同じ値） |
| 入力を書かない Modelica 由来の FMU（preCICE） | CI で実行（`precice` ジョブ） | run 42461476413、42461793763 |
| この章の手元での FMU の実行、信頼できない FMU、実機 | 未実行 | この章の環境に FMPy を入れていない（21 章の書き出し FMU は手元で FMPy 照合済み） |

## simulate_fmu と FMU2Slave

`simulate_fmu`（高水準）は `time` 列つきの入力表を渡すと、補間・刻み・記録を FMPy が行う。連続入力は線形補間、離散入力は直前の値で、刻みは `output_interval`（CI の照合は 10 s と 1 s）[162]。`fmu_run.py` と `verify_results.py` が使う。

入力が出力に依存する閉ループは、表を先に作れない。そのときは低水準の `FMU2Slave` で上の手順を自分で書く（`fmu_bridge.py`、`thermal_closed_loop.py`）。ループが手元にあるので、単位の変換や年齢の検査（32 章）を挟める。

## よくある誤りと切り分け

- 定常値がずれる: 書かない入力は `start` で進む。確認: XML の `start` と `missing input` の警告。
- 初期温度が合わない: OpenModelica 由来の FMU は状態 `T` の `start` を設定できず、`T0` を使う（S016）。確認: [ThermalPlant](../../src/Modelica/ThermalPlant/ThermalPlant.mo)。
- K と ℃を取り違える: Feedthrough は単位が未指定で、機械は検出できない。熱 FMU は XML の `unit` が K で、K のまま ℃ の PID に渡すと 0 W になる（32 章）。確認: 境界の変換。
- 同じ通信点でやり直す: 拒否される。確認: `test_thermal_native_fmi.py`。

## FMU ではない 2 例

[OMPython の最小呼出](../../src/Python/examples/ompython_example.py) は `omc` にバージョンを問い合わせる。CI に OMPython は無く、未実行。[掃引](../../src/Python/examples/parameter_sweep.py) は標準ライブラリの 1R1C で熱抵抗 1、2、3 K/kW と不正値 -1 を評価する。

```bash
python3 src/Python/examples/parameter_sweep.py /var/tmp/sweep.csv
```

4 行のうち 3 行が `ok`、負の抵抗は `error` と理由を記録し、エネルギー欄は空。

## 演習

[演習 22](../exercises/22-python-fmu.md) の 7 問と発展 1 問（遅れ、start、書き忘れ、呼び出し順、入力時刻、高水準と低水準、区分）。

図解は [ch22-fmu-call-flow.html](../figures/explainers/ch22-fmu-call-flow.html)。ノートは `src/marimo/ch22_fmu_io.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 手順は XML を読む、作る、初期化する、`doStep` を刻みごとに呼ぶ、終了する。書かない入力は `start` が使われる。
- Feedthrough の出力は 1 刻み（0.004 s）遅れる。TEnv を書かないと室温は 248.458 K で止まり、48.9 K ずれた。
- FMU の実行は CI の記録で、この章では手元で動かしていない。

次は [23 RustとFMUライフサイクル](23-rust.md)。

## 制約と出典

- 確認日: 2026-12-02。FMPy 0.3.26、FMI 2.0.5。
- 【未確認】: FMPy の公式文書（<https://fmpy.readthedocs.io/en/latest/> は入口のみ。挙動はソースで確認）。Feedthrough の XML。
- [62] FMI 2.0.5 Co-Simulation API。<https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_2_co-simulation_api.adoc>（確認日 2026-12-02 UTC、本文を取得）。
- [160] 共通スキーマ。<https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/2_2_common_schema.adoc>（同上）。
- [161] 共通 API。<https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/2_1_common_api.adoc>（同上）。
- [162] FMPy 0.3.26 の `simulation.py`。<https://github.com/CATIA-Systems/FMPy/blob/v0.3.26/src/fmpy/simulation.py>（同上）。
- [164] Reference FMUs v0.0.42。<https://github.com/modelica/Reference-FMUs/releases/tag/v0.0.42>（同上、頁のみ）。

[//]: # (chapter-type: v2)
