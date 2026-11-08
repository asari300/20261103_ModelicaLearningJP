# preCICE の OpenFOAM adapter で、固体スラブと熱 FMU を連成する（S020、CI で実行）

1 次元の固体スラブ（OpenFOAM の `laplacianFoam`）の一端（`interface` 面、1 m²）を、preCICE の OpenFOAM adapter（CHT module）で、C 製の 1R1C 熱 FMU（`fmiprecice`）につなぐ例です。方針と版の選択は [ADR-0004](../../../doc/adr/0004-precice-openfoam-esi.md)。**OpenFOAM は ESI 系（openfoam.com）の v2606 です。** `src/OpenFOAM/solid-slab`（Foundation 12、S011・S015）とは別のケースで、adapter は Foundation 12 に対応しないため、こちらは ESI 系で動かします。

| | |
| --- | --- |
| 固体 | 1 m × 1 m × 1 m、20 セル、k = 200 W/(m K)、ρ c = 2700 × 900 J/(m³ K)（`solid-slab` と同じアルミニウム相当）。x = 0 は 310 K 固定（`hot`）、x = 1 が `interface`、他の 4 面は断熱。初期 300 K |
| 室（Room） | 熱 FMU（`src/C/thermal-fmu`）。C = 1e5 J/K、G = 10 W/K、T_env = 293.15 K、初期 293.15 K |
| 連成 | serial-explicit、窓 10 s、20000 s（2000 窓）。Room が先に進む |

## データの向きと符号

| データ | 書く側 | 読む側 | 単位・符号 |
| --- | --- | --- | --- |
| `Temperature` | Room（FMU の `T`） | Solid（`interface` の固定温度） | K |
| `Heat-Flux` | Solid（adapter の CHT module: `−k ∂T/∂n`、法線は外向き） | Room（FMU の入力 `Q`） | W/m²。**固体から出る向きが正**。面積 1 m² なので同じ数を W として室が読む（室に入る向きが正） |

各窓で Room が先に進み（前の窓の `Heat-Flux` で `Q` を保持）、Solid はその窓の終わりの室温を `interface` の固定温度にして進みます（熱 FMU は状態の保存と復元を持たないので implicit にはできません）。定常の解析値は `T = (k T_hot + G T_env) / (k + G) = 309.197619 K`（L = 1 m、A = 1 m²）で、時定数が約 1230 s のスラブが相手なので、20000 s ではまだ 0.25 K 手前です。

## 実行

OpenFOAM v2606（ESI）と libprecice 3、adapter v1.4.0 のビルドが先に要ります。手元の機械には入れておらず、**GitHub Actions の `precice-openfoam` ジョブで実行しています**。

```sh
source /usr/lib/openfoam/openfoam2606/etc/bashrc
git clone --depth 1 --branch v1.4.0 https://github.com/precice/openfoam-adapter.git && (cd openfoam-adapter && ./Allwmake)   # libpreciceAdapterFunctionObject.so が $FOAM_USER_LIBBIN にできる
python -m venv .venv-precice && .venv-precice/bin/pip install -r src/Python/precice/requirements.txt
.venv-precice/bin/python src/OpenFOAM/precice-slab/run.py /tmp/pslab      # リポジトリの根で。Room と laplacianFoam を同時に起こす
python3 src/OpenFOAM/precice-slab/check.py /tmp/pslab
```

`check.py` は物理として言えることだけで合否を決めます。窓ごとの `Heat-Flux` が OpenFOAM の `T` から自分で計算した値と一致する（受け渡し）、室の更新が熱 FMU の解析的な式と一致する、固体のエネルギー収支が合う、室温が単調に上がって定常値を超えない、独立した 1 次元の連成モデル（`solid-slab/check.py` の `fv_step`）と一致する、の 5 つです。結果（run 42463173336、2026-11-08）:

| 確かめたこと | 結果 |
| --- | --- |
| 実行 | 2000 窓を最後まで完走。室温は 308.944657 K、`Heat-Flux` は 162.8795 W/m²（定常値 309.197619 K の手前 0.25 K） |
| 固体の収支 | 累積のずれ 0.0013 J（hot 壁から入った 2.71164e7 J の 4.8e-11） |
| 受け渡し | 室が読んだ `Heat-Flux` と OpenFOAM の `T` から計算した値の差は相対 5.4e-8（`T` の書き出しは有効数字 12 桁） |
| 室の更新 | 熱 FMU の解析的な式との差 1.1e-13 K |
| 独立モデル | 室温との差 9.9e-12 K、固体の温度との差 5.1e-10 K |

判定の閾値（収支 1e-3、モデルとの差 1e-3 K、受け渡し 1e-6）は、窓の 1 つ分のずれや符号の取り違えを検出できる幅で、上の実測値よりずっと緩い。

## 由来とライセンス

- ケースの構成（`laplacianFoam`、`transportProperties` の `DT`、`preciceDict` の CHT module と `solverType "basic"`、`fvSchemes`）は、preCICE の [tutorials/flow-over-heated-plate](https://github.com/precice/tutorials/tree/develop/flow-over-heated-plate) の `solid-openfoam` に倣った。tutorials は LGPL-3.0（確認 2026-11-08）。物性・格子・境界の値はこの教材のもの。
- adapter は [precice/openfoam-adapter](https://github.com/precice/openfoam-adapter)（GPL-3.0）をソースからビルドして使い、リポジトリには取り込まない。
- OpenFOAM は OpenCFD の ESI 版（GPL-3.0）で、apt から入れる。このリポジトリは OpenCFD の承認や推奨を受けていない。
- `fmiprecice` は LGPL-3.0 で、pip で入れて別プロセスで使う（ADR-0002）。

## 制限

- `interface` は 1 面なので、複数面のパッチでの面の並び順（adapter の面の順と preCICE のメッシュの対応）は確かめていない。
- 室と固体の 1 点のメッシュでの最近傍の写像（`consistent`）だけ。面積を持つ保存的な写像（`conservative`）は使っていない。
- 熱流束の向きと符号は adapter の CHT module の規約（`Heat-Flux` = `−k ∂T/∂n`）で、S005 の `wallHeatFlux` の規約（CFD 内向きが正）とは別。混ぜない。
