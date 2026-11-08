# 独立C実装の検証用熱FMU

これは **C製検証用FMUでありOpenModelica生成ではない**。既存の [ThermalPlant.mo](../../Modelica/ThermalPlant/ThermalPlant.mo) と [export.mos](../../Modelica/ThermalPlant/export.mos) はそのまま残す。OpenModelica生成FMUの検証は未実施。公式Feedthrough FMUおよびmock plant例も別物。

| Modelica名 | FMU名/VR | 単位 | 意味・既定値 |
|---|---|---|---|
| TEnv | TEnv / 0 | K | 外気 293.15 |
| Q | Q / 1 | W | 正の加熱 0 |
| T | T / 2 | K | 室温初期値 293.15 |
| C | C / 3 | J/K | 熱容量 1000 |
| G | G / 4 | W/K | 熱貫流 10 |

共通式は `C dT/dt = G(TEnv-T)+Q`。保持入力の各stepで `Tnext=T+(TEnv+Q/G-T)*(1-exp(-G*dt/C))` を解析更新する。C/G>0。検証用の追加制限: 温度1～1000 K、Q 0～1,000,000 W、CとGは1e-12～1e12。出力が1～1000 Kを外れるstepもエラー。これらの範囲は元Modelicaの制約とは同一ではない。C/Gと初期温度は初期化時に指定し、初期化後は固定。時刻は直前の通信点と一致し、正の刻み・stop以内であること。可変step可、rollback/シリアライズ/非同期/入力補間/方向微分は未対応。

## 再現（Linux x86_64、cc、FMPy 0.3.26）
リポジトリルートで:

```sh
.venv-integration/bin/python src/C/thermal-fmu/build.py
.venv-integration/bin/python -m fmpy validate data/cache/thermal-native/ThermalNative.fmu
.venv-integration/bin/python -m unittest discover -s tests -p test_thermal_native_fmi.py -v
.venv-integration/bin/python src/Python/controls/thermal_closed_loop.py data/cache/thermal-native/ThermalNative.fmu data/thermal-native
```

仮想環境の用意はルートREADME、固定版は `requirements-fmi.txt`。生成バイナリはGit除外のdata/cacheのみ、CSV/SVGはdata/thermal-native。FMUにresources依存なし。`binaries/linux64/ThermalNative.so` はLinux x86_64向け、他OS/ABIではbuildを拒否。ZIPは固定の相対名から生成。アダプタはサイズ・重複・絶対パス・`..`・symlinkを検査するが **FMUはネイティブコードを実行するため、信頼できないFMUを読み込んではならない**。この検査はサンドボックスではない。実設備には絶対接続しない。

## ヘッダとライセンス
`include/fmi2*.h` は [modelica/fmi-standard v2.0.1 headers](https://github.com/modelica/fmi-standard/tree/v2.0.1/headers) に由来する、インストール済FMPy 0.3.26同梱のFMI 2.0.1ヘッダ（FMPy側のエクスポートマクロ変更あり）。各ファイルのMODELISAR/Modelica Association Project著作権・2-Clause BSD本文を保持。バイナリZIPにも同じライセンス本文を含む `documentation/fmi2Functions.h` を収録。プロジェクト独自コードは Apache-2.0（リポジトリの [LICENSE](../../../LICENSE)）。ヘッダは上のとおり元のBSD-2-Clause。

[実行・数値結果](../../../doc/reports/thermal-closed-loop-validation.md) / [PID adapter](../../Python/controls/thermal_closed_loop.py)。
