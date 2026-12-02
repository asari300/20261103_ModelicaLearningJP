# 25 協調シミュレーションの master：通信刻みと誤差、代数ループ

## 学習目標・前提・時間

- Jacobi 型と Gauss-Seidel 型の master が、通信刻みごとに値を渡す手順を説明できる。
- 通信刻みを半分にすると誤差が約半分になることと、順番で結果が変わることを、数値で示せる。
- 代数ループは交換だけでは解けないことと、反復の収束条件を導ける。

前提は [05 ODE・DAEと数値計算](05-numerics.md) の陽 Euler の安定、[10 建物の熱と室温制御](10-building-thermal.md) の定数、[32 FMU・制御・通信の分離](32-integration.md) の 3 つの時計。時間は 60 分。次は [26 OpenFOAMと熱境界](26-openfoam.md)。玩具の master は Python の計算。実設備・FMU・preCICE は使わない。

## 原理

協調シミュレーション（co-simulation）は、2 つの部分モデルがそれぞれ自分のソルバで進み、**通信刻み H** ごとにだけ値を交換する方式である [142]。交換を受け持つのが master。FMI 2 では、master が `fmi2GetXXX`・`fmi2SetXXX` で値を運び、各 FMU に `fmi2DoStep(現在の通信点, H)` を呼ぶ [62]。刻みの中で相手の値は定数として保持され、この古さが誤差の源である。

**Jacobi 型**は、両方が刻みの始めの値を使う。**Gauss-Seidel 型**は、片方が先に進み、もう片方がその新しい値を使う。名前はこの章の整理で、preCICE の parallel と serial に近い [141]。どちらも explicit（1 刻みに 1 回だけ実行）である。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| C1、C2 | 部屋の熱容量 1e6、壁の熱容量 4e6（玩具の仮定） | J/K |
| G | 結合の熱コンダクタンス 100（10 章の損失の値） | W/K |
| T1、T2 | 部屋と壁の温度。初期値 17 ℃ と 5 ℃（28 章の値） | ℃ |
| H、lam | 通信刻み、差の減衰率 G (1/C1 + 1/C2) | s、1/s |
| Rs、q、Ts | 表面抵抗、熱流、表面温度（代数ループの例） | K/W、W、℃ |

## 式の導出と単位の確認

1. 部分モデルは `C1 dT1/dt = G (T2 - T1)` と `C2 dT2/dt = G (T1 - T2)`。各項は W。
2. 足すと `C1 T1 + C2 T2` は一定。差 d = T1 - T2 は `dd/dt = -lam d`、`lam = 100 × 1.25e-6 = 1.25e-4` 1/s、時定数は 8000 s。厳密解は `d(t) = d(0) exp(-lam t)`。
3. 刻み H の間、相手の値 u を保持して各部分を厳密に解くと `T(H) = u + (T - u) exp(-a)`、`a = G H / C`。a は (W/K × s) ÷ (J/K) で無次元。
4. 1 刻みの食い違いは H² の項から出て、N = T/H 刻みで積もるので、誤差は H に比例する（1 次）。d の係数は、Jacobi 型が `exp(-a1) + exp(-a2) - 1` 倍、Gauss-Seidel 型が順番によらず `exp(-lam H)` 倍（厳密と同じ）。ただし `C1 T1 + C2 T2` は保存されない。
5. 部分が陽 Euler で刻みが H なら、d は `1 - lam H` 倍。`|1 - lam H| < 1` から `H < 2/lam`。05 章の限界と同じ形である。部分が刻みの中を厳密に解くなら、Jacobi 型の係数は -1 と 1 の間で、H が大きくても発散しない。

## 数値例 1: 通信刻みと誤差

厳密解は平均 7.4 ℃、16000 s（2 時定数）で T1 = 8.699 ℃。H = 1000 s（16 刻み）の通信点での最大誤差は、Jacobi 型 0.076 K、Gauss-Seidel 型 A 先 0.102 K、B 先 0.105 K。H = 500 s では 0.038 K、0.052 K、0.052 K で、ほぼ半分になる。

Gauss-Seidel 型の最後の T1 の誤差は、A 先で -0.102 K、B 先で +0.105 K と符号が逆になる。先に進む側が相手の古い値を使うからである。

`C1 T1 + C2 T2` は H = 1000 s の終わりで、Jacobi 型が 314 kJ 増え、Gauss-Seidel 型は A 先で -512 kJ、B 先で 525 kJ 動く。H = 500 s では半分。

1 刻みの係数は H = 1000 s で、厳密と Gauss-Seidel 型が 0.8825、Jacobi 型が 0.8801。陽 Euler の部分は H = 20000 s で `1 - lam H = -1.50`、10 刻みで差が 57.7 倍になる。限界は 2/lam = 16000 s。

## 数値例 2: 代数ループ

部分 A は熱流 `q = G (T1 - Ts)`、部分 B は表面温度 `Ts = T2 + Rs q` を出す。出力が同時刻の相手の入力に直接依存し、順番を決めても解けない。上の例は出力 T が状態だけで決まるので、交換だけで進められた。

T1 = 17 ℃、T2 = 5 ℃ なら解は `q = G (T1 - T2) / (1 + G Rs)`。Rs = 0.005 K/W（G Rs = 0.5）で q = 800 W、Ts = 9 ℃。Rs = 0.02 K/W（G Rs = 2）で q = 400 W、Ts = 13 ℃。

q = 0 から交換だけで繰り返すと、誤差は毎回 -G Rs 倍になる。G Rs = 0.5 は 10 回で相対誤差 1e-3 未満。G Rs = 2 は 2 倍ずつ増え、5 回目で 13200 W（真値の 33 倍）。緩和 `q(k+1) = (1 - ω) q(k) + ω G (T1 - Ts)` は誤差を `1 - ω (1 + G Rs)` 倍にし、`0 < ω < 2/(1 + G Rs) = 0.67` で収束する。ω = 0.25 なら 5 回で 1e-3 未満。

FMI 2 では `fmi2DoStep` が計算をするので、get と set の並びだけでは代数ループを扱えない [62]。反復は刻みのやり直しで、状態の保存と復元（能力 `canGetAndSetFMUstate`）が要る [140]。この教材の熱 FMU は持たず、preCICE の例は implicit にできない。

## 構成図

```mermaid
flowchart LR
  M["master"] -->|"T2(t) を設定"| A["部分 A: 部屋 C1"]
  M -->|"T1(t) を設定"| B["部分 B: 壁 C2"]
  A -->|"doStep(t, H) で T1(t+H)"| M
  B -->|"doStep(t, H) で T2(t+H)"| M
```

Jacobi 型は 2 本の設定を先に済ませてから両方を進める。Gauss-Seidel 型は A を進めて得た T1(t+H) を B に設定してから、B を進める。

## 実行

```bash
python3 src/Python/figures/fig_cosim_step.py
python3 -m unittest tests.test_book_figures -v
```

1 本目は `data/cosim-step/` に CSV 3 本と図 3 枚を作り、解析解との一致と 1 次の誤差を assert で確かめる。

## 期待結果と図の読み方

![通信刻み H に対する最大誤差。Jacobi 型と Gauss-Seidel 型の両方の順番で、誤差は H に比例する](../../data/cosim-step/cosim_error.svg)

横軸は H（250〜8000 s）、縦軸は最大誤差（K）。3 本とも H にほぼ比例する（H ≤ 4000 s の隣り合う比は 0.48〜0.54）。

![1 刻みで差 T1 - T2 に掛かる係数。厳密と Gauss-Seidel 型は同じ曲線、部分が陽 Euler の Jacobi 型は H = 16000 s で -1 に達する](../../data/cosim-step/cosim_factor.svg)

縦軸は 1 刻みの係数。部分が厳密な Jacobi 型は -0.13 より下がらない（16000 s で -0.128）。部分が陽 Euler の型は 16000 s で -1 に達する。

![代数ループの固定点反復。G Rs = 0.5 は収束、2 は発散、緩和 0.25 で収束](../../data/cosim-step/algebraic_loop.svg)

縦軸は q の相対誤差の常用対数。傾きは係数 0.5、2、0.25 の対数。

| 内容 | 区分 | 根拠 |
| --- | --- | --- |
| 玩具の master、代数ループ、上の 3 枚 | 実行した（手元、Python の計算） | 図のモジュール（2026-12-02、S075） |
| preCICE（熱 FMU と比例制御のヒーター、serial-explicit、窓 10 s、3600 s） | CI で実行（既存の記録）。解析的な定常値 297.316667 K との差 5.68e-14 K | run 42457940336（S010）。Modelica 由来の 2 つの FMU でも同じ（run 42461793763、S018） |
| preCICE と OpenFOAM の adapter（固体スラブと熱 FMU、2000 窓） | CI で実行（既存の記録）。室温 308.944657 K | run 42463173336（S020） |
| 実機・HIL、implicit の連成 | 未実行 | 機器が無い。熱 FMU は状態を戻せない |

preCICE の合否は定常値との差で、途中の過渡の誤差（この章の 1 次の誤差）は見えない（S018）。玩具の値と CI の値は別の系で、比べない。

## よくある誤りと切り分け

- 刻みを半分にしても誤差が 1/10 にならない: 1 次の方法なので半分になる。確認: `cosim_error.csv` の隣り合う行の比。
- 順番を変えたら値が変わった: Gauss-Seidel 型の性質。確認: A 先と B 先の `final_T1` の符号。
- 反復の誤差が増える: G Rs > 1。確認: `algebraic_loop.csv` と ω の範囲。
- 交換しない入力を既定値に任せた: `TEnv` が 0 K になり、T_end が 248.458 K になった（S018）。全入力を設定する。

## 演習

[演習 25](../exercises/25-cosimulation.md) の 6 問と発展 1 問（エネルギー）。

図解は [ch25-cosim-master.html](../figures/explainers/ch25-cosim-master.html)。対話のノートは `src/marimo/ch25_cosim_step.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 2 つの型とも 1 次で、H を半分にすると誤差が約半分。Gauss-Seidel 型は順番で結果が変わる。実物の連成は CI の記録で、玩具の値と混ぜない。
- 部分が陽 Euler なら H < 2/lam（16000 s）。直接通過の双方向は代数ループで、反復と状態の復元が要る。

次は [26 OpenFOAMと熱境界](26-openfoam.md)。

## 制約と出典

- 確認日: 2026-12-02。玩具は手元で実行、preCICE と OpenFOAM は CI の記録。C2 と Rs は仮定。
- 【未確認】: preCICE の serial・parallel と 2 つの型の対応（筆者の整理）。[141]・[142] は要約を経由した。
- [62] FMI 2.0.5 Co-Simulation API。<https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_2_co-simulation_api.adoc>（確認日 2026-12-02 UTC、本文を取得）。
- [140] 同スキーマ（能力のフラグ）。<https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_3_co-simulation_schema.adoc>（同上）。
- [141] preCICE の結合の設定。<https://precice.org/docs/configuration/basics/coupling/>（同上、要約経由）。
- [142] Gomes ほか、Co-simulation: State of the Art。<https://arxiv.org/abs/1702.00686>（同上、要旨のみ）。

[//]: # (chapter-type: v2)
