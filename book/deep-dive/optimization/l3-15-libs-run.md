# L3-15 自作とライブラリの比較（この版で実行）

- 段: L3（実装・仕様・ツール別）
- 前提: [L3-6](l3-6-py-libs.md)、[L1-3](l1-3-identification.md)、[L1-4](l1-4-search-methods.md)、[L1-6](l1-6-global-methods.md)、[L2-4](l2-4-sobol.md)、[L2-6](l2-6-gp-bo.md)、[L2-8](l2-8-nsga2.md)
- 読む時間: 約 40 分
- ここで分かること:
  - 同じ問題を自作とライブラリで解いたときの、解・評価回数・種ごとの幅（実行した結果）
  - 同じ算法なら同じ解・同じ経路になるか。ならないとき、何が違うか
  - ライブラリの既定が、自作の前提と食い違う点

## 何を比べたか

既存のページと同じ問題・同じデータ・同じ種の整数で、自作（標準ライブラリだけ）とライブラリを動かしました。実行は 2026-12-17、手元、Python 3.14.7 です（CI ではありません）。ライブラリは使い捨ての venv に入れ、リポジトリの環境には入れていません（L3-6）。1 スレッド・1 実験ずつで、乱数の生成器が違うので、確率的な方法は「同じ種で同じ値」にならず、種を変えた幅で比べます。1 回の結果を一般の結論にはしません。

## 同定（33 章の部屋）

L1-3〜L1-5 と同じデータ（種 33）です。G は W/K、C は J/K の推定値で、評価は目的関数（または残差）を呼んだ回数です。

| 呼び方 | 座標 | 開始 | 評価 | 勾配・ヤコビアン | G | C | 自作（評価） |
| --- | --- | --- | --- | --- | --- | --- | --- |
| minimize の Nelder-Mead (defaults) | raw | near | 162 | - | 100.9607 | 986844.2 | 125（Nelder-Mead, raw 10） |
| minimize の Nelder-Mead (own simplex, xatol 1e-8, fatol 1e-12) | raw | near | 217 | - | 100.9607 | 986844.2 | 125（Nelder-Mead, raw 10） |
| minimize の Nelder-Mead (own simplex, xatol 1e-8, fatol 1e-12) | log | near | 117 | - | 100.9607 | 986844.2 | 107（Nelder-Mead, log） |
| minimize の BFGS (jac=None) | raw | near | 240 | 76 | 100.9487 | 987016.3 | 34（bfgs raw near） |
| minimize の Nelder-Mead (defaults) | log | near | 66 | - | 100.9632 | 986839.7 | （対応なし） |
| minimize の BFGS (jac=None) | log | near | 45 | 15 | 100.9607 | 986844.2 | 16（bfgs log near） |
| minimize の BFGS (closed-form gradient) | log | near | 15 | 15 | 100.9607 | 986844.2 | 16（bfgs log near） |
| least_squares の lm, jac=2-point | log | near | 8 | - | 100.9607 | 986844.2 | 11（levenberg-marquardt log near） |
| least_squares の lm, closed-form Jacobian | log | near | 8 | 7 | 100.9607 | 986844.2 | 11（levenberg-marquardt log near） |
| least_squares の trf, jac=2-point | log | near | 9 | 7 | 100.9607 | 986844.2 | 7（Gauss-Newton (near)） |
| least_squares の trf, closed-form Jacobian | log | near | 9 | 7 | 100.9607 | 986844.2 | 7（Gauss-Newton (near)） |
| minimize の Nelder-Mead (defaults) | log | far | 74 | - | 100.9579 | 986895.6 | （対応なし） |
| minimize の BFGS (jac=None) | log | far | 57 | 19 | 100.9607 | 986844.2 | 24（bfgs log far） |
| minimize の BFGS (closed-form gradient) | log | far | 19 | 19 | 100.9607 | 986844.2 | 24（bfgs log far） |
| least_squares の lm, jac=2-point | log | far | 10 | - | 100.9607 | 986844.2 | 10（levenberg-marquardt log far） |
| least_squares の lm, closed-form Jacobian | log | far | 10 | 7 | 100.9607 | 986844.2 | 10（levenberg-marquardt log far） |
| least_squares の trf, jac=2-point | log | far | 8 | 7 | 100.9607 | 986844.2 | 8（Gauss-Newton (far)） |
| least_squares の trf, closed-form Jacobian | log | far | 8 | 7 | 100.9607 | 986844.2 | 8（Gauss-Newton (far)） |

- 収束した行は、どれも G = 100.9607、C = 986844.2 に着きます。例外は 2 つで、既定の許容誤差（`xatol`・`fatol` が 1e-4 の絶対値）で止めた対数座標の Nelder–Mead 法（100.9632、986839.7）と、生の座標の BFGS（100.9487、987016.3。状態は「精度の損失」）です [711]。
- Nelder–Mead 法は、同じ初期単体を渡すと、自作が止まるまでの評価点がすべて一致します。下の表のとおりで、評価回数の差は停止の判定だけです。自作は相対許容誤差（`xtol` 1e-8）、SciPy は絶対値です。SciPy の既定の初期単体は各成分の 5% です [711]。

| 座標 | 自作の評価 | SciPy の評価 | 一致した評価 | 最初の食い違い |
| --- | --- | --- | --- | --- |
| log | 107 | 117 | 107 | none |
| raw 10 | 125 | 217 | 125 | none |

- BFGS は、閉形式の勾配を渡すと 15 回（自作 16 回）、渡さないと前進差分で 45 回、生の座標では 240 回でも収束と判定されません。座標の尺度を合わせる効果は、ライブラリでも同じです（L1-4）。表の自作の列は閉形式の勾配の回数なので、差分の勾配を使う `jac=None` の行と並べても、同じ条件の比較ではありません。同じ条件は閉形式の勾配どうしの 15 回対 16 回です。
- 遠い開始（G = 50、C = 2e6）では、自作の素の Gauss–Newton 法は発散しました（L1-5）。`lm` と `trf` は 10 回と 8 回で同じ解に着きます。減衰か信頼領域を内蔵しているためで、自作の減衰つき Gauss–Newton 法も 8 回です。
- 雑音の種を 20 通り（33〜52）にしたときの、反復・評価の幅と、自作との解の相対差の最大です。

| 方法 | 反復・評価 | G の相対差 | C の相対差 |
| --- | --- | --- | --- |
| 自作の Gauss–Newton 法 | 7〜9 | （基準） | （基準） |
| `least_squares` の `lm` | 8〜9 | 1e-08 | 1e-08 |
| `least_squares` の `trf` | 9〜9 | 6e-08 | 7e-08 |

## 大域探索（Rastrigin）

L1-6 と同じ関数と成功の基準（最良値 0.5 未満）、種 129 + k です。成功率は 2 変数で 200 回、5 変数で 40 回（既定は 20 回）、± は二項分布の標準誤差、ブロックは試行を 4 つに分けた成功率の最小と最大です。

| 方法 | 変数 | 試行 | 成功率（%） | 評価の中央値 | 自作の成功率（評価の中央値） |
| --- | --- | --- | --- | --- | --- |
| `differential_evolution` rand1bin F 0.5 CR 0.9 pop 20, budget 200 | 2 | 200 | 11.5 ± 2.3（ブロック 6.0〜16.0） | 200.0 | 5.5（200.0） |
| `differential_evolution` rand1bin F 0.5 CR 0.9 pop 20, budget 500 | 2 | 200 | 56.0 ± 3.5（ブロック 48.0〜68.0） | 500.0 | 50.5（500.0） |
| `differential_evolution` rand1bin F 0.5 CR 0.9 pop 20, budget 1000 | 2 | 200 | 96.0 ± 1.4（ブロック 92.0〜98.0） | 1000.0 | 98.5（1000.0） |
| `differential_evolution` defaults | 2 | 200 | 94.5 ± 1.6（ブロック 92.0〜98.0） | 1953.0 | - |
| `differential_evolution` rand1bin F 0.5 CR 0.9 pop 20, budget 10000 | 5 | 40 | 52.5 ± 7.9（ブロック 30.0〜90.0） | 8510.0 | 45.0（10000.0） |
| `differential_evolution` defaults | 5 | 20 | 95.0 ± 4.9（ブロック 80.0〜100.0） | 14368.5 | - |
| `dual_annealing` defaults | 2 | 40 | 100.0 ± 0.0（ブロック 100.0〜100.0） | 4086.5 | - |
| `shgo` defaults, minimum at the centre of the box | 2 | 1 | 100.0 | 19 | - |
| `shgo` defaults, minimum moved to (1.234, -0.777) | 2 | 1 | 0.0 | 33 | - |

![Rastrigin 2 変数の成功率と評価の予算。自作と SciPy は近い](../../../data/optimization-libs-run/de_success.svg)

- 差分進化の同じ設定（rand1bin、F 0.5、CR 0.9、個体 20、仕上げなし）は、自作と近い成功率です。200 では 11.5% 対 5.5% で、差 6.0 点は標準誤差の約 2.2 倍です。500 と 1000 では +5.5 点・-2.5 点と向きが逆です。範囲外の扱い（自作は端に切り、SciPy は引き直す [713]）は原因ではありません。引き直す変種を足した 1000 試行では、200・500・1000 回で、切る 5.9・54.4・97.2%、引き直す 6.6・55.9・96.7%、差は約 1 標準誤差。200 の差は約 2 標準誤差で残ります。
- SciPy の既定（best1bin、個体 15×変数、仕上げあり）は、2 変数で 94.5%（約 1950 回）です。同じ設定の予算 1000 の 96.0% より評価が約 2 倍かかり、成功率は上がりません。5 変数では 95%（約 14400 回）で、設定を合わせた 52.5%（約 8500 回）より成功率が高く、評価は約 1.7 倍です。自作の個体 20 は 5 変数で 45% でした。
- `dual_annealing` は 40 回中 40 回成功で、標準誤差は 0.0 ですが、成功率の 95% 区間の下限は約 91% です（標準誤差は 0 % や 100 % の近くでは幅を過小に示す）。
- Rastrigin の最小は箱の中心にあります。`shgo` は 19 回で見つけましたが、最小を動かすと 33 回で失敗しました。SciPy は箱の中心を最初の分割に足します [920]。この関数だけで算法の良し悪しは言えません。

## 感度（Sobol と Morris）

Ishigami 関数の Sobol 指数を、10 通りの種で推定した誤差です（6 つの指数の二乗平均平方根）。SALib は N を 2 のべき、自作は 100・1000・10000 でした。

| N | モデルの実行 | SALib の誤差 | SALib の S1(x1) の幅 | 自作（実行、誤差、S1(x1) の幅） |
| --- | --- | --- | --- | --- |
| 128（第 2 次なし） | 640 | 0.0538 | 0.0400 | 500 回、0.1234、0.1886 |
| 1024（第 2 次なし） | 5120 | 0.0063 | 0.0081 | 5000 回、0.0318、0.0419 |
| 8192（第 2 次なし） | 40960 | 0.0009 | 0.0005 | 50000 回、0.0115、0.0163 |
| 128（第 2 次あり） | 1024 | 0.0538 | 0.0400 | - |

- 実行数が近いと、SALib の誤差は自作の約 1/2 から 1/13 です。考えられる理由は、標本が SALib はスクランブルつきの Sobol' 列、自作は擬似乱数であることですが、標本だけを入れ替える実験はしていません（L2-4）。第 2 次指数を足すと行は 1024 に増えますが、S1 と ST は同じ値でした。
- **推定式の食い違い**: SALib の `analyze` は、推定の前に出力を標準化します（平均を引き、標準偏差で割る）[723]。自作の 1 次の式を生の出力に使うと、N = 128 で最大 0.0275 ずれます。標準化した出力に使うと、どの N でも 1e-16 まで一致します。全効果の式は、標準化に関係なく一致します。

| N | SALib の S1(x1) | 自作の式（生の出力） | S1 の最大差（生） | S1 の最大差（標準化） | ST の最大差（生） |
| --- | --- | --- | --- | --- | --- |
| 128 | 0.2861 | 0.3135 | 0.0275 | 1.1e-16 | 1.1e-16 |
| 1024 | 0.3156 | 0.3156 | 0.0001 | 0.0e+00 | 2.8e-17 |
| 8192 | 0.3141 | 0.3141 | 0.0000 | 0.0e+00 | 1.1e-16 |

33 章の部屋（L1-2）の Morris を、12 軌道で 20 通りの種について比べました。表は μ* の中央値と最小〜最大です。SALib は `scaled=False` で、自作と同じ単位立方体の効果です [720]。

| パラメータ | 出力 | 自作 | SALib |
| --- | --- | --- | --- |
| R | 電力量 | 23.95（15.68〜31.66） | 23.76（17.26〜29.43） |
| R | 偏差 | 58.68（28.74〜105.19） | 57.26（35.17〜97.21） |
| cap | 電力量 | 6.81（1.51〜15.62） | 8.71（3.81〜12.41） |
| cap | 偏差 | 38.90（12.67〜72.57） | 41.97（27.48〜66.06） |
| setpoint | 電力量 | 8.91（5.42〜10.56） | 9.07（5.39〜11.33） |
| setpoint | 偏差 | 37.20（20.21〜55.22） | 36.14（23.30〜52.20） |
| cop | 電力量 | 23.41（17.99〜31.76） | 23.14（19.04〜28.57） |
| cop | 偏差 | 0.00（0.00〜0.00） | 0.00（0.00〜0.00） |
| capacity | 電力量 | 1.00（0.42〜1.18） | 0.91（0.54〜1.29） |
| capacity | 偏差 | 4.56（3.18〜6.90） | 4.06（2.35〜6.83） |

| 出力 | 実装 | μ* が最大の因子（最頻） | 20 種のうち |
| --- | --- | --- | --- |
| 電力量 | 自作 | cop | 11 |
| 電力量 | SALib | cop | 10 |
| 偏差 | 自作 | R | 18 |
| 偏差 | SALib | R | 16 |

- 中央値は重なります。ただし 1 つの種の μ* は 2 倍近く動き、電力量で μ* が最大になる因子は、最頻の cop でも 20 種のうち 10〜11 種だけです。順位を 1 つの種で決めてはいけません。

## 予算（ベイズ最適化と TPE）

L2-6 と同じ問題で、評価 36 回、種 142 + k です。値は、最小との差の中央値（最小〜最大）です。

| 問題 | 方法 | 種 | 9 回 | 16 回 | 36 回 |
| --- | --- | --- | --- | --- | --- |
| 部屋 | 自作の random（記録済みの値） | 16 | 30.21（1.85〜526.06） | 13.96（1.85〜36.38） | 7.13（0.67〜24.86） |
| 部屋 | 自作の ei（記録済みの値） | 16 | 15.26（4.36〜36.82） | 8.64（4.36〜19.72） | 2.30（2.24〜9.40） |
| 部屋 | Optuna TPESampler (defaults) | 16 | 19.62（6.27〜42.88） | 8.31（2.87〜24.29） | 4.39（0.78〜7.72） |
| 部屋 | Optuna RandomSampler | 16 | 19.62（6.27〜42.88） | 12.11（3.66〜34.48） | 8.34（0.76〜24.59） |
| 部屋 | Optuna QMCSampler (defaults: scramble=False) | 16 | 3.76（3.76〜3.76） | 3.76（3.76〜3.76） | 3.76（3.76〜3.76） |
| 部屋 | Optuna QMCSampler (scramble=True) | 16 | 21.71（1.87〜37.83） | 8.24（0.17〜27.70） | 5.71（0.17〜12.98） |
| Rastrigin | 自作の random（記録済みの値） | 16 | 18.61（4.74〜28.11） | 13.06（4.74〜25.00） | 7.97（3.17〜16.88） |
| Rastrigin | 自作の ei（記録済みの値） | 16 | 11.04（1.63〜28.43） | 9.97（1.63〜23.00） | 8.30（1.39〜16.91） |
| Rastrigin | Optuna TPESampler (defaults) | 16 | 11.33（1.17〜25.09） | 10.09（1.17〜22.22） | 8.54（1.17〜13.47） |
| Rastrigin | Optuna RandomSampler | 16 | 11.33（1.17〜25.09） | 9.55（1.17〜23.55） | 8.42（1.17〜13.96） |
| Rastrigin | Optuna QMCSampler (defaults: scramble=False) | 16 | 0.00（0.00〜0.00） | 0.00（0.00〜0.00） | 0.00（0.00〜0.00） |
| Rastrigin | Optuna QMCSampler (scramble=True) | 16 | 14.33（4.24〜24.13） | 11.34（2.47〜17.95） | 8.92（1.94〜12.97） |
| 部屋 | 自作の EI（同じ 4 つの種） | 4 | 10.69（4.36〜14.59） | 4.36（4.36〜14.59） | 4.36（2.30〜8.39） |
| 部屋 | scikit-optimize gp_minimize (defaults) | 4 | 17.67（2.69〜38.97） | 2.62（0.52〜3.72） | 2.33（0.00〜3.43） |
| Rastrigin | 自作の EI（同じ 4 つの種） | 4 | 10.56（3.62〜16.91） | 10.56（3.62〜16.91） | 9.02（3.62〜16.91） |
| Rastrigin | scikit-optimize gp_minimize (defaults) | 4 | 16.22（11.41〜21.97） | 12.93（7.91〜16.84） | 3.85（1.23〜16.83） |

- Optuna の TPE は、部屋で自作の EI（2.30）より遅く 4.39 ですが、ランダム（7.1〜8.3）より良い値です。Rastrigin（8.54）はランダム（8.42）と区別できません。
- `QMCSampler` の既定は `scramble=False` で、種が効きません [739]。点列の 3 試行目が箱の中心 (0.5, 0.5) で、Rastrigin の最小に当たるため、全種で差 0 です。部屋では 3.76 で全種が同じです。`scramble=True` にすると、ランダムと同程度です。
- `GPSampler` は `torch` が要ります [738]。入れていないので、実行できませんでした（`ModuleNotFoundError`）。
- scikit-optimize の `gp_minimize` は 1 回が数秒かかり、4 種だけです。傾向としてだけ読んでください（部屋 2.33 対 4.36、Rastrigin 3.85 対 9.02）。

## 多目的（NSGA-II）

L2-8 の部屋で、40 個体・評価 1200 回、16 種です。面積は、121 × 121 の格子の前線に対する比です。

| 実装 | 個体 | 最終の非劣解の面積比 | 全評価の面積比 | 最終の前線の数 |
| --- | --- | --- | --- | --- |
| 自作 `nsga2.py` | 40 | 0.9714（0.9657〜0.9751） | 0.9982（0.9972〜0.9992） | 40 |
| pymoo NSGA2(pop_size=40), 30 generations | 40 | 0.9742（0.9709〜0.9770） | 0.9987（0.9971〜0.9993） | 40 |
| Optuna NSGAIISampler(population_size=50), 1200 trials (default) | 50 | 0.9937（0.9904〜0.9952） | 0.9937（0.9904〜0.9952） | 520 |
| Optuna NSGAIISampler(population_size=40), 1200 trials | 40 | 0.9938（0.9898〜0.9954） | 0.9938（0.9898〜0.9954） | 529 |
| 記録済みの値（自作） | 40 | 0.9714（0.9657〜0.9751） | 0.9982 | - |

- pymoo の `NSGA2`（個体 40、30 世代）は、評価がちょうど 1200 回で、自作と幅が重なります（0.9742 と 0.9714）。SBX の η 15・確率 0.9 と PM の η 20 は同じ既定です。pymoo は重複を既定で除き、PM は個体ごとに確率 0.9 で変異します。自作は個体ごとの確率を使いません。
- Optuna の `best_trials` は全試行の非劣解（約 520 件）なので、最終個体群ではなく全評価に当たります。比べる列は右の「全評価」で、0.9937 は自作・pymoo の約 0.998 より低い値です。

## ラテン超方格

16 点・2 変数の設計 100 通りで、区間が埋まる数と、centered discrepancy（小さいほど一様）の平均です。

| 設計 | 区間が埋まる数（平均） | 最小 | discrepancy |
| --- | --- | --- | --- |
| own latin_hypercube(16, 2, rng) | 16.00 | 16 | 0.0034 |
| own random_design (plain random numbers) | 10.25 | 8 | 0.0244 |
| scipy qmc.LatinHypercube(d=2) | 16.00 | 16 | 0.0033 |
| scipy qmc.LatinHypercube(d=2, optimization="random-cd") | 16.00 | 16 | 0.0019 |
| pydoe lhs(2, samples=16) | 16.00 | 16 | 0.0034 |
| pydoe lhs(2, samples=16, criterion="maximin") | 16.00 | 16 | 0.0031 |
| SALib sample.latin(problem, 16) | 16.00 | 16 | 0.0034 |

どのライブラリも、各区間に 1 点ずつ入ります。違いは一様さの尺度に出ます。`lhs(10, 5)` は 5 行 10 列で、第 1 引数が因子の数です。

## 数値例（再現）

使い捨ての venv は、リポジトリの外に作ります。入れたライブラリの版と容量は L3-6 にあります。

```bash
python3 -m venv /var/tmp/optlibs && /var/tmp/optlibs/bin/pip install --only-binary=:all: --require-hashes -r requirements-optlibs.txt
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 /var/tmp/optlibs/bin/python src/Modelica/optimization-experiments/refresh_optimization_libs.py
python3 -m unittest tests/test_optimization_libs_run.py   # CSV とページの数字の一致（ライブラリは読み込まない）
```

実行は 7 つの実験に分かれ、いちばん長いもので約 90 秒でした。

## よくある誤り

- 「同じ算法なら評価回数も同じ」: 経路は同じでも、止める判定が違えば回数は違います（Nelder–Mead 法の 107 回と 117 回）。
- 「ライブラリの既定は自作より良い」: 既定は別の選択の束です。差分進化の既定は 2 変数では同じ設定より評価が約 2 倍かかり、成功率は上がりませんでした。
- 「種を渡せば再現する」: `QMCSampler` は既定で種を使いません。乱数の生成器が違えば、同じ種でも別の値です。
- 「Sobol の式は同じだから値も同じ」: 標準化の有無で、小さい N の S1 が変わります。

## もっと深く

- 関連: [L3-6 ライブラリの対応表](l3-6-py-libs.md)、[L1-6](l1-6-global-methods.md)、[L2-4](l2-4-sobol.md)、[L2-8](l2-8-nsga2.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。結果はこの教材の手元の実行（CSV は `data/optimization-libs-run/`）。
- [711] [SciPy v1.18.1 `optimize/_optimize.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_optimize.py)（確認日 2026-12-17。Nelder–Mead の初期単体 5%、`xatol`・`fatol` の絶対値。本文を取得）。
- [713] [SciPy v1.18.1 `optimize/_differentialevolution.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_differentialevolution.py)（確認日 2026-12-23。範囲外の成分を箱全体から引き直す `_ensure_constraint`（1740〜1744 行）。受け入れは「以下」（1556〜1566 行）。本文を取得）。
- [720] [SALib v1.6.0 `analyze/morris.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/analyze/morris.py)（確認日 2026-12-17。`scaled` の既定。本文を取得）。
- [920] [SciPy v1.18.1 `optimize/_shgo_lib/_complex.py`](https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_shgo_lib/_complex.py)（確認日 2026-12-23。`triangulate` の既定 `centroid=True` と、箱の中心点を足す処理。344〜355 行。本文を取得）。
- [723] [SALib v1.6.0 `analyze/sobol.py`](https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/analyze/sobol.py)（確認日 2026-12-17。`Y = (Y - Y.mean()) / Y.std()`。本文を取得）。
- [738] [Optuna v5.1.0 `samplers/_gp/sampler.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_gp/sampler.py)（確認日 2026-12-17。`torch` が要る。本文を取得）。
- [739] [Optuna v5.1.0 `samplers/_qmc.py`](https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_qmc.py)（確認日 2026-12-17。`scramble` の既定と、種が使われる条件。本文を取得）。
- 【未確認】SciPy の差分進化が 200 評価で自作より成功率が高い残りの原因（範囲外の扱いは違った。`data/unknowns-2026-12/de_resample.csv`）。`shgo` が最小を動かすと失敗した原因（SciPy は入れていない。ソースを読んだだけ）。ライブラリの版が変わったときの結果。Python・numpy の版が変わったときの乱数の列（種ごとの値は、この版の記録）。GPU・並列・Windows・macOS。
