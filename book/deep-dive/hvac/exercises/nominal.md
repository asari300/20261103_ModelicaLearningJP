# 確かめる問い（熱流体・設備の物理の掘り下げ資料）nominal

[熱流体・設備の物理の掘り下げ資料](../index.md) の公称値とゼロ流量の 2 ページ（[L2-6](../l2-6-nominal-values.md)・[L2-7](../l2-7-flow-regularization.md)）を読んだあとに、手を動かして確かめる問いです。1 ページに 3 問、全部で 6 問あります。本文だけで解けるように作りました。

数値の出どころ: 手計算の答えは式の値です。「実行」の問いは `src/Python/hvac/nominal.py` の関数を `cd src/Python/hvac && python3 -c 'import nominal; print(...)'` の形で呼びます。新しい依存は要らず、数秒で終わります。「解釈」「誤り」の問いは、`data/hvac-nominal-omc/` の omc の記録（omc 1.28.0-dev.beta.2、MSL 4.1.0、Buildings 12.1.2。1.27.2 では未実行）を読みます。解答の数字は試験 `tests/test_hvac_nominal.py` が同じ計算と記録の読み直しで、書いた桁まで照合します。問題の文に書いて与えた数字は照合の対象ではありません。

問いの種類は手計算・実行・解釈・誤りです。解答は末尾にまとめました。先に自分で答えてから見てください。

## L2-6 流体モデルの公称値

### 問 L2-6-1（手計算）

Buildings の `PressureDrop` に `m_flow_nominal = 2 kg/s`、`dp_nominal = 20 kPa`、`deltaM = 0.3` を与えた。抵抗係数 `k`（`m = k√Δp` の `k`、単位 kg/s/√Pa）、正則化の流量の幅 `m_flow_turbulent`（kg/s）、差圧の幅（Pa）を求めよ。

ヒント: `k = m_flow_nominal/√dp_nominal`、`m_flow_turbulent = deltaM·m_flow_nominal`、差圧の幅は `deltaM²·dp_nominal`。

### 問 L2-6-2（実行）

同じ抵抗 `k = 0.01` を (1 kg/s, 10 kPa) と (0.1 kg/s, 100 Pa) で書く。差圧 100 Pa の流量を、それぞれ `nominal.flow_at(100.0, 1.0, 1e4)` と `nominal.flow_at(100.0, 0.1, 100.0)` で求めよ。何 kg/s と何 kg/s で、後者は前者の何倍か。

### 問 L2-6-3（解釈）

慣性のある流れで、状態 `m` の `nominal` を 1e3 に変え、`tolerance = 1e-6` で omc（cvode）を走らせた。ソルバーが許す絶対誤差の目安 `tolerance·nominal` は何 kg/s か。最終の流量は 0.002 kg/s である。目安は最終の流量の何 % か。記録（`nominal_series.csv` の列 `nominal=1e3|default`）と厳密解 `nominal.inertia_flow(t)` の差の最大は何 kg/s で、最終の流量の何 % か。

## L2-7 逆流・ゼロ流量の正則化

### 問 L2-7-1（手計算）

同じ抵抗の間にある節点で、両端の圧力が 0 Pa の等しいとき、正則化しない式 `m = k·sgn(Δp)√|Δp|` で節点の圧力をニュートン法で解く。初期値 800 Pa から 2 歩進めた値は何 Pa と何 Pa か。1 歩ごとに値は何倍になるか。

ヒント: 残差は `-2k·sgn(p)√|p|`、傾きは `-k/√|p|`。

### 問 L2-7-2（実行）

`nominal.newton_iterations(500.0, 0.0, 0.0, nominal.bld_flow(1.0, 1e4, 0.3))` を呼べ（初期値 500 Pa、`deltaM = 0.3`）。収束までの反復は何回か。`nominal.newton_node(500.0, 0.0, 0.0, nominal.bld_flow(1.0, 1e4, 0.3), limit=3)` の最初の戻り値（反復の列）の 2 番目は何 Pa か。初期値 1000 Pa（領域の幅 900 Pa の外）では何が起きるか。

### 問 L2-7-3（誤り）

「`allowFlowReversal = false` の抵抗に逆流が来れば、`PressureDrop` はエラーで止まる」と言う人がいる。記録 `data/hvac-nominal-omc/reverse.csv` の `bare_norev`（`PressureDrop` と温度センサーだけ、80 °C と 20 °C の流入）で、最小流量の点のセンサーの温度は何 °C か。逆流を許した `bare_rev` では何 °C か。変数の下限の警告が出たのは何秒か。

## 解答

### 答 L2-6-1

`k = 2/√20000 = 0.01414`（kg/s/√Pa）、`m_flow_turbulent = 0.3·2 = 0.6` kg/s、差圧の幅は `0.09·20000 = 1800` Pa。

### 答 L2-6-2

どちらも `k√Δp = 0.1` kg/s のはずが、(1 kg/s, 10 kPa) は 0.0466 kg/s（差圧の幅が 900 Pa で、100 Pa は領域の中）、(0.1 kg/s, 100 Pa) は 0.1 kg/s（幅が 9 Pa）です。前者は後者の 0.466 倍で、後者は前者の約 2.1 倍です。公称値の組が違うと、低い差圧の流量が変わります。

### 答 L2-6-3

`tolerance·nominal = 1e-3` kg/s で、最終の流量の 50 % です。記録の最大誤差は 1.8e-3 kg/s で、最終の流量の 89 % です。許す誤差の目安（流量の 50 %）を上回る誤差が出て、答えが流量そのものと同じ大きさで外れます。

### 答 L2-7-1

`p - g/g' = p - 2p = -p` なので、1 歩目は -800 Pa、2 歩目は 800 Pa に戻ります。1 歩ごとに -1 倍で、収束しません。

### 答 L2-7-2

5 回です。反復の列は 500、-149.9、3.4 … で、2 番目は -149.9 Pa です。1000 Pa から始めると、既定の反復の上限までに収束しません（`None`）。反復が領域の外へ出るためです。

### 答 L2-7-3

逆流を許さない `bare_norev` でも、最小流量の点で 80 °C を読みます。誤りです。変数の下限（`min = 0`）の警告は 15.12 秒に 1 回出ただけで、実行は最後まで続きました。逆流を許した `bare_rev` では同じ点で 20 °C です。止まるのは、`assert` を持つ体積などが入ったときです。
