# Buildings：熱輸送・配管の遅れ・依存の読み方

## 学習目標・前提・時間

- 熱輸送 `Q = m_dot*cp*dT` を保存則から導き、単位が W になることを確かめられる。
- 配管の輸送遅れ `tau = rho*A*L/m_dot` を、流量を変えて計算し、完全混合の近似との違いを数値で示せる。
- `package.mo` の `uses` から依存する MSL の版を読み、SimpleHouse の CI の記録を、何が実行され何が実行されていないかと分けて説明できる。

前提は [09](09-fluid-media.md) の配管と流量、[10](10-building-thermal.md) の熱容量。時間は 90 分。次は [12](12-ibpsa.md)。

## 対象と位置づけ

Modelica Buildings Library は、建物のエネルギーと制御系の動的モデルを集めた無償のオープンソースのライブラリで、空調機器・蓄熱・制御・伝熱・多ゾーンの空気の流れなどを含む [1]。EnergyPlus との実行時の結合（Spawn of EnergyPlus）も README に書かれているが、本章では扱わない。ライセンスは 3-clause BSD [82]。

本章が扱う版は、CI が commit まで固定している v12.1.0（2025-05-29 のリリース）[82]。2026-12-02 に取得した README の現行の案内は 14.0.0（2026-10-05）、開発ブランチの `package.mo` は 15.0.0 で、どちらも別の版である [1][18]。IBPSA ライブラリとの関係は [12](12-ibpsa.md) で扱う。

手元では Buildings を取得も実行もしない。SimpleHouse の結果は CI の記録だけを読む。

## 原理: 熱輸送と輸送遅れ

水が配管を流れると、熱は 2 つの形で運ばれる。1 つは流れが持つ熱の量である。入口と出口の温度差 dT と質量流量 m_dot から `Q = m_dot*cp*dT` が決まる。もう 1 つは輸送遅れで、入口の温度の変化は、水の塊が入口から出口まで動く時間 tau だけ遅れて出口に届く。

どちらも質量流量 m_dot で決まる。流量が大きいほど運ぶ熱は増え、遅れは短くなる。

| 記号 | 意味 | 単位 |
| --- | --- | --- |
| m_dot | 質量流量 | kg/s |
| cp | 比熱 | J/(kg K) |
| dT | 入口と出口の温度差 | K |
| Q | 運ばれる熱流 | W |
| rho | 密度 | kg/m3 |
| A, L | 配管の断面積、長さ | m2、m |
| M | 配管が抱える水の質量 `rho*A*L` | kg |
| tau | 輸送遅れ | s |
| n | 直列にした完全混合の体積の数 | - |

## 式の導出と単位の確認

1. 配管を 1 つの検査体積とし、定常・非圧縮・cp 一定、軸方向の熱伝導と壁への熱損失は無視する。入る熱流は `m_dot*cp*T_in`、出る熱流は `m_dot*cp*T_out` で、その差が水から取り去られる熱流 `Q = m_dot*cp*(T_in - T_out)`。
2. 単位は `kg/s * J/(kg K) * K = J/s = W`。
3. 配管が抱える水の質量は `M = rho*A*L`。これが流量 m_dot で入れ替わる時間が `tau = M/m_dot`。単位は `kg / (kg/s) = s`。流速 `v = m_dot/(rho*A)` を使うと `tau = L/v` に書き直せる。
4. 近似として、M を n 個に分け、各体積が完全に混ざるとして直列につなぐ。各体積の時定数は `tau/n`。入口が階段に変わったときの出口の上昇は `1 - exp(-x)*sum(x^k/k!, k=0..n-1)`、`x = n*t/tau`。n = 1 は `1 - exp(-t/tau)`。どの n でも平均の遅れは tau で、n を増やすほど階段（plug flow）に近づく。MSL の `DynamicPipe` は配管を nNodes 個の体積に分ける [86]。Buildings の `PlugFlowPipe` は遅れそのものを plug flow として扱う [83]。

## 数値例

**09 章の配管。** L = 10 m、D = 0.05 m、rho = 995.586 kg/m3、cp = 4184 J/(kg K)、m_dot = 14.62 kg/s。断面積は 0.0019635 m2、配管の体積は 19.6 L、水の質量は M = 19.55 kg。遅れは `19.55/14.62 = 1.337 s`。流速 7.48 m/s から `L/v = 10/7.48 = 1.337 s` と同じになる。熱は 1 K あたり `14.62*4184 = 61.2 kW/K`、dT = 10 K なら 612 kW。

**SimpleHouse の流量。** 加熱の公称は 700 W、放熱器は入口 50 ℃・出口 40 ℃ で dT = 10 K。SimpleHouse は `mWat_flow_nominal = 700/10/4200` と書き [81]、0.01667 kg/s になる。4200 を使えば `0.01667*4200*10 = 700 W` で閉じる。同じ水の媒体は MSL の `ConstantPropertyLiquidWater`（cp = 4184）を拡張している [84] ので（cp = 4184 は MSL v4.0.0 で確認 [85]。v4.1.0 も同一）、`0.01667*4184*10 = 697.3 W`。700 W を出すには dT = 10.04 K で、4200 と 4184 の差は 0.38 % である。

妥当性は、Q が m_dot に比例し tau が m_dot に反比例することで確かめる。

## 依存を読む: package.mo の uses

`package.mo` の先頭の注釈 `annotation(version="…", uses(Modelica(version="…")))` がそのライブラリの版と、依存する MSL の版の宣言である。

1. 取得した版の `Buildings/package.mo` を開き、`version` と `uses` を読む。
2. `uses` の MSL の版と、実行環境で読み込む MSL の版を照合する。
3. 合わなければ、翻訳ログの警告を読み、版を揃えるか、別の版の Buildings を選ぶ。

| 取得した版 | version | uses の MSL |
| --- | --- | --- |
| v12.1.0（CI の版） | 12.1.0 | 4.0.0 [80] |
| 開発ブランチ（2026-12-02） | 15.0.0 | 4.1.0 [18] |

12.1.1 以降は MSL 4.1.0 を使う（`src/Modelica/external/README.md` に OpenModelica のパッケージ索引の確認 2026-11-08 として記録）。CI の `buildings` ジョブは `loadModel(Modelica, {"4.0.0"})` で v12.1.0 の `uses` と同じ 4.0.0 を要求するが、読み込まれるのは 4.1.0 で、`Buildings requested package Modelica of version 4.0.0. Modelica 4.1.0 is used instead` と通知される（run 46892562086）。`uses` は宣言であり、実際に読み込まれた版は翻訳ログで確かめる。教材の他のモデルも 2026-12-03 から 4.1.0 を要求するので（[07](07-msl.md)）、同じ MSL 4.1.0 が使われる。

## 構成図

```mermaid
flowchart LR
  In["入口の水温 T_in"] -->|"輸送遅れ tau"| Pipe["配管 M = rho*A*L"]
  Pipe --> Out["出口の水温 T_out"]
  Out -->|"Q = m_dot*cp*dT"| Load["放熱器・負荷"]
  Flow["質量流量 m_dot"] --> Pipe
  Flow --> Load
```

本章の式の流れを表す図で、Buildings のモデルの接続図ではない。質量流量 m_dot が遅れ tau と熱流 Q の両方を決める。SimpleHouse の水の回路は加熱器・ポンプ・放熱器・圧力境界で、配管を持たない [81]。したがって tau は SimpleHouse の結果には現れず、09 章の配管と同じ寸法を仮に使った算数である。

## 実行

```bash
python3 src/Python/figures/fig_pipe_heat_transport.py
python3 scripts/build_figures.py --check
python3 -m unittest tests.test_book_figures -v
```

1 本目は `data/pipe-heat-transport/` の CSV と SVG を作り直す。手元で実行できるのは Python の計算だけである。SimpleHouse の実行の手順と基準は [外部ライブラリの README](../../src/Modelica/external/README.md) にあり、CI の `buildings` ジョブが回す。

## 期待結果と図の読み方

流量を変えたときの配管（L = 10 m、D = 0.05 m）の値（Python の計算、手元で実行）。熱は dT = 10 K、cp = 4184 の場合。

| m_dot kg/s | v m/s | Re | tau s | Q kW |
| --- | --- | --- | --- | --- |
| 14.62（09 章） | 7.48 | 372354 | 1.337 | 611.8 |
| 1 | 0.5116 | 25465 | 19.55 | 41.84 |
| 0.1 | 0.05116 | 2546 | 195.5 | 4.184 |
| 0.01667（SimpleHouse の公称） | 0.008526 | 424 | 1173 | 0.6973 |

![入口を 20 ℃ から 30 ℃ に変えたときの出口の水温。階段、完全混合 1 個、5 個の比較](../../data/pipe-heat-transport/outlet_step.svg)

横軸は時間 s、縦軸は出口の水温 ℃。青の階段（plug flow）は 1.337 s で立ち上がる。赤の破線（完全混合 1 個）は t = tau で上昇の 0.632 に届き、90 % には 3.08 s かかる。緑の点線（5 個）は t = tau で 0.560。n = 20 では 0.530 で、n を増やすと階段の途中の 0.5 に近づく。

![配管の輸送遅れと質量流量の関係。双曲線で、14.62 kg/s と 1 kg/s の点](../../data/pipe-heat-transport/delay_vs_flow.svg)

横軸は質量流量 kg/s、縦軸は遅れ s。流量が小さいと遅れは急に長くなる。表の Re が 424 の行は層流で、2546 は 09 章の遷移域に近いが、遅れは質量の収支だけで決まり、摩擦の式には依らない。

## SimpleHouse の CI の記録を読む

実行した（CI、run 42466555449、2026-11-08、Buildings v12.1.0、OpenModelica 1.27.2）。手元では未実行。右の列の割り算は Python の算術で、Modelica の新しい結果ではない。

| 記録 | 値 | 読み方 |
| --- | --- | --- |
| checkModel | 1247 式・1247 変数 | 式と変数の数が等しい |
| 室温 | 19.84〜22.00 ℃ | 暖房の 20〜22 ℃ のヒステリシスの範囲 |
| 暖房のオン時間 | 85 % | 公称 700 W なら平均 595 W |
| 壁 C ΔT | 1.403e7 J（ポートの積分 1.405e7 J） | C = 5e7 J/K なら壁の温度の上昇は 0.281 K |
| 放熱器 5.10e7 J、加熱器 5.17e7 J | 86400 s で割る | 平均 590 W と 598 W |

加熱器の 5.17e7 J から、700 W のオン率は 0.855 と読める。記録の 85 % との差は 0.5 ポイントで、丸めの範囲である。配管が無いので、輸送遅れの検証にはならない。

## よくある誤りと切り分け

- 症状: 熱流が約 0.4 % ずれる（697.3 W と 700 W）。原因: 比熱 4200 と 4184 の違い。確認: `python3 src/Python/figures/fig_pipe_heat_transport.py` の `house_q_msl`。
- 症状: SimpleHouse の結果に配管の遅れを探しても見つからない。原因: 水の回路に配管が無い。確認: `SimpleHouse.mo` のインスタンス一覧 [81]。
- 症状: ロード時に MSL の版の警告が出る。原因: `uses` の版と読み込んだ MSL の版の不一致。確認: `grep -n 'uses(Modelica' Buildings/package.mo` と `loadModel(Modelica, {"4.0.0"})`。
- 症状: 放熱器の `Q_flow` が負で、放熱していないと読んでしまう。原因: Buildings の放熱器は出した熱の符号を反転する（暖房中は -700 W）。確認: `src/Modelica/external/README.md` の符号の約束。
- 症状: 完全混合 1 個を遅れの代わりにして、出口が t = 0 から動く。原因: 平均の遅れは同じでも、立ち上がりの形が違う。確認: 上の図 1。

## 演習

[演習 11](../exercises/11-buildings.md) の「熱輸送」「SimpleHouse の流量」「輸送遅れ」「完全混合の近似」「uses の読み方」「CI の記録を読む」「誤りの指摘」の 7 問と、発展 1 問。

仕組みの図解は [ch11-pipe-heat-transport.html](../figures/explainers/ch11-pipe-heat-transport.html)。スライド・スライダー（流量・温度差・配管の長さ）をまとめたノートは `src/marimo/ch11_pipe_heat_transport.py`（[開き方](../../src/marimo/README.md)）。

## まとめと次の章

- 熱輸送 `m_dot*cp*dT` と輸送遅れ `rho*A*L/m_dot` はどちらも質量流量で決まる。
- `uses` は依存の宣言で、CI は MSL 4.0.0 を要求したが、読み込まれたのは 4.1.0（通知）。読み込まれた版は翻訳ログで確かめる。
- SimpleHouse は CI の 1 日の記録で、水の回路に配管は無く、手元では実行していない。

次は [12](12-ibpsa.md) で、Buildings と共通の部品を持つ IBPSA ライブラリを扱う。

## 制約と出典

- 確認日: 2026-12-02 UTC。版は Buildings v12.1.0（commit 560c8e4337169b95d6570716784ff0bff5d7ad4e）、MSL は 4.0.0 を要求し 4.1.0 が読み込まれた、OpenModelica 1.27.2。
- 水は非圧縮・cp 一定（MSL v4.0.0 の `Media/Water/package.mo:50` で 4184 を確認。v4.1.0 も同一、2026-12-03）。cp の温度・圧力による変化の大きさは【未確認】。4200 は SimpleHouse の流量を決める定数。
- 輸送遅れは 1 次元の押し出し流れで、軸方向の熱伝導、壁の熱容量、壁からの熱損失を無視する。完全混合の直列が MSL の `DynamicPipe` の方程式と一致するかは確かめていない【未確認】。
- Buildings のファイルは、ページを取得して要約モデル経由で読んだ（要旨のみ）。SimpleHouse の水の回路の接続の順と放熱器の熱の式は【未確認】。
- [1] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md
- [18] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/package.mo
- [80] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/package.mo
- [81] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Examples/SimpleHouse.mo
- [82] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/README.md
- [83] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/FixedResistances/PlugFlowPipe.mo
- [84] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Media/Water.mo
- [85] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Media/Water/package.mo（ローカルの MSL 4.0.0 で確認）
- [86] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Pipes.mo（同上）
- CI の記録は [STATUS.md](../../doc/reports/STATUS.md) と [外部ライブラリの README](../../src/Modelica/external/README.md)。

[//]: # (chapter-type: v2)
