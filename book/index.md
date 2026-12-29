# 学習目次

建築設備・熱流体を軸に、式を理解する → 部品を選ぶ → 外部と接続する → 検証して運用する順で学ぶ。各章の実行状態は章内と [STATUS](../doc/reports/STATUS.md) を優先し、HTMLが存在することをシミュレーション成功と解釈しない。

- 初級: 01 → 02 → 03 → 04 → 05 → 07 → 08 → 10。まずPythonによる解析解比較を自分で実行する。
- 建築設備実務: 初級 → 06 → 09 → 11〜16 → 20〜22 → 28〜33。外部ライブラリの版と媒体を固定して比較する。
- 連成・研究: 実務 → 23〜27 → 34〜36。誤差・同定・不確かさ・配布条件を記録する。

[HTMLスライド入口](../slides/index.html) / [過去のHostinger移行手順](../doc/setup/hostinger.md) / [用語集](glossary.md) / [参考文献](references.md)

章の外にある 6 つ（章の番号・字数・スライドには入らない）:

- [ソルバーの掘り下げ資料](deep-dive/solvers/index.md)（35 ページ。05 章の続きを、必要なページだけ降りて読む）
- [最適化・スイープ・同定の掘り下げ資料](deep-dive/optimization/index.md)（40 ページ。28・33・36 章の続きを、調べる・合わせる・決めるの順に、必要なページだけ降りて読む）
- [熱流体・設備の物理の掘り下げ資料](deep-dive/hvac/index.md)（39 ページ。09・10・15・36 章が簡略化している所の中身を、必要なページから降りて読む。39 ページはすべて書き、書き手と別のワーカーが、失敗する試験か再計算で再現してから直す監査を 9 回行いました。omc の結果は手元の 1.28.0-dev.beta.2 で、教材と CI の 1.27.2 では未実行です）
- [Modelica 言語と道具の掘り下げ資料](deep-dive/language/index.md)（計画 28 ページ、書いたページ 13。配列と `for`・診断の読み方・名前の出どころの追い方・結果の比較など、03・06・07 章が 1 つずつ書く形で止まった先を、書いたページから降りて読む。準備中のページはリンクなし）
- ソフトを入れる前に: [インストール無しで最初のモデルを動かす](start/browser.md)（ブラウザで RC を動かす入口）
- [付録 A Notebook で学ぶ](appendix/notebooks/index.md)（4 ページ。OMNotebook・Jupyter（Julia）・marimo を比べ、同じ RC を動かして記録と照合する）

ソルバーの掘り下げ資料には、読んだあとに手を動かして確かめる問い（解答つき）があります: [L1](deep-dive/solvers/exercises/l1.md)・[L2](deep-dive/solvers/exercises/l2.md)・[L3](deep-dive/solvers/exercises/l3.md)。 最適化・スイープ・同定の資料にも同じ形の問いがあります: [L1](deep-dive/optimization/exercises/l1.md)・[L2](deep-dive/optimization/exercises/l2.md)・[L3](deep-dive/optimization/exercises/l3.md)。熱流体・設備の物理の資料の問いは [入口](deep-dive/hvac/index.md)の「確かめる問い」の表から 16 本（117 問）に降ります。

## 道筋のどこで章の外へ降りるか

各資料の入口が「どの章の続きか」を書いている所を、道筋ごとに集めた表です。資料は上から順に読むものではなく、必要になったページだけ降ります。L1 は微積分の初歩、L2 は線形代数と微積分、L3 はツールの経験が前提です。ノートは `src/marimo/` の marimo で、手元で動かします（サイトには載りません）。

| 道筋 | ソルバーの資料 | 最適化の資料 | 入口・付録・ノート |
| --- | --- | --- | --- |
| 初級 | 05 章の続きに L1。刻みを大きくすると値が符号を変えて増える理由は [L1-3](deep-dive/solvers/l1-3-explicit-implicit.md)・[L1-5](deep-dive/solvers/l1-5-stiffness.md)、次数は [L1-4](deep-dive/solvers/l1-4-order-accuracy.md)。L2 以降は必要になってから | 降りない（05 章の刻みの掃引の続きは、ソルバーの資料が受ける） | 入口: [ブラウザで動かす](start/browser.md)（ソフトを入れる前。導入は [02 章](chapters/02-environment.md)）。付録: 05 章の RC を読んだ後に [付録 A](appendix/notebooks/index.md)。ノート: `dd_solver_explicit_implicit.py`・`dd_solver_order.py` |
| 建築設備実務 | 症状から選ぶなら [L1-8](deep-dive/solvers/l1-8-choosing.md)。OpenModelica の `-s` は [L3-1](deep-dive/solvers/l3-1-openmodelica-solvers.md)、FMU の中の積分法は [L3-5](deep-dive/solvers/l3-5-fmu-embedded-solvers.md)（21 章の続き） | 16 章の `N_runs × t_run` は [L1-1](deep-dive/optimization/l1-1-sweep-and-doe.md)・[L1-11](deep-dive/optimization/l1-11-cost-reproducibility.md)、22 章の掃引は L1-1、28 章の 1 ステップ MPC の続きは [L1-9](deep-dive/optimization/l1-9-multistep-mpc.md)、33 章は [L1-2](deep-dive/optimization/l1-2-sensitivity.md)・[L1-3](deep-dive/optimization/l1-3-identification.md)・[L1-8](deep-dive/optimization/l1-8-monte-carlo.md) | 付録: 手を動かしたくなったら Jupyter（Julia）か OMNotebook。ノート: `dd_optimization_sweep.py`・`dd_optimization_sensitivity.py`・`dd_optimization_identify.py`・`dd_optimization_mpc.py` |
| 連成・研究 | 25 章の連成の master は [L3-7](deep-dive/solvers/l3-7-master-algorithm.md)（刻みを大きくすると発散する境目）。ほかのツールの積分器を借りるなら [L3-9](deep-dive/solvers/l3-9-borrowing-solvers.md) | 36 章の部屋は [L1-7](deep-dive/optimization/l1-7-pareto-front.md)（パレート前線）・[L2-6](deep-dive/optimization/l2-6-gp-bo.md)・[L2-8](deep-dive/optimization/l2-8-nsga2.md)、33 章の同定は [L2-1](deep-dive/optimization/l2-1-least-squares-qr-svd.md)・[L2-5](deep-dive/optimization/l2-5-bayes.md) | ノート: `dd_solver_cosim.py`・`dd_optimization_pareto.py`・`dd_optimization_identify.py` |

章ごとのノート 36 本（`ch01_*.py`〜`ch36_*.py`）は、どの道筋でも、その章を読むときに開けます。掘り下げ資料のノートは 47 本です。

## 基礎とMSL

1. [Modelicaの全体像と学習経路](chapters/01-learning-path.md)
2. [実行環境を整える](chapters/02-environment.md)
3. [Modelicaの文法と方程式](chapters/03-language.md)
4. [非因果モデリングと接続](chapters/04-acausal.md)
5. [ODE・DAEと数値計算](chapters/05-numerics.md)
6. [再利用できるモデルの設計](chapters/06-design.md)
7. [Modelica Standard Libraryの地図](chapters/07-msl.md)
8. [RC・ばね質点・熱容量を比べる](chapters/08-basic-models.md)
9. [配管の流れと圧力損失](chapters/09-fluid-media.md)
10. [建物の熱と室温制御](chapters/10-building-thermal.md)

## ライブラリとツール選定

11. [Buildings：熱輸送・配管の遅れ・依存の読み方](chapters/11-buildings.md)
12. [IBPSA：共通の核と、派生ライブラリでの読み方](chapters/12-ibpsa.md)
13. [AixLib：低次の建物モデルと HVAC の部品、追加の依存の読み方](chapters/13-aixlib.md)
14. [蒸気サイクルの収支と ClaRa](chapters/14-clara.md)
15. [VCLib と VCLibPy：ヒートポンプの COP](chapters/15-vclib.md)
16. [ライブラリ比較：カタログの表を読み、計算の手間を見積もる](chapters/16-library-comparison.md)
17. [他分野のライブラリ：カタログの分野の語で地図を作り、空白を数える](chapters/17-other-domains.md)
18. [FOSSEE：OpenModelica の公開資料と、この教材との併用](chapters/18-fossee.md)
19. [Modelica とその周りの版の年表：自分の版はどこにあるか](chapters/19-ide-history.md)

## FMI・SSP・連成

20. [FMIとFMUの中身：modelDescription.xml の読み方と、Model Exchange・Co-Simulation の違い](chapters/20-fmi.md)
21. [ModelicaからFMUを書き出す：ThermalPlantの陽Eulerと刻みの誤差](chapters/21-fmu-export.md)
22. [PythonによるFMU実行：modelDescriptionを読み、入力を書いて doStep を呼ぶ](chapters/22-python-fmu.md)
23. [RustとFMUライフサイクル：所有権で、作った順の逆に片付ける](chapters/23-rust.md)
24. [SSPの構造とパラメータ：ZIP のツリーと、部品のつなぎ方](chapters/24-ssp.md)
25. [協調シミュレーションの master：通信刻みと誤差、代数ループ](chapters/25-cosimulation.md)
26. [OpenFOAMと熱境界](chapters/26-openfoam.md)
27. [Rumoca：Rust 製のコンパイラで Decay を解く](chapters/27-rumoca.md)

## 制御・検証・運用

28. [PID・オンオフ・1 ステップ MPC：同一プラントでの比較](chapters/28-controls.md)
29. [Modbus のレジスタ：温度の符号化、float32 のバイト順、FC03 のフレーム](chapters/29-modbus.md)
30. [BACnet の優先度配列：書込み・解除の順と Present_Value](chapters/30-bacnet.md)
31. [KNX の DPT 9.001：2 バイト浮動小数の符号化と量子化誤差](chapters/31-knx.md)
32. [FMU・制御・通信の分離：シミュレーション時刻と壁時計、信号の鮮度](chapters/32-integration.md)
33. [検証・推定・感度・不確かさ：一室の利得と 1R1C の同定](chapters/33-validation.md)
34. [国内外の知財と公開事例：このリポジトリが第三者の資産をどう扱うか](chapters/34-ip-cases.md)
35. [FMUの流通と再現可能性：SHA-256 が保証することと、しないこと](chapters/35-fmu-distribution.md)
36. [総合：一室とヒートポンプの離散熱収支、熱抵抗の掃引、3 方式の比較](chapters/36-integrated-hvac.md)
