# 独立C製熱FMU＋PID 検証記録

2026-11-06 04:37 UTC、Linux x86_64、cc 13.3.0、Python 3.12.3、FMPy 0.3.26。実設備・ネットワークなし。対象は[独立C実装](../../src/C/thermal-fmu/README.md)で、OpenModelica生成ではない。

## 実行済み

```sh
.venv-integration/bin/python examples/fmi/thermal-native/build.py
.venv-integration/bin/python -m fmpy validate data/cache/thermal-native/ThermalNative.fmu
.venv-integration/bin/python -m unittest discover -s tests -p test_thermal_native_fmi.py -v
.venv-integration/bin/python examples/controls/thermal_closed_loop.py data/cache/thermal-native/ThermalNative.fmu data/thermal-native
```

`fmpy validate`: No problems found。6試験合格。閉ループ: `final_K=293.051902 energy_J=354647.194924 max_power_W=99.954053`。360 step、10 s、初期291.15 K、外気283.15 K、目標295.15 K、100 W上限。加熱電力量は保持入力のΣQΔt、熱量[J]と電力量[J]をこの例では理想抵抗加熱で等置。実器のCOPや効率は扱わない。[CSV](../../data/thermal-native/thermal_closed_loop.csv)は各時刻の温度、保持W、次点温度、[SVG](../../data/thermal-native/thermal_closed_loop.svg)は温度推移。

加えてFMPy `simulate_fmu` の標準ドライバで100秒開ループを実行し、最終300.6406286221184 K、独立式の値も300.6406286221184 K（表示差0.0 K）だった。

開ループでは別式 `T∞+(T0-T∞)exp(-tG/C)` と、入力熱量＝蓄熱変化＋積分熱損失を比較。閉ループ試験も毎stepを独立した解析式と比較し、飽和100 Wの100秒で10000 Jを検算。stale時刻、期限超過、不正値、初期化後のparameter変更、異常lifecycle、stale/NaN測定の安全出力、過大ZIPを試験。実施前にテスト追加し、欠けたmodule、制御関数とstale処理、ZIP上限の失敗を確認してから実装した。最初のstaleテストの指数を-2と誤記し、単位を再計算して-0.2に修正。

## 限界

OpenModelicaの[Modelicaモデル](../../src/Modelica/ThermalPlant/ThermalPlant.mo)のコンパイル、Modelica生成FMUの出力比較は未実施。FMPy実行とXML検証は全FMI適合性を保証しない。Linux x86_64以外、実プロトコル、障害時の実機フェイルセーフ、実時間期限、機器安全認証は未検証。元のFeedthrough+MockPlantも別例として維持。実行コードは信頼できるローカルFMU専用であり、信頼できないFMUのネイティブコード実行を安全化しない。

**後日の追記（2026-12-02、S067）**: 上の「Modelica生成FMUの出力比較は未実施」は 2026-11-06 の時点の記述で、S016（2026-11-08）の CI（run 42460560782）で実行済み。C 製との最大の差は陽的オイラー版 0.0239 K、CVODE 版 0.0127 K（`doc/reports/STATUS.md`、`doc/plan/rebuild.md`）。この報告の本文は書き換えていない。
