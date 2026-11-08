# preCICE の連成例（S010）

1R1C の室（C 製の熱 FMU）と、比例制御のヒーターを preCICE で 1 点の連成にする例です。方針は [ADR-0002](../../../doc/adr/0002-external-integrations.md)。

| 参加者 | 実体 | 書く | 読む |
| --- | --- | --- | --- |
| Room | `src/C/thermal-fmu` の FMU を `fmiprecice` で動かす | 室温 `T` [K] | 加熱量 `Q` [W] |
| Heater | `heater.py`（pyprecice） | `Q = max(0, K (Tset − T))` | 室温 `T` |

- 方式は serial-explicit、窓の幅 10 s、3600 s まで。熱 FMU は状態の保存と復元を持たないので、implicit にはできません。
- 合否は、最終の室温と解析的な定常値 `T = (G·TEnv + K·Tset) / (G + K)` の差が 1e-6 K 未満かどうかです。`G = 10 W/K`、`TEnv = 293.15 K`、`K = 50 W/K`、`Tset = 298.15 K` で 297.316667 K になります。

## 実行

preCICE 本体（libprecice 3）が要ります。この教材の手元の機械には入れておらず、**GitHub Actions の `precice` ジョブで実行しています**（公式の deb、版と SHA-256 を固定）。

```sh
python -m venv .venv-precice
.venv-precice/bin/pip install -r src/Python/precice/requirements.txt
.venv-precice/bin/python src/Python/precice/run.py    # リポジトリの根で
```

- `run.py` は熱 FMU が無ければ `src/C/thermal-fmu/build.py` で作り、2 つの参加者を同時に起こします。結果は `data/cache/precice/room.csv`（Git の対象外）。
- `fmiprecice` 0.2.1 は LGPL-3.0 です。pip で入れて別プロセスで使い、このリポジトリには取り込みません。
