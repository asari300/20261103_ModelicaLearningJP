# L3-3 配管網と圧力の基準

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-4 配管網の流量配分](l2-4-pipe-network.md)（節点の圧力は差しか決まらない）、[L3-2 ポンプ・ファンのモデル](l3-2-fluid-movers.md)（MSL のポンプ）、[09 配管の流れと圧力損失](../../chapters/09-fluid-media.md)
- 読む時間: 約 35 分
- ここで分かること:
  - 非圧縮の閉じた回路は圧力の基準をちょうど 1 か所で与えないと解けないこと（0 か所・2 か所の omc の結果）
  - MSL の閉じた回路の例（HeatingSystem）が、タンクで圧力を決めていること
  - 水の熱膨張の大きさと、膨張タンクの役割
  - 自然循環の駆動圧と NPSH の考え方（入口だけ）

## 閉じた回路の圧力は、流れからは決まらない

非圧縮の流体では、流量は圧力の差で決まり、全体の圧力を一律に上げても流れは変わりません。L2-4 の Hardy Cross 法が A を基準にした圧力降下しか出せなかったのは同じ理由です。境界が開いた系は、境界の圧力が基準になりますが、閉じた回路にはその境界がありません。MSL の HeatingSystem の説明も、閉じた流れの循環は質量流量の式が循環し、圧力が未定義になると書き、タンクの `massDynamics` を `FixedInitial` にして液位を圧力の基準にしていると説明しています [1041]。

## omc で 0 か所・1 か所・2 か所

ポンプ（L1-4 のポンプ曲線を 3 点で与えたもの）と等温の 10 m・50 mm の配管（`DynamicPipe`、壁温は一定）を閉じた輪にし、圧力の境界（`FixedBoundary`）の数を変えました。手元の omc 1.28.0-dev.beta.2（MSL 4.1.0。1.27.2 では未実行）の結果です。等温にしたのは、断熱のままだと、MSL のポンプのエネルギー式が定常に固定され（`Machines.mo` の 370 行付近）、ポンプの仕事の熱の逃げ場がなく温度が定まらないためです。基準 1 か所の断熱の輪で定常の初期状態を求めると初期化が 3.8e6 K に発散し、既定の初期化では 273.15 K から約 0.02 K/s で上がり続けました（記録は `data/hvac-bodies-audit-2026-12-h4/`）。

| 基準の数 | 結果 |
| --- | --- |
| 0 か所 | ビルドが失敗。`Pantelides failed`（メッセージは `Found empty set of continuous equations`、時間連続な式の集合が空） |
| 1 か所（入口 1 bar） | 流量 14.010 L/s、ポンプの圧力差 91.25 kPa、出口 191.3 kPa |
| 1 か所（入口 3 bar） | 同じ流量と圧力差、出口 391.3 kPa |
| 1 か所（出口 1 bar） | 同じ流量と圧力差、入口 8.7 kPa |
| 2 か所（ともに 1 bar） | ポンプの流量 20 L/s、圧力差 0。配管の流量は 0 で、境界に ∓19.912 kg/s が出入り |
| 2 か所（1 bar と 1.913 bar） | 流量 14.007 L/s、境界に ±0.0077 kg/s |
| 同じ節点に 2 か所 | ビルドが失敗。構造的に特異 |

基準が 1 か所なら、基準の値を変えても流量と圧力差は同じで、圧力の水準だけが動きます。0 か所の失敗のメッセージは、圧力が決まらないとは書いていません。同じ輪に基準を 1 か所足すだけで解けることから、原因を基準の欠如と読みます。2 か所では、2 つの境界が漏れの経路になります。ともに 1 bar なら、ポンプの圧力差も配管の圧力差も 0 で、配管には流れず（omc で 5e-18 kg/s）、ポンプの 20 L/s は 2 つの境界を通ります。1 bar と 1.913 bar なら、ポンプの圧力差（91.3 kPa）がちょうど補うので漏れは 0.0077 kg/s と小さく、流量は 1 か所のときと 0.03 % しか違いません。ただし、2 つ目の値をポンプの圧力差に合わせた条件で、1 bar どうしでは上のとおりポンプの流量が 20 L/s に変わります。同じ節点に 2 か所置くと、方程式が重複して解けません。Python の同じ回路（ポンプ曲線と L2-4 の管の式）は 14.010 L/s と 91.25 kPa で、omc の記録と相対 3.9e-10 以内で合います（摩擦の式は MSL と同じなので、実装の照合です）。2 か所の漏れは Python の連続の式で 0.008 kg/s、omc は 0.0077 kg/s でした。

## 膨張タンクと、水の熱膨張

実際の閉じた回路は、タンクが基準の圧力を作ると同時に、温度による体積の変化を吸収します。Buildings 12.1.2 の `ExpansionVessel` は `port_a.p = p_start` と置いて圧力を固定し、体積が足りなければ「undersized」の assertion を出します [1045]。なお Wikipedia は、膨張タンクがボイラーなどの系で水の膨張を吸収し、圧力の過大な上昇を防ぐと説明しています [1050]。

水の膨張を MSL の IF97 の水（`StandardWater`、300 kPa）で測ると、密度は 5 ℃で 1000.1、20 ℃で 998.3、60 ℃で 983.3、80 ℃で 971.9 kg/m³ でした。20 ℃から 80 ℃では体積が 2.72 % 増え、1000 L の系で 27 L です。20 ℃から 60 ℃は 1.53 % です。この体積の分は、タンクが受け持ちます。

![水の密度（300 kPa）と、20 ℃を基準にした体積の増加の割合](../../../data/hvac-network/expansion.svg)

縦軸が 20 ℃を基準にした体積の増加の割合、横軸が温度です。MSL の HeatingSystem（`stopTime` 6000 s）では、タンクの液位が 1.0000 m から 1.0047 m（0.47 %）に増え、タンクの水温は 22.1 ℃から 39.1 ℃へ上がりました。タンクの上の圧力は 101.325 kPa で一定、ポートの圧力は 111.11 kPa です。この回路の圧力はタンクの液位と大気圧で決まっています。

## 自然循環と NPSH の入口

ポンプがなくても、供給管と戻り管の密度が違えば、熱源と放熱器の高さの差 `H` の分だけ駆動する圧力が生じます。`Δp = gH(ρ_戻 − ρ_供)` です。供給 80 ℃・戻り 60 ℃、`H = 5 m` なら 559 Pa（水柱で 5.7 cm）で、上の閉じた回路のポンプの圧力差（91.25 kPa）の 0.6 % です。配管の損失が少ない小さな系でだけ、自然循環が意味を持つ大きさです。

ポンプの入口の圧力が低すぎると、水が沸騰します（キャビテーション）。入口の絶対圧力 `p_i`、流速 `v`、蒸気圧 `p_v` で、有効吸込みヘッドは `NPSHA = p_i/(ρg) + v²/(2g) − p_v/(ρg)` です [1049]。入口が 1 bar（絶対）なら、80 ℃の水（蒸気圧 47.4 kPa）で 5.5 m、20 ℃で 10.0 m で、水温が高いほど余裕が減ります。出口を 1 bar にした上の回路では入口が 8.7 kPa（絶対）に下がり、仮にこの水が 80 ℃なら蒸気圧を下回って NPSHA は -4.1 m です。この数字は速度ヘッドと吸込側の損失を 0 と置いた値で、この回路の 50 mm の管は 14 L/s で 7.1 m/s、速度ヘッド `v²/(2g)` は 2.6 m あります。入れると 1 bar・80 ℃は 8.1 m、8.7 kPa は -1.5 m で、負の結論は変わりません。必要な NPSH（NPSHR）はポンプごとの値で、ここでは扱いません。

## 数値例（この教材で実行したもの）

omc は手元の 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2。1.27.2 では未実行）、Python は 3.14.7（標準ライブラリ）です。記録は [`data/hvac-network-omc/`](../../../data/hvac-network-omc/loops.csv)（`loops.csv`・`water.csv`・`heating_system.csv`・`fluid_network.csv`・`messages.txt`・`provenance.json`）、モデルは [`src/Modelica/hvac-experiments/network/NetworkExperiments.mo`](../../../src/Modelica/hvac-experiments/network/NetworkExperiments.mo) です。

MSL の `IncompressibleFluidNetwork`（グリコール 47 の非圧縮の媒体で、圧力の動特性が消える [1040]。弁 1 が 50 s に閉じる）も動かしました。`pipe8` の流量は 40 s で +0.31、90 s で -0.83 kg/s と向きが逆転し、質量の釣り合いは記録の精度で成り立ちます。

```bash
python3 src/Python/figures/fig_hvac_network.py
python3 src/Modelica/hvac-experiments/network/refresh_hvac_network.py
```

## よくある誤り

- 「基準の境界は多いほど安全」: 2 か所では漏れの経路ができ、同じ 1 bar ならポンプの流量が 14.010 から 20 L/s に変わりました（輪の配管には流れません）。
- 「ポンプの出口の圧力は、ポンプの仕様で決まる」: 基準を入口 1 bar から 3 bar に変えると、出口は 191.3 から 391.3 kPa で、ポンプの圧力差は同じでした。
- 圧力の単位とゲージ・絶対の取り違え: NPSH は絶対圧力で計算します。蒸気圧は絶対圧力なので、ゲージ圧力のまま引くと、大気圧の分（水柱で約 10 m）だけずれます。
- 膨張を「1 % 程度」と丸める: 20 ℃から 80 ℃では 2.72 % で、1000 L なら 27 L です。

## もっと深く

- [L2-4 配管網の流量配分](l2-4-pipe-network.md): 圧力の差しか決まらない網の解き方
- [L2-5 制御弁の特性](l2-5-control-valve.md): 弁を入れた枝の特性
- [L3-2 ポンプ・ファンのモデル](l3-2-fluid-movers.md): MSL のポンプの揚程と効率

## 出典

- 確認日: 2026-12-25。omc は 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）で実行（手元）。Python 3.14.7。
- [1041] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Examples/HeatingSystem.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Examples/HeatingSystem.mo)（確認日 2026-12-25。閉じた流れの循環が圧力を未定義にすること、`tank.massDynamics` を `FixedInitial` にすること（180〜197 行）。本文を取得）。
- [1045] [Buildings v12.1.2: `Fluid/Storage/ExpansionVessel.mo`](https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/ExpansionVessel.mo)（確認日 2026-12-25。`port_a.p = p_start`（47 行）と「Expansion vessel is undersized」の assertion（39 行）。本文を取得）。
- [1040] [Modelica Standard Library v4.1.0: `Modelica/Fluid/Examples/IncompressibleFluidNetwork.mo`](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Examples/IncompressibleFluidNetwork.mo)（確認日 2026-12-25。グリコール 47 の媒体、非圧縮のため圧力の動特性が消えるという説明（255 行）。本文を取得）。
- [1049] [Net positive suction head（Wikipedia）](https://en.wikipedia.org/wiki/Net_positive_suction_head)（確認日 2026-12-25。NPSHA の式（入口の圧力のヘッドと速度ヘッドから蒸気圧のヘッドを引く）。HTML を取得し、該当の節を読んだ。一部）。
- [1050] [Expansion tank（Wikipedia）](https://en.wikipedia.org/wiki/Expansion_tank)（確認日 2026-12-25。膨張タンクが暖房・給湯の系の水の膨張を吸収し、圧力の上昇を防ぐという説明。HTML を取得し、冒頭を読んだ。一部）。
- 【未確認】実機の膨張タンクの容量の選定式と、プレチャージ圧力の決め方。NPSHR の実機の値。自然循環の実際の配管での流量（駆動圧だけを計算し、流量は求めていない）。1.27.2 での実行結果。
