# L3-6 SciPy・SALib・pyDOE・Optuna の対応表

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-1](l1-1-sweep-and-doe.md)、[L1-2](l1-2-sensitivity.md)、[L1-4](l1-4-search-methods.md)、[L1-5](l1-5-gradient-methods.md)、[L2-4](l2-4-sobol.md)。Python の関数呼び出しが読めること
- 読む時間: 約 35 分
- ここで分かること:
  - SciPy・SALib・pyDOE・Optuna・pymoo の公式の記述（版と既定値）と、保守の状態（PyPI と GitHub の日付）
  - この教材が標準ライブラリで自作した方法に、どの関数・クラスが当たるか
  - 自作と同じ点・違う点（ソースを読んで確かめられた範囲だけ）

## 先に断ること

このページの表は、公式のソースと文書の記述です。ライブラリは 1 つも依存に入れておらず、実行していません（未実行）。依存を足す判断が出ていないためです。呼び出しの形は、公式の文書にある例の引用で、この教材で動くと確かめたコードではありません。

文書は `curl -sL` で本文を取得し、表の語句を grep で確かめました（確認日は出典の節）。出典の欄の（本文）は、そのファイルを読んだ印です。版は SciPy 1.18.1、SALib 1.6.0、pyDOE 1.8.0、Optuna 5.1.0、pymoo 0.6.2 のタグで、既定値は版で変わります。優劣と推奨は書きません。

## 保守の状態

PyPI の JSON と GitHub の API の応答です（表の元は [`py_packages.csv`](../../../data/optimization-tools-libs/py_packages.csv)）。日付の事実だけを書き、「保守されている」とは判断しません。

| パッケージ | PyPI の最新 | リリース日 | GitHub | archived | 最後の push | 出典 |
| --- | --- | --- | --- | --- | --- | --- |
| scipy | 1.18.1 | 2026-08-21 | scipy/scipy | false | 2026-12-15 | [717]（本文）・[470]（本文） |
| SALib | 1.6.0 | 2026-09-19 | SALib/SALib | false | 2026-12-16 | [726]（本文） |
| pyDOE | 1.8.0 | 2026-11-27 | pydoe/pydoe | false | 2026-12-14 | [730]（本文） |
| pyDOE2 | 1.3.0 | 2020-01-27 | clicumu/pyDOE2 | false | 2023-10-13 | [731]（本文） |
| pyDOE3 | 1.6.2 | 2026-01-12 | relf/pyDOE3 | true | 2026-02-09 | [732]（本文） |
| optuna | 5.1.0 | 2026-11-16 | optuna/optuna | false | 2026-12-11 | [740]（本文） |
| pymoo | 0.6.2 | 2026-06-28 | the-dual-space/pymoo | false | 2026-12-13 | [742]（本文） |
| scikit-optimize | 0.10.2 | 2024-06-04 | scikit-optimize/scikit-optimize | true | 2024-02-23 | [743]（本文） |
| scikit-optimize | 0.10.2 | 2024-06-04 | holgern/scikit-optimize | false | 2024-06-04 | [743]（本文） |

名前の食い違いが 4 つあります。旧名 tisimst/pyDOE の API は pydoe/pydoe の応答を返します [730]。pyDOE2 の API は pydoe/pydoe の fork と答えます [731]。anyoptimization/pymoo の API は the-dual-space/pymoo の応答を返します [742]。scikit-optimize の PyPI の 0.10.2 は holgern/scikit-optimize を指し、元のリポジトリは archived です [743]。SALib は PyPI の 1.6.0 が GitHub の最新リリース v1.5.2（2025-10-12）より新しく、タグ v1.6.0 は在ります [726]。

## SciPy

`scipy.optimize` と `scipy.stats.qmc` です。`minimize` は method を選ぶ関数で、選ばなければ問題の形（制約・境界）から決まります [710]。この教材の L1-4・L1-5 は黄金分割・Nelder–Mead 法・最急降下・ニュートン法・BFGS を別々に書きましたが、SciPy ではどれも `minimize` の method の名前です。`tol` を 1 つ渡すと、各 method の許容誤差がその値になります。細かく決めるときは、method ごとの `options` を使います [710]。

| 名前 | 公式の記述（既定・助言） | 出典 |
| --- | --- | --- |
| `minimize`（method なし） | 制約があれば SLSQP、境界だけなら L-BFGS-B、どちらも無ければ BFGS。`tol` は各 method の許容誤差に配られる | [710]（本文） |
| `minimize`（Nelder-Mead） | `xatol`・`fatol` が 1e-4、`adaptive=False`。係数は 1・2・0.5・0.5 | [711]（本文） |
| `minimize`（BFGS） | `gtol` が 1e-5（無限大ノルム）、強 Wolfe 条件の直線探索。`jac` を渡さないと前進差分（絶対刻み √eps） | [711]（本文）・[710]（本文） |
| `least_squares` | 既定は `trf`。`lm` は MINPACK の Levenberg–Marquardt で、境界は扱えず、小さな制約なしの問題に通常いちばん効率がよい。`ftol`・`xtol`・`gtol` は 1e-8、`jac='2-point'` | [712]（本文） |
| `differential_evolution` | `best1bin`、個体数は 15×変数の数、`tol` 0.01、`mutation=(0.5, 1)`、`recombination` 0.7、`init='latinhypercube'`、`polish=True`（L-BFGS-B） | [713]（本文） |
| `dual_annealing` | `maxiter` 1000、`initial_temp` 5230、`visit` 2.62、`accept` -5.0。局所探索は L-BFGS-B | [714]（本文） |
| `shgo` | `n` 100、`iters` 1、`sampling_method='simplicial'`（`sobol`・`halton` もある） | [715]（本文） |
| `qmc.LatinHypercube` | `scramble=True`（区間の中で乱数）、`strength=1`、`optimization=None` | [716]（本文） |
| `qmc.Sobol` | `scramble=True`。点の数が 2 のべきでないと、バランスの性質が成り立たないと警告する | [716]（本文） |

## SALib

標本を作る `sample` と、結果を読む `analyze` が組になっています。シミュレーションは利用者が回し、標本の行を順にモデルへ入れて、出力の列を `analyze` に渡します [718]。Sobol の標本は内部で SciPy の `qmc.Sobol` を呼ぶので、SALib は SciPy に依存します [722]。v1.5.2（L2-4 が読んだ版）と v1.6.0 の標本の関数は、差分を取ると同一で、解析の関数は import と分散がほぼ 0 のときの保護が違うだけでした [722]・[723]。

| 名前 | 公式の記述（既定・式） | 出典 |
| --- | --- | --- |
| `sample.sobol`・`analyze.sobol` | 第 2 次指数ありが既定で行数は N(2D+2)、なしで N(D+2)。標本は `qmc.Sobol` のスクランブルつき。1 次は mean(B(AB−A))/V、全効果は ½ mean((A−AB)²)/V。V は A と B を合わせた `np.var`。`num_resamples` 100 | [722]（本文）・[723]（本文） |
| `sample.saltelli` | 1.4.6 から非推奨。README の例はこちらを使う | [724]（本文）・[718]（本文） |
| `sample.morris`・`analyze.morris` | `num_levels` 4、行数 N(g+1)、Δ = num_levels/(2(num_levels−1))。`mu_star` は絶対値の平均、`sigma` は ddof=1、`mu_star_conf` はブートストラップ。`optimal_trajectories` は既定で無し | [719]（本文）・[720]（本文）・[721]（本文） |
| `sample.latin` | 各区間 1/N の中で一様に取り、軸ごとに並べ替える | [725]（本文） |
| そのほかの手法 | eFAST・RBD-FAST・Delta・DGSM・Shapley・HDMR・PAWN などの名前 | [718]（本文） |

## pyDOE

実験計画法の部品集です。L1-1 の格子とラテン超方格のほか、要因計画・応答曲面の設計・Sobol 列まで、README が名前を並べています [727]。

| 名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| `fullfact(levels)` | 各因子の水準の数の配列から、水準を 0〜k−1 にコード化した全組合せを返す | [729]（本文） |
| `lhs(n, samples=None, criterion=None, iterations=None, seed=None)` | `n` が因子の数、`samples` の既定は `n`。`criterion` が無ければ区間の中で一様に取って並べ替える。`center`・`maximin`・`centermaximin`・`correlation` があり、`iterations` の既定は 5 | [728]（本文） |
| 機能の一覧 | `fracfact`・`pbdesign`・`bbdesign`・`ccdesign`・Sobol 列・`morris_sampling`・`saltelli_sampling` など | [727]（本文） |

## Optuna と pymoo

Optuna は、目的関数 `objective(trial)` の中で `trial.suggest_*` により値を受け取り、`study.optimize` が `n_trials` 回呼ぶ形です [733]。次の点を選ぶ規則がサンプラーで、既定は TPE です [735]。`seed` の既定は無し（None）なので、再現するには自分で渡す必要があります [736]。L1-11 の「種を残す」に当たります。pymoo は多目的の進化計算が中心で、この教材では NSGA-II の既定値だけを引きました [741]。

| 名前 | 公式の記述（既定） | 出典 |
| --- | --- | --- |
| サンプラーの既定 | 指定しないと `TPESampler` | [735]（本文） |
| `TPESampler` | `n_startup_trials` 10、`n_ei_candidates` 24、`seed` なし | [736]（本文） |
| `GPSampler` | `n_startup_trials` 10。核は Matérn ν=2.5、ハイパーパラメータは周辺対数尤度の最大化、単目的の獲得関数は logEI | [738]（本文） |
| `QMCSampler` | `qmc_type="sobol"`、`scramble=False` | [739]（本文） |
| `NSGAIISampler` | 個体数 50、`crossover_prob` 0.9、`swapping_prob` 0.5。交叉の既定は一様交叉、`mutation_prob` は 1/パラメータ数 | [737]（本文）・[640]（本文） |
| サンプラーの一覧 | CmaEs・Grid・Random・BruteForce・NSGAIII ほか | [734]（本文） |
| pymoo の `NSGA2` | `pop_size` 100、`SBX(eta=15, prob=0.9)`、`PM(eta=20)` | [741]（本文）・[643]（本文） |

## 公式の文書にある呼び出しの形（この教材では実行していない）

公式の例を、そのまま引用します。この教材で実行して確かめたものではありません。

```python
# SciPy 1.18.1 の minimize の docstring。未実行
res = minimize(rosen, x0, method='Nelder-Mead', tol=1e-6)

# SALib 1.6.0 の README。未実行
param_values = saltelli.sample(problem, 1024)
Y = Ishigami.evaluate(param_values)
Si = sobol.analyze(problem, Y, print_to_console=True)

# Optuna 5.1.0 の README。未実行
study = optuna.create_study()
study.optimize(objective, n_trials=100)
```

## 使う前に確かめること

ライブラリの既定値は、この教材の自作とは別の選択の束です。採用するときは、版を固定すること、乱数の種と評価回数を記録すること、既定値を調べて報告に書くことが先です。自作との比較は、同じ評価回数で行います（L2-6・L2-8 の流儀）。ここでは、そのどれも実行していません。

## この教材の実装との対応

実装は [`src/Python/optimization/`](../../../src/Python/optimization/doe.py)（標準ライブラリだけ）にあります。「同じ点」は、ライブラリのソースと自作のコードを読み比べて確かめた範囲です。同じ入力から同じ数字が出るかは、確かめていません。

| ライブラリの名前 | この教材の実装 | 同じ点・違う点 | 実験のページ |
| --- | --- | --- | --- |
| SALib の `sample.latin`、SciPy の `LatinHypercube`、pyDOE の `lhs` | `doe.py` の `latin_hypercube(n, k, rng)` | 区間に分け、区間の中で一様に取り、軸ごとに並べ替える点は SALib と同じ。引数の順は、pyDOE が（因子数, 点数）、この教材は（点数, 因子数） | [L1-1](l1-1-sweep-and-doe.md) |
| pyDOE の `fullfact` | `doe.py` の `grid_sweep` | 全組合せである点は同じ。pyDOE は水準を 0〜k−1 にコード化し、この教材は値そのもの | [L1-1](l1-1-sweep-and-doe.md) |
| SALib の Morris | `sensitivity.py` の `morris` | 水準 4、Δ = 2/3、`mu_star` は絶対値の平均、`sigma` は ddof=1、行数 r(k+1) は同じ。最適な軌道の選択・グループ・ブートストラップの区間は、この教材に無い | [L1-2](l1-2-sensitivity.md) |
| SALib の Sobol | `sobol.py` の `estimate` | 1 次と全効果の 2 式と、V を A と B で作る点は同じ。SALib は既定で第 2 次も出して N(2D+2)、この教材は N(k+2)。標本は、SALib がスクランブルつきの準乱数、この教材は擬似乱数 | [L2-4](l2-4-sobol.md)（読んだ版は [577]（本文）・[578]（本文）） |
| `minimize` の Nelder-Mead | `search.py` の `nelder_mead` | 係数 1・2・1/2・1/2 は同じ。停止は、SciPy が `xatol`・`fatol` 1e-4、この教材が `ftol` 1e-12・`xtol` 1e-8 | [L1-4](l1-4-search-methods.md) |
| `minimize` の BFGS | `gradient.py` の `minimize` | 準ニュートン法の BFGS は同じ。直線探索は、SciPy が強 Wolfe 条件、この教材が Armijo の後退探索。差分は、SciPy が前進差分、この教材が中心差分 | [L1-5](l1-5-gradient-methods.md) |
| `least_squares`（`trf`・`lm`） | `identify.py` の `gauss_newton`、`gradient.py` の `levenberg_marquardt` | どちらも自作は Gauss–Newton と LM の系統。`trf` の中身と停止基準の対応は読んでいない | [L1-3](l1-3-identification.md)・[L2-1](l2-1-least-squares-qr-svd.md) |
| `differential_evolution` | `globalopt.py` の `differential_evolution` | 差分進化の系統は同じ。自作は rand/1/bin、F 0.5、CR 0.9 の固定。SciPy の既定は best1bin、F を (0.5, 1) で振り、recombination 0.7、最後に L-BFGS-B で仕上げる | [L1-6](l1-6-global-methods.md) |
| `minimize` の SLSQP | `kkt.py` の `sqp` | 制約があるときの既定が SLSQP。自作は等式の KKT 系へのニュートン法で、SLSQP の中身は読んでいない | [L2-2](l2-2-kkt-sqp-interior-point.md) |
| Optuna の `GPSampler` | `gpbo.py` の `GP`・`expected_improvement` | 期待改善量を使う点は同じ（Optuna は logEI）。自作は二乗指数の核・固定の長さの尺度・nugget 1e-6、Optuna は Matérn ν=2.5 で尤度を最大化 | [L2-6](l2-6-gp-bo.md) |
| pymoo の `NSGA2`、Optuna の `NSGAIISampler` | `nsga2.py` | SBX の η 15・確率 0.9・突然変異の η 20 は、自作と pymoo が同じ。Optuna の既定は一様交叉。個体数は pymoo 100、Optuna 50、自作 40 | [L2-8](l2-8-nsga2.md) |

## 数値例（この教材で実行したもの）

新しい実験はありません。保守の状態の表は `data/optimization-tools-libs/py_packages.csv` と一致します。「同じ点」に書いた自作の値（Δ、F・CR、η、許容誤差）は、実装のソースの文字列と照合します。ライブラリの記述は公式のソースで、未実行です。

```bash
python3 -m unittest tests/test_optimization_tools_tables.py   # 表の行と出典・CSV・自作の値の一致（通信しない）
```

## よくある誤り

- 「SciPy の `differential_evolution` は L1-6 の差分進化と同じ」: 既定の戦略・F・CR・個体数・仕上げが違います [713]。同じ成功率になるかは比べていません。
- 「SALib は第 2 次指数なしの N(k+2) で動く」: 既定は第 2 次ありで N(2D+2) です [722]。`calc_second_order=False` を渡したときの行数です。
- 「`lhs(10, 5)` は 10 点 5 因子」: pyDOE の第 1 引数は因子の数です [728]。
- 「pyDOE は 1 つ」: PyPI に pyDOE・pyDOE2・pyDOE3 があり、日付と archived が違います（上の表）。

## もっと深く

- 関連: [L1-1](l1-1-sweep-and-doe.md)（掃引・ラテン超方格）、[L1-6](l1-6-global-methods.md)（差分進化）、[L2-6](l2-6-gp-bo.md)、[L2-8](l2-8-nsga2.md)
- 商用ツールの対応: [L3-7 商用ツールの対応表](l3-7-commercial.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。ライブラリは実行していない。
- [710] [SciPy v1.18.1 `optimize/_minimize.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_minimize.py)（確認日 2026-12-17。method の一覧、method なしの選び方。本文を取得）。
- [711] [SciPy v1.18.1 `optimize/_optimize.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_optimize.py)（確認日 2026-12-17。Nelder–Mead と BFGS の既定。本文を取得）。
- [712] [SciPy v1.18.1 `optimize/_lsq/least_squares.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_lsq/least_squares.py)（確認日 2026-12-17。method と既定。本文を取得）。
- [713] [SciPy v1.18.1 `optimize/_differentialevolution.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_differentialevolution.py)（確認日 2026-12-17。既定と停止の判定。本文を取得）。
- [714] [SciPy v1.18.1 `optimize/_dual_annealing.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_dual_annealing.py)（確認日 2026-12-17。既定。本文を取得）。
- [715] [SciPy v1.18.1 `optimize/_shgo.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_shgo.py)（確認日 2026-12-17。既定と標本の方法。本文を取得）。
- [716] [SciPy v1.18.1 `stats/_qmc.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/stats/_qmc.py)（確認日 2026-12-17。Sobol と LatinHypercube。本文を取得）。
- [717] [SciPy の保守の状態（GitHub の API）](https://api.github.com/repos/scipy/scipy)（確認日 2026-12-17。archived と最後の push、最新のリリース。応答を取得）。
- [470] [PyPI: scipy の JSON](https://pypi.org/pypi/scipy/json)（確認日 2026-12-17。最新が 1.18.1。再取得で同じ）。
- [718] [SALib v1.6.0 README](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/README.rst)（確認日 2026-12-17。手法の一覧と例。本文を取得）。
- [719] [SALib v1.6.0 `sample/morris/morris.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/morris/morris.py)（確認日 2026-12-17。本文を取得）。
- [720] [SALib v1.6.0 `analyze/morris.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/analyze/morris.py)（確認日 2026-12-17。本文を取得）。
- [721] [SALib v1.6.0 `util/__init__.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/util/__init__.py)（確認日 2026-12-17。`_compute_delta`。本文を取得）。
- [722] [SALib v1.6.0 `sample/sobol.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/sobol.py)（確認日 2026-12-17。v1.5.2 とは差分なし。本文を取得）。
- [723] [SALib v1.6.0 `analyze/sobol.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/analyze/sobol.py)（確認日 2026-12-17。推定式。v1.5.2 との差は import と分散 0 の保護。本文を取得）。
- [724] [SALib v1.6.0 `sample/saltelli.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/saltelli.py)（確認日 2026-12-17。1.4.6 から非推奨。本文を取得）。
- [725] [SALib v1.6.0 `sample/latin.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/latin.py)（確認日 2026-12-17。本文を取得）。
- [726] [SALib の保守の状態（PyPI の JSON と GitHub の API）](https://pypi.org/pypi/SALib/json)（確認日 2026-12-17。応答を取得）。
- [577] [SALib v1.5.2 `analyze/sobol.py`](https://raw.githubusercontent.com/SALib/SALib/v1.5.2/src/SALib/analyze/sobol.py)（確認日 2026-12-17。L2-4 が読んだ版）。
- [578] [SALib v1.5.2 `sample/sobol.py`](https://raw.githubusercontent.com/SALib/SALib/v1.5.2/src/SALib/sample/sobol.py)（確認日 2026-12-17。L2-4 が読んだ版）。
- [727] [pyDOE v1.8.0 README](https://raw.githubusercontent.com/pydoe/pydoe/v1.8.0/README.md)（確認日 2026-12-17。機能の一覧。本文を取得）。
- [728] [pyDOE v1.8.0 `lhs.py`](https://raw.githubusercontent.com/pydoe/pydoe/v1.8.0/pydoe/space_filling/stochastic/lhs.py)（確認日 2026-12-17。引数と既定。本文を取得）。
- [729] [pyDOE v1.8.0 `factorial.py`](https://raw.githubusercontent.com/pydoe/pydoe/v1.8.0/pydoe/factorial/factorial.py)（確認日 2026-12-17。`fullfact`。本文を取得）。
- [730] [pyDOE の保守の状態（PyPI の JSON と GitHub の API）](https://pypi.org/pypi/pyDOE/json)（確認日 2026-12-17。応答を取得）。
- [731] [pyDOE2 の保守の状態（PyPI の JSON と GitHub の API）](https://pypi.org/pypi/pyDOE2/json)（確認日 2026-12-17。応答を取得）。
- [732] [pyDOE3 の保守の状態（PyPI の JSON と GitHub の API）](https://pypi.org/pypi/pyDOE3/json)（確認日 2026-12-17。応答を取得）。
- [733] [Optuna v5.1.0 README](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/README.md)（確認日 2026-12-17。例。本文を取得）。
- [734] [Optuna v5.1.0 `samplers/__init__.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/__init__.py)（確認日 2026-12-17。サンプラーの一覧。本文を取得）。
- [735] [Optuna v5.1.0 `study/study.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/study/study.py)（確認日 2026-12-17。既定は TPESampler。本文を取得）。
- [736] [Optuna v5.1.0 `samplers/_tpe/sampler.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_tpe/sampler.py)（確認日 2026-12-17。本文を取得）。
- [737] [Optuna v5.1.0 `samplers/nsgaii/_sampler.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/nsgaii/_sampler.py)（確認日 2026-12-17。本文を取得）。
- [738] [Optuna v5.1.0 `samplers/_gp/sampler.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_gp/sampler.py)（確認日 2026-12-17。本文を取得）。
- [739] [Optuna v5.1.0 `samplers/_qmc.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_qmc.py)（確認日 2026-12-17。本文を取得）。
- [740] [Optuna の保守の状態（PyPI の JSON と GitHub の API）](https://pypi.org/pypi/optuna/json)（確認日 2026-12-17。応答を取得）。
- [640] [Optuna 5.1.0 documentation: optuna.samplers.NSGAIISampler](https://optuna.readthedocs.io/en/stable/reference/samplers/generated/optuna.samplers.NSGAIISampler.html)（確認日 2026-12-17。L2-8 が読んだ文書）。
- [741] [pymoo 0.6.2 `pymoo/algorithms/moo/nsga2.py`（GitHub）](https://raw.githubusercontent.com/anyoptimization/pymoo/0.6.2/pymoo/algorithms/moo/nsga2.py)（確認日 2026-12-17。既定。本文を取得）。
- [643] [pymoo 0.6.1.3 `pymoo/algorithms/moo/nsga2.py`（GitHub）](https://raw.githubusercontent.com/anyoptimization/pymoo/0.6.1.3/pymoo/algorithms/moo/nsga2.py)（確認日 2026-12-17。L2-8 が読んだ版）。
- [742] [pymoo の保守の状態（PyPI の JSON と GitHub の API）](https://pypi.org/pypi/pymoo/json)（確認日 2026-12-17。応答を取得）。
- [743] [scikit-optimize の保守の状態（PyPI の JSON と GitHub の API）](https://pypi.org/pypi/scikit-optimize/json)（確認日 2026-12-17。応答を取得）。
- 【未確認】ライブラリの実行結果（未実行）。SciPy の `trf` の中身と SLSQP の内部。SALib の軌道の作り方。Python 3.14 の wheel の有無。Optuna・SALib の版が変わったときの既定。pyDOE2・pyDOE3 の README と更新の中身。
