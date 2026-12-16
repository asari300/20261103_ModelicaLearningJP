# L3-8 BOPTEST と GenOpt

- 段: L3（実装・仕様・ツール別）
- 前提: [36 統合](../../chapters/36-integrated-hvac.md)、[L1-4 最適化の方法の地図](l1-4-search-methods.md)、[L1-6 大域的な方法](l1-6-global-methods.md)
- 読む時間: 約 25 分
- ここで分かること:
  - BOPTEST（建物の制御の評価の枠組み）が提供するもの（テストケース、KPI、API）と、36 章の評価量との対応
  - GenOpt（外部のシミュレーションを呼ぶ古い最適化プログラム）のアルゴリズムの名前と、L1 の方法との対応
  - 両方のリポジトリの状態（バージョン、最後の release、license）。2026-12-17 に確認
  - この教材で実行していないこと

## 確認の範囲

このページは、公式の文書と GitHub の API を読んだ結果です。確認は 2026-12-17 です。BOPTEST は Docker か Podman を、GenOpt は Java を使いますが、**この教材では両方とも動かしていません（未実行）**。表は公式の記述の対応づけで、動作の確認ではありません。

## BOPTEST

README は、BOPTEST を IBPSA Project 2 の一部として開発していて、以前は IBPSA Project 1 の一部だったと書きます [9]。公式のサイトは、実行環境（RTE）、テストケースのリポジトリ、KPI の報告を提供すると説明し、IBPSA Project 1 の作業パッケージ 1.2 に始まり、Project 2 で続くと書きます [672]。このページは、この範囲より先の Project 1 との関係は書きません。

提供するものは 3 つです。

- **テストケース**: 建物の Modelica モデルを FMU にしたものです。リポジトリの `testcases/` に 12 個のフォルダがあります（`bestest_air`・`multizone_office_simple_air`・`twozone_apartment_hydronic` など）[674]。
- **KPI**: 熱的不快、エネルギー使用、ピーク需要、CO2 排出、運用費用などです [673]。
- **API**: HTTP の REST API です。テストケースの選択、初期化、`advance`（1 刻み進める）、測定値の取得、制御入力の設定、KPI の取得、予報、シナリオ（電力価格、期間、不確かさ）が README にあります [9]。公開のサービスの URL も README にあります。

制御の側は、API で値を読み、入力を送るだけなので、どの言語で書いた制御や最適化器でも、外から動かせる形です。

### 36 章の評価量との対応

| 36 章の量 | 定義 | 近い BOPTEST の KPI | 違い |
| --- | --- | --- | --- |
| 電力量 E | Σ Qheat・dt / COP（kWh） | エネルギー使用（kWh/m²） | KPI は床面積で割る。すべてのエネルギー源を足す |
| 逸脱 | Σ\|e\|・dt（K h） | 熱的不快（K·h/ゾーン） | KPI はゾーンの数で割る。快適な範囲からの逸脱 |
| 逸脱の 2 乗 S2 | Σ e²・dt（K² h） | 該当するコアの KPI なし | S2 は最適化の都合の量 |
| 費用 p×E | p = 30 円/kWh（仮定） | 運用費用（$/m²） | KPI は 3 つの料金の型（一定・中程度に動的・大きく動的）を持つ |
| ピーク | 36 章は計算していない | ピーク需要（kW/m²） | 15 分平均の最大 [673] |

定義は 36 章と [673] の文言から取りました。KPI は面積やゾーンで正規化し、36 章の量は 1 室の合計なので、数字はそのままでは比べられません。評価の重みを足し合わせた J のような量は、BOPTEST のコアの KPI にありません。BOPTEST で評価するときは、コアの KPI の組から、自分の目的関数を作ります。

## GenOpt

GenOpt は、カリフォルニア大学と Lawrence Berkeley National Laboratory が著作権を持つ Java のプログラムで、外部のシミュレーションで評価する目的関数の最小化に使います。マニュアルは、勾配が得られない場合を想定し、入力をテキストで読み、出力をテキストに書くプログラムなら、どれにでもつなげると書きます [676]。連続の変数、離散の変数、両方に対応し、制約は罰則か障壁の関数で扱い、並列にシミュレーションを走らせます [676]。線形・2 次の計画や、勾配が得られる問題向けではない、とも書きます。

つなぐ仕組みは、テキストファイルの差し替えです。入力のテンプレートの中の変数の位置に、最適化器が値を書き込み、コマンドでシミュレーションを起動し、出力のファイルから費用を読みます [676]。README の例のフォルダには、EnergyPlus・IDA・Java・Dymola 用の評価器の名前があります [675]。この教材の Modelica では、`-override`（L3-1）や FMU（L3-2）が、この役を果たします。

### アルゴリズムの名前と L1 の方法

| L1 の方法 | GenOpt のアルゴリズムの名前 | マニュアルの記述 |
| --- | --- | --- |
| 格子（[L1-1](l1-1-sweep-and-doe.md)） | Parametric（1 変数ずつ、または格子 EquMesh） | 1 次元では、複数の局所解が見込まれるときに勧める |
| 黄金分割（[L1-4](l1-4-search-methods.md)） | Golden Section、Fibonacci | 1 変数の区間分割 |
| Nelder–Mead 法（[L1-4](l1-4-search-methods.md)） | Simplex of Nelder and Mead（O'Neill の修正） | 不連続な費用では、勧めない |
| パターン探索（[L1-4](l1-4-search-methods.md)） | Coordinate Search、Hooke–Jeeves（GPS） | Hooke–Jeeves を、微分できない費用に勧める。複数の出発点も可 |
| 多スタート（[L1-6](l1-6-global-methods.md)） | Multi-start GPS | Hooke–Jeeves の複数の出発点 |
| 最急降下（[L1-5](l1-5-gradient-methods.md)） | Discrete Armijo Gradient | 勾配を有限差分で近似する。不連続に弱く、勧めない |
| 差分進化・焼きなまし（[L1-6](l1-6-global-methods.md)） | 該当なし | 粒子群（Particle Swarm Optimization）と、GPS との混合はある |

名前の対応は、マニュアルの目次と各節からです [676]。同じ名前でも、実装の細部はこの教材の自作とは違うので、結果は比べていません。

マニュアルの 4.1.4 は、建物のシミュレーションの目的関数が、積分器の反復回数や刻みの選び方の変化で、設計変数に対して不連続になりうると書きます。L1-4 の数値雑音と同じ話です。4.2 は、微分できない場合や近似誤差を制御できない場合に、混合のアルゴリズム、Hooke–Jeeves（複数の出発点も可）、粒子群を勧め、Nelder–Mead 法と Discrete Armijo Gradient は勧めない、と書きます [676]。

## リポジトリの状態

| リポジトリ | archive | 最後の push | 最新の release | license の識別子 |
| --- | --- | --- | --- | --- |
| project1-boptest | archive ではない | 2026-11-25 | v0.9.0（2025-11-18） | 識別子なし |
| GenOpt | archive ではない | 2016-10-17 | v3.1.1（2016-03-30） | 識別子なし |

GitHub が license を識別子に結びつけられなかった、という意味で、license が無いという意味ではありません。GenOpt の README には、BSD 系の文面があります [675]。BOPTEST の license は【未確認】で、条件の詳細は各リポジトリの文面を読んでください。GenOpt のマニュアルは 3.1.1 の 2016-03-29 付けで、109 ページです [676]。

## 数値例（この教材で実行したもの）

実行したのは、データの取得だけで、BOPTEST も GenOpt も動かしていません（未実行）。

```bash
python3 src/Modelica/optimization-experiments/refresh_optimization_tools.py
python3 src/Python/figures/fig_optimization_tools.py
python3 -m unittest tests/test_optimization_tools_results.py
```

結果は [`data/optimization-tools/`](../../../data/optimization-tools/README.md) にあります。

## よくある誤り

- 「BOPTEST の KPI は 36 章の量と同じ」: 面積・ゾーンで割り、費用は料金の型を持ちます。確認: 式の分母を見る
- 「GenOpt に差分進化がある」: マニュアルの一覧にありません。確認: アルゴリズムの章の目次を見る
- 「古いから動かない」: 最後の push が 2016 年であることは事実ですが、動くかは確かめていません。確認: Java で例を 1 つ動かす

## もっと深く

- 方法の地図: [L1-4](l1-4-search-methods.md)、[L1-6](l1-6-global-methods.md)。評価量の定義: [L1-7](l1-7-pareto-front.md)
- 外部のシミュレーターを呼ぶ形: [L3-1](l3-1-omc-override-sweep.md)、[L3-2](l3-2-fmi-flags.md)
- 道具の現状: [L3-5](l3-5-om-tools.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。
- [9] [BOPTEST README](https://raw.githubusercontent.com/ibpsa/project1-boptest/master/README.md)（確認日 2026-12-03。2026-12-17 に取り直して再確認。Project との関係、API、ディレクトリ）。
- [672] [BOPTEST の公式サイト](https://ibpsa.github.io/project1-boptest/)（確認日 2026-12-17。RTE・テストケース・KPI・Project 1 の作業パッケージ。本文を取得）。
- [673] [BOPTEST: Core KPI Specification and Calculation](https://ibpsa.github.io/project1-boptest/docs-design/core_kpi.html)（確認日 2026-12-17。KPI の定義と単位。本文を取得）。
- [674] [GitHub REST API: ibpsa/project1-boptest](https://api.github.com/repos/ibpsa/project1-boptest)（確認日 2026-12-17。状態と `testcases/` の一覧。`gh api` で読み取り）。
- [675] [GenOpt README](https://raw.githubusercontent.com/lbl-srg/GenOpt/master/README.md)（確認日 2026-12-17。本文を取得）。
- [676] [GenOpt マニュアル 3.1.1（manual.pdf）](https://raw.githubusercontent.com/lbl-srg/GenOpt/master/documentation/manual.pdf)（確認日 2026-12-17。PDF から文字を取り出して読んだ）。
- 【未確認】BOPTEST と GenOpt の実際の動作（Docker・Java を使わず未実行）。GenOpt 以後のリポジトリの更新が互換かどうか。IBPSA Project 1 と Project 2 の関係のうち、公式の文面にない部分。
