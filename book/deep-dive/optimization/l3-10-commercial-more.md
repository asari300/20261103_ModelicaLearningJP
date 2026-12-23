# L3-10 商用ツールの対応表の補遺: Amesim・MapleSim・Dymola の追加分

- 段: L3（実装・仕様・ツール別）
- 前提: [L3-7 商用ツールの対応表](l3-7-commercial.md)、[L1-1](l1-1-sweep-and-doe.md)、[L1-4](l1-4-search-methods.md)。Modelica か 1D シミュレーションのツールを 1 つ使った経験
- 読む時間: 約 20 分
- ここで分かること:
  - L3-7 が取れなかった Amesim と MapleSim について、公式の公開ページが書いていること、書いていないこと
  - Dymola の最新版のページと、DLR の Optimization ライブラリの紹介が書くこと（L3-7 の記述は広げず、新しく取ったページ分だけ）
  - SimulationX は公式ページが自動取得を断ったので、何も書けなかったこと

## 先に断ること

このページに実験はありません。表の語は公式の公開ページの語を言い換えたもので、**どのツールも実行していません**（未実行）。ログインが要る文書、ライセンスが要る文書は読んでいません。公式でない再掲（大学や販売店の転載、解説記事）は、公式の記述として使いません。ページの更新日、版の表示がないものは、その旨を書きます。

L3-7 はDymola・Modelon・MATLAB / Simulink・Wolfram System Modeler を扱い、MapleSim・SimulationX・Amesim・Dymola の Optimization ライブラリを「入れなかったもの」に挙げていました。ここはその続きです。

## 表: 公開ページが書くこと

| ツール | 公開ページの記述 | 出典 |
| --- | --- | --- |
| Amesim | 製品ページは、性能の最適化と設計空間の探索を機能に挙げる。算法の名前はない | [832]（本文） |
| Amesim | 設計探索の紹介（2016 年）は、実験計画、NLPQL か遺伝的アルゴリズムによる最適化、Monte Carlo によるロバスト性の評価を挙げる | [833]（本文） |
| MapleSim | 解析と最適化の紹介は、Maple の数学の道具で、同調質量ダンパの最適な値を求める | [834]（本文） |
| MapleSim | モデルの当てはめの例は、測定値から Maple の最適化の道具で最良のパラメータを求める | [835]（本文） |
| Maple | Optimization パッケージは線形・二次・非線形の計画と最小二乗を解く。`LPSolve` は整数計画を受け付け、`NLPSolve` は限られた場合に大域探索を持つ | [836]（本文） |
| Dymola | 最新版のページは、較正・掃引・Monte Carlo・最適化の設定の保存と、最適化の画面の改良を挙げる。標準の版で最適化できるパラメータは 3 つまで、それ以上は Optimization の option が要る | [837]（本文） |
| Dymola | 2026x の記述は、ODE の随伴微分を解析的に作り `fmi3GetAdjointDerivative` を効率よくすると書く | [837]（本文） |
| Dymola | DLR の Optimization ライブラリ（開発元の SCIL のページ）は、連続と離散のパラメータ、複数の運転点、最適制御、並列の評価を挙げる。販売元は LTX と Dassault Systemes | [838]（本文） |

## Amesim

Siemens の製品ページ [832] は、「解析と最適化の道具」と「設計空間の探索」を挙げます。算法の名前、パラメータの数、勾配を使うかは書いていません。2016 年のブログ [833] は、LMS Imagine.Lab 15（当時の版）の設計探索の道具を紹介し、実験計画、NLPQL か遺伝的アルゴリズムによる最適化、Monte Carlo を挙げます。NLPQL は逐次二次計画法の一種の名前です（L2-2 の SQP に当たる）が、これは 2016 年の版の記述で、今の版の機能の一覧ではありません。製品の設計探索のページ（plm 側の URL）は 404 を返し、最適化専用の公式ページは取れませんでした。

## MapleSim と Maple

MapleSim の製品ページと機能のページは「最適化」の語を一般的な意味でしか使っていません（掃引・較正の機能名はなし）。「解析と最適化」の紹介 [834] は、同調質量ダンパの最適な値を Maple の数学の道具で求める例です。モデルの当てはめの例 [835] も、Maple の最適化の道具を使うと書きます。つまり MapleSim 自身の最適化の機能名ではなく、親製品の Maple の道具を呼ぶ使い方です。

Maple の Optimization パッケージの手引き [836] は、線形計画・二次計画・非線形計画・最小二乗と NAG の算法を書き、`LPSolve` が整数計画を受け付けること、`NLPSolve` が限られた場合に大域探索を持つことを書きます。これは Maple の手引きで、MapleSim のモデルにそのまま使えるかは書いていません（確認していない）。L2-12 の混合整数は、整数の変数を持つ最適化という点では `LPSolve` の整数計画に当たります。ただし L2-12 の緩和は `0.002 q²` の項を持つ凸な二次計画で、手引きが `LPSolve` について書くのは整数計画を受け付けることまでです（二次の目的で受けるかは書いていません）。算法名のページ（`Optimization/Methods`）は 410 で取れませんでした。

## Dymola の追加分

最新版のページ [837] は、リリースごとの記述を並べます。取れたのは次の点です。2025x Refresh 1 でパラメータ最適化の画面が新しくなり、標準のライセンスでは 3 パラメータまで、それ以上は Optimization の option が要る。2026x で、ODE の問題の随伴微分を解析的に作り、`fmi3GetAdjointDerivative` を効率よくする（L3-11 の FMI 3.0 の随伴微分に当たる）。較正・掃引・Monte Carlo・最適化の設定を保存できる。2027x は 2026-11-27 から一般提供と書かれています。いずれもページの記述で、手元の確認ではありません。

DLR の SCIL のページ [838] は、DLR Optimization ライブラリを、連続と離散のパラメータ、複数の運転点、最適制御、対話の実行、並列のシミュレーションを持つものとして紹介し、Dassault Systemes と LTX で入手できると書きます。開発元のページで、Dymola の公式の手引きではありません。Dymola の製品ページ（最適化専用の URL）は 404 でした。L3-7 の Dymola の記述は広げていません。

## 取れなかったもの

SimulationX は、公式のドメインへ行くと別の会社のドメインへ移され、自動取得に 403 を返しました。取得できなかったので、SimulationX については何も書きません（未取得）。回避の取得はしていません。検索結果に出た大学の文書や販売店の紹介は、公式でないので使っていません。

## 読み方

この表の機能名が、この教材のどの方法に当たるかを、次のように読めます。ただし、名前が同じでも実装の中身（収束の判定、勾配の取り方）は文書に書かれていません。

- 実験計画・掃引: [L1-1](l1-1-sweep-and-doe.md)
- NLPQL（逐次二次計画）: [L2-2](l2-2-kkt-sqp-interior-point.md)。遺伝的アルゴリズム: [L1-6](l1-6-global-methods.md)
- Monte Carlo によるロバスト性: [L1-8](l1-8-monte-carlo.md)、[L2-11](l2-11-uncertain-opt.md)
- 整数計画: [L2-12](l2-12-mixed-integer.md)。随伴微分: [L2-3](l2-3-adjoint.md)、[L3-11](l3-11-ad-fmi3.md)

## 数値例（この教材で実行したもの）

実験はありません。表の元の `data/optimization-extra-b/commercial_b.csv` と、ページの表を試験が照合します。

```bash
python3 -m unittest tests/test_optimization_extra_b.py   # 表の行と出典・CSV の一致（通信しない）
```

## よくある誤り

- 公式ページに名前があることを、そのツールで実際に動くことと読む: どれも未実行。確認: 自分のライセンスで動かす
- 2016 年のブログの記述を、今の版の機能の一覧にする: 版が当時のもの。確認: 製品の今の文書
- 親製品（Maple）の手引きを、子の製品（MapleSim）の機能とみなす: 同じとは書いていない。確認: 子の製品の文書
- 取れなかったことを、機能が無いことと読む: SimulationX は 403 で未取得。確認: 取得できた文書の範囲

## もっと深く

- 前のページ: [L3-7](l3-7-commercial.md)（Dymola・Modelon・MATLAB・Wolfram）、[L3-6](l3-6-py-libs.md)（Python のライブラリ）
- 関連: [L3-8](l3-8-boptest-genopt.md)（外部の最適化ツール）、[L3-11](l3-11-ad-fmi3.md)（FMI 3.0 の随伴微分）
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。実行はしていません（文書の取得だけ）。
- [832] [Siemens Simcenter Amesim（製品ページ）](https://www.siemens.com/en-us/products/simcenter/systems-simulation/amesim/)（確認日 2026-12-17。本文を取得。版の表示なし）。
- [833] [Siemens ブログ Discover the design exploration tools of Simcenter Amesim（2016-10-11）](https://blogs.sw.siemens.com/simcenter/discover-the-design-exploration-tools-of-simcenter-amesim/)（確認日 2026-12-17。本文を取得。2016 年の記事で LMS Imagine.Lab 15 の時点）。
- [834] [Maplesoft MapleSim How to Analyze & Optimize](https://de.maplesoft.com/products/maplesim/demo/player/ResourceCenter/AnalyzeOptimize.aspx)（確認日 2026-12-17。本文を取得。Maplesoft の公式ドメイン配下の地域のホスト `de.`。ページ自身の canonical も同じ URL）。
- [835] [Maplesoft MapleSim Model Fitting（モデルギャラリー）](https://cn.maplesoft.com/products/maplesim/gallery/fitted_model.aspx)（確認日 2026-12-17。本文を取得。同じく地域のホスト `cn.`）。
- [836] [Maple のヘルプ Optimization パッケージ](https://www.maplesoft.com/support/help/Maple/view.aspx?path=Optimization)（確認日 2026-12-17。本文を取得。Maple の手引きで MapleSim のものではない）。
- [837] [Dassault Systemes Dymola Latest Release](https://www.3ds.com/products/catia/dymola/latest-release)（確認日 2026-12-17。本文を取得）。
- [838] [DLR SCIL Optimization（シミュレーションライブラリ）](https://scil.dlr.de/simulationsbibliotheken/kommerziell-verfuegbar/optimization/)（確認日 2026-12-17。本文を取得。開発元のページ）。
- 【未確認】SimulationX の最適化機能（403 で未取得）。Amesim の今の版の算法の一覧。MapleSim のパラメータ最適化の専用機能。Dymola の Optimization ライブラリの手引き（公開の文書なし）。
