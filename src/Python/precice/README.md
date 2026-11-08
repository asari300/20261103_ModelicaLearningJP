# preCICE の連成例（S010）

1R1C の室（C 製の熱 FMU）と、比例制御のヒーターを preCICE で 1 点の連成にする例です。方針は [ADR-0002](../../../doc/adr/0002-external-integrations.md)。

| 参加者 | 実体 | 書く | 読む |
| --- | --- | --- | --- |
| Room | `src/C/thermal-fmu` の FMU を `fmiprecice` で動かす | 室温 `T` [K] | 加熱量 `Q` [W] |
| Heater | `heater.py`（pyprecice） | `Q = max(0, K (Tset − T))` | 室温 `T` |

- 方式は serial-explicit、窓の幅 10 s、3600 s まで。熱 FMU は状態の保存と復元を持たないので、implicit にはできません。
- 合否は、最終の室温と解析的な定常値 `T = (G·TEnv + K·Tset) / (G + K)` の差が 1e-6 K 未満かどうかです。`G = 10 W/K`、`TEnv = 293.15 K`、`K = 50 W/K`、`Tset = 298.15 K` で 297.316667 K になります。

## Modelica 由来の FMU で（S018）

`run.py` に FMU のパスを渡すと、Room をその FMU にします（変数名 `T`・`Q` は同じ）。CI の `precice` ジョブは、`openmodelica` ジョブが作った `ThermalPlant.fmu`（既定の陽的オイラー）と `ThermalPlantCVODE.fmu` でも回し、3 つとも解析的な定常値との差は 5.68e-14 K でした（run 42461793763）。serial-explicit の固定点は積分法によらず同じ定常値になるので、途中の過渡の差はここでは見えません（閉ループの過渡の差は S016・S017）。

Modelica 由来の FMU は、入力 `TEnv` を設定しないと 0 K のままでした（最初の run で T_end 248.458 K。外気 0 K の定常値と一致）。fmiprecice は交換する入力 `Q` しか設定しないので、`room-fmi-settings.json` の `model_params` で `TEnv = 293.15` を明示しています。

## 実行

preCICE 本体（libprecice 3）が要ります。この教材の手元の機械には入れておらず、**GitHub Actions の `precice` ジョブで実行しています**（公式の deb、版と SHA-256 を固定）。

```sh
python -m venv .venv-precice
.venv-precice/bin/pip install -r src/Python/precice/requirements.txt
.venv-precice/bin/python src/Python/precice/run.py    # リポジトリの根で
```

- `run.py` は熱 FMU が無ければ `src/C/thermal-fmu/build.py` で作り、2 つの参加者を同時に起こします。結果は `data/cache/precice/room.csv`（Git の対象外）。
- `fmiprecice` 0.2.1 は LGPL-3.0 です。pip で入れて別プロセスで使い、このリポジトリには取り込みません。
