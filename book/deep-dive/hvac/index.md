# 熱流体・設備の物理の掘り下げ資料（入口）

建築設備・熱流体・冷凍空調の機器と建物を、式と小さな実験から少しずつ掘り下げる資料の入口です。章（[09](../../chapters/09-fluid-media.md)・[10](../../chapters/10-building-thermal.md)・[15](../../chapters/15-vclib.md)・[36](../../chapters/36-integrated-hvac.md) ほか）は、一室の熱、1 本の配管、固定の COP といった簡略化の上に立っています。この資料はその簡略化の中身を、必要になったページだけ降りて読むためのものです。上から順に読む必要はありません。各ページの冒頭に、前提と「ここで分かること」を書きます。

資料の位置づけと、段（L0〜L3）・ページの型は [掘り下げ資料とは](../README.md) にあります。ここでの段の割り当ては、その README の定義にそろえています（後の「段とページの一覧」）。

**39 ページがすべてそろっています。** 下の一覧の「状態」はどのページも「あり」で、題にリンクがあります。題と前提は、各ページの冒頭に合わせてあります。章は増やさず（36 章のまま）、この資料の決定は [ADR-0011](../../../doc/adr/0011-hvac-deep-dive-series.md) にあります。ページの計画の元は [`doc/plan/hvac-deep-dive.csv`](../../../doc/plan/hvac-deep-dive.csv)、候補の根拠は [教材全体の「欠けている主題」の監査](../../../doc/audit/2026-12-25-curriculum-gaps.md)（候補 A01〜A17）です。

## 知りたいことから降りる

知りたいことの行から読むページへ降ります。どのページもちょうど 1 行に入っています。

| 知りたいこと | 読むページ |
| --- | --- |
| 冷房で除湿が要るのはなぜか。露点・相対湿度・結露は、どの量で決まるか | [L1-1](l1-1-psychrometrics.md)・[L1-2](l1-2-air-processes.md) |
| 湿り空気の式はどこまで正しいか。Modelica の湿り空気の媒体は、どう使うか | [L2-1](l2-1-moist-air-formulas.md)・[L3-1](l3-1-moistair-media.md) |
| コイルや熱交換器の出口温度と熱量は、何で決まるか。流量が変わると | [L1-3](l1-3-heat-exchanger.md)・[L2-2](l2-2-effectiveness-ntu.md) |
| ポンプやファンの流量は、何で決まるか。回転数を落とすと、動力はどれだけ減るか | [L1-4](l1-4-pump-fan-curve.md)・[L2-3](l2-3-affinity-power.md)・[L3-2](l3-2-fluid-movers.md) |
| 並列の枝に流量はどう配分されるか。弁は何を見て選ぶか。閉鎖系の圧力は何で決まるか | [L2-4](l2-4-pipe-network.md)・[L2-5](l2-5-control-valve.md)・[L3-3](l3-3-network-pressure.md) |
| Buildings・AixLib の流体モデルで警告が出る。結果を信用してよいか | [L2-6](l2-6-nominal-values.md)・[L2-7](l2-7-flow-regularization.md) |
| ヒートポンプ・冷凍機の COP は、なぜ外気温や負荷で変わるか。冷媒の物性はどこから | [L1-5](l1-5-refrigeration-cycle.md)・[L2-8](l2-8-cycle-losses.md)・[L2-9](l2-9-heat-pump-part-load.md)・[L2-10](l2-10-seasonal-performance.md)・[L3-4](l3-4-r134a-media.md) |
| 蓄熱槽は、集中の熱容量とどこが違うか | [L2-11](l2-11-stratified-storage.md)・[L3-5](l3-5-storage-components.md) |
| 壁の層から、10 章の `G` を作るには。対流と放射は | [L1-6](l1-6-wall-heat-transmission.md)・[L2-12](l2-12-wall-finite-difference.md)・[L2-13](l2-13-convection-radiation.md) |
| 日射は、窓からどれだけ入るか | [L1-7](l1-7-solar-position.md)・[L2-14](l2-14-window-solar-gain.md) |
| 換気と多室は、一室モデルに何を足すか | [L2-15](l2-15-ventilation-co2.md)・[L2-16](l2-16-multizone.md) |
| 年間の計算に使う気象データは、どんな形か | [L1-8](l1-8-weather-data.md)・[L3-6](l3-6-weather-reader.md) |
| 設備の容量は、何で決まるか。国内の計算方法とどう対応するか | [L1-9](l1-9-heat-load.md)・[L2-17](l2-17-peak-load-sizing.md)・[L3-12](l3-12-domestic-codes.md) |
| 快適を、温度でなく指標で決めるには | [L2-18](l2-18-thermal-comfort.md) |
| 空調機・VAV・熱源・端末は、部品からどう組むか | [L3-7](l3-7-ahu-vav-assembly.md)・[L3-8](l3-8-plant-assembly.md)・[L3-9](l3-9-chiller-cooling-tower.md)・[L3-10](l3-10-ground-solar-thermal.md)・[L3-11](l3-11-terminals-pv-battery.md) |

## 話題の地図

空気 → 機器 → 建物 → システムの順に並べた 17 の話題です。番号は監査の候補の番号（A01〜A17）です。

| 候補 | 話題 | ページ |
| --- | --- | --- |
| A01 | 湿り空気と空調の状態変化（湿り空気線図、顕熱と潜熱、除湿・加湿、結露。Modelica の湿り空気の媒体の使い方を含む） | L1-1・L1-2・L2-1・L3-1 |
| A02 | 熱交換器の設計式と部分負荷 | L1-3・L2-2 |
| A03 | ポンプ・ファンの特性曲線・運転点・相似則・動力 | L1-4・L2-3・L3-2 |
| A04 | 配管網・制御弁・圧力の基準 | L2-4・L2-5・L3-3 |
| A05 | 流体モデルの数値の作法（公称値・逆流・ゼロ流量） | L2-6・L2-7 |
| A06 | 冷凍サイクルと冷媒の物性 | L1-5・L2-8・L3-4 |
| A07 | 圧縮機・ヒートポンプの外気温依存・部分負荷・季節性能 | L2-9・L2-10 |
| A08 | 蓄熱槽 | L2-11・L3-5 |
| A09 | 壁体の熱伝導と熱伝達 | L1-6・L2-12・L2-13 |
| A10 | 日射・太陽位置・窓 | L1-7・L2-14 |
| A11 | 換気・隙間風・多室 | L2-15・L2-16 |
| A12 | 気象データ | L1-8・L3-6 |
| A13 | 熱負荷計算 | L1-9・L2-17 |
| A14 | 熱的快適 | L2-18 |
| A15 | 空調システムの組立 | L3-7・L3-8 |
| A16 | 熱源・端末・電気 | L3-9・L3-10・L3-11 |
| A17 | 国内の省エネ計算の規準との対応（読み方の案内だけ） | L3-12 |

## L0: 章のどこから降りるか

L0 は章そのものです（章の本文は変えません）。章が簡略化している所から、この資料へ降ります。

| 章 | 章が置いている前提 | 降りるページ |
| --- | --- | --- |
| [09 配管の流れと圧力損失](../../chapters/09-fluid-media.md) | ポンプも弁もない 1 本の直管。流量は両端の圧力境界の差で決まる | L1-4・L2-4・L2-5・L3-2・L3-3 |
| [10 建物の熱と室温制御](../../chapters/10-building-thermal.md) | 壁・窓・換気・湿度・日射・内部発熱を、1 つの `C` と `G` にまとめる | L1-1・L1-6・L1-7・L2-12・L2-15・L1-9 |
| [11 Buildings](../../chapters/11-buildings.md) | SimpleHouse の流量の公称値。空調機器・蓄熱などは名前だけ | L2-6・L2-7・L3-5・L3-7 |
| [13 AixLib](../../chapters/13-aixlib.md) | 機器の部品表は、名前を読んだだけ | L3-9・L3-10・L3-11 |
| [14 蒸気サイクルと ClaRa](../../chapters/14-clara.md) | 抽気の熱交換器は、式を使わず名前で | L1-3・L2-2 |
| [15 VCLib と VCLibPy](../../chapters/15-vclib.md) | COP は固定の 3。冷媒の物性・外気温・部分負荷・霜は入れない | L1-5・L2-8・L2-9・L2-10・L3-4 |
| [36 総合例](../../chapters/36-integrated-hvac.md) | 顕熱だけの一室。冷房・湿度・除霜・COP の変化は含まない | L1-1・L1-8・L1-9・L2-9・L2-17 |

制御の理想化（[28 章](../../chapters/28-controls.md)）と、検証の合成データ（[33 章](../../chapters/33-validation.md)）は、この資料の対象ではありません。

## 既存の章の棚卸し

何を簡略化しているかを、行の位置つきで挙げます（2026-12-25 に確かめた行）。

| 場所 | 簡略化している内容 | 扱うページ |
| --- | --- | --- |
| `09-fluid-media.md:13` | 200000 Pa と 100000 Pa の圧力境界の間の 1 本の直管。ポンプの曲線はない | L1-4 |
| `09-fluid-media.md:47` | 媒体は一定物性の水 1 種（`ConstantPropertyLiquidWater`）。密度と比熱は一定で、沸騰・蒸気・温度依存の物性は表さない | L3-1・L3-4 |
| `09-fluid-media.md:69` | 配管は 1 本の `StaticPipe`。曲がり・継手・高さ差・入口損失は入れない | L2-4・L3-3 |
| `10-building-thermal.md:15` | 壁の層構造、窓、換気、湿度、日射、内部発熱を 1 つの `C` と `G` にまとめる | L1-6・L1-7・L2-15 |
| `10-building-thermal.md:115` | 室温は一様で、外気は一定。日射・内部発熱・換気・湿度・壁の層構造はない | L1-9・L2-12 |
| `11-buildings.md:13` | 空調機器・蓄熱・制御・伝熱・多ゾーンを含むライブラリ、と名前を挙げるだけ | L3-5・L3-7 |
| `11-buildings.md:48` | SimpleHouse の公称流量は 1 例だけで、公称値の効き方は扱わない | L2-6 |
| `13-aixlib.md:30` | 部品は「名前を読んだだけ」で、各クラスの中身は読んでいない | L3-9〜L3-11 |
| `14-clara.md:64` | 抽気を熱交換器で凝縮させる、と書くだけで、熱交換器の式はない | L1-3・L2-2 |
| `15-vclib.md:64` | COP は定数 3。冷媒の物性・外気温・供給温度・部分負荷・霜は入っていない | L2-9・L2-10 |
| `15-vclib.md:96` | 物性ライブラリを依存に入れない方針で、本章は物性値を載せない | L1-5・L3-4 |
| `36-integrated-hvac.md:13` | 一室は顕熱だけ。冷房・湿度・除霜・COP の変化は含まない。固定 COP は絶対の電力の根拠にならない | L1-2・L2-9 |
| `36-integrated-hvac.md:180` | 一室 1 点、顕熱のみ、固定 COP=3。外気と内部発熱は与えた関数 | L1-8・L1-9 |

## 段とページの一覧

段は読み手の前提で分けています。L1 は式と 1 つの実験（大学入学レベルの式、微積分の初歩）、L2 は仕組み（式の導出と、モデルの限界）、L3 はツールとライブラリ（MSL・Buildings・AixLib の部品の使い方）です。全部で 39 ページを計画し、すべて書きました。「確かめ方」の列は、実験（標準ライブラリの Python）、omc で実行（MSL・Buildings の例）、読むだけ、のどれかです。

### L1 式と 1 つの実験（9 ページ）

| ページ | 題 | 内容 | 前提 | 確かめ方 | 状態 |
| --- | --- | --- | --- | --- | --- |
| L1-1 | [湿り空気の状態量](l1-1-psychrometrics.md) | 乾き空気と水蒸気の混合。絶対湿度・相対湿度・露点・比エンタルピーの換算を標準ライブラリの Python で計算する | 10 章・高校の物理 | 実験（Python） | あり |
| L1-2 | [空調の状態変化](l1-2-air-processes.md) | 冷却・除湿・加湿・結露を線図の上の動きとして追い、顕熱と潜熱に分けて熱量を出す | L1-1・36 章 | 実験（Python） | あり |
| L1-3 | [熱交換器の設計式](l1-3-heat-exchanger.md) | UA と対数平均温度差で熱交換量を出す。向流と並流で何が違うか | 09 章・10 章 | 実験（Python） | あり |
| L1-4 | [ポンプ・ファンの特性曲線と運転点](l1-4-pump-fan-curve.md) | 機器の曲線と配管・ダクトの抵抗曲線の交点で流量が決まる。09 章の固定圧の運転点の続き | 09 章 | 実験（Python） | あり |
| L1-5 | [冷凍サイクルと p-h 線図](l1-5-refrigeration-cycle.md) | 4 つの過程を p-h 線図で追い、理想サイクルの COP を MSL の R134a の物性で出す | 15 章 | omc で実行 | あり |
| L1-6 | [壁体の熱貫流](l1-6-wall-heat-transmission.md) | 多層壁の熱抵抗の直列と熱貫流率。10 章の G の中身を層から作る | 10 章・L1-1 | 実験（Python） | あり |
| L1-7 | [日射と太陽位置](l1-7-solar-position.md) | 赤緯・時角・高度と、面への入射角。窓から入る日射の入口 | 10 章 | 実験（Python） | あり |
| L1-8 | [気象データの読み方](l1-8-weather-data.md) | TMY・EPW・拡張アメダスの形式と、外気温・日射の入力としての使い方 | 36 章・L1-7 | 実験（Python）・読むだけ | あり |
| L1-9 | [熱負荷計算の入口](l1-9-heat-load.md) | 設計負荷・内部発熱・人体発熱・在室を合成データで足し上げ、最大負荷を出す | 10 章・L1-6・L1-2・L1-7・L2-14・L2-15 | 実験（Python） | あり |

### L2 仕組み（18 ページ）

| ページ | 題 | 内容 | 前提 | 確かめ方 | 状態 |
| --- | --- | --- | --- | --- | --- |
| L2-1 | [湿り空気の物性式](l2-1-moist-air-formulas.md) | 飽和水蒸気圧の式と理想混合の仮定。式の精度と、どこまで使えるか | L1-1 | 実験（Python） | あり |
| L2-2 | [ε-NTU 法と部分負荷](l2-2-effectiveness-ntu.md) | 有効度と NTU でコイルの出口温度を出す。流量が変わると何が変わるか | L1-3 | 実験（Python）・omc で実行 | あり |
| L2-3 | [相似則・回転数制御・動力](l2-3-affinity-power.md) | 回転数を変えたときの流量・圧力・動力。台数制御と動力の見積もり | L1-4 | 実験（Python） | あり |
| L2-4 | [配管網の流量配分](l2-4-pipe-network.md) | 並列の分岐で流量がどう配分されるか。Hardy Cross 法と差圧 | L1-4・09 章 | 実験（Python）・omc で実行 | あり |
| L2-5 | [制御弁の特性](l2-5-control-valve.md) | Kv・等比率と直線・弁権限。弁の開度と流量の関係 | L2-4・L2-2 | 実験（Python）・omc で実行 | あり |
| L2-6 | [流体モデルの公称値](l2-6-nominal-values.md) | m_flow_nominal の役割と、変えたときの結果と警告の違い | 11 章・L2-4 | 実験（Python）・omc で実行 | あり |
| L2-7 | [逆流・ゼロ流量の正則化](l2-7-flow-regularization.md) | 流量がゼロ付近で式が壊れる理由と、正則化・警告の読み方 | L2-6・L2-4 | 実験（Python）・omc で実行 | あり |
| L2-8 | [冷凍サイクルの損失](l2-8-cycle-losses.md) | 圧縮機効率・過熱度・過冷却が COP をどう動かすか | L1-5 | omc で実行 | あり |
| L2-9 | [ヒートポンプの外気温依存と部分負荷](l2-9-heat-pump-part-load.md) | 外気温と部分負荷で COP が変わる様子。固定 COP の限界 | L2-8・15 章・36 章 | 実験（Python） | あり |
| L2-10 | [季節性能と霜取り](l2-10-seasonal-performance.md) | 年間の電力量を外気温の分布から積算する。霜取りの損失 | L2-9・L1-1・10 章 | 実験（Python） | あり |
| L2-11 | [蓄熱槽の成層](l2-11-stratified-storage.md) | 層に分けた熱収支。成層が崩れると何が起きるか | 10 章・L2-12 | 実験（Python） | あり |
| L2-12 | [多層壁の 1 次元差分と RC への分割](l2-12-wall-finite-difference.md) | 壁を層に分けた差分と、RC の段数を増やしたときの収束 | L1-6・10 章 | 実験（Python） | あり |
| L2-13 | [対流・放射の熱伝達](l2-13-convection-radiation.md) | 室内表面の対流と放射の係数。作用温度への入口 | L1-6・10 章 | 実験（Python） | あり |
| L2-14 | [窓の日射取得](l2-14-window-solar-gain.md) | 透過・吸収・遮蔽と日射熱取得率。窓から入る熱量 | L1-7・L1-6 | 実験（Python） | あり |
| L2-15 | [換気・隙間風と CO2](l2-15-ventilation-co2.md) | 換気回数と室内の CO2 濃度・熱の出入りの関係 | 10 章・L1-6・L1-2・L1-1 | 実験（Python） | あり |
| L2-16 | [多室の熱と空気の移動](l2-16-multizone.md) | 2 室以上の熱と空気のやり取り。壁と開口でつなぐ | L2-15・10 章・L1-6 | 実験（Python） | あり |
| L2-17 | [最大負荷と設備容量](l2-17-peak-load-sizing.md) | 最大負荷から機器の容量を決める手順と、余裕の見方 | L1-9・L2-9・L2-10・10 章 | 実験（Python） | あり |
| L2-18 | [熱的快適](l2-18-thermal-comfort.md) | 作用温度と、公開の資料で確かめられる範囲の快適指標。規格の式は再現しない | L2-13・L1-6・L2-15 | 実験（Python）・読むだけ | あり |

### L3 ツールとライブラリ（12 ページ）

| ページ | 題 | 内容 | 前提 | 確かめ方 | 状態 |
| --- | --- | --- | --- | --- | --- |
| L3-1 | [MSL の湿り空気 Media](l3-1-moistair-media.md) | Modelica.Media.Air.MoistAir の状態量の関数の使い方と、手計算との照合 | L1-1・09 章 | omc で実行 | あり |
| L3-2 | [ポンプ・ファンのモデル](l3-2-fluid-movers.md) | MSL の Fluid.Machines と Buildings の Movers の使い方 | L1-4・09 章・L2-3 | omc で実行 | あり |
| L3-3 | [配管網と圧力の基準](l3-3-network-pressure.md) | MSL の配管網の例。膨張タンクと閉鎖系の圧力の決まり方 | L2-4・L3-2・09 章 | omc で実行 | あり |
| L3-4 | [冷媒の物性と R134a](l3-4-r134a-media.md) | MSL の R134a の使い方と、サイクルの計算 | L1-5・09 章 | omc で実行 | あり |
| L3-5 | [蓄熱槽のライブラリ部品](l3-5-storage-components.md) | Buildings と AixLib の蓄熱槽の部品の読み方 | L2-11・11 章・13 章 | omc で実行 | あり |
| L3-6 | [気象ファイルの読み込み](l3-6-weather-reader.md) | ReaderTMY3 で TMY3 の `.mos` を入力にする。EPW の変換は載せていない | L1-8・L1-7 | omc で実行 | あり |
| L3-7 | [空調機と VAV の組立](l3-7-ahu-vav-assembly.md) | 顕熱だけの理想のコイルと 2 枝の VAV を組み、`VAVReheat` は checkModel だけ | L1-4・L2-2・L2-6 | 実験（Python）・omc で実行 | あり |
| L3-8 | [熱源プラントの組立](l3-8-plant-assembly.md) | チラー・冷却塔・2 本の水系統・ポンプ・負荷を組んだ 1 日の電力と、設定温度の掃引 | L2-4・L3-7・L3-9 | 実験（Python）・omc で実行 | あり |
| L3-9 | [チラーと冷却塔](l3-9-chiller-cooling-tower.md) | チラーと冷却塔の部品の式、部分負荷と湿球温度の掃引、氷蓄熱（PCM は読んだだけ） | L2-2・L2-8・L3-5 | 実験（Python）・omc で実行 | あり |
| L3-10 | [地中熱と太陽熱](l3-10-ground-solar-thermal.md) | 地中熱交換器と太陽熱集熱器の部品の読み方 | L2-2・L1-7・L2-14 | omc で実行 | あり |
| L3-11 | [放熱器・ファンコイル・太陽光発電・蓄電池](l3-11-terminals-pv-battery.md) | 端末と電気の部品の読み方 | L2-2・L1-7・L2-9 | omc で実行 | あり |
| L3-12 | [国内の省エネ計算の規準の読み方](l3-12-domestic-codes.md) | 公的機関の公開資料の読み方の案内だけ。算定プログラムは再現しない | L1-9・L2-17 | 読むだけ | あり |

## 実行の区分と版の書き方

数値は区分を分けて書きます。

| 区分 | 意味 |
| --- | --- |
| 実行した（手元） | この教材のコードを手元で動かした。コマンドと結果の CSV を載せる |
| 実行した（CI） | GitHub Actions のジョブで動かした。run の番号を書く |
| 合成 | 式から作った数値や、合成データ。実機・実測ではない |
| 未実行 | 動かしていない。式や記述を読んだだけ |
| 未取得 | 出典を取得できなかった。該当の主張は【未確認】 |

- **標準ライブラリの Python の実験**は `src/Python/hvac/` に置き、結果の CSV は `data/hvac-<名前>/` に残します（既存の `data/hvac/` は 36 章の総合例の記録で、別です）。新しい依存は入れません。
- **omc で実行する例**（MSL・Buildings）は、版を必ず書きます。手元の omc は 1.28.0-dev.beta.2 で（2026-12-23 から）、教材と CI が固定するのは 1.27.2 です。手元でだけ回した結果は「1.27.2 では未実行」と書き、1.28.0-dev の結果を 1.27.2 のふるまいとして書きません。ライブラリの版（MSL 4.1.0、Buildings 12.1.2 など）も添えます。
- 物性は MSL に同梱のもの（`Modelica.Media`）か、式を書いた Python です。CoolProp などは入れません。
- 規格の式（PMV など有料のもの）と、国内の算定方法の再現はしません。公開の資料で確かめられる範囲だけ書き、確かめられないものは【未確認】とします。
- 出典はページを書くときに取ります。この入口には出典の番号つきの事実を載せません（章の行の引用は、上の「既存の章の棚卸し」のとおり本リポジトリのファイルです）。

## 記号と単位

ページをまたいで同じ記号を使います。Python の計算は SI で行い（温度は K、圧力は Pa、質量流量は kg/s、比エンタルピーは J/kg）、表示で ℃・kJ/kg に直すときは、そう書きます。

| 量 | 記号 | 単位 | 備考 |
| --- | --- | --- | --- |
| 温度 | `T` | K（表示は ℃） | 差は K |
| 圧力 | `p` | Pa | 圧力差は `Δp`。揚程は `H = Δp/(ρg)`（m） |
| 質量流量・体積流量 | `ṁ`（コードは `m_flow`）、`V̇` | kg/s、m³/s | 向きは `port_a` から入る向きが正（09 章） |
| 密度・比熱 | `ρ`、`c_p` | kg/m³、J/(kg·K) | |
| 熱流量 | `Q̇`（顕熱 `Q̇_s`、潜熱 `Q̇_l`） | W | 暖房・冷房の向きは、ページごとに図で示す |
| 絶対湿度 | `x` | kg/kg(DA)（乾き空気 1 kg あたりの水蒸気） | MSL の湿り空気の組成の量が、乾き空気基準か湿り空気基準かは L3-1 で確かめる【未確認】 |
| 相対湿度 | `φ` | 無次元（表示は %） | |
| 比エンタルピー | `h` | J/kg（湿り空気は乾き空気 1 kg あたり。表示は kJ/kg(DA)） | |
| 熱貫流率・UA | `U`、`UA` | W/(m²·K)、W/K | |
| 有効度・NTU | `ε`、`NTU` | 無次元 | `C = ṁ c_p` は熱容量流量（W/K） |
| 回転数・効率・動力 | `n`、`η`、`P` | 1/s、無次元、W | |
| 成績係数 | `COP` | 無次元 | 分母の電力の範囲を書く（15 章） |

## 動かして学ぶ・確かめる問い

どちらもページを書いたあとに足します（既存のソルバー・最適化の資料と同じ型。`tests/test_deep_dive_shape.py` が型を、各ページの試験が数値を見ます）。確かめる問いは 39 ページすべての分を下の表に並べました。ノート（marimo）は、16 の持ち分のすべての分が下の表にあります。

### 動かして学ぶノート

値を動かして確かめるノート（marimo）です。起動の仕方は [`src/marimo/README.md`](../../../src/marimo/README.md) にあります。サイトには載せません。

| 主題 | 対応ページ | ノート |
| --- | --- | --- |
| 湿り空気の状態、コイルの出口、近似式の誤差、標高 | [L1-1](l1-1-psychrometrics.md)・[L1-2](l1-2-air-processes.md)・[L2-1](l2-1-moist-air-formulas.md)・[L3-1](l3-1-moistair-media.md) | `src/marimo/dd_hvac_psychro.py` |
| 熱交換器の UA・有効度・NTU、部分負荷、セルの数 | [L1-3](l1-3-heat-exchanger.md)・[L2-2](l2-2-effectiveness-ntu.md) | `src/marimo/dd_hvac_hx.py` |
| ポンプの運転点、並列・直列、相似則、回転数制御と絞り | [L1-4](l1-4-pump-fan-curve.md)・[L2-3](l2-3-affinity-power.md)・[L3-2](l3-2-fluid-movers.md) | `src/marimo/dd_hvac_pumpfan.py` |
| 壁の熱貫流、断熱の位置、RC の分割、放射の線形化 | [L1-6](l1-6-wall-heat-transmission.md)・[L2-12](l2-12-wall-finite-difference.md)・[L2-13](l2-13-convection-radiation.md) | `src/marimo/dd_hvac_envelope.py` |
| 冷凍サイクルの COP、損失の内訳、過熱・過冷却 | [L1-5](l1-5-refrigeration-cycle.md)・[L2-8](l2-8-cycle-losses.md)・[L3-4](l3-4-r134a-media.md) | `src/marimo/dd_hvac_refcycle.py` |
| 換気の CO2、煙突効果、2 室の時定数 | [L2-15](l2-15-ventilation-co2.md)・[L2-16](l2-16-multizone.md) | `src/marimo/dd_hvac_vent.py` |
| 太陽の位置、面の日射、窓ガラスと庇 | [L1-7](l1-7-solar-position.md)・[L1-8](l1-8-weather-data.md)・[L2-14](l2-14-window-solar-gain.md) | `src/marimo/dd_hvac_solar.py` |
| ヒートポンプの外気温依存、部分負荷、季節の COP、霜取り | [L2-9](l2-9-heat-pump-part-load.md)・[L2-10](l2-10-seasonal-performance.md) | `src/marimo/dd_hvac_heatpump.py` |
| 並列の枝を絞る、弁権限とコイル、閉じた輪の反復 | [L2-4](l2-4-pipe-network.md)・[L2-5](l2-5-control-valve.md)・[L3-3](l3-3-network-pressure.md) | `src/marimo/dd_hvac_network.py` |
| 公称値の書き方、正則化の幅、ニュートン法の初期値、属性 `nominal` | [L2-6](l2-6-nominal-values.md)・[L2-7](l2-7-flow-regularization.md) | `src/marimo/dd_hvac_nominal.py` |
| 蓄熱槽の層の数、数値拡散、陽 Euler の刻み、逆転 | [L2-11](l2-11-stratified-storage.md)・[L3-5](l3-5-storage-components.md) | `src/marimo/dd_hvac_storage.py` |
| 夏の設計日の負荷、熱取得と冷房負荷、設計負荷、同時使用、予熱 | [L1-9](l1-9-heat-load.md)・[L2-17](l2-17-peak-load-sizing.md) | `src/marimo/dd_hvac_loads.py` |
| 窓際の作用温度、重みづけ、暖房の出し方（PMV・PPD は扱わない） | [L2-18](l2-18-thermal-comfort.md)・[L3-12](l3-12-domestic-codes.md) | `src/marimo/dd_hvac_comfort.py` |
| 太陽時と高度の差、日射を読む時刻のずらし、空の温度、ファンの曲線、枝 2 を閉じる VAV | [L3-6](l3-6-weather-reader.md)・[L3-7](l3-7-ahu-vav-assembly.md) | `src/marimo/dd_hvac_tmyvav.py` |
| 地中の壁温と本数、集熱器と止まった水、放熱器の要素の数、PV の傾き、電池の SOC と 1 日の収支 | [L3-10](l3-10-ground-solar-thermal.md)・[L3-11](l3-11-terminals-pv-battery.md) | `src/marimo/dd_hvac_renewables.py` |
| チラーの COP と冷却水温、冷却塔の 3 つの式、氷槽、プラントの 1 日の電力、1 台か 2 台か | [L3-8](l3-8-plant-assembly.md)・[L3-9](l3-9-chiller-cooling-tower.md) | `src/marimo/dd_hvac_plant.py` |

### 確かめる問い

| 持ち分 | ファイル | 種類 | 問いの数 |
| --- | --- | --- | --- |
| 湿り空気（L1-1・L1-2・L2-1・L3-1） | [exercises/psychro.md](exercises/psychro.md) | 手計算・実行・解釈・誤り・段 | 12 |
| 熱交換器（L1-3・L2-2） | [exercises/hx.md](exercises/hx.md) | 手計算・実行・解釈・誤り | 6 |
| ポンプ・ファン（L1-4・L2-3・L3-2） | [exercises/pumpfan.md](exercises/pumpfan.md) | 手計算・実行・解釈・誤り | 9 |
| 配管網と弁（L2-4・L2-5・L3-3） | [exercises/network.md](exercises/network.md) | 手計算・実行・解釈・誤り | 9 |
| 公称値とゼロ流量（L2-6・L2-7） | [exercises/nominal.md](exercises/nominal.md) | 手計算・実行・解釈・誤り | 6 |
| 壁体と熱伝達（L1-6・L2-12・L2-13） | [exercises/envelope.md](exercises/envelope.md) | 手計算・実行・解釈・誤り | 9 |
| 冷凍サイクル（L1-5・L2-8・L3-4） | [exercises/refcycle.md](exercises/refcycle.md) | 手計算・実行・解釈・誤り | 9 |
| 換気と多室（L2-15・L2-16） | [exercises/vent.md](exercises/vent.md) | 手計算・実行・解釈・誤り | 6 |
| 日射と気象（L1-7・L1-8・L2-14） | [exercises/solar.md](exercises/solar.md) | 手計算・実行・解釈・誤り | 9 |
| 気象ファイルと空調機（L3-6・L3-7） | [exercises/tmyvav.md](exercises/tmyvav.md) | 手計算・実行・解釈 | 6 |
| ヒートポンプ（L2-9・L2-10） | [exercises/heatpump.md](exercises/heatpump.md) | 手計算・実行・解釈・誤り | 6 |
| 熱負荷と設備容量（L1-9・L2-17） | [exercises/loads.md](exercises/loads.md) | 手計算・実行・解釈・誤り | 6 |
| 熱的快適と国内の規準（L2-18・L3-12） | [exercises/comfort.md](exercises/comfort.md) | 手計算・実行・解釈・誤り | 6 |
| 蓄熱槽（L2-11・L3-5） | [exercises/storage.md](exercises/storage.md) | 手計算・実行・解釈・誤り | 6 |
| 熱源プラント（L3-8・L3-9） | [exercises/plant.md](exercises/plant.md) | 手計算・実行・解釈・誤り | 6 |
| 地中熱・太陽熱・端末・電気（L3-10・L3-11） | [exercises/renewables.md](exercises/renewables.md) | 手計算・実行・解釈・誤り | 6 |

## この資料の数値

数値例は、この教材で実行した実験の出力です。コードは `src/Python/hvac/`、結果は `data/hvac-<名前>/` にあり、標準ライブラリだけの Python で動きます。omc の結果は版と実行のコマンドを添えて別の記録（`data/hvac-<名前>-omc/`）に残し、公式の記述（手引き・ソース・文書）は出典の番号と確認日をつけて、実行した結果と分けて書きます。確かめていないことは【未確認】とします。
