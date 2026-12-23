# 26 OpenFOAMと熱境界

## 学習目標・前提・時間

- solid-slab のケースの辞書が何を決めるか説明できる。
- 格子と刻みを細かくした誤差の記録から、収束の次数を求められる。
- 壁の熱流束を 0D に渡す符号と時刻の約束を、数値で示せる。

前提は [05](05-numerics.md) の 1 次の収束、[25](25-cosimulation.md) の通信刻み。保存則の残差は [33](33-validation.md) と同じ考え方。時間は 50 分。次は [27](27-rumoca.md)。OpenFOAM は手元に無く（ADR-0002・0004）、実 CFD は CI の記録。

## 原理

固体の非定常熱伝導は `ρ c ∂T/∂t = ∇·(k∇T)`。Foundation 12 では `foamRun` の solid module が有限体積法で解く [240]。1 次元なら `∂T/∂t = α ∂²T/∂x²`、`α = k/(ρ c)`。solid-slab は長さ 1 m のアルミ相当の板で、k = 200、ρ = 2700、c = 900 から α = 8.23e-5 m²/s。

つなぐのは壁で、CFD は壁の温度を受けて熱流束を返し、0D は熱流の合計を受けて温度を返す。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| T、t | 温度、時刻 | K、s |
| k、ρ、c、α | 熱伝導率、密度、比熱、温度拡散率 | W/(m K)、kg/m³、J/(kg K)、m²/s |
| q_f、A_f | 面の熱流束（`wallHeatFlux`）、面積 | W/m²、m² |
| C | 0D の熱容量 | J/K |

## 式の導出と単位の確認

1. x = 0 を 310 K、x = 1 m を 300 K、初期値 300 K なら `T(x, t) = 310 - 10 x - Σ 20/(nπ) sin(nπx) exp(-α n²π² t)`（`check.py`）。
2. 定常は `T = 310 - 10 x`、`Q = k A ΔT/L = 2000 W`（A = 1 m²）。単位は W/(m K) × m² × K / m で W。
3. 100 s は過渡で、拡散の長さ `√(α t)` = 0.091 m は 20 セルの幅 0.05 m の 1.8 倍。
4. 誤差が `h^p` なら、幅を半分にした比は `2^p`、`p = log2(比)`。空間は中心差分で 2 次、時間は陰 Euler（`ddtSchemes` の `Euler`）で 1 次。
5. 時間の誤差は、解析解との差に空間の誤差が混ざるので、解どうしの差で見る。

![solid-slab の解析解。100 s では hot 面の近くだけが温まり、20000 s で直線の定常に着く](../../data/recorded-convergence/profile.svg)

100 s の曲線は x = 0.5 m で 300 K のまま。

## ケースの構成と構成図

ケースは初期値と境界の `0/`、メッシュと物性の `constant/`、手順の `system/` に分かれる [241]。solid-slab（`src/OpenFOAM/solid-slab/`）では次のとおり。

| 場所 | 決めること | solid-slab の値 |
| --- | --- | --- |
| `0/T` | 初期値と境界 | 300 K。hot 面 310 K、cold 面 300 K（`fixedValue`）、他の 4 面は断熱（`zeroGradient`） |
| `constant/physicalProperties` | 物性 | `heSolidThermo`、kappa 200、rho 2700、Cv 900 |
| `system/blockMeshDict` | メッシュ | 1 m の立方体を 20×1×1 に分割 |
| `system/controlDict` | 時間 | solver `solid`、endTime 100 s、deltaT 1 s |
| `system/fvSchemes` | 離散化 | ddt `Euler`、laplacian `Gauss linear corrected` |
| `system/fvSolution` | 線形ソルバ | `GAMG`、tolerance 1e-6 |

```mermaid
flowchart LR
  Z["0D 熱容量 C、温度 T0D"] -->|"cold 面の T に書く"| S["solid-slab（foamRun）"]
  H["hot 面 310 K 固定"] --> S
  S -->|"wallHeatFlux（面ごと、W/m2）"| A["field_adapter.py"]
  A -->|"Q の合計（W）"| Z
```

## 0D との受け渡し：符号と時刻

交換は [field_adapter.py](../../src/Python/openfoam/field_adapter.py) の 1 本。cold 面の `T` に 0D の温度を書き、`foamRun` を進め、`wallHeatFlux` を読む。Foundation 12 の `wallHeatFlux` は CFD 内向きが正で、`Q = Σ q_f A_f` が CFD に入る熱。0D へは -Q で、`T0D ← T0D + (-Q) Δt / C`。時刻は区間の終了時刻 `time_s = (step + 1) Δt`。

例: q = [10, 20] W/m²、A = [2, 3] m² なら CFD に 80 W、0D は -80 W。5 s、100 J/K、300 K で -400 J、296 K（合成 fixture で、実 CFD ではない）。

## 数値例 1: 格子と刻みを細かくする

ケースのまま（20 セル、刻み 1 s）の 100 s は解析解と最大 0.1124 K 差（run 42458286935）。run 42460522590 は複製の格子と刻みを変えた。

- 空間: 刻み 0.0125 s、20・40・80 セル（幅 0.05・0.025・0.0125 m）で 0.098342・0.024771・0.0063351 K。比は 3.970・3.910、次数 1.99・1.97 で 2 次。
- 時間: 40 セル、刻み 1・0.5・0.25・0.125 s の解どうしの最大差は 0.0069695・0.0034818・0.0017403 K。比は 2.002・2.001、次数 1.00 で 1 次。

同じ離散化の Python の 1 次元モデル（`fv_1d`）は、記録と最大 1.0e-6 K で一致した。

## 数値例 2: CFD と 0D の連成

`run_field.py` が `foamRun` を 10 s ごとに区切り、cold 面の熱流束を熱容量 1e5 J/K の 0D と 3000 s 交換した（run 42460522590）。0D は 300 K から 302.793333 K まで単調に上がった。

hot 壁から入った 1.35799e7 J に対し、蓄熱（固体と 0D）の合計は 1.35798e7 J、累積ずれは最大 9.7e-6。0D が受けたのは (302.793333 - 300) × 1e5 = 279333 J で、入熱の 2.1%（計算）。独立の 1 次元モデルとの差は固体 7.5e-5 K、0D 1.9e-5 K。

## 実行

```bash
python3 src/Python/figures/fig_recorded_convergence.py
python3 -m unittest tests.test_openfoam_field -v
```

1 本目は `data/recorded-convergence/` に CSV 3 本と SVG 3 枚を作り、OpenFOAM は動かさない。2 本目は合成 fixture の試験。ケースを解くのは CI の `openfoam` ジョブだけ。

## 期待結果と図の読み方

![格子を細かくしたときの最大誤差。3 点が傾き 2 の線に乗る](../../data/recorded-convergence/convergence_space.svg)

横軸は幅の、縦軸は最大誤差の常用対数。傾き 2 が 2 次。

![刻みを細かくしたときの隣り合う解の差。3 点が傾き 1 の線に乗る](../../data/recorded-convergence/convergence_time.svg)

横軸は刻みの常用対数。傾き 1 が 1 次。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| 3 枚の図、Python の 1 次元モデルとの照合 | 実行した（手元、Python の計算） | 図のモジュール（2026-12-02、S084） |
| 80 W の交換の例 | 合成 fixture | `src/OpenFOAM/fixtures/synthetic-field` |
| 100 s と定常（0.1124 K、0.001 K） | CI で実行（既存の記録） | run 42458286935（S011） |
| 格子と刻みの収束、0D との連成 | CI で実行（既存の記録） | run 42460522590（S015） |
| 複数面のパッチの面の並び順、実機 | 未実行 | 1 面のパッチだけ確かめた |

## Foundation 版と ESI 版、preCICE との違い

`openfoam` ジョブは Foundation 12（`openfoam12=20250206`）。[25](25-cosimulation.md) の `precice-openfoam` ジョブは ESI v2606 で、別のケース（`src/OpenFOAM/precice-slab/`、`laplacianFoam`）に preCICE の adapter v1.4.0 をつなぎ、熱 FMU と連成した（run 42463173336）。adapter は主に v2606 以前に対応し [242]、Foundation 12 ではヘッダが無く止まった（run 42463390822、ADR-0004）。2 つの結果は比べない。adapter の `Heat-Flux` は固体から出る向きが正で、`wallHeatFlux` と逆。

## よくある誤りと切り分け

- 0D の温度が下がり続ける: `wallHeatFlux` を外向き正と読んだ。確認: `tests.test_openfoam_field`。
- 刻みを半分にしても解析解との差が半分にならない: 空間の誤差が混ざる。確認: `convergence.py`。
- `foamRun: command not found`: Foundation 12 が無い。成功を推測せず CI で確かめる。

## 演習

[演習 26](../exercises/26-openfoam.md)。図解は [ch26-openfoam-exchange.html](../figures/explainers/ch26-openfoam-exchange.html)、ノートは `src/marimo/ch26_openfoam_convergence.py`。

## まとめと次の章

- 誤差は格子で 2 次、刻みで 1 次に収束した（CI の記録）。
- 0D とは壁の温度と熱流束だけを交換し、`wallHeatFlux` は CFD 内向きが正。
- 実 CFD は CI の記録で、fixture と Python の計算とは別。

## 制約と出典

- 確認日: 2026-12-02。【未確認】: 1.0e-6 K の差の原因、複数面のパッチの面の並び順。
- ケースの物性と数値設定は Foundation の公式例 `heatedDuct` 由来（[ライセンス](../../src/OpenFOAM/solid-slab/OPENFOAM-COPYING)）。
- [240] Foundation 12 のリリース。<https://openfoam.org/release/12/>（2026-12-02 UTC、要旨のみ）。
- [241] v12 ユーザーガイド。<https://doc.cfd.direct/openfoam/user-guide-v12/case-file-structure>（同上、要旨のみ）。
- [242] preCICE adapter v1.4.0。<https://github.com/precice/openfoam-adapter/releases/tag/v1.4.0>（同上、本文を取得）。

[//]: # (chapter-type: v2)
