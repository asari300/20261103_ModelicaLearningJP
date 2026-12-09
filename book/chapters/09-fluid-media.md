# 配管の流れと圧力損失

## 学習目標・前提・時間

- 圧力境界の差から流量を求める手順を、Darcy-Weisbach の式と単位で説明できる。
- レイノルズ数から層流・乱流を判定し、摩擦係数の違いを数値で示せる。
- 図の運転点を読み、CI の 14.6 kg/s、手元の OpenModelica の 14.6235 kg/s、Python の 14.6223 kg/s を、仮定と物性の範囲で説明できる。

前提は [04 非因果モデリングと接続](04-acausal.md) の flow 変数と、[05 数値解法](05-numerics.md) の反復解法です。時間は 90 分。次は [10 建物の熱と室温制御](10-building-thermal.md) です。

## 配管の流れと圧力損失とは

両端を 200000 Pa と 100000 Pa の圧力境界につないだ 1 本の直管を考えます。水は高い圧力から低い圧力へ流れ、流量は「圧力差と摩擦損失が釣り合う値」に落ち着きます。配管の長さは 10 m、内径は 0.05 m です。

摩擦損失は、流速の二乗と管の長さに比例し、直径に反比例します。比例係数の摩擦係数 f は、流れが層流か乱流かで決まります。その判定にはレイノルズ数 Re を使います。Re が 2300 未満なら層流、それ以上なら乱流として Colebrook の式で f を求めます。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| m_dot | 質量流量 | kg/s |
| v | 平均流速 | m/s |
| D | 管内径 | m |
| L | 管の長さ | m |
| rho | 密度 | kg/m3 |
| mu | 粘性係数 | Pa s |
| eps | 管の粗さ | m |
| f | 摩擦係数 | - |
| dp | 圧力損失 | Pa |

## 式の導出と単位の確認

1. 連続の式から、流速は `v = m_dot/(rho*A)`、断面積は `A = pi*D^2/4` です。
2. レイノルズ数は `Re = rho*v*D/mu` で、無次元です。
3. 圧力損失は `dp = f*(L/D)*(rho*v^2/2)` です。

乱流の f は、管の粗さ eps を使って次の式で解きます。

```text
1/sqrt(f) = -2*log10(eps/(3.7*D) + 2.51/(Re*sqrt(f)))
```

左辺と右辺の両方に f が入るので、反復で解きます。層流なら `f=64/Re` です。与えた圧力差に対する流量は、上の 3 式を満たす m_dot を探す問題になります。

単位は、`m_dot` が (kg/m3)*(m2)*(m/s)=kg/s、`dp` が (m/m)*(kg/m3)*(m/s)^2=kg/(m*s2)=Pa です。kPa と Pa、絶対圧とゲージ圧を混ぜないよう、入力の圧力を先に Pa にそろえます。

## 媒体の選び方と物性

Modelica の例では、`Modelica.Media.Water.ConstantPropertyLiquidWater` を `Medium` として使います。これは密度と比熱を一定とし、沸騰・蒸気・温度依存の物性を表しません。配管と境界のすべての部品で同じ `Medium` を `redeclare` し、`inner Modelica.Fluid.System` を 1 つ置きます。

流向が反転し得る接続では、`m_flow` の符号と `stream` 量を合わせて読みます。`port_a.m_flow` はポートへ入る向きが正で、上流側の比エンタルピーは `actualStream(port_a.h_outflow)` で選ばれます。境界の `p` は絶対圧です。ゲージ圧で与えたい場合は、大気圧を足してから入力します。

Python の計算では、MSL の `ConstantPropertyLiquidWater` の rho=995.586 kg/m3、mu=1.0e-3 Pa s と、`StaticPipe` の粗さの既定値 eps=2.5e-5 m を使います。値はローカルに取得した MSL v4.0.0 の `Media/Water/package.mo:52-53` と `Fluid/Pipes.mo:244` で確認しました。この教材が使う v4.1.0 の同じ値と同じファイルは、配布元で比べて同じです（`Pipes.mo` は 241 行目。2026-12-03）。

## 数値例: 14.62 kg/s の運転点

断面積は `pi*0.05^2/4=0.0019635` m2 です。圧力差 100000 Pa に対する解は、m_dot=14.62 kg/s、v=7.48 m/s、Re=372354、f=0.0180 です。Re は 2300 を大きく超えるので乱流と判定できます。

同じ流量を層流とみなすと f=64/Re=0.000172 となり、損失は 957 Pa しか出ません。層流の式を乱流に使うと、圧力差を 104 倍ほど読み違えます。

CI（OpenModelica 1.27.2）の記録は 14.6 kg/s です。手元でも OpenModelica 1.27.2 と MSL 4.1.0 で `FluidCircuit` を 10 秒実行し、14.6235 kg/s、v=7.4807 m/s、Re=372385 を得ました。Python の 14.6223 kg/s との差は 0.01% 未満です。CI の 14.6 は STATUS の丸めで、run ID は【未確認】。同じ式を別に実装した結果の比較で、厳密なソルバー一致ではありません。

## 構成図: 圧力境界と配管

```mermaid
flowchart LR
  S[source 200000 Pa] --> P[StaticPipe L=10 m, D=0.05 m]
  P --> K[sink 100000 Pa]
```

配管は 1 本の StaticPipe で、曲がり・継手・高さ差・入口損失は入れていません。境界の圧力が一定なので、流量は過渡を経て上の運転点に近づきます。両端の圧力を入れ替えると流向は逆になりますが、定常の流量の大きさは同じです。

## 実行

```bash
python3 src/Python/figures/fig_pipe_flow.py
python3 scripts/build_figures.py --check
python3 -m unittest tests.test_book_figures -v
```

Modelica の `FluidCircuit` は CI の S012 が実行しました。S012 は `.github/workflows/ci.yml` のコメントのラベルで、STATUS に S012 の表記はありません。手元の結果は下の図です。CI の run ID と時間窓は【未確認】です。

## 期待結果と図の読み方

![流量と圧力損失の曲線、運転点、境界の圧力差](../../data/pipe-flow/pressure_flow.svg)

横軸は質量流量 kg/s、縦軸は圧力損失 Pa です。曲線が Darcy-Weisbach の損失、横向きの破線が境界の圧力差 100000 Pa、縦向きの破線が運転点 14.62 kg/s、緑の点が CI の 14.6 kg/s です。曲線と横向きの破線の交点が運転点で、そこで圧力差と損失が釣り合います。

図の曲線はほとんどが乱流で、層流の範囲は流量 0.09 kg/s 未満の原点近くにあり、この縮尺では見えません。層流の式は数値例で別に確かめます。流量を 2 倍にすると損失は約 3.87 倍になります。f が一定なら 4 倍ですが、Re が上がると f が約 3% 下がるため、3.87 倍程度になります。1.75 乗で 3.4 倍とする近似は、f の変化を無視した別の見積もりで、この範囲では成り立ちません。図の曲線が直線でないことで、比例関係ではないことを確かめられます。運転点が大きくずれる場合は、直径・粗さ・物性の単位を疑います。

CSV は層流側の 0.01〜0.09 kg/s を 0.01 刻みで 9 点、Re が 2300 を超える側の 0.1〜20 kg/s を 0.1 刻みで 200 点、合計 209 行です。流量・圧力損失・Re・f を記録しており、図を作ったのと同じ計算から出ているので、1 点を選んで手計算と照合できます。

![FluidCircuit の流量（OpenModelica）](../../data/modelica-results/flow_omc.svg)

図は手元の omc の結果（2026-12-09）で、10 s の間 14.6235 kg/s のままです。破線は Python と CI です。

## よくある誤りと切り分け

- 層流の式を乱流に使う: Re を計算せずに f=64/Re としている。Re が 2300 を超えていないか確かめる。
- 直径と半径を混同する: 断面積を `pi*D^2/4` ではなく `pi*D^2` としている。流量が 4 倍になる。
- 圧力の単位を混ぜる: ゲージ圧と絶対圧、kPa と Pa を混ぜている。すべて Pa にそろえる。
- 粗さを無視する: eps=0 とすると f が小さくなり、この条件では流量が約 15% 増える。
- 媒体と System を合わせない: 部品ごとに `Medium` が違う、`inner system` が無い。`redeclare package Medium=Medium` を全部品でそろえる。
- 流向の符号を読み違える: 境界を入れ替えたときに `m_flow` が負になることを、上流側の `stream` と一緒に確かめる。
- 定常の値と過渡の値を混同する: 図と本文の 14.62 kg/s は定常の運転点。起動直後の流量はこれとは別の量。

## 演習

[演習 09](../exercises/09.md) の「圧力差と流向」「レイノルズ数」「運転点」「直径の感度」「単位と基準の誤り」の 5 問。

仕組みの図解は [ch09-pipe-flow.html](../figures/explainers/ch09-pipe-flow.html)。スライド・スライダー・`omc` の実行をまとめたノートは `src/marimo/ch09_pipe_flow.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 圧力差が決まると、摩擦損失との釣り合いから流量が決まる。
- 乱流では f が Re と粗さの関数になり、この条件では流量が 2 倍になると損失は約 3.87 倍（2 乗より少し小さい）。
- 手計算の 14.62 kg/s は、手元の OpenModelica 14.6235 kg/s と 0.01% 未満で対応し、CI の 14.6 kg/s は丸め。層流の式では説明できない。

次は [10 建物の熱と室温制御](10-building-thermal.md) で、熱の一次遅れとオンオフ制御を扱います。

## 制約と出典

- 確認日: 2026-11-26。
- 定常、非圧縮、一定物性、1 本の直管、曲がり・継手・高さ差・入口損失なし。実配管の設計値や省エネ効果の保証には使えない。
- 層流と乱流の境界は、Python では Re=2300、MSL の StaticPipe は Re=4000 を既定にする。運転点 Re≈3.7e5 はどちらも大きく超えるため、境界の違いは流量に影響しない。2300〜4000 の遷移域も Colebrook で概算した教材用の単純化で、実設計の値ではない。
- 手計算は Colebrook の式を反復で解いた。手元の OpenModelica 1.27.2 + MSL 4.1.0 の FluidCircuit は 14.6235 kg/s、Python は 14.6223 kg/s。CI の STATUS は 14.6 kg/s（丸め）で、run ID は【未確認】。
- MSL の `ConstantPropertyLiquidWater` は rho=995.586 kg/m3、mu=1.0e-3 Pa s（`Media/Water/package.mo:52-53`）、`StaticPipe` の粗さの既定値は 2.5e-5 m（`Fluid/Pipes.mo`。v4.0.0 は 244 行目、v4.1.0 は 241 行目）。値は v4.0.0 と v4.1.0 で同じ（2026-12-03）。
- [53] [Modelica.Fluid Users Guide](https://doc.modelica.org/Modelica%204.0.0/Resources/helpDymola/Modelica_Fluid_UsersGuide.html)（参照日 2026-12-03。取得して一部を読んだ。Re の境界と摩擦の式は載っていない）。
- [54] [Colebrook 1939](https://doi.org/10.1680/ijoti.1939.13150)（参照日 2026-12-03。403 で本文は未取得）。
- [55] [MSL 4.0.0 Media/Water](https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Media/Water/package.mo)（参照日 2026-12-03。配布元の本文を取得して確認。v4.1.0 のファイルは同一）。
- [56] [MSL 4.0.0 Fluid/Pipes](https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Pipes.mo)（参照日 2026-12-03。配布元の本文を取得して確認。v4.1.0 は `DynamicPipe` の式などが違うが、`StaticPipe` と粗さの既定値は同じ）。
- 記録（番号なし）: [STATUS.md](../../doc/reports/STATUS.md) の FluidCircuit の行（14.6 kg/s）。

[//]: # (chapter-type: v2)
