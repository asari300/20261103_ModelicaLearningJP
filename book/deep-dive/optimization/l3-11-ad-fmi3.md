# L3-11 自動微分と FMI 3.0: 二重数の勾配、随伴微分の API、tunable

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-3 随伴法](l2-3-adjoint.md)、[L1-5 勾配を使う最適化](l1-5-gradient-methods.md)、[L3-2 FMI のフラグ](l3-2-fmi-flags.md)
- 読む時間: 約 35 分
- ここで分かること:
  - 自動微分（前進モードの二重数）が、手書きの随伴法と 1e-15 の桁で同じ勾配を出し、有限差分は刻みを縮めると 8.7e-2 まで悪化すること
  - FMI 3.0 の方向微分と随伴微分が、前進・後退のどちらに当たるか。仕様の文面で読めること
  - `tunable` の仕様と、OpenModelica 1.27.2 が FMU に書き出す variability（全部 `fixed`）、FMI 3.0 を書き出せないこと
  - FMU を実際に動かして随伴微分と `tunable` を試すことは、していないこと

## 自動微分

L2-3 は暖房のスケジュールの勾配を、随伴法（後退モード）で 1 回の逆向きの計算で求めました。**自動微分**は、プログラムの 1 つ 1 つの演算に微分の規則を当てて、勾配を機械的に作る方法です。総説は [843]、教科書は L2-3 と同じ [572] です。**前進モード**の最も簡単な形が**二重数**で、値 `v` と微分 `d` の組を持つ数の型です。足し算・掛け算・割り算に、`d` を更新する規則を決めます。元のプログラムの計算を書き換えずに、数の型だけ二重数にして走らせると、`d` が出力の微分になります。

この教材では`adjoint.Room.simulate`（L2-3 の陽 Euler の部屋）を一切変えず、二重数を渡しました。パラメータが `N` 個なら、微分の種を 1 つずつ変えた `N` 回の実行で勾配が揃います。随伴法の 1 回の逆向き計算と比べて、パラメータの数に比例する費用です。

| 手法 | 最大相対差 |
| --- | --- |
| 自動微分（N = 8） | 7e-16 |
| 自動微分（N = 96） | 1e-15 |

随伴法の勾配との最大相対差で、倍精度の丸めの大きさです。随伴法の側は L2-3 で有限差分と照合済みです。

有限差分は刻み `h` の選びで結果が変わります（`N = 8`、中心差分と随伴法の最大相対差）。

| h | 最大相対差 |
| --- | --- |
| 1e-1 | 3.2e-14 |
| 1e-3 | 3.5e-12 |
| 1e-5 | 2.3e-10 |
| 1e-7 | 2.2e-8 |
| 1e-9 | 2.4e-6 |
| 1e-11 | 2.8e-4 |
| 1e-13 | 8.7e-2 |

目的関数が 2 次式なので、中心差分の打ち切り誤差は 0 に近く、`h` を縮めるほど丸め誤差が `1/h` で増えます。普通の非線形な問題では、打ち切り誤差と釣り合う最適な `h` があります（L1-5）。自動微分には `h` がありません。ただし L1-15 のとおり、実行した経路だけを微分するので、イベントの時刻の動きは拾いません。

## FMI 3.0 の方向微分と随伴微分

FMI 3.0.2 の仕様 [661] は、2 つの関数を持ちます。`fmi3GetDirectionalDerivative` は、ヤコビアン `J` と方向ベクトルの積 `J·v_seed` を返します（前進モードに当たる）。`fmi3GetAdjointDerivative` は、`v_seedᵀ·J` を返します（後退モードに当たる）。仕様はヤコビアン全体を作るには、方向微分は列ごと、随伴は行ごとに呼べ、目的関数のようにスカラーに畳むなら、随伴の 1 回で済む場合があると例で書きます。使えるかはモデル記述の `providesDirectionalDerivatives`・`providesAdjointDerivatives` が示します [660]。仕様はさらに、随伴微分の用途として逆伝播やパラメータ推定を挙げます。Dymola 2026x の随伴微分は L3-10 に書きました。

Reference FMUs v0.0.42 の `VanDerPol/model.c` [842] は、`getPartialDerivative` という関数に、偏微分の式（`-2·x0·x1·mu - 1`、`mu·(1 - x0²)` など）を手で書いています。ただし、**FMU を実行して、方向微分と随伴微分の値を、有限差分や二重数と照合する実験はしていません**（未実行）。ソースを読んだだけです。

## tunable

FMI 3.0.2 の共通スキーマ [660] は、`variability = tunable` を、イベントの間と通信点の間で一定のパラメータとして定義し、変えられるのは EventMode の中（EventMode がない FMU では通信点）と書きます。変えるときはイベントの時刻で止めて値を変え、再計算して、保存した状態から再開します（ディラックのような急な変化にはならない）。Co-Simulation の API [844] も、`tunable` なパラメータを設定する手順を持ちます。Reference FMUs の `Feedthrough/model.c` [841] は `Float64_tunable_parameter` を持ち、「初期化、インスタンス化直後、イベントモードでだけ設定できる」というエラーの文を、条件に合わない設定に返します（モデル交換の場合）。これらは文書とソースの記述です。

OpenModelica 1.27.2 は、手元で、6 通りのパラメータの書き方を FMI 2.0 の FMU として書き出しました（`ExtraExperiments.TunableProbe`）。`modelDescription.xml` を読んだ結果です。

| 書き方 | causality | variability |
| --- | --- | --- |
| parameter C = 1000 | parameter | fixed |
| parameter G = 10 | parameter | fixed |
| annotation(Evaluate = false) | parameter | fixed |
| G2 = 2*G (depends on a parameter) | calculatedParameter | fixed |
| fixed = false (initial equation) | calculatedParameter | fixed |
| Integer parameter | parameter | fixed |

どれも `fixed` でした。`Evaluate = false` を付けても変わりません。ソース（v1.27.2）では、`SimCodeUtil.mo` が変数の variability を決める所に `// TODO SimCodeVar.TUNABLE()` と書かれ [839]、テンプレート `CodegenFMUCommon.tpl` には `tunable` を出力する分岐があるが [840]、`getVariability2` に `TUNABLE` が渡されない形でした。FMI 3.0 は、`buildModelFMU(version="3.0")` に `Error: Unknown FMU version 3.0. Only version 1.0 & 2.0 are supported.` と返し、書き出せませんでした。したがって、OpenModelica で `tunable` を持つ FMU を作ることも、FMI 3.0 の随伴微分を提供する FMU を作ることも、この版では上の書き方と呼び方の範囲ではできませんでした。パラメータを変えて繰り返し動かすなら、L3-1 の `-override` か、パラメータを入力に出す形になります。

## まだ扱っていません

後退モードの自動微分（テープ）、ソースの変換による自動微分、自動微分のライブラリ、FMU の方向微分・随伴微分と `tunable` の実行（未実行）。

## 数値例（この教材で実行したもの）

Python の部分は標準ライブラリだけです（手元で実行、Python 3.14.7、乱数なし）。コードは [`autodiff.py`](../../../src/Python/optimization/autodiff.py)（[`adjoint.py`](../../../src/Python/optimization/adjoint.py) の部屋を、変えずに呼ぶ）、OpenModelica の部分は [`ExtraExperiments.mo`](../../../src/Modelica/optimization-experiments/ExtraExperiments.mo) と [`refresh_optimization_extra_b.py`](../../../src/Modelica/optimization-experiments/refresh_optimization_extra_b.py)（手元の omc 1.27.2 で 1 回実行、CI では回していない）、結果は [`data/optimization-extra-b/`](../../../data/optimization-extra-b/README.md) の `ad_*.csv`・`omc_tunable_probe.csv`・`omc_fmi3_export.csv` です。

```bash
python3 src/Python/figures/fig_optimization_extra_b.py
python3 -m unittest tests/test_optimization_extra_b.py
```

試験は二重数の勾配が随伴法と 1e-12 以内で合うこと、二重数の四則と `exp`・`sin` の微分が閉形式と合うこと、`omc_*.csv` の値がページの表と合うことを確かめます。

## よくある誤り

- 自動微分を近似だと思う: 丸めの範囲で厳密。ただし経路が変わる所（イベント）の微分は拾わない。確認: 差分との照合
- 随伴微分を方向微分の言い換えと考える: 向きが逆で、使い分けは出力と入力の数による。確認: 仕様の例
- `Evaluate = false` を付ければ FMU で `tunable` になると考える: omc 1.27.2 は `fixed` のまま。確認: `modelDescription.xml`
- FMU が `providesAdjointDerivatives` を宣言していれば値が正しいと考える: ここでは実行していない。確認: 有限差分との照合
- 1 回の h の差分で、微分の正しさを確かめる: 8.7e-2 まで悪化した。確認: h を変えた掃引

## もっと深く

- 前のページ: [L2-3](l2-3-adjoint.md)（随伴法）、[L3-2](l3-2-fmi-flags.md)（FMI のフラグ）、[L3-3](l3-3-omc-forward-sensitivity.md)（前進感度）
- 関連: [L1-15](l1-15-noise-events.md)（イベントのある関数の微分）、[L3-10](l3-10-commercial-more.md)（Dymola の随伴微分）
- ソルバーの資料: [感度方程式を積分器に足す](../solvers/l2-12-sensitivity.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。Python 3.14.7 と OpenModelica 1.27.2 で実行（手元）。FMU は実行していません。
- [572] [Griewank・Walther（2008）Evaluating Derivatives（SIAM、第 2 版）](https://doi.org/10.1137/1.9780898717761)（確認日 2026-12-17。書誌だけ。L2-3 と同じ）。
- [843] [Baydin ほか（2018）Automatic differentiation in machine learning: a survey（arXiv 1502.05767）](https://arxiv.org/abs/1502.05767)（確認日 2026-12-17。要旨。概要ページだけ確認し、本文は読んでいない）。
- [660] [FMI 3.0.2 共通スキーマ（2_4_common_schema.adoc）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_4_common_schema.adoc)（確認日 2026-12-17。`tunable` の定義、`providesAdjointDerivatives`。本文を取得）。
- [661] [FMI 3.0.2 共通の仕組み（2_2_common_mechanisms.adoc）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_2_common_mechanisms.adoc)（確認日 2026-12-17。方向微分・随伴微分の節を読んだ）。
- [844] [FMI 3.0.2 Co-Simulation API（4_2_co-simulation_api.adoc）](https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc)（確認日 2026-12-17。一部。`tunable` のパラメータの設定に触れた行だけ読んだ）。
- [839] [OpenModelica v1.27.2 SimCodeUtil.mo](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/SimCode/SimCodeUtil.mo)（確認日 2026-12-17。一部。variability を決める関数の周りだけ読んだ）。
- [840] [OpenModelica v1.27.2 CodegenFMUCommon.tpl](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/Template/CodegenFMUCommon.tpl)（確認日 2026-12-17。一部。`variability` を出力する関数の周りだけ読んだ）。
- [841] [Reference FMUs v0.0.42 Feedthrough/model.c](https://raw.githubusercontent.com/modelica/Reference-FMUs/v0.0.42/Feedthrough/model.c)（確認日 2026-12-17。一部。`Float64_tunable_parameter` の周りだけ読んだ。実行していない）。
- [842] [Reference FMUs v0.0.42 VanDerPol/model.c](https://raw.githubusercontent.com/modelica/Reference-FMUs/v0.0.42/VanDerPol/model.c)（確認日 2026-12-17。一部。`getPartialDerivative` の周りだけ読んだ。実行していない）。
- 【未確認】[843] の本文。FMU の方向微分・随伴微分の実行時の値。`tunable` の FMU を実行したときの振る舞い。OpenModelica の今後の版の対応。
