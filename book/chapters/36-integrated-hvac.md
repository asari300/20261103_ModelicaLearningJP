# 総合：HVAC、最適制御、検証

## 学習目標・前提・時間

目標：プラント、制御、検証基盤、実装の責任境界を設計する。 前提：Modelica の基本式と単位。目安：45分。

## 対象と位置づけ

BOPTEST は建物制御の性能評価フレームワークとして公開される。[9] Buildings は Spawn を介した EnergyPlus 実行時結合を説明する。[1] モデルベース制御は予測器と制御対象の分離、測定同化、誤差監視が要る。

## 構成と境界

```mermaid
flowchart LR
  気象予測 --> MPC
  MPC --> 設備モデル --> 室温
  室温 --> 測定同化 --> MPC
  BOPTEST --> MPC
```

矢印は情報・エネルギーまたは作業の関係を示す。接続変数の符号と実装依存は別途確認する。

## 原理と単位

目的関数の例 J=Σ(価格 p [通貨/kWh] × 消費 E [kWh] + λ × 温度偏差² [K²])。λ は通貨/K² とし、快適性制約を別途設定する。

## 手順と期待結果

最初に開ループ熱収支、次に PID、最後に予測制御を同じ入力で比較。SIL はソフト同士、HIL は実ハードをループに含み、実時間制約と安全停止を確認する。

期待結果は境界条件と版を記した再現可能な記録であり、この章の説明だけでは実行成功の証拠にならない。

## エラーと切り分け

予測時刻ずれ・単位・気象データと測定の時刻系・推定値の stale を確認。物理機器に接続する前に安全条件と人手介入を設計。

## 演習とヒント

価格だけを最小化すると何が欠けるか。

ヒント：上の境界と式に戻り、何が既知でどの単位かを書き出す。演習一覧は [こちら](../exercises/36-integrated-hvac.md)。

## 解答・評価基準

温度快適性、設備制約、始動回数、安全性など。温度制約や重み付き罰則を追加し、ベースラインと同条件で比較する。

## 再現実習：室とヒートポンプ

[標準ライブラリ実装](../../src/Python/examples/hvac_capstone.py) は外気と室間の熱抵抗 R=2 K/kW、熱容量 C=3 kWh/K、固定 COP=3、最大暖房 6 kW の単一室を扱う。1時間当たりの収支は `C dT/dt = (Tout-T)/R + Qinternal + Qheat`。T と Tout は °C、熱流 Q は kW、時間は h。電力は Qheat/COP。室の蓄熱量 CΔT と各熱流×Δt の差を残差 kWh とする。モデルは顕熱のみで冷房、湿度、除霜、実機 COP 変化を含まない。

## 合成入力と比較条件

乱数を使わず24時間を15分刻み（96点）、初期室温19°C、設定21°C。外気は `5 + 4 sin(2π(t-8)/24)` °C、内部負荷は8–18時に1.0、それ以外0.3 kW。同一条件でPID（飽和時積分抑制）、20.5/21.5°Cヒステリシス、1ステップ予測制御を比較する。MPCは既知の現在外気・負荷による1ステップ予測で、次温度の設定値誤差² + 0.002 × 熱出力² を最小化し0〜6 kWに制限する。価格予測・長期最適化は含まない。

## 実行と成果の読み方

```sh
python3 src/Python/examples/hvac_capstone.py /tmp/hvac-capstone
```

`hvac_timeseries.csv` は3方式×96行、時刻 h、外気/室温 °C、内部負荷/暖房 kW、電力量 kWh、絶対温度逸脱 K h、保存残差 kWh。`hvac_summary.csv` は方式別合計と最大絶対残差、`hvac_temperature.svg` は室温の可視化。代表実行では PID 46.57、ヒステリシス 48.00、MPC 47.86 kWh、最大残差約 5.3e-15 kWh。温度逸脱の積分はそれぞれ 68.30、61.56、62.14 K h。PID は第28章などと同じ `extended.PID`（出力は 0〜6 kW、初回は微分項なし、飽和したら積分を止める）で、S028 で内蔵の PID から統合した（統合前の PID は 46.63 kWh、67.98 K h だった）。容量不足のため設定温度を常時達成できず、この条件での結果を一般的な優劣としない。ファイルは同一入力で再生成できる。

## Digital twin の更新設計

この実装は固定の合成オフラインモデルであり twin や同化の実装ではない。実運用に拡張する際はセンサの時刻・単位・品質を検査し、予測室温と測定の残差を計算し、観測更新した状態を次の予測に使う。欠測や古い値を拒否し、残差が継続的に大きい場合は更新停止・点検・安全側運転へ移す。更新前後の推定値、校正期間と未使用検証期間を保存し、適合を汎化性能と混同しない。

## QA とチームの受渡し

建築担当は熱容量・境界・単位、設備担当は出力上限と安全制約、制御担当は飽和・時刻同期、データ担当は品質・欠測、QA担当は独立データと残差・回帰を担当する。各自が仮定、版、入力、結果と承認者を記録し、接続点の符号と単位を共同レビューする。実機書込み前に権限・安全停止を別途審査する。

## 学習順と次の実験

[建物熱](10-building-thermal.md) → [制御](28-controls.md) → [検証](33-validation.md) → この例 → [演習](../exercises/36-integrated-hvac.md) の順。Rや最大出力を変え収支と快適性を再計算し、[パラメータ掃引](../../src/Python/examples/parameter_sweep.py)の失敗行を確認する。外部のBOPTESTまたはEnergyPlusによる比較は別途セットアップと検証が必要。

## 制約と確認日

BOPTEST、EnergyPlus、外部MPCツール、HIL の実行は今回未実施。上の1ステップMPCは合成モデルで実行した。概念図は統合の成功を意味しない。 情報確認日：2026-11-05 UTC。

## BOPTESTとEnergyPlusを区別する

BOPTEST はテストケース、気象・価格などの境界条件、KPI とサービス API を提供し、Modelica の信号交換ブロックから wrapper FMU を作る仕組みを持つ。[9] EnergyPlus は建物エネルギー計算側で、Buildings の Spawn 結合は別の統合経路である。[1][15] 例として同じ天候・初期状態・評価期間で既定制御と MPC を比較し、エネルギーだけでなく温度逸脱時間、ピーク、制約違反を記録する。測定同化ではセンサ値の時刻・欠測・単位を点検し、推定状態をコントローラに戻す前に不確かさを監視する。SIL 合格だけで HIL の実時間期限や機器安全は保証できない。

## Sources

[1] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md — Buildings
[9] https://raw.githubusercontent.com/ibpsa/project1-boptest/master/README.md — BOPTEST

[15] https://www.energy.gov/cmei/buildings/articles/spawn-energyplus-spawn — Spawn DOE

## C製熱FMUによる再現可能な閉ループ

SILの小さな足場として独立C製1R1C熱FMUとPIDを3600秒連成した。終点293.051902 K、加熱電力量354647.194924 J。外気283.15 K、目標295.15 Kであり、100 W上限では定常到達できない。これは冷凍サイクル、実建物、HIL、BOPTESTの検証ではない。 [手順・式と制約](../../src/C/thermal-fmu/README.md)、[検証記録](../../doc/reports/thermal-closed-loop-validation.md)、[CSV](../../data/thermal-native/thermal_closed_loop.csv)、[SVG](../../data/thermal-native/thermal_closed_loop.svg)。
