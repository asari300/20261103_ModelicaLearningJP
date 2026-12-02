# 20 FMIとFMUの中身：modelDescription.xml の読み方と、Model Exchange・Co-Simulation の違い

## 学習目標・前提・時間

- FMU の ZIP と `modelDescription.xml` から、変数の役割・単位・能力を読み取れる。
- Model Exchange と Co-Simulation で、積分する側と 1 刻みの呼び出しが違うことを説明できる。
- FMI 2 と FMI 3 の違いのうち、読み方に効くものを挙げられる。

前提は [05 ODE・DAEと数値計算](05-numerics.md) の数値解法と [08 RC・ばね質点・熱容量を比べる](08-basic-models.md) の熱容量。時間は 45 分。FMU の書き出しは [21](21-fmu-export.md)、Python からの実行は [22](22-python-fmu.md)、master は [25](25-cosimulation.md)、時計は [32](32-integration.md) で扱う。次は [21](21-fmu-export.md)。実設備には接続せず、手元で FMU のビルドも実行もしない。

## 原理

FMI は道具の間でモデルを受け渡すための規格で、C の関数と、変数を記す XML からなる [170]。モデルは **FMU** という 1 つの ZIP になる。ルートに必須の `modelDescription.xml`、`binaries/<プラットフォーム>/` の共有ライブラリ、任意の `sources/`・`resources/`・`documentation/` などを置く [171]。FMU を呼ぶ側をこの章では「使う側」と呼ぶ。

**Model Exchange（ME）** は、FMU が微分方程式を差し出し、積分は使う側のソルバが行う。**Co-Simulation（CS）** は、FMU が自分のソルバを持ち、使う側は `fmi2DoStep` で通信刻みだけ進めさせる [170][62]。時間を進めるのは、ME では使う側、CS では FMU である。ME はイベントの処理も使う側が `fmi2EnterEventMode` などで進める [174]。CS では内部のイベントが FMU の外から見えない [175]。

変数の属性は 3 つ。`causality` は役割（`parameter`・`input`・`output` など）、`variability` は値が変わる時点（`constant`・`fixed`・`tunable`・`discrete`・`continuous`）、`initial` は初期化の仕方（`exact`・`approx`・`calculated`）。入力に `initial` は書けず、`start` が要る [172]。

## FMI 2 と FMI 3 の違い

FMI 3.0 は ME・CS に Scheduled Execution（SE、外部のスケジューラがクロックでモデルの区画を起動する）を足した [176]。FMI 2 に SE は無い。

| 項目 | FMI 2.0 | FMI 3.0 |
| --- | --- | --- |
| インスタンス化に渡す識別子 | `guid` | `instantiationToken` |
| Linux 64 bit の配置 | `binaries/linux64/` | `binaries/x86_64-linux/` |
| 関数の接頭辞 | `fmi2` | `fmi3` |
| 能力フラグの綴り | `canGetAndSetFMUstate` | `canGetAndSetFMUState` |

## 式の導出と単位の確認

熱 FMU の式 `C*der(T) = G*(TEnv - T) + Q` の単位を、`UnitDefinitions` の `BaseUnit` の指数で確かめる。`fig_fmu_anatomy.py` が同じ確認を assert する。

1. 4 つの単位の指数は下の表のとおり（K・W・J/K・W/K）。
2. 左辺は J/K に K/s を掛けるので、`kg m^2 s^-3` で W。
3. 右辺の `G*(TEnv - T)` は W/K に K を掛けて W、`Q` は W。3 項とも W。
4. `C/G` は J/K を W/K で割るので `s^1`。start の値で 1000 ÷ 10 = 100 s。

| 単位 | kg | m | s | K |
| --- | --- | --- | --- | --- |
| K | 0 | 0 | 0 | 1 |
| W | 1 | 2 | -3 | 0 |
| J/K | 1 | 2 | -2 | -1 |
| W/K | 1 | 2 | -3 | -1 |

## 数値例 1: 熱 FMU の modelDescription.xml を数える

[`src/C/thermal-fmu/modelDescription.xml`](../../src/C/thermal-fmu/modelDescription.xml) は FMI 2.0 の CS。変数は 5 個で、入力 2（`TEnv` 293.15 K、`Q` 0 W）、出力 1（`T`、start 293.15 K、`initial="exact"`）、パラメータ 2（`C` 1000 J/K、`G` 10 W/K、`variability="fixed"`）。`valueReference` は 0 から 4、単位は 4 つ、`numberOfEventIndicators` は 0。start は min と max の間（`Q` は min と同じ 0）。

`ModelStructure` の出力は `T` だけで、`dependencies=""`。仕様は空のリストを「どの既知の変数にも依存しない」と定める [172]。`T` は状態なので、同じ通信点の入力には直接依存しない。25 章の代数ループが起きない形である。

`CoSimulation` 要素の任意の属性は 10 個。宣言があるのは `canHandleVariableCommunicationStepSize="true"` の 1 つで、残る 9 個は既定の false [173]。その中に `canGetAndSetFMUstate` がある。この FMU は状態を保存・復元できず、25 章の「刻みのやり直し」が使えない。

## 数値例 2: 1 刻みの呼び出し数

FMI 2.0.5 の疑似コードの 1 刻みを数える。ME（陽 Euler、イベント無し）は 7 回。`fmi2GetDerivatives`、`fmi2SetTime`、`fmi2SetReal`、`fmi2SetContinuousStates`、`fmi2GetEventIndicators`、`fmi2CompletedIntegratorStep`、`fmi2GetReal` で、`x = x + h*der` は使う側が計算する [174]。CS は 1 つの FMU に 3 回。`fmi2GetReal`、`fmi2SetReal`、`fmi2DoStep` である [62]。

7 は陽 Euler の例の値で、導関数を何度も評価するソルバなら増える【筆者の整理】。CS では通信刻みの間に FMU が何度刻むかは、使う側から見えない。

## 構成図

```mermaid
flowchart LR
  S1["使う側のソルバ"] -->|"状態 x を設定"| F1["ME の FMU"]
  F1 -->|"導関数 der を返す"| S1
  M["使う側（master）"] -->|"入力を設定し doStep"| F2["CS の FMU とそのソルバ"]
  F2 -->|"出力を返す"| M
```

上の組が ME、下の組が CS。ME は使う側が時間を進め、CS は FMU の中のソルバが通信刻みの間を進める。

## 実行

```bash
python3 src/Python/figures/fig_fmu_anatomy.py
python3 -m unittest tests.test_book_figures -v
```

1 本目は `data/fmu-anatomy/` に CSV 1 本と図 2 枚を作る。ソースの XML と `build.py` を読むだけで、FMU は作らず動かさない。

## 期待結果と図の読み方

![ThermalNative.fmu の ZIP の中身。FMI 2.0.5 の 8 つの最上位の項目のうち、modelDescription.xml・binaries・documentation の 3 つを置く](../../data/fmu-anatomy/fmu_zip_tree.svg)

`build.py` が書く 3 ファイルと、仕様の 8 項目を並べた図。必須は `modelDescription.xml` の 1 つで、`binaries/linux64/` は Linux x86_64 だけ。`documentation/` には上流のライセンス本文を含むヘッダを置く。

![1 刻みの呼び出し。ME は 7 回、CS は 1 つの FMU に 3 回。破線は呼び出しの無い計算](../../data/fmu-anatomy/call_order.svg)

破線は呼び出しの無い仕事で、ME は使う側の Euler 刻み、CS は FMU の中の積分。変数の表は [variables.csv](../../data/fmu-anatomy/variables.csv)。

## 結果の区分

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| xml の変数 5・単位 4・能力 1 宣言、ZIP の 3 ファイル、呼び出し 7 と 3 | 実行した（手元、ソースの読み取り） | 図のモジュール（2026-12-02、S078）。FMU は作っていない |
| 公式 Feedthrough FMU（FMI 2 CS、Reference FMUs v0.0.42）の Rust からの実行 | CI で実行（既存の記録） | rust ジョブの実 FMU の試験、fmi ジョブ FMI 9 件（run 42457703276、S009。`t=1 output=2` は手元の記録） [177] |
| C 製の熱 FMU（`cc` でビルド）の開ループ・閉ループの試験 | CI で実行（既存の記録） | fmi ジョブの FMI 9 件（run 42457703276、S009） |
| 同 FMU の `fmpy validate` | 過去の手元の記録 | `No problems found`（2026-11-06）。今回は動かしていない |
| OpenModelica 1.27.2 が書き出した FMU | CI で生成・実行（既存の記録） | openmodelica ジョブ（run 42459071712、S012）。xml は CI のビルドで生成され、この章では読んでいない |
| FMI 3.0 の FMU、ME の FMU | 未実行 | このリポジトリに無い。仕様の記述だけ |

## よくある誤りと切り分け

- `wrong ELF class` や共有ライブラリを開けない: 別の OS・CPU の `binaries/` を読んだ、または外部の共有ライブラリが足りない。確認: `binaries/` の名前と、`documentation/externalDependencies` の有無 [171]。
- 入力を設定していないのに温度が動く: 入力に値を設定しないと、FMU は `start` を使う [172]。熱 FMU の `TEnv` は 293.15 K、`Q` は 0 W。確認: `variables.csv` の start。
- FMI 3 の FMU に 2 の流儀で `guid` を渡した: 3.0 は `instantiationToken` で、`binaries/` の名前も違う [176]。確認: `fmiVersion` と `binaries/` の名前。

## 演習

[演習 20](../exercises/20-fmi.md) の 6 問（変数の内訳、単位と時定数、能力の宣言、1 刻みの呼び出し、結果の区分、誤り探し）と発展 1 問（直接の依存）。

図解は [ch20-fmu-anatomy.html](../figures/explainers/ch20-fmu-anatomy.html)。対話のノートは `src/marimo/ch20_fmu_anatomy.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- FMU は ZIP で、`modelDescription.xml` が変数・単位・能力を宣言する。熱 FMU は変数 5 個、能力の宣言は 1 つで、残りは既定の false。
- ME は使う側が積分し、CS は FMU が積分する。1 刻みの呼び出しは例で 7 回と 3 回。
- FMI 3 は `instantiationToken`・`x86_64-linux`・SE を足した。

次は [21 ModelicaからFMUを書き出す](21-fmu-export.md)。

## 制約と出典

- 確認日: 2026-12-02。対象は FMI 2.0.5（FMU は FMI 2.0）と FMI 3.0.2。下の表の文書はすべて確認日 2026-12-02 UTC に本文を取得して読んだ（[177] はリリースのページと README で、FMU 自体は未取得）。
- 【未確認】: OpenModelica の FMU の xml（CI で生成）。Reference FMUs の Feedthrough の中身。疑似コードの 7 と 3 は 2.0.5 の例の数で、他の版・ソルバでは変わる。

| 番号 | 文書 | URL |
| --- | --- | --- |
| [62] | FMI 2.0.5 CS の API | <https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_2_co-simulation_api.adoc> |
| [170] | 同 概要 | <https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/1___overview.adoc> |
| [171] | 同 FMU の配布 | <https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc> |
| [172] | 同 共通スキーマ | <https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_2_common_schema.adoc> |
| [173] | 同 CS のスキーマ | <https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_3_co-simulation_schema.adoc> |
| [174] | 同 ME の API | <https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_2_model_exchange_api.adoc> |
| [175] | 同 CS の数式 | <https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_1_co-simulation_math.adoc> |
| [176] | FMI 3.0.2 | <https://fmi-standard.org/docs/3.0.2/> |
| [177] | Reference FMUs v0.0.42 | <https://github.com/modelica/Reference-FMUs/releases/tag/v0.0.42> |

[//]: # (chapter-type: v2)
