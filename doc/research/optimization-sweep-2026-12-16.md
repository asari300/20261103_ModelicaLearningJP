# パラメータ最適化・スイープ・感度・同定の調査と構成案（S122、2026-12-16）

所有者の問い（2026-12-16）「パラメータ最適化やスイープ探索などは網羅している？」に答える調査。教材には「シミュレーション初学者がスペシャリストになるために必要な教材」という狙いがあり、難しい数学は「まず外観だけ示し、必要に応じて学習者が掘る」段階式（大学入学レベルから）にする。出典は `doc/research/sources-optimization-sweep-2026-12-16.json` の id（R01〜R39 は Web・リポジトリ、P01〜P23 は論文・規格）。確認日は全部 2026-12-16。調査だけで、`book/` の本文・`catalog/`・`site/` は変えていない。数値実験と `omc` の実行はしていない（`omc --version` で 1.27.2 を確かめただけ）。

## 要約

1. 答えは「部分的」。親の検索結果は本文・コードで確かめ直して全部合った。掃引は 36 章（R と λ）、同定・感度・誤差の伝播・1000 回の繰り返しは 33 章、刻み dt の掃引は 05 章にある。
2. 最適化は 3 か所（16・17・19 章）に語が出るだけで、方法を教える章は無い。実験計画法・大域的感度解析・ベイズ・遺伝的アルゴリズム・勾配法・多目的・サロゲートは 0 件。
3. 33 章は実際には「モンテカルロ法」をしている（種 34 で 1000 回、標準偏差 0.0582）が、その語は【未確認】の注記（JCGM 101 を取得していない）に 1 回出るだけ。語として教えていない。
4. 36 章の「最適」は 3 方式から J が最小のものを選ぶ表（λ = 0・1・3・10）で、探索ではない。28 章の `mpc` は候補 0/1 の全探索で、コードの docstring が「制約つき最適化器ではない」と書く。
5. 話題の地図は 17 の話題（節 2）。各話題に L0（外観）・L1（中身を追う）・L2（実装・仕様・道具）・L3（原論文）の段を置く。
6. 道具では、OpenModelica 側が「掃引は `-override`、感度は IDA の前進感度、動的最適化は `-g=Optimica` と `optimize`」と揃っている。OMOptim は 1.28 を最後に削除され archive 済み、OMSysIdent は 2021-10 から更新が無い、ModestPy は作者が「積極的には開発していない」と書く、scikit-optimize は archive 済み、GenOpt は 2016 から更新が無い。JModelica.org は 2019-12 に closed source へ移った。
7. FMI では、2.0.5 は方向微分（2.1.9）だけで、3.0.2 が随伴微分（2.2.12.2）を足した。FMU 状態の節（3.0.2 の 2.2.7.4）が「最適化器が提案する入力で初期化後の状態から再開する」用途を仕様自身が挙げる。このリポジトリの熱 FMU は FMI 2.0 の CS のみで、状態の取得・方向微分は `fmi2Error` を返し、C と G は `fixed`。
8. 実験は新しい依存無しでかなりできる（numpy だけの格子・有限差分・ガウス・ニュートン・Morris・ラテン超方格）。SciPy・SALib・Optuna・OMPython は所有者の判断待ち。
9. 構成は (ア) 章の外の掘り下げ資料 `book/deep-dive/optimization/` を推奨。36 章の新設は `tests/test_book_shape.py:179`・`:203`、`scripts/validate_repository.py:70` の「36」の固定、スライド・図解・marimo・Astro・カタログに波及する。
10. 取得できなかった出典: MathWorks（HTTP 403、回避せず）、JCGM 101 の本文。直読の出典は 36 件（ほかにリポジトリ内 1 件）。【未確認】は 22 件（節 9）。

## 0. 読み方

- 取得状態は台帳の `read_level`（body・partial・summary・not_fetched）と `how` を見る。「直読」は curl で raw のソース・HTML・API の応答を保存して自分で読んだもの。WebSearch の要約は「要旨だけ」。論文は Crossref で題名と年だけ確かめた書誌で、本文は読んでいない。
- 話題の L0 の説明と L1・L2 の「教えること」は、教科書にある一般的な内容の設計案で、事実の主張ではない。L1・L2 を書くときに一次の出典を取得する（今の出典欄は「書く前に取得する候補」）。
- 版・日付は GitHub の API（releases/latest、pushed_at、archived）と PyPI の JSON の値。GitHub と PyPI で版が食い違うものは併記した。

## 1. いまの教材の棚卸し

「語の検索」は `book/chapters/` と `book/exercises/` の行数（親の結果と照合）。

| 語 | 結果（行数・出る場所） | 判定 |
| --- | --- | --- |
| 掃引 | 10 行（01・22・32・36 章、演習 36） | 親の結果と一致 |
| スイープ | 0 行 | - |
| 同定 | 20 行（01・13・33 章、演習 13・33） | - |
| 最小二乗 | 6 行（33 章だけ） | - |
| 感度 | 18 行（09・33・36 章、演習 09・33） | - |
| 不確かさ | 17 行（33・36 章、演習 33） | 親の「12 か所」は 33 章本文の行数。演習・36 章を含めると 17 |
| モンテカルロ | 1 行（`33-validation.md:179`、【未確認】の注記の中） | 一致。ただし中身は実行している（下表） |
| 最適 | 3 行（`16-library-comparison.md:79`、`17-other-domains.md:64`、`19-ide-history.md:87`） | 一致。方法を教える章は無い |
| ラテン・Sobol・遺伝・勾配・Nelder・ベイズ・サロゲート・パレート・実験計画・随伴・識別可能・過適合 | すべて 0 行 | 一致 |

実際に何を教え、何を計算しているか。

| 領域 | 教えていること | 計算している中身（path:line） | 足りないもの |
| --- | --- | --- | --- |
| 1 次元の掃引 | R = 1・2・3 K/kW と不正値 -1（失敗を CSV の行に残す） | `src/Python/examples/parameter_sweep.py:11`（4 つの値のループ）、`book/chapters/22-python-fmu.md:95`、`36-integrated-hvac.md:80` | 格子（多次元）・並列・結果の管理・N_runs × t_run の実測 |
| 掃引と比較 | R = 1〜6 の 8 点で 3 方式（PID・ヒステリシス・1 ステップ MPC）の電力量と逸脱を比べる。R が小さいと 6 kW の上限で差が消える | `src/Python/figures/fig_capstone_sweep.py:36`（`RS`）、`36-integrated-hvac.md:65`〜`82`、marimo `src/marimo/ch36_capstone_sweep.py:166`（R のスライダー） | 掃引の設計（なぜ 8 点か）、2 変数の掃引 |
| 目的関数の重み | J = p E + λ S2 で λ = 0・1・3・10 の最小の方式。順位が入れ替わる λ（2.02・1.91・4.17）を解く | `fig_capstone_sweep.py:76`（`objective`）、`:194`（`break_even`）、`36-integrated-hvac.md:88`〜`97`、演習 36 問題 7 | 重み付き和の限界、パレート、探索 |
| 刻みの掃引 | dt = 0.1〜0.002 s で誤差と次数を表にし、陽 Euler の安定範囲を確かめる | `book/chapters/05-numerics.md:53`（dt の表）、`:68`（増幅率の表） | 許容誤差の掃引（ソルバーの話は S119 の領分） |
| 同定 | y = Tinf + B exp(-t/tau) を、tau 固定の線形最小二乗（正規方程式）と tau の黄金分割で合わせる。37 点・±0.2 K の雑音の合成データ | `fig_identification.py:73`〜`:80`（`fit_1r1c`）、`33-validation.md:43`・`:67`〜`:78` | 非線形最小二乗の一般形・重み・正則化・識別可能性・検証データの分割 |
| 窓の長さ | 損失を無視した推定の偏り（窓 s）と雑音の兼ね合いで、1500 s が最小（10.2 %）。全点の当てはめは偏りが無い | `33-validation.md:53`〜`:65` | 識別可能性として一般化 |
| 局所感度 | 閉形式 S_G・S_C、中心差分と前進差分の誤差の h 依存、丸め誤差で h = 1e-12 は逆に悪化、`S_G + S_C = -(T - Tout)` | `fig_identification.py:106`（`sensitivities`）、`:113`（`fd_scaled`）、`33-validation.md:84`〜`:105`、marimo `ch33_identification.py:155`（雑音と種のスライダー） | 前進感度（微分方程式で解く）・随伴・大域的感度 |
| 不確かさ | 誤差の伝播（一様分布の a/√3、二乗和）、種 34 で 1000 回の標準偏差、同定の 1000 回の標準偏差（G 0.77 %、C 1.18 %） | `33-validation.md:42`・`:49`、`fig_identification.py:161`・`:227`（種の分離）、乱数は `random.Random(種)` | 手法の名前（モンテカルロ）、区間の扱い、収束（回数と精度） |
| 最適化 | 3 方式から J 最小を選ぶ表のみ。MPC は 28 章が候補 0/1 の全探索、36 章が 1 ステップの二次最小化（解析解 `Q = g(21 - free)/(g² + 0.002)`） | `src/Python/controls/extended.py:42`（`mpc`、docstring に「制約つき最適化器ではない」）、`28-controls.md:17`・`:160`、`36-integrated-hvac.md:24`・`:63` | 反復法・制約・多ステップ・動的最適化 |
| 計算コスト | `T = N_runs × t_run`、予算から `N_max = floor(T_budget / t_run)`。記録のある t_run は SimpleHouse の 12 s だけ | `16-library-comparison.md:29`〜`:36`、`:145` | 掃引・同定・最適化の N_runs の見積もり |
| 再現性 | 整数の種で `random.Random(種).random()`（系列は版で変わらないと保証、R39）。同じ入力で同じバイト列 | `33-validation.md:157`・`:177`、`36-integrated-hvac.md:134` | 実験の記録の様式（条件・版・種・結果のハッシュ） |

結論: 「掃引・同定・感度・不確かさ」は「小さく具体的な例が 1 本ずつ」あり、質は高い（数値が試験で固定されている）。体系・方法の名前・一般化が無い。最適化は教えていない。

## 2. 話題の地図

段の意味: **L0 外観**（大学入学レベル。3〜5 行）、**L1 中身を追う**（導出・手計算・numpy 実験。新しい依存なし）、**L2 実装と仕様**（Modelica / FMI / 道具に接続する）、**L3 発展**（原論文・厳密な数学。文献案内が中心）。2 段階の掘り下げ = L1 と L2。「根拠」は書く前に取得する候補（節 0）。

### T01 パラメータスイープ（1 次元・格子・並列・結果の管理）

- L0: モデルのパラメータを 1 つずつ変えて何度も動かし、結果が変わる様子を見る。1 つなら折れ線、2 つなら面、3 つ以上は散布図。回数は「値の数の積」で増え、1 回の時間との積が総時間になる（16 章の `N_runs × t_run`）。
- L1: 格子の作り方と回数の爆発（10 値の 4 変数は 1 万回）、失敗した行を捨てず記録する（`parameter_sweep.py` の方式）、結果を CSV に条件つきで 1 行ずつ残す、`N_runs × t_run` を実測する。
- L2: `-override` / `-overrideFile`（R03）、OMPython の `ModelicaSystemDoE`（R08、全組合せ・`num_workers=3`）、FMPy の `start_values`（R15）、Dymola は変数を選ぶだけの掃引で全コア並列（R35。製品紹介の記述）。FMU の `fixed` は掃引のたびに新しいインスタンス（節 4）。
- 根拠: R03・R08・R15・R35・R38。

### T02 実験計画法（要因計画・ラテン超方格・Sobol 列）

- L0: 全部の組合せを試すと回数が足りない。少ない回数でパラメータ空間を偏りなく覆う配置のしかたがある（要因計画の一部、ラテン超方格、Sobol 列）。
- L1: 2 水準の要因計画と交互作用の読み方、ラテン超方格を numpy で数行で作り、ランダムとの隙間の違いを見る、低食い違い量の列のイメージ。
- L2: pyDOE（R26）、`scipy.stats.qmc`（R17。Sobol・Halton・LatinHypercube・PoissonDisk）、Optuna の `QMCSampler`・`GridSampler`（R20）。
- L3: McKay ほか（P03、ラテン超方格の原論文）。
- 根拠: R17・R20・R26・P03。

### T03 局所感度解析（微分・有限差分・前進感度・随伴）

- L0: パラメータを少し変えたとき出力がどれだけ変わるか（偏微分）。大きさをそろえるために p·dT/dp（33 章の規格化感度）で比べる。
- L1: 前進差分・中心差分の誤差と刻み h（33 章に既にある。丸め誤差で悪化する点まで）、感度行列、感度を微分方程式として同時に解く前進感度の考え方、パラメータが多いと随伴法が有利（出力が少なく入力が多いとき）。
- L2: OpenModelica は `--calculateSensitivities` と `-idaSensitivity`（IDA の前進感度、結果の `$Sensitivities`。最上位の Real パラメータのみ、R02・R03・R04）。FMI 2.0.5 は方向微分（2.1.9、R13）、FMI 3.0.2 は随伴微分も（2.2.12.2、R10・R11）。CasADi は前進・後退の自動微分（R25）。Julia の SciMLSensitivity（R28）。
- L3: Cao ほか（P18、DAE の随伴）、SUNDIALS（P19）。
- 根拠: R02・R03・R10・R11・R13・R25・R28・P18・P19。

### T04 大域的感度解析（Morris・Sobol 指数）

- L0: 局所の微分は「いまの点のまわり」しか語らない。パラメータの全範囲を動かして、出力のばらつきのうちどのパラメータがどれだけ担うかを見るのが大域的感度解析。
- L1: Morris の要素効果（1 回ずつ動かす軌跡。numpy で 20 行）で「効くパラメータ」と「相互作用・非線形の目印」を見る。Sobol 指数は分散分解の考え方と、一次指数・全次指数の意味（モンテカルロ推定の式は L3）。
- L2: SALib（R21。Sobol・Morris・eFAST・RBD-FAST・Delta・DGSM）。OMSens は個別感度・多パラメータの掃引・ベクトル的な解析と最適化のモジュール（R07。手引きの中身は【未確認】）。
- L3: Morris（P01）、Sobol'（P02）、Saltelli ほか（P04）、SALib（P20）。
- 根拠: R07・R21・P01・P02・P04・P20。

### T05 パラメータ推定・同定・較正（最小二乗・重み・最尤・正則化・識別可能性・検証データの分割）

- L0: 測定とシミュレーションの差（残差）が小さくなるようにパラメータを選ぶ。残差の二乗和を最小にするのが最小二乗。選んだ値がデータで一意に決まるか（識別可能性）、別のデータでも合うか（過適合）を必ず確かめる。
- L1: 線形最小二乗の正規方程式（33 章の導出 4）、非線形最小二乗のガウス・ニュートン法（ヤコビアン = 感度行列。33 章の S_G・S_C を再利用）、重みつき最小二乗と雑音の大きさ、ヤコビアンの条件数で見る識別可能性（33 章の窓の長さの結論を一般化）、データを前半（学習）と後半（検証）に分ける、正則化（パラメータが暴れないよう罰則を足す）。
- L2: SciPy の `least_squares`・`curve_fit`（R17。依存の判断待ち）、FMU を直接合わせる ModestPy（R18。保守停止）、OMSysIdent（R09。Ceres、2021 から更新なし）、Dymola の較正（R35）、OCT の導関数不要な較正（R34）、Julia の SciMLSensitivity と ModelingToolkit（R28・R29）。
- L3: Marquardt（P14）、Raue ほか（P15、識別可能性とプロファイル尤度）。
- 根拠: R09・R17・R18・R28・R29・R34・R35・P14・P15。

### T06 ベイズ推定（名前と外観まで）

- L0: パラメータを 1 つの値ではなく「もっともらしさの分布」で表す。事前の知識とデータから事後分布を作り、不確かさも一緒に得る。
- L1: 1 パラメータで事後分布を格子上で計算し、尤度の幅と雑音の関係を見る（numpy）。MCMC は名前だけ。
- L2: 名前の紹介にとどめる（emcee は PyPI に 3.1.6、2024-04-19 で更新が止まり気味。【調査の範囲外・台帳に無し】）。
- L3: Kennedy と O'Hagan（P13）。
- 根拠: P13。

### T07 勾配を使う最適化（勾配法・準ニュートン・SQP・内点法）

- L0: 谷を下る（最急降下）。傾きと曲がり方（ヘッセ行列）を使うとはやく収束する。制約があるときは制約を満たしながら下る手法（SQP・内点法）を使う。
- L1: 1 変数のニュートン法、2 変数の最急降下とステップ幅（直線探索）、準ニュートンが行列を更新で近似する考え方、制約つきの例（36 章の暖房 0〜6 kW の上限）、有限差分の勾配は目的関数の雑音に弱い（ソルバーの許容誤差が効く。S119 と接続）。
- L2: SciPy の `minimize`（R17）、IPOPT（内点法、P09）、CasADi（R25）、OpenModelica の動的最適化が IPOPT を使う（R01）。
- L3: KKT 条件の導出、SQP の構造。
- 根拠: R01・R17・R25・P09。

### T08 導関数を使わない方法（Nelder-Mead・パターン探索）

- L0: 勾配が信頼できないとき（シミュレーションの結果に雑音・事象・不連続がある）、値の比較だけで進む方法。
- L1: Nelder-Mead の単体の反射・伸張・収縮を 2 変数で手で追い、numpy で 30 行で書く。33 章の黄金分割（1 変数）の延長として導入する。
- L2: SciPy の `minimize`（method）、ModestPy のパターン探索（R18）、GenOpt（R23。Java、外部の入出力ファイル経由でシミュレーションを呼ぶ。2016 から更新なし）。
- L3: Nelder と Mead（P05）、Wetter と Wright（P16。建物のシミュレーションの滑らかでない目的関数での比較。著者は記憶、【未確認（記憶）】）。
- 根拠: R17・R18・R23・P05・P16。

### T09 大域的な方法（遺伝的アルゴリズム・PSO・差分進化・焼きなまし）

- L0: 谷がいくつもあるとき（局所解）、初期値を変えて何度も試す、あるいは集団で探す。ランダムさを使うので、種を決めないと再現しない。
- L1: 多スタートの局所探索（numpy）で局所解の分布を見る、差分進化の変異・交叉・選択の 1 世代、焼きなましの受理確率。回数（関数評価）の予算の見積もり。
- L2: SciPy の `differential_evolution`・`dual_annealing`・`shgo`・`direct`・`basinhopping`・`brute`（R17）、CMA-ES（`cma` は PyPI 4.6.0、2026-11-15、BSD-3-Clause。台帳には載せていない【未確認（PyPI の値だけ）】）、Optuna の `CmaEsSampler`（R20）、Julia の Optimization.jl（R27。BBO・CMAEvolutionStrategy・Evolutionary・NOMAD・PyCMA 等）。
- L3: Storn と Price（P06）、Kirkpatrick ほか（P07）。PSO は原論文の DOI を取得していない。
- 根拠: R17・R20・R27・P06・P07。

### T10 ベイズ最適化

- L0: 1 回の計算が高価なとき、これまでの結果から「次に試すべき点」を賢く選ぶ。結果の予測（代理モデル）とその不確かさを使う。
- L1: 1 次元で、ガウス過程の予測の帯と期待改善の山を図にする（numpy で小さく）。探索と活用のトレードオフ。
- L2: Optuna（TPE と GP、R20）、BoTorch（R30）、scikit-optimize は archive 済みで勧めない（R19）。
- L3: Jones ほか（P12）。
- 根拠: R19・R20・R30・P12。

### T11 多目的・パレート・制約・離散変数

- L0: コストと快適性のように両立しない目的は、1 つの数にまとめる（重み付き和）か、トレードオフの曲線（パレート前線）を求めて選ぶ。制約は罰則か領域の制限で扱い、整数は探索が難しくなる。
- L1: 36 章の λ の掃引をパレート前線として描き直す（電力量と逸脱の 2 軸。36 章の `tradeoff.svg` の考え方）、重み付き和が前線の凹部を見逃す例、制約の罰則関数。
- L2: Optuna の `NSGAIISampler`・`NSGAIIISampler`（R20）、SciPy の `milp`・`linprog`（R17。線形の整数・線形計画）、OMOptim は多目的・整数対応のメタヒューリスティクス（R01。削除済み、R06）。
- L3: Deb ほか（P08、NSGA-II）。
- 根拠: R01・R06・R17・R20・P08。

### T12 動的最適化・最適制御（single / multiple shooting・直接選点法・MPC）

- L0: 時間の関数（操作量の軌跡）を最適化する。軌跡を有限個の数に直して、普通の最適化の問題にする。MPC は、これを毎回先の時刻まで解き直す制御。28 章の 1 ステップ MPC・36 章の二次最小化はその最も簡単な形。
- L1: 3〜5 ステップの先読みを 1 変数ずつ手で解く（36 章の `Q = g(21 - free)/(g² + 0.002)` の多ステップ版。numpy の線形方程式）、single shooting（初期値からの射影）と multiple shooting（区間に分けて接続条件を拘束にする）の違い、選点法の離散化のイメージ。
- L2: OpenModelica は `-g=Optimica` の後に `optimize(...)`（`method="optimization"`）で選点法 + Ipopt。記述は「preliminary」で Optimica は部分対応（R01・R04・R05）。CasADi へ XML を書き出す経路は古い記述が残る【未確認】。OCT は Optimica と CasADi の直接選点法（R34）。Dymola は FMU の動的最適化がベータ（WebSearch の要約だけ、【未確認】）。
- L3: Bock と Plitt（P11）、CasADi（P10）。
- 根拠: R01・R04・R05・R34・P10・P11。分担: 28・36 章は 1 ステップのまま。多ステップ以降は掘り下げ資料。

### T13 不確かさの定量化（モンテカルロ・区間・多項式カオスは名前だけ）

- L0: 入力（パラメータ・測定誤差）が不確かなとき、出力がどれだけばらつくか。入力を乱数で何度も振って出力の分布を見るのがモンテカルロ法。
- L1: 33 章の 1000 回の繰り返しを「モンテカルロ法」と名づけ、回数と精度（誤差は 1/√N）、信頼区間、種の分離（33 章の方式）、区間演算は最悪の和（33 章の 12 %）との対応、多項式カオスは名前だけ。
- L2: SALib の標本生成（R21）、Dakota は最適化と UQ の統合ソフト（R24。手引き本文は未読）。
- L3: JCGM 101（P23、取得できず【未確認】）。
- 根拠: R21・R24・P23。

### T14 サロゲートモデル・次元削減（応答曲面・ガウス過程・ニューラルネットは名前と注意だけ）

- L0: 計算が重いモデルの代わりに、少数の実行結果から作る軽い近似式を使う。近似なので、使える範囲（学習した範囲の外へ出さない）と誤差を示す必要がある。
- L1: 2 次の応答曲面を最小二乗で当てる（numpy）と、33 章の同定の同じ道具で書けること、範囲外で外れる例、交差検証。ガウス過程・ニューラルネットは名前と「データ量・外挿」の注意だけ。
- L2: BoTorch の `SingleTaskGP`（R30）、`smt`（PyPI 2.15.1、BSD-3-Clause。台帳には載せていない【未確認（PyPI の値だけ）】）。
- 根拠: R30。

### T15 検証と妥当性確認（V&V。33 章との分担）

- L0: 検証（式を正しく解いているか）と妥当性確認（実物に合っているか）は別。検証は保存則の残差や既知の解との比較、妥当性確認は測定との比較。
- L1: 33 章の保存則の残差と「誤りを見つけられる/られない」を、最適化・同定の結果の点検に使う（残差の構造を見る、検証用データ）。
- L2: 実測を使う妥当性確認は BOPTEST の KPI（R22）で、評価の枠組みを見る。
- L3: Oberkampf と Trucano（P22。著者は記憶）。
- 根拠: R22・P22。33 章に置いてある内容を超えて足さない。

### T16 計算コストの見積もりと並列実行

- L0: 総時間 = 実行の回数 × 1 回の時間。回数は掃引・同定・最適化・感度のそれぞれで式が違い（格子は値の数の積、有限差分の勾配は変数の数 + 1 回など）、並列にすれば壁時計の時間は割れるが CPU・メモリは割れない。
- L1: 方法ごとの N_runs の見積もりの表、計時（`time.perf_counter`）、予算から逆算する 16 章の式の応用。
- L2: OMPython の `num_workers`、Dymola の全コア並列（R35）、FMU の並列は 1 プロセスに 1 回だけの FMU がある（節 4）、CI の時間枠（`timeout-minutes`）との関係。
- 根拠: R08・R12・R13・R35。

### T17 再現性（乱数の種・結果の記録）

- L0: 乱数を使う方法は、同じ結果を出し直せるように種と条件を残す。結果は「いつ・どの版・どの条件か」と一緒に保存する。
- L1: 種を引数にする、複数の種で結果の幅を見る、条件と結果の組を 1 行の CSV にする、ハッシュで同一性を見る（36 章の「同じバイト列」）。
- L2: 版の固定（`mise.lock`・`requirements*.txt`）、`random.Random(種)` の保証（R39）、Optuna の種とストレージ。
- L3: Sandve ほか（P21）。
- 根拠: R39・P21。

## 3. 道具

プロプライエタリは公式のページの記述だけで、優劣は断定しない。版・日付は 2026-12-16 時点の GitHub の API・PyPI の値。

| 道具 | 版・最後のリリース・保守 | ライセンス | できること | Modelica / FMU とのつなぎ方 | 出典 |
| --- | --- | --- | --- | --- | --- |
| OpenModelica | 1.27.2（2026-10-30）。1.28.0-dev.beta.1（2026-12-04）。活発 | OSMC-PL（README のバッジ） | `-override` / `-overrideFile`、`--calculateSensitivities` + IDA、`optimize`（Optimica・Ipopt） | 本体の機能 | R01〜R05・R37 |
| OMSens | 1.0.3（2026-12-12）。活発 | PyPI は OSMC 系。GitHub の SPDX は NOASSERTION【未確認】 | 個別感度、多パラメータの掃引、ベクトル解析と最適化（ソースの構成から） | OpenModelica に依存（Python 3.12 以上） | R07 |
| OMOptim | 1.28 が最後。リポジトリは archive 済み | ライセンスは未読 | 掃引型の多目的最適化（メタヒューリスティクス） | 1.28 の maintenance ブランチでだけビルド可能。手引きの OMOptim の節は残るが、機能は削除済み | R06・R01 |
| OMSysIdent | 最後の push 2021-10-14（archive ではない） | OSMC-PL（バッジ） | FMU のパラメータ推定（Ceres） | OMSimulator の上。手引きの `systemidentification` の節は未読【未確認】 | R09 |
| OMPython | 4.1.0（2026-09-01）。活発 | OpenModelica Run-time System Public License | `ModelicaSystem`（`setParameters`・`setSimulationOptions`・`simulate`）と DoE（全組合せ・並列） | 内部で `-override` を使う（R08） | R08 |
| OMJulia.jl | v1.1.0（2026-11-19）。活発 | BSD-3-Clause | OpenModelica を Julia から | `sendExpression` など | R31 |
| Dymola | 版は未読（2026x の記事あり、要旨だけ） | 商用 | 掃引・設計最適化・較正（製品紹介の記述）。ライブラリ名・関数名は【未確認】 | Modelica 本体 | R35 |
| Modelon OCT（Optimica Compiler Toolkit） | 1.70 のリリースノートあり | 商用【未確認】 | Optimica、直接選点法（IPOPT + CasADi）、導関数不要の較正と最適化 | Python から FMU・最適化 | R34 |
| JModelica.org | 2019-12-18 に closed source へ（二次資料）。jmodelica/JModelica の最新リリースは 2.14（2020-04-07）、README は「Modernized」の fork を自称、運営主体は【未確認】 | 不明 | 旧: Optimica と動的最適化 | OCT の元（Modelon の資料） | R32・R33 |
| CasADi | 3.8.2（2026-10-27）。活発 | LGPL-3.0 | 自動微分、NLP、IPOPT・SUNDIALS への接続、C コード生成 | OpenModelica からは XML 経由（手引き、古い可能性） | R25・R01 |
| FMPy | 0.3.32（2026-09-09）。活発。このリポジトリは 0.3.26 に固定 | BSD-2-Clause | `simulate_fmu` の `start_values`・`fmu_instance`（実験的）・`fmu_state` | FMI 1/2/3 | R15 |
| PyFMI | GitHub 2.24.0（2026-11-23）。PyPI は 2.5（2018）のまま | LGPL-3.0 | FMI 2・3 の `get_fmu_state`・`set_fmu_state`・`get_directional_derivative`・`reset` | FMU を Python から | R16 |
| ModestPy | 0.1.1（2022-06）。「積極的には開発していない」と作者が明記 | BSD-2-Clause | FMU のパラメータ推定（GA + 局所探索） | FMI 準拠の FMU | R18 |
| SciPy | 1.18.1（2026-08-21）。活発。Python 3.12 以上 | BSD | `minimize`・`least_squares`・`differential_evolution`・`dual_annealing`・`shgo`・`direct`・`milp`・`linprog`、`stats.qmc` | numpy の関数として使う（FMU は自分で呼ぶ） | R17 |
| SALib | PyPI 1.6.0（2026-09-19）、GitHub の最新リリースは v1.5.2（2025-10-12） | MIT | Sobol・Morris・eFAST・RBD-FAST・Delta・DGSM | 標本を作り、シミュレーションは自分で回す | R21 |
| pyDOE | 1.8.0（2026-11-27）。pyDOE2 は 1.3.0（2020）で停止気味、pyDOE3 は 1.6.2（2026-01） | BSD-3-Clause | 要因計画・ラテン超方格 | 同上 | R26 |
| Optuna | 5.1.0（2026-11-16）。活発 | MIT | TPE・CMA-ES・GP・NSGA-II/III・QMC・多目的・枝刈り | 目的関数の中で自分でシミュレーション | R20 |
| scikit-optimize | archive 済み（最後の push 2024-02、PyPI 0.10.2 は 2024-06） | BSD-3-Clause | 逐次モデルベースの最適化 | 勧めない | R19 |
| BoTorch | 0.18.1（2026-06-08）。活発 | MIT | ガウス過程と獲得関数のベイズ最適化（PyTorch） | 同上 | R30 |
| Optimization.jl | 活発（push 2026-12-16） | MIT | 多数のソルバーへの共通の窓口 | Julia の ModelingToolkit と連携 | R27 |
| SciMLSensitivity.jl | v7.112.1（2026-06-25）。活発 | MIT | 前進・随伴の感度、ODE の推定 | Julia | R28 |
| ModelingToolkit.jl | v11.48.0（2026-12-03）。活発 | MIT | 記号的なモデル、最適化問題 | Julia。推定は別パッケージへ | R29 |
| MATLAB / Simulink Design Optimization | 版・ライセンスは未読 | 商用 | パラメータ推定・応答の最適化・感度解析のアプリ（要約だけ） | 本文は HTTP 403 で未取得【未確認】 | R36 |
| GenOpt | 最新 v3.1.1（2016-03-30）、最後の push 2016-10。停止 | LBNL の使用許諾（legal.html） | 外部のシミュレーションを呼ぶ汎用の最適化（建築設備で使われてきた、とのこと） | 入出力ファイル経由 | R23・P16 |
| BOPTEST | v0.9.0（2025-11-18）。push 2026-11-25 | 3 条項 BSD 形式 | 建物の制御の評価の枠組み（テストケース・KPI・予報・API） | Modelica から wrapper FMU を作る | R22 |
| Dakota | v7.0.0（2026-11-17）。活発 | LGPL | 最適化・UQ・較正の統合ソフト（サイトの記述） | 外部ソルバーを呼ぶ形（手引きは未読【未確認】） | R24 |

保守が止まっているもの: OMOptim（削除・archive）、OMSysIdent（2021）、ModestPy（2022、作者が明記）、scikit-optimize（archive）、GenOpt（2016）、JModelica.org（2019 に closed source）、PyFMI の PyPI の版（2018。GitHub は活発）、pyDOE2（2020 のリリース）。

## 4. FMI と最適化の接点

仕様の節番号は FMI 3.0.2 の公開 HTML（R10）と、2.0.5 の adoc の見出しの順（R13・R14）から。

| 事項 | FMI 2.0.5 | FMI 3.0.2 | 最適化・掃引での意味 |
| --- | --- | --- | --- |
| 方向微分 | 2.1.9 `fmi2GetDirectionalDerivative`（能力フラグ `providesDirectionalDerivative`、2.2.1 のスキーマ） | 2.2.12.1 `fmi3GetDirectionalDerivative`、`providesDirectionalDerivatives`（2.4.2） | 感度（ヤコビアン × 方向）を差分でなく FMU から得る。勾配法・ガウス・ニュートン法に必要 |
| 随伴微分 | 無い（adjoint の語が 0 件） | 2.2.12.2 `fmi3GetAdjointDerivative`、`providesAdjointDerivatives`（2.4.2） | 出力が少なく入力（パラメータ）が多い勾配を 1 回で得る |
| パラメータの種類 | 2.2.7 `variability`: `fixed` は初期化の後に固定、`tunable` は通信点で変更可（810〜815 行） | 2.4.7.4 `fixed`・`tunable`・`structuralParameter`（構造を変えるのは Configuration Mode、2.3.6）。`tunable` はイベントモードか通信点でだけ変更（`2_4_common_schema.adoc` の 1014〜1016 行） | 掃引の値を `fixed` に設定するなら、初期化の前（新しい実行）。`tunable` なら途中で変えられる |
| 初期化 | 2.1.6 | 2.3 の状態遷移 | 掃引のたびに初期化が走る。初期化が重いなら次の FMU 状態を使う |
| FMU 状態の取得と復元 | 2.1.8、`canGetAndSetFMUstate`・`canSerializeFMUstate` | 2.2.7.4、`canGetAndSetFMUState`（2.4.2） | 仕様自身が「非線形 MPC: 初期化後の状態を取り、最適化器の提案する入力で多数のシミュレーションをそこから再開」「高価な定常初期化の結果を保存」を用途に挙げる（R11） |
| 1 プロセスに 1 回 | 2.1.5 `fmi2Instantiate` の説明 | 2.4.2 `canBeInstantiatedOnlyOncePerProcess`（true なら 1 回だけ） | 並列には、別プロセスにするか、複数のインスタンスを許す FMU かを確かめる |

このリポジトリの熱 FMU（R38）は、FMI 2.0 の CS だけで、`canHandleVariableCommunicationStepSize` のみ宣言。C と G は `fixed` なので、掃引は新しいインスタンス（または `fmi2Reset` の後、初期化の前に再設定）が要る。`fmi2GetFMUstate`・`fmi2SetFMUstate`・`fmi2GetDirectionalDerivative` はどれも `fmi2Error`（`thermal.c:37`・`:38`・`:43`）。つまり状態の保存・復元・方向微分による感度はこの FMU でできず、有限差分と再実行になる。教材で「FMU の能力フラグを見て手段を選ぶ」という例になる。OpenModelica が出す FMU の `providesDirectionalDerivative` の値は【未確認】（手元で FMU を出せば `modelDescription.xml` で確かめられる）。

## 5. この教材で手元・CI で動かせる実験の案（案だけ。実行していない）

環境の確認: OpenModelica 1.27.2（`omc --version`、手元と CI）。MSL 4.1.0（ADR-0007）。Python は `.venv` が 3.14.7、`requirements-fmi.txt` に numpy 2.5.4・FMPy 0.3.26、SciPy・SALib・Optuna・pyDOE は無い（`requirements*.txt` を grep して 0 件）。ただし 33・36 章の計算は標準ライブラリだけで書かれている（numpy すら不要）。

| 順 | 案 | 道具 | 新しい依存 | 場所 |
| --- | --- | --- | --- | --- |
| 1 | ガウス・ニュートン法の自作で 33 章の (G, C) を 2 パラメータ同時に同定し、ヤコビアンの条件数で窓の長さと識別可能性を見る | numpy（または標準だけ） | 無し | CI の core |
| 2 | 有限差分の感度のステップ幅の走査と、Morris の要素効果の自作（36 章の R・qmax・設定温度・COP の感度） | numpy | 無し | CI の core |
| 3 | 36 章の `hvac_capstone.simulate` で 2 変数の格子掃引（R × 設定温度）と、`t_run` の実測、16 章の `N_runs × t_run` の検証 | 標準 + `time` | 無し | CI の core |
| 4 | 手元の `omc` で `-override`・`-overrideFile` の掃引（10 章の `RoomControl`）、再コンパイル無しの時間と、再ビルドの時間の比較。`-override` と `-overrideFile` の併用エラーも確認 | omc 1.27.2 | 無し（CI の openmodelica ジョブに足せる） | 手元と CI |
| 5 | 熱 FMU を FMPy で、`start_values` で C・G を変えた掃引。`fmi2GetFMUstate` が `fmi2Error` を返すこと（`thermal.c:37`）を実演し、FMU 状態の節の用途が使えないことを示す | FMPy 0.3.26 | 無し（既存の fmi 群） | CI の fmi |
| 6 | ラテン超方格の自作（数行）とランダム・格子の隙間の比較。Sobol 列は SciPy の `qmc` が簡単 | numpy | 無し（Sobol は SciPy） | CI の core |
| 7 | OpenModelica の動的最適化（`-g=Optimica`、`optimize`、手引きの BatchReactor）が 1.27.2 で動くか。動けば 36 章の 1 ステップ MPC と多ステップの最適を比べる。Ipopt が同梱かを含め【未確認】 | omc 1.27.2 | 無し | 手元で試し、動けば CI |
| 8 | `--calculateSensitivities` と `method="ida"` と `-idaSensitivity` で `$Sensitivities` を出し、33 章の閉形式 S_G・S_C と比べる（R02 の流れ） | omc 1.27.2 | 無し | 手元で試す |
| 9 | 多スタートと Nelder-Mead の自作で局所解の分布。種の記録 | numpy | 無し | CI の core |

上位 5 件（学習効果と依存の少なさの順）: 1（ガウス・ニュートン + 識別可能性）、2（有限差分と Morris）、3（2 変数の格子と N_runs × t_run の実測）、4（`-override` の掃引）、5（熱 FMU の掃引と状態の制約）。7・8 は結果が不確実なので手元で試してから決める。

新しい依存が要るもの（所有者の判断待ち）: SciPy 1.18.1（`least_squares`・`differential_evolution`・`qmc`。Python 3.14 の wheel は【未確認】）、SALib 1.6.0、pyDOE 1.8.0、Optuna 5.1.0、OMPython 4.1.0（CI に無い、22 章）。

## 6. 構成案

### 2 案の比較

| 観点 | (ア) 章の外の掘り下げ `book/deep-dive/optimization/` | (イ) 新しい章（37 章）を足す |
| --- | --- | --- |
| 字数の上限（B 4000・A 5000・C 3500） | 変えない。章の外なので上限の対象外（所有者に確認） | 上限の中に L0〜L2 を収める必要があり、17 話題は収まらない |
| 段式（L0〜L3）との相性 | 良い。ページごとに L0〜L3 を分けられる | 悪い。1 章に 4 段 × 17 話題を詰める |
| 既存の固定 | 影響なし | `tests/test_book_shape.py:179`（01〜36 の固定）、`:203`（目次 02〜36）、`scripts/validate_repository.py:70`（36 章）、スライド・図解・marimo・カタログ・Astro の一覧・01 章の表 |
| Astro（S120） | `site/src/content.config.ts` が `glob` で `book/` を読む。deep-dive の glob と目次のページを足す | 章の glob に乗る。増える番号を足すだけ |
| 33・36・28・05 章 | 外観のまま、末尾に deep-dive へのリンクを足す | 33・36 章との境界が曖昧になる |
| ソルバーの掘り下げ（S119）との形の統一 | そろえやすい | 別の形になる |

推奨: **(ア)**。理由は、(1) 話題が 17 と広く、L0〜L3 の段を 1 章に収められない、(2) 36 章の固定の検査と派生物への波及が無い、(3) S119 と同じ形にそろえられる、(4) 33・36 章の既存の例は質が高く、外観のまま残して「次はここ」とリンクする方が、本文の字数と検査を守れる。

### ページの一覧（案。★は第 1 波）

配置は `book/deep-dive/optimization/` の下に `L0-*.md`・`L1-*.md`・`L2-*.md`・`L3-*.md` を置く案（S119 の命名にそろえる）。前提は章の番号か同じ資料内のページ。「実験」は新しい依存の有無。

| 段 | ページ | 1 行の内容 | 前提 | 実験 |
| --- | --- | --- | --- | --- |
| L0 ★ | 00 地図 | 「調べる・合わせる・決める」の全体と、33・36・28・05 章との関係 | 01 章 | 無し |
| L0 ★ | 01 掃引と実験計画 | 掃引・格子・ラテン超方格・回数の爆発 | 36 章 | 無し |
| L0 ★ | 02 感度 | 局所と大域、何のために使うか | 33 章 | 無し |
| L0 ★ | 03 合わせる（同定） | 最小二乗・識別可能性・検証データ | 33 章 | 無し |
| L0 ★ | 04 決める（最適化） | 勾配・導関数不要・大域・制約・多目的 | 36 章 | 無し |
| L0 | 05 動的最適化と MPC | 軌跡の最適化と、毎回解き直す MPC | 28 章 | 無し |
| L0 | 06 不確かさ | モンテカルロ・区間 | 33 章 | 無し |
| L0 | 07 サロゲート・V&V・コスト・再現性 | 軽い近似、検証と妥当性、N_runs × t_run、種と記録 | 16・33 章 | 無し |
| L1 ★ | 11 格子の掃引と結果の管理 | 2 変数の格子、失敗の行、N_runs × t_run の実測 | L0-01 | 標準のみ |
| L1 | 12 実験計画 | 要因計画とラテン超方格を数行で | L0-01 | numpy |
| L1 ★ | 13 有限差分の感度 | ステップ幅と丸め誤差（33 章の拡張）、感度行列 | L0-02 | numpy |
| L1 | 14 Morris の要素効果 | 20 行の大域的感度 | L1-13 | numpy |
| L1 ★ | 15 ガウス・ニュートン法 | 2 パラメータの同定、ヤコビアン = 感度行列 | L1-13 | numpy |
| L1 | 16 識別可能性と窓 | 条件数、33 章の窓の長さの一般化 | L1-15 | numpy |
| L1 | 17 検証データの分割と過適合 | 時間で分ける、正則化 | L1-15 | numpy |
| L1 | 18 勾配法・準ニュートン | 2 変数の降下、直線探索、制約 | L0-04 | numpy |
| L1 | 19 導関数を使わない方法 | Nelder-Mead の自作（33 章の黄金分割の延長） | L0-04 | numpy |
| L1 | 20 大域的な方法 | 多スタート・差分進化・焼きなましの 1 世代 | L1-19 | numpy |
| L1 | 21 重み付き和とパレート | 36 章の λ をパレート前線に | 36 章 | numpy |
| L1 | 22 モンテカルロ法 | 33 章の 1000 回に名前を付ける、回数と精度 | 33 章 | 標準 |
| L1 | 23 多ステップの MPC | 3〜5 ステップの先読み、shooting の違い | 28・36 章 | numpy |
| L1 | 24 応答曲面とガウス過程 | 2 次の応答曲面、範囲外、GP は名前 | L1-15 | numpy |
| L1 | 25 再現性の記録 | 種・条件・版・結果の 1 行 | 33 章 | 標準 |
| L2 ★ | 31 OpenModelica の `-override` 掃引 | `-override` / `-overrideFile`、併用不可、再コンパイル無し | L1-11 | omc（依存なし） |
| L2 ★ | 32 FMI の能力フラグと最適化 | 方向微分・随伴・FMU 状態・`fixed`/`tunable`・1 プロセス | 20 章 | 熱 FMU を FMPy で |
| L2 | 33 OpenModelica の前進感度 | `--calculateSensitivities`・IDA・`$Sensitivities` | L1-13 | omc |
| L2 | 34 OpenModelica の動的最適化 | `-g=Optimica`・`optimize`・Ipopt、CasADi の古い経路 | L1-23 | omc（動くか【未確認】） |
| L2 | 35 OMPython の DoE | `ModelicaSystemDoE`、並列 | L2-31 | OMPython（依存の判断） |
| L2 | 36 OMSens・OMSysIdent・OMOptim の現状 | 何が生きていて何が止まっているか | L2-31 | 無し（読み物） |
| L2 | 37 SciPy・SALib・pyDOE・Optuna | 道具の対応表と最小の例 | L1 | SciPy 等（依存の判断） |
| L2 | 38 商用ツールの対応表 | Dymola・OCT・Simulink の機能の名前（公式の記述の範囲） | - | 無し |
| L2 | 39 BOPTEST と GenOpt | 建築設備の評価の枠組みと古い最適化プログラム | 36 章 | 無し |
| L3 | 41〜48 文献案内と導出 | 最小二乗の QR・SVD、KKT・SQP、DAE の随伴、Sobol の分散分解、ベイズ推定、多重射撃と選点、GP と獲得関数、NSGA-II | 各 L1 | 無し |

### 既存の章との分担

| 章 | 今のまま残す | 掘り下げ資料に任せる |
| --- | --- | --- |
| 33 | 一室の同定・感度・誤差の伝播の 1 本の例。末尾に L0-02・L0-03・L1-22 へのリンク | 識別可能性、非線形の一般形、大域的感度、モンテカルロの名前 |
| 36 | R の掃引と J の表。末尾に L0-01・L0-04 へのリンク | 格子・実験計画・探索・パレート |
| 28 | 1 ステップ MPC（候補 0/1）。「制約つき最適化器ではない」の注意はそのまま | 多ステップ・shooting・選点（L1-23、L2-34） |
| 05 | 刻み dt と許容誤差 | ソルバーの掘り下げ（S119）。目的関数のノイズが勾配に与える影響は L1-18 から 05 章と S119 へリンク |
| 16・17 | `N_runs × t_run` | L1-11 と L0-07 から引く（式は 16 章を正本にする） |

### marimo ノートの候補

`src/marimo/` に、既存の ch33・ch36 のスライダーを引き継ぐ形で、(1) 格子の掃引と N_runs × t_run のスライダー、(2) 有限差分の h のスライダー（感度）、(3) ガウス・ニュートン法の反復と窓の長さ（識別可能性）、(4) Morris の軌跡、(5) 多ステップ MPC の先読みの長さ、(6) パレート前線と λ。新しい依存を使う L2 のノートは、依存の判断が出るまで作らない。

## 7. 網羅性の点検（所有者の一覧にも本調査の話題にも無いが要る話題）

1. 目的関数の数値雑音（ソルバーの許容誤差・事象・不連続）が勾配と有限差分に与える影響（S119 と接続）。
2. シミュレーションの失敗・初期化の失敗の扱い（失敗を目的関数にどう入れるか。36 章の `ValueError` の行がその入口）。
3. 目的関数の設計と正規化（スケーリング。単位の違うパラメータの扱い）。
4. 励起と実験の設計（同定に使う入力信号。ステップだけでは足りない場合。33 章の窓の長さと同じ問題）。
5. 状態推定（観測器・カルマンフィルタ・移動窓推定）。同定と制御の間にある話題。
6. モデルの選択と複雑さ（AIC・BIC・1R1C か 2R2C か。13 章の AixLib の低次と高次）。
7. 停止基準と収束の診断。
8. ロバスト最適化・確率的最適化（不確かさの下での最適化）。
9. 時系列の検証（時間順の交差検証。データの前処理・欠測）。
10. 多忠実度（粗いモデルと細かいモデルを併用する）。
11. 結果の可視化（散布図行列・並行座標・応答曲面。Dymola の散布図の記述 R35）。
12. ワークフローの管理（条件と結果の台帳、再実行）。名前だけ。
13. ハードウェア（並列・GPU）と計算の予算。
14. 自動微分（CasADi・Julia）。随伴の実装の基礎。
15. 倫理・安全の観点（実設備に最適化の結果をそのまま入れない。34 章とは別。新しい企業・特許・人名は足さない）。

## 8. 用語の対訳表

| 日本語 | 英語 |
| --- | --- |
| 掃引、スイープ | sweep |
| 実験計画法 | design of experiments（DoE） |
| 要因計画 | factorial design |
| ラテン超方格 | Latin hypercube sampling（LHS） |
| 低食い違い量列 | low-discrepancy sequence |
| 感度解析 | sensitivity analysis |
| 前進感度 / 随伴感度 | forward sensitivity / adjoint sensitivity |
| 方向微分 / 随伴微分 | directional derivative / adjoint derivative |
| 同定、パラメータ推定、較正 | identification, parameter estimation, calibration |
| 最小二乗 | least squares |
| 識別可能性 | identifiability |
| 正則化 | regularization |
| 過適合 | overfitting |
| 検証データ | validation data |
| 最適化 | optimization |
| 準ニュートン法 | quasi-Newton method |
| 逐次二次計画法 | sequential quadratic programming（SQP） |
| 内点法 | interior-point method |
| 導関数を使わない最適化 | derivative-free optimization |
| 遺伝的アルゴリズム | genetic algorithm（GA） |
| 粒子群最適化 | particle swarm optimization（PSO） |
| 差分進化 | differential evolution |
| 焼きなまし法 | simulated annealing |
| ベイズ最適化 | Bayesian optimization |
| パレート前線 | Pareto front |
| 動的最適化、最適制御 | dynamic optimization, optimal control |
| 単一射撃法 / 多重射撃法 | single shooting / multiple shooting |
| 直接選点法 | direct collocation |
| モデル予測制御 | model predictive control（MPC） |
| 不確かさの定量化 | uncertainty quantification（UQ） |
| モンテカルロ法 | Monte Carlo method |
| サロゲートモデル、応答曲面 | surrogate model, response surface |
| 検証 / 妥当性確認 | verification / validation（V&V） |
| 自動微分 | automatic differentiation |

## 9. 【未確認】の一覧（22 件）

1. OpenModelica 1.27.2 で `optimize`（BatchReactor）が動くか、Ipopt が同梱か（案 7）。
2. CasADi への XML 書き出し（`translateModelXML`）の経路が 1.27.2 でまだ使えるか。
3. `--calculateSensitivities` + IDA が、階層のあるモデル・MSL 4.1.0 のモデルでどこまで動くか（手引きは最上位の Real パラメータだけ）。
4. OMSens 1.0.3 の機能の実際（README が簡素で、手引きを読んでいない）。
5. OMSens のライセンスの正式な表記（PyPI は OSMC 系、GitHub の SPDX は NOASSERTION）。
6. OMPython の `ModelicaSystemDoE` の並列の実測と、OMC の同時実行の安全性。
7. Dymola の手引きの関数名・ライブラリ名・版（製品紹介のページだけ）。動的最適化がベータという記述は要約だけ。
8. Modelon OCT のライセンス・価格・「Derivative free」の中身。
9. jmodelica/JModelica の運営主体（Modelon の公式か）。
10. MathWorks の製品の本文（HTTP 403。要約だけ）。
11. Dakota の手引きの本文（Modelica・FMU との接続）。
12. GenOpt の現行の Modelica・FMU との接続とライセンスの表記。Wetter と Wright（P16）の内容。
13. ModelingToolkit のパラメータ推定の手順の現行の API。
14. PyFMI に `get_adjoint_derivative` が無いこと（grep 0 件だけ）。
15. FMPy の `fmu_instance`（「実験的」）の実用性と、FMPy で並列に回すときの注意。
16. OpenModelica の FMU 出力が `providesDirectionalDerivative` を true にするか、FMI 3.0 の出力の対応版。
17. 論文 P01〜P22 の本文（Crossref で題名と年だけ確かめた）。P09 の誌の年、P16・P18・P22 の著者は記憶。PSO の原論文の DOI は未取得。
18. JCGM 101（モンテカルロ法）の本文。33 章の注記と同じ。
19. SALib の PyPI（1.6.0）と GitHub のリリース（v1.5.2）の食い違いの理由。
20. SciPy 1.18.1 の Python 3.14 用の wheel の有無（`.venv` は 3.14.7）。
21. CMA-ES（`cma`）・`smt`・`emcee` は PyPI の値だけで、本文・README を読んでいない。
22. 手引きの OMOptim の節と、OMOptim 削除済みの README の食い違いの扱い（どちらを正とするか）。

## 10. 所有者の判断待ち（1 件 1 行、既定つき）

1. 構成は (ア) 章の外の `book/deep-dive/optimization/` か、(イ) 新しい章か。既定: (ア)。
2. 掘り下げ資料は章の字数の上限（B 4000・A 5000・C 3500）の対象外でよいか。既定: 対象外（ページごとの目安は別に決める）。
3. 第 1 波の範囲（★の 12 ページ前後）でよいか。既定: ★だけ。
4. SciPy・SALib・pyDOE・Optuna を依存に入れてよいか（入れると L2-37 と案 6 の Sobol が書ける）。既定: 入れない。numpy の自作と OpenModelica で進める。
5. OMPython 4.1.0 を CI に入れてよいか（L2-35）。既定: 入れない。`-override` を `subprocess` で直接使う。
6. OpenModelica の動的最適化（案 7）と前進感度（案 8）を手元で試して、動いたものだけ載せてよいか。既定: 試して動いたものだけ。
7. 商用ツール（Dymola・OCT・Simulink）は対応表（L2-38）に、公式の記述の範囲で載せてよいか。既定: 載せる（優劣は断定しない、版と未読の範囲を書く）。
8. 33 章に「モンテカルロ法」の語を足す・36 章の末尾にリンクを足すなど、本文の最小の追記を行ってよいか。既定: 掘り下げ資料ができてからリンクだけ。
9. ベイズ推定・MCMC を名前と外観に留めてよいか。既定: 留める。
