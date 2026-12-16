# ソルバー調査 B「ツールと実装」（S119、2026-12-16）

ソルバー教材（大学入学レベルから掘り下げる形）を書く前の一次情報集め。章の本文ではない。確認日はすべて 2026-12-16。出典番号は `B01` からの台帳（`sources-solvers-2026-12-16-B-tools.json`）の番号で、既存の `book/references.md` の番号とは別。

S119 の統合役の照合（2026-12-16）: 要の事実を原文で読み直した結果は [solvers-2026-12-16.md](solvers-2026-12-16.md) の 2 節の表。この文書を直した箇所は、そこに「直した」と書いた。

## 0. 取得状態の読み方と全体の注意

| 区分 | 意味 |
| --- | --- |
| 本文（直読） | `gh api` でソース・rst・md の生のテキストを読んだ。逐語で引ける |
| 本文（要約経由） | WebFetch が返した要約を読んだ。引用符つきの文は取得ツールが逐語として返したもので、原文との照合はしていない（短い句だけを使う） |
| 一部 | 表の列が欠けた、ページの一部だけ取れた |
| 要旨だけ | 検索結果の抜粋だけ |
| 取得できず | 403・404・PDF の本文が読めない等 |

- 製品同士の優劣は書かない。プロプライエタリは「公式がこう書いている」の形だけで、ログイン無しで読めなかったものは【未確認】。
- 記憶だけで書いた事実は【未確認（記憶）】と分けた。本調査では数が少ない（9 節）。
- 版の対応: OpenModelica 1.27.2（手引き v1.27.2、2026-10-30 リリース）、SUNDIALS 7.9.0（2026-09-03）、SciPy 1.18.1（2026-08-21）、MATLAB R2026b、Rumoca v0.10.4（CI の固定版）と v0.11.1（2026-12-09、最新）。
- この調査は Python・Node・omc を動かしていない。ソースの読み取り（`gh api` で取得したテキスト）と Web の閲覧だけ。

## 1. 要約

1. OpenModelica 1.27.2 の `-s` の値は `dassl`（既定）・`ida`・`cvode`・`gbode`・`euler`・`rungekutta`・`symSolver`・`symSolverSsc`・`qss`・`optimization` の 10 個（手引きの旗の一覧とソース `simulation_options.c` が一致し、手元の omc の印字（`omc-behaviour-2026-12-10.md`）とも合う）。`heun`・`impeuler`・`trapezoid`・`imprungekutta`・`irksco` は 1.19・1.22 の手引きには `-s` の値としてあり、1.27 の一覧には無い。「最新」の手引き（v2.0.0-dev）では `-s=heun` などが `gbode` の短縮名として復活し、既定が `auto`、DASSL が非推奨になっている。版で別物なので、05 章の「手引きの既定は auto」は 2.0.0-dev の記述。
2. 1.27 の手引きが「非推奨」と名指しするのは `rungekutta`・`symSolver`・`symSolverSsc`・`qss`（「今後の版で削除」）。`qss` は旗の一覧で「experimental」。
3. OpenModelica の `dassl` の実体は DASSL の後継の DDASKR（根探索つき）を呼ぶ C のコードで、状態ごとに rtol = tolerance、atol = tolerance × max(|nominal|, 1e-32) を与える。名前が同じでも、原版 DDASSL（netlib で「daskr に置き換えられた」と注記）とは別の実装。
4. Rumoca の積分は内蔵（Rust）。既定の `auto` は、初期点の線形化（方向微分）が使えれば BDF（diffsol 0.13.2 に Rumoca が修正を当てたもの）、使えなければ陽 Runge-Kutta（Dormand-Prince 5(4)）。許容誤差の既定は rtol = atol = 1e-6（`SimOptions`、v0.10.4 と main で同じ）。27 章の「積分法と許容差は記録に無い」は、ソースで答えが出る（ただし CI がどちらを選んだかのログは無く【未確認】）。
5. 教材の固定版 v0.10.4 より新しい v0.11.0（NDF の修正、疎 LU の再利用）と v0.11.1（2026-12-09）がある。`--solver` の名前は docs 上で `auto`・`bdf`・`rk-like` の 3 つ（v0.10.4・v0.11.0・v0.11.1・main で同じ文面）。
6. 公式が名指しで注意するもの: Simulink の固定刻みは「誤差制御が無い」、SciPy は RK45 が失敗・発散したら剛性を疑う、Rumoca は事象が密な模型で陰解法が「Step size is too small」で止まりうる、Julia は SimpleDiffEq を「実験用」、EPIRK を「試験段階」。
7. SUNDIALS は BSD-3-Clause、CVODE は Adams-Moulton（1〜12 次）と BDF（1〜5 次）、IDA は DASPK 由来の BDF（1〜5 次）、根探索は奇数重根だけ。
8. プロプライエタリの積分法の公開記述: Wolfram System Modeler は DASSL・CVODES・Euler・Heun・RungeKutta、Dymola は（Dassault 系ヘルプの写しで）LSODAR・DASSL・Radau IIa・Esdirk・Dopri・Sdirk・Cerk・Rkfix と Euler、Modelon Impact は CVode（推奨）・Radau5ODE・RungeKutta34・Dopri5・RodasODE・LSODAR・ExplicitEuler、Simulink は auto（既定）と ode45 系・ode15s 系・固定刻みの ode1〜ode8・ode14x・ode1be。
9. 読めなかった: SimulationX・Simcenter Amesim・MapleSim の公式のソルバー記述、Altair Twin Activate の solver 名（PDF）、Hairer のコードの原本（unige.ch が 403）。すべて【未確認】。

## 2. 節 A: いま使えるソフトのソルバー一覧（問い 1）

### 2.1 大学入学レベルの説明（外観）

- 微分方程式を計算機で解くとき、時間を小さな刻みに区切り、1 歩ずつ状態を進める。この 1 歩の進め方が「積分法（ソルバー）」。
- 刻みが決まった固定刻みと、誤差を見て刻みを変える可変刻みがある。可変刻みは「許容誤差」を目安に刻みを決める。
- 変化の速さが極端に違う問題（剛性、stiff）では、陽的な方法は刻みを極端に小さくしないと発散し、陰的な方法（連立方程式を毎歩解く）が向く。
- 制御や熱・流体の模型は、方程式の一部が微分でなく代数（DAE）で、スイッチなどで途中で式が切り替わる（事象）ので、ツールはこれらも扱える積分法を選んで渡す。
- ほとんどのツールは既定の方法と許容誤差を持ち、そのまま動く。値と方法は設定で変えられ、変えると結果がわずかに変わる。

### 2.2 掘り下げの案

もう少し詳しく（学習者が能動的に開く第 1 段）:

- 各ツールの既定の名前と許容誤差を 1 枚の表で見せる（2.4〜2.6 の表が素材）。
- 「名前の系統」を 4 つに分ける: 陽 Runge-Kutta（RK45・Dopri・RK4）、BDF/NDF（DASSL・IDA・CVODE-BDF・ode15s）、Adams（CVODE-Adams・LSODA の非剛性側）、陰 Runge-Kutta/Rosenbrock（Radau・ESDIRK・Rodas・ode23s）。5 節の対応表。
- 「許容誤差は局所誤差の目安で、全体誤差の保証ではない」を、05 章の RC と OpenModelica の実測（既定 dassl・1e-6）で見せる。
- 剛性の判定を「陽の RK45 が失敗・遅いなら疑う」（SciPy、MATLAB の公式の言い方）で教える。

実装・仕様まで（第 2 段）:

- BDF の式（CVODE の式 K1 = q、K2 = 0）、Newton 反復の行列 M ≈ I − γJ、Jacobian の与え方（数値・記号・色づけ）、疎行列の線形ソルバー（KLU・UMFPACK）。
- 根探索の実装（符号変化の検出と修正割線法、奇数重根だけ見つかる）、事象の後の再初期化。
- 同名ソルバーの実装差（DASSL / DDASKR / IDA）と、SUNDIALS の版（7.9.0 と、Assimulo が追う 2.7.0）。

### 2.3 OpenModelica（1.27.2）

| 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- |
| 手引きの版は「OpenModelica User's Guide v1.27.2」。解くページの題は Solving Modelica Models | B01 | https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html | 2026-12-16 | 本文（要約経由） |
| 表: DASSL = BDF・陰・stiff・sparse/dense・次数 1〜5 適応・刻み適応。IDA = BDF・stiff・sparse/dense・次数 1〜5。CVODE = Adams-Moulton・non-stiff・dense・次数 1〜12、CVODE = BDF・stiff・dense・次数 1〜5。GBODE = RK・陽・non-stiff・1〜14 次、陰・stiff・1〜12 次、multi-rate・1〜14 次。Euler = 陽・non-stiff・dense・1 次・固定刻み | B01 | 同上 | 2026-12-16 | 本文（要約経由） |
| 既定: 「DASSL is the default solver in OpenModelica, because of a severals reasons.」（原文の綴りのまま） | B01 | 同上 | 2026-12-16 | 本文（要約経由） |
| 手引きは既定の許容誤差を書いていない（このページ） | B01 | 同上 | 2026-12-16 | 本文（要約経由） |
| 旗 `-s` の既定は `dassl`。値と説明: dassl「BDF method - implicit (dense solver)」次数 1〜5、ida「SUNDIALS IDA solver - BDF method - implicit (sparse/dense solver, default sparse)」、cvode「BDF or Adams-Moulton」次数 1〜12、gbode「generic Runge-Kutta ODE solver」次数 1〜14・二刻み（bi-rate）可、euler「explicit Euler, fixed step size, order 1」、rungekutta「classical Runge-Kutta - explicit, fixed step, order 4」、symSolver「symbolic inline Solver [compiler flag '--symSolver' needed]」、symSolverSsc、qss「A QSS solver [experimental]」、optimization「Special solver for dynamic optimization」 | B02 | https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html | 2026-12-16 | 本文（要約経由） |
| ソースの配列 `SOLVER_METHOD_NAME`・`SOLVER_METHOD_DESC` も同じ 10 個（`unknown` は占い札で有効値ではない） | B07 | https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c | 2026-12-16 | 本文（要約経由） |
| 手元の omc 1.27.2 の `simulate` は既定で `method = 'dassl'`、`tolerance = 1e-6`、500 区間。`-s auto` は「unrecognized option」。LOG_SOLVER で「recognized solver: dassl」「The relative tolerance is 1e-06」、最大次数 5、等間隔の時間格子 | B11 | `doc/research/omc-behaviour-2026-12-10.md` 3 節（この教材の記録、手元の実行） | 2026-12-10（記録） | 本文（直読、自分で再実行はしていない） |
| `-jacobian`: 既定は dassl・ida で `coloredNumerical`（要 `--generateDynamicJacobian=numeric`）。ほかに `internalNumerical`・`coloredSymbolical`・`coloredSymbolicalAdjoint`・`numerical`・`symbolical` | B02 | 同 simulationflags | 2026-12-16 | 本文（要約経由） |
| `-ls`（線形ソルバー）の値: lapack・lis・klu・umfpack・totalpivot・default（LAPACK、全面ピボットを予備） | B02 | 同上 | 2026-12-16 | 本文（要約経由） |
| `-noRootFinding`: dassl・ida の内部の根探索を止める。`-cvodeLinearMultistepMethod`（既定 CV_BDF、CV_ADAMS）・`-cvodeNonlinearSolverIteration`（Newton は BDF 向き、固定点は Adams 向き）。`-tolerance`: 「Specifies solver tolerance」（既定の記載なし） | B02 | 同上 | 2026-12-16 | 本文（要約経由） |
| GBODE の旗: gbm の値は adams・expl_euler・impl_euler・trapezoid・sdirk2〜4・esdirk2〜4s7・radauIA2〜4・radauIIA2〜7・lobattoIIIA/B/C3〜4・gauss2〜6・merson・heun・fehlberg 系・dopri 系・tsit5・rungekutta・rungekuttaSsc。gbctrl（刻み制御）の値は i・pi_33 など多数と const。gbint（補間）、gberr（誤差推定）、gbnls（newton・kinsol・internal 等）。既定は旗の一覧に無い。手引きの本文は「By default the solver runs in single-rate mode using the embedded RK scheme ESDIRK4」 | B02・B01 | 同上 | 2026-12-16 | 本文（要約経由） |
| 1.27 の手引きは CVODE の Jacobian を「its internal dense difference quotient approximation」、IDA は疎な非線形ソルバー KINSOL への接続、DASSL は「Internal non-linear and linear equation systems are solved using dense methods」と書く | B01 | 同 solving | 2026-12-16 | 本文（要約経由） |
| 「最新」の手引きは v2.0.0-dev。既定の `auto` は「状態なしなら陽 Euler、`--daeMode` なら IDA、それ以外は CVODE」。「DASSL is deprecated and will be removed in OpenModelica 2.0.0.」「Use IDA instead」。状態の無いモデルは、方法を明示しても陽 Euler で動く（S119 の照合で追加した、同じページの記述）。DASSL は 1.27 までの `auto` の選び先だった、とも書く。許容誤差の既定の記載なし | B03 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html | 2026-12-16 | 本文（要約経由） |
| 最新の手引きの短縮名: `-s=rungekutta`→gbm=rungekutta、`heun`→heun、`impeuler`→impl_euler、`trapezoid`→trapezoid、`imprungekutta`→radauIA2、`irksco`→trapezoid、`rungekuttassc`→rungekuttaSsc（いずれも `-s=gbode`） | B03 | 同上 | 2026-12-16 | 本文（要約経由） |
| 1.19 と 1.22 の手引きの `-s` の値には heun・impeuler・trapezoid・imprungekutta（Radau・Lobatto IIA、1〜6 次、`-impRKOrder`）・irksco（独自 RK、1〜2 次、陰・刻み制御）がある。1.22 には gbode もあり、cvode は「experimental implementation」、rungekuttaSsc は「[experimental]」。1.19 に gbode は無い | B05・B06 | https://openmodelica.org/doc/OpenModelicaUsersGuide/1.22/simulationflags.html 、https://openmodelica.org/doc/OpenModelicaUsersGuide/1.19/simulationflags.html | 2026-12-16 | 本文（要約経由） |
| 1.26.0 の手引きも非推奨に `rungekutta`・`symSolver`・`symSolverSsc`・`qss` を挙げる（1.27 と同じ） | B04 | https://openmodelica.org/doc/OpenModelicaUsersGuide/v1.26.0/solving.html | 2026-12-16 | 本文（要約経由） |
| ソース `solver_main.c`（v1.27.2）の `solver_main_step` が扱う列挙: S_EULER・S_RUNGEKUTTA・S_DASSL・S_OPTIMIZATION（Ipopt あり）・S_IDA・S_CVODE・S_SYM_SOLVER・S_SYM_SOLVER_SSC・S_GBODE。S_QSS は別処理。`impeuler` 等の文字列はこのファイルに無い。状態が無いのに optimization のときは S_EULER に落とす | B08 | https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/solver_main.c | 2026-12-16 | 本文（要約経由） |
| 最新のリリース表示は v1.27.2（2026-10-30）、その前が v1.27.1（2026-09-08）、v1.27.0（2026-07-02） | B63 | GitHub API `repos/OpenModelica/OpenModelica/releases` | 2026-12-16 | 本文（直読） |

### 2.4 他の Modelica ツール（商用を含む）

| ツール（版） | 積分法の名前（公式の記述） | 既定・許容誤差・選び方（公式の記述） | 出典・取得状態 |
| --- | --- | --- | --- |
| Dymola（版不明。Dassault 系の CATIA ヘルプにある「Dymosim Integrators」。Dymola 本体の公式マニュアルではなく、写しの可能性がある） | 可変刻み: LSODAR（次数 1〜12 と 1〜5、Adams）、DASSL（1〜5、BDF）、Radau IIa（5）、Esdirk23a（3）、Esdirk34a（4）、Esdirk45a（5）、Dopri45（5）、Dopri853（8）、Sdirk34hw（4）、Cerk23・34・45。固定刻み: Euler（1）、Rkfix2・3・4 | 「事象が多くないとき: 剛性なら LSODAR、非剛性なら DASSL。事象が多いとき: 剛性なら Radau IIa か Esdirk（厳しい許容誤差なら高次）、非剛性なら Cerk か Dopri」。固定刻み 4 種は「intended for real-time simulations」。既定の許容誤差はこのページに無い。表の列見出しが取れず、次数以外の列（剛性・事象など）の意味は【未確認】 | B52、一部 |
| Wolfram System Modeler（Simulation Center の記述は版の表示なし。`SystemModelSimulate` は 2018（11.3）導入、2022（13.2）更新） | Simulation Center: DASSL、CVODES（どちらも可変刻み・可変次数の BDF、CVODES は前進感度解析つき）、Explicit Euler、Heun、Runge-Kutta（RK4）の固定刻み。`SystemModelSimulate` の Method: 適応刻み "DASSL"（DAE）・"CVODES"（ODE）、固定刻み "Euler"（1 次）・"Heun"（2 次）・"RungeKutta"（4 次）、"NDSolve" | 適応刻みの許容誤差の既定は 10^-6、固定刻みの StepSize 既定は 10^-3。Simulation Center の既定の区間数は 2000。既定のソルバーはどちらのページにも明記なし（Method の既定は Automatic でその中身も書かず）。「Accurate event detection: Toggles root finding when using fixed-step solvers. If turned off, events will occur at the next output point.」。許容誤差の目安として「reduce the desired global tolerance with a factor of 0.01 and use that as tolerance」 | B50・B51、本文（要約経由） |
| Modelon Impact（Help Center v10.27.0）/ OPTIMICA Compiler Toolkit | 「Currently supported solvers are, CVode, Radau5ODE, RungeKutta34, Dopri5, RodasODE, LSODAR, and ExplicitEuler.」 | 「The recommended solver is "CVODE".」rtol の既定 1e-4（FMU の default experiment から取る）。maxh・minh・inith。ExplicitEuler は `h`「This setting is mandatory!」。`with_jacobian`（既定 False）「all models can't generate an analytical Jacobian」。`store_event_points`（既定 true） | B53、本文（要約経由）。OCT の別ページ（CS FMU 用）の記述は検索の抜粋だけ（B65、要旨だけ） |
| Altair Twin Activate（ヘルプの表示は 2026、版の数は書かれず） | Solvers タブで選ぶ。名前の一覧は HTML ヘルプに無く、Extended Definitions の「hybrid simulator and its interface with numerical solvers」の章にあるとされる。PDF は取得したが本文を取り出せなかった | 時間許容の助言（auto で失敗するなら小さな値から）。solver 名・既定は【未確認】 | B54、一部。PDF は取得できず（B66） |
| SimulationX（ESI） | 【未確認】（公開の公式ドキュメントを見つけられなかった） | 【未確認】 | 検索のみ、取得できず |
| MapleSim | 【未確認】（MapleSim の設定画面の公式記述は取得できず）。隣接情報として Maple の `dsolve,numeric` の方法: rkf45・ck45・rosenbrock・bvp・rkf45_dae・ck45_dae・rosenbrock_dae・dverk78・lsode・gear・taylorseries・mebdfi・classical。既定は rkf45（5 次）、`stiff=true` で rosenbrock | MapleSim がこの方法を使うかは【未確認】 | B55（Maple の本体）、本文（要約経由）。MapleSim: 取得できず |
| Simcenter Amesim | 【未確認】（公式ドキュメントはログインが要る/見つからず）。二次: Wikipedia の機能一覧に LSODA・DASSL・DASKR・固定刻みとある | 【未確認】 | B67（二次、要旨だけ） |

### 2.5 MATLAB / Simulink / Simscape

| 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- |
| Simulink: 「New models have their solver selection set to auto solver by default.」可変刻みは「better suited for purely continuous models」、固定刻みは「recommended for a model that contains several switches」。剛性なら ode15s を自動選択。コード生成して配備すると「you can use only a fixed-step solver」。剛性対応の接尾辞は s・t・tb | B28 | https://www.mathworks.com/help/simulink/ug/choose-a-solver.html | 2026-12-16 | 本文（要約経由）、R2026b |
| 自動選択の結果として挙がる名前: ode45・ode15s・ode23t・ode23tb・ode3・ode14x | B28 | 同上 | 2026-12-16 | 本文（要約経由） |
| ソルバー選択の旗 Solver の変数刻み側に `daessc (DAE solver for Simscape)`。「available only with Simscape products」。既定は `auto`（プログラムでは "VariableStepAuto"）。相対許容誤差・絶対許容誤差の既定はこのページに無い | B31 | https://www.mathworks.com/help/simulink/gui/solver.html | 2026-12-16 | 本文（要約経由）、R2026b |
| 固定刻み: ode1 = Euler、ode2 = Heun、ode3 = Bogacki-Shampine、ode4 = RK4、ode5 = Dormand-Prince、ode8 = Dormand-Prince RK8(7)。ode14x・ode1be は陰解法。「None of these solvers have an error control mechanism.」 | B30 | https://www.mathworks.com/help/simulink/ug/fixed-step-solvers-in-simulink.html | 2026-12-16 | 本文（要約経由）。ode14x・ode1be の次数はページに無い（取得ツールが「Newton と外挿の組み合わせ」と返したが、原文照合なし） |
| 解法の比較ページ: ode113 = 陽・多段・可変次数（1〜13 次）、ode15s = 陰・多段・可変次数（1〜5 次、Maximum Order で上限を変えられる）。それ以外の solver は表に無い | B29 | https://www.mathworks.com/help/simulink/ug/compare-solvers.html | 2026-12-16 | 本文（要約経由） |
| MATLAB 本体: 「ode45 should be the first solver you try.」ode15s: 「Try ode15s when ode45 fails or is inefficient and you suspect that the problem is stiff.」ode23t: 「if the problem is only moderately stiff and you need a solution without numerical damping」。ode15i: 完全陰 f(t,y,y')=0 と指数 1 の DAE | B33 | https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html | 2026-12-16 | 本文（要約経由）、R2026b |
| `odeset`: RelTol 既定 1e-3、AbsTol 既定 1e-6。Jacobian、JPattern（疎パターン）、Vectorized、Events、Mass（質量行列）、MStateDependence、MassSingular、NonNegative の引数 | B34 | https://www.mathworks.com/help/matlab/ref/odeset.html | 2026-12-16 | 本文（要約経由）、R2026b |
| Simscape: 「For desktop simulation, it is recommended that you use a variable-step solver.」「The ode15s solver is more stable, but tends to damp out oscillations.」「The ode23t solver captures oscillations better but is less stable.」「The daessc variable-step Simulink solver is designed specifically for physical modeling.」固定刻みのローカルソルバーは大域の可変刻みと組み合わせる。Backward Euler は「tends to damp out oscillations, but is more stable」、台形則は「captures oscillations better but is less stable」。DAE の指数・Jacobian の記述は無い | B32 | https://www.mathworks.com/help/physmod/simscape/ug/making-optimal-solver-choices-for-physical-simulation.html | 2026-12-16 | 本文（要約経由）、R2026b |
| Simulink の相対許容誤差・絶対許容誤差の既定は、取得できたページに無い（`relative-tolerance.html` は 404）【未確認】。ode45 の内部の式、daessc の式も【未確認】 | B31 | — | 2026-12-16 | 取得できず |

### 2.6 Julia / Python / C・Fortran ライブラリ / FMI 系

| 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- |
| DifferentialEquations.jl（v8.1.1、2026-08-27 のリリース。ページは OrdinaryDiffEq v7 と DifferentialEquations.jl v8 を参照）の既定の助言: 「For default tolerances, `AutoTsit5(Rosenbrock23())` is a good choice.」非剛性は Tsit5、高精度の非剛性は Vern9、剛性の高い許容誤差は Rosenbrock23 か TRBDF2、中程度は Rodas5P・Rodas4P、低許容誤差は radau、最大規模は QNDF か FBDF、他に CVODE_BDF と lsoda。「ode15i → IDA() or DFBDF()」、ただし多くの場合 Rodas5P が DAE を扱え効率がよい | B47 | https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/ | 2026-12-16 | 本文（要約経由） |
| 共通の許容誤差の既定: abstol 1e-6、reltol 1e-3（決定論的方程式）、確率方程式は 1e-2。「Many of the defaults depend on the algorithm or the package the algorithm derives from.」`adaptive` 既定 true | B48 | https://docs.sciml.ai/DiffEqDocs/stable/basics/common_solver_opts/ | 2026-12-16 | 本文（要約経由） |
| ModelingToolkit（ページの表示は v11.47.0、最新リリースは v11.48.0・2026-12-03）: 「Automatic symbolic transformations, such as index reduction of differential-algebraic equations, make it possible to solve equations that are impossible to solve with a purely numeric-based technique.」別名消去と非線形の tearing。記号 Jacobian・疎 Jacobian の詳細はトップページに無い。解くのは DifferentialEquations.jl に渡す | B49 | https://docs.sciml.ai/ModelingToolkit/stable/ | 2026-12-16 | 本文（要約経由） |
| SciPy `solve_ivp`（1.18.1、2026-08-21。docstring は main のソースを直読）: method 既定 'RK45'（5(4) 次の陽 RK）、'RK23'（3(2)）、'DOP853'（8 次、Fortran の DOP853 の Python 実装）、'Radau'（Radau IIA 5 次の陰 RK）、'BDF'（1〜5 次、NDF 修正）、'LSODA'（Adams/BDF の自動切替、ODEPACK の Fortran のラッパー）。rtol 既定 1e-3、atol 既定 1e-6。「If not sure, first try to run 'RK45'. If it makes unusually many iterations, diverges, or fails, your problem is likely to be stiff and you should use 'Radau' or 'BDF'.」「'DOP853' is recommended for solving with high precision」 | B26・B27 | https://github.com/scipy/scipy/blob/main/scipy/integrate/_ivp/ivp.py | 2026-12-16 | 本文（直読） |
| SciPy の Jacobian: `jac`（定数行列・疎・関数。省略時は有限差分、「It is generally recommended to provide the Jacobian」）、`jac_sparsity`（有限差分の疎構造。LSODA は不可）、LSODA は `lband`・`uband`。事象は符号変化で探し、「if multiple zero crossings occur within one step, events may be missed」 | B26 | 同上 | 2026-12-16 | 本文（直読） |
| SUNDIALS 7.9.0（2026-09-03、BSD-3-Clause）。CVODE: 「variable-order, variable-step multistep methods」、非剛性に Adams-Moulton（次数 1〜12）、剛性に BDF（固定先頭係数の形、1〜5 次）。非線形は既定 Newton、非剛性向けに Anderson 加速つき固定点反復。Krylov は GMRES を「best overall choice」と推奨。Jacobian は密/帯の行列なら利用者関数か差分商（S119 の照合で直した: 「GMRES を best overall choice」の文は Mathematics.rst でなく `Introduction.rst` にある。reltol の助言「1e-3 より大きくするのは勧めない」は `Usage/index.rst`） | B35・B36・B40 | https://github.com/LLNL/sundials/blob/v7.9.0/doc/cvode/guide/source/Mathematics.rst 、同 `Introduction.rst` | 2026-12-16 | 本文（直読） |
| IDA: 「IDA is based on DASPK」で ANSI C に書き直したもの。DAE の IVP 用。BDF の固定先頭係数形、1〜5 次。指数 1 の半陽的な系は一貫した初期条件を計算する routine がある。根探索あり | B37 | https://github.com/LLNL/sundials/blob/v7.9.0/doc/ida/guide/source/Mathematics.rst | 2026-12-16 | 本文（直読） |
| ARKODE: 「adaptive-step time integration modules for stiff, nonstiff and mixed stiff/nonstiff systems of ODEs」。ARKStep（加法的 RK、陽 + 対角陰、ImEx）・ERKStep・SPRKStep・MRIStep。KINSOL: Newton-Krylov の非線形系ソルバー（固定点反復も）。IDA と KINSOL は OpenModelica の GBODE・IDA が使う | B38・B39 | https://github.com/LLNL/sundials/blob/v7.9.0/doc/arkode/guide/source/Introduction.rst | 2026-12-16 | 本文（直読） |
| ODEPACK（LLNL）: 「ODEPACK is a collection of Fortran solvers for the initial value problem for ordinary differential equation systems.」LSODE と 8 つの変種（LSODES・LSODA・LSODAR・LSODPK・LSODKR・LSODI・LSOIBT・LSODIS）の 9 つ。「All are in the public domain and are freely available.」DLSODE の `MF`: 10 = Adams・Jacobian 不要、21/22 = BDF・密・利用者/内部の Jacobian、24/25 = 帯。DLSODES は疎。2003-11-12 版 | B44・B43 | https://computing.llnl.gov/projects/odepack 、https://www.netlib.org/odepack/opkdmain.f | 2026-12-16 | LLNL: 本文（要約経由）。opkdmain.f は最初の 10 万字（DLSODE・DLSODES）だけ。LSODA・LSODAR の記述は取得できず【未確認】（SciPy の docstring の「Adams/BDF の自動切替」で代替） |
| DDASSL: 「solves a system of differential/algebraic equations of the form G(T,Y,YPRIME) = 0」、BDF の 1〜5 次、作者 Petzold（LLNL）、改版履歴は 830315 から 000711。Jacobian は `INFO(5)`（0 = 数値差分、1 = 利用者の JAC）、`INFO(6)` で帯、許容誤差はスカラかベクトル、`INFO(11)` で初期の YPRIME を計算。ソースに根探索の記述は無い。netlib の目録は ddassl.f・ddasrt.f に「superseded by daskr.tgz」と注記し、daskr は「differential-algebraic system solver with rootfinding」（Brown・Hindmarsh・Petzold、SIAM J. Sci. Comp. 15(6) 1994・19(5) 1998 が参照） | B41・B42 | https://www.netlib.org/ode/ddassl.f 、https://www.netlib.org/ode/ | 2026-12-16 | ddassl.f は先頭 10 万字（全体の約 9 割）を要約経由。目録は直読 |
| Hairer の DOPRI5・DOP853・RADAU5・RODAS・SEULEX: 原本のページ（`unige.ch`）は WebFetch・curl とも 403。二次: DOP853 は「explicit Runge-Kutta method of order 8(5,3) due to Dormand & Prince (with stepsize control and dense output)」（現代化した Fortran 版の README）、Assimulo は「Hairer's codes Radau5, Rodas and Dopri5 is also available」、SciPy の DOP853 は Fortran の原本の Python 実装 | B45・B46・B57・B26 | https://www.unige.ch/~hairer/software.html（取得できず） | 2026-12-16 | 原本: 取得できず。二次: 本文（直読/要約経由） |
| Assimulo（3.9.0、2026-11-20、GitHub の表示は LGPL-3.0）: 解法クラスは明示 Euler・陰 Euler・RungeKutta4・RungeKutta34・Dopri5・Radau5ODE・RodasODE・LSODAR・DASP3ODE（陽的）、IDA・Radau5DAE・GLIMDA・ODASSL（陰的）、CVode。「Current Assimulo development aims for compliancy with Sundials v2.7.0」。CVode と IDA は事象（根）関数に対応 | B57 | https://github.com/modelon-community/Assimulo | 2026-12-16 | 本文（直読） |
| PyFMI（2.24.0、2026-11-23）: `simulate` の solver 既定は 'CVode'、ncp（通信点の数）500。他に Radau5ODE・RungeKutta34・Dopri5・RodasODE・LSODAR・ExplicitEuler・ImplicitEuler。atol の既定は rtol × 0.01 × 状態の公称値。rtol は FMU の許容誤差から。ライセンス LGPL-3.0（GitHub の表示）。S119 の照合: PyPI の PyFMI は 2.5 のままで、GitHub のリリース 2.24.0 と版が食い違う（`pip install pyfmi` で GitHub の最新が入るとは限らない） | B58 | https://github.com/modelon-community/PyFMI（`src/pyfmi/fmi_algorithm_drivers.py`） | 2026-12-16 | 本文（直読） |
| FMPy（v0.3.32、2026-09-09、2 条項 BSD）: `simulate_fmu` の ME の solver は 'CVode'（既定）と 'Euler' の 2 つ。「Unknown solver ... Must be one of 'Euler' or 'CVode'.」相対許容誤差は引数、無ければ FMU の experiment の tolerance、それも無ければ 1e-5。CVode は SUNDIALS 7.5.0 を自前でビルドして同梱（main の `native/build_cvode.py`。教材が固定する v0.3.26 は SUNDIALS 5.3.0 をビルドし、実行時に主版 5 を確かめる。S119 の照合） | B59 | https://github.com/CATIA-Systems/FMPy（`src/fmpy/simulation.py`） | 2026-12-16 | 本文（直読） |
| OMSimulator（最新のリリース表示は v2.1.3、2024-11-22）の `oms_setSolver`: 強連成系（sc）に `oms_solver_sc_explicit_euler`・`oms_solver_sc_cvode`、弱連成系（wc）に `oms_solver_wc_ma`・`wc_mav`・`wc_mav2`（マスターアルゴリズム）。`oms_setTolerance` の説明は「Default values are 1e-4 for both relative and absolute tolerances.」（S119 の照合: master の `setSolver.rst` の列挙に ida は無いが、v2.0.0-dev の CLI は `--solver {euler,cvode,ida}`、1.27 の CLI は `euler,[cvode]` で cvode が既定）強連成では相対許容誤差を CVODE に、絶対許容誤差を代数ループに使う | B60 | https://github.com/OpenModelica/OMSimulator/tree/master/doc/UsersGuide/source/api | 2026-12-16 | 本文（直読、master のソース） |

## 3. 節 B: Rumoca（問い 2）

### 3.1 大学入学レベルの説明（外観）

- Rumoca は、Modelica で書いた模型を「記号の連立方程式（DAE）」に直し、その方程式を計算する道具。Rust 言語で書かれている。
- 積分（時間を進める計算）は Rumoca の中に入っている。外部のソルバー（SUNDIALS など）には渡さない（FMI の Model Exchange の形で内部のホストが回す）。
- 利用者は `--solver` で積分法を選べ、既定の `auto` は模型を見て方法を決める。選べる名前は 3 つ（`auto`・`bdf`・`rk-like`）。
- 計算結果は CSV や HTML で出て、別の道具へ渡す変換（CasADi・JAX・C・Rust・FMU）もできる。
- 教材では、Decay（`der(x) = -k*x`）を CI で動かし、解析解と比べた。

### 3.2 掘り下げの案

もう少し詳しく:

- 3 つの名前の意味: `bdf` = 陰的多段（diffsol）で剛性・滑らかな DAE 向き、`rk-like` = 陽 RK 系で非剛性・事象が密な模型向き（公式の言い方）。
- 許容誤差は rtol = atol = 1e-6 が既定。`--dt` は「出力の間隔」（陽の経路では固定刻み）で、陰の経路の内部刻みではない（公式の言い方。27 章の「`--dt` を積分の刻みと読んだ」誤りの切り分けに使える）。
- 「`auto` は剛性を判定しているわけではない」（ソース）。

実装・仕様まで:

- 設計の文書（SPEC_0038）: 内部のソルバーとの境界は FMI 3 Model Exchange だけで、数値法は `MeIntegratorBackend` を実装するだけ。事象・初期化・再初期化は共通のホストが持ち、数値法が変わってもモデルの意味が変わらない。
- diffsol 0.13.2 を取り込み、BDF の 2 か所と線探索の 1 か所を直している（受理した状態と連続拡張の食い違い、最小刻みの処理、Newton の収束履歴）。
- 版の更新: v0.10.4 で `--solver velimplicit`（固定刻みの陰解法、opt-in）、v0.11.0 で NDF の誤差次数の修正と疎 LU の再利用、v0.11.1 で diffsol の fork を直接依存に。

### 3.3 根拠の事実

| 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- |
| 「Rumoca is a Modelica compiler for scientific computing.」Apache License 2.0。静的リンクのバイナリは依存先のライセンスも負う（`option-ext` に MPL-2.0 の告知）。CasADi・JAX・CUDA・実験的 WebGPU、eFMI の書き出し、Python・JavaScript から使える。README に版の数は無い（PyPI・npm のバッジだけ） | B12 | https://raw.githubusercontent.com/CogniPilot/rumoca/main/README.md | 2026-12-16 | 本文（要約経由）。27 章の出典 [8] と同じ文書で、2026-12-03 の確認と同じかは再比較していない |
| リリース: v0.10.3（2026-10-27）、v0.10.4（2026-11-02）、v0.11.0（2026-11-30）、v0.11.1（2026-12-09、Latest）。`sim-*` の名前は事前リリースで、`/sim` の部品 | B13・B63 | https://github.com/CogniPilot/rumoca/releases | 2026-12-16 | 本文（要約経由）＋ API で日付（直読） |
| v0.10.4 の注記: 「Add an opt-in fixed-step implicit solver (--solver velimplicit)」、FMI の方向微分の書き出し、Co-Simulation の substep の再試行。v0.11.0: 「fix(solver): align NDF error order and refresh truncated-step matrices」「perf(solver): reuse sparse LU factors for implicit iteration and projection」。v0.11.1: 「Depend on the diffsol fork directly」「Apply rust-fixed-ode time events near the step end at the step end」 | B13 | 同上 | 2026-12-16 | 本文（要約経由） |
| docs「Solvers and Accuracy」: 「Rumoca ships several integration methods behind one `--solver` flag (CLI), `solver` key (`[sim]` in scenarios), or `Solver` experiment annotation.」表の全体は `auto`（既定、「picks a method from the model's structure」）、`bdf`（「Implicit multistep (diffsol)」、剛性・滑らかな DAE）、`rk-like`（「Explicit Runge–Kutta-style」、非剛性・事象が多い）。「A name that is not in it is an error ... rumoca never falls back to a different solver」。この文面は v0.10.4・v0.11.0・v0.11.1・main で同一 | B14 | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/simulation/solvers.md | 2026-12-16 | 本文（直読。4 つの版を差分で比べた） |
| 同ページ: 「Implicit solvers control local error against relative/absolute tolerances.」`--dt` は「sets the *output* interval — and the fixed step for the explicit solver path. If omitted, the runtime chooses automatically.」`experiment` 注釈の `Tolerance`・`Interval`・`Solver`（`Algorithm`・`__Dymola_Algorithm` も受理）は scenario とブラウザの実行で使い、直接の CLI は終了時刻を `--t-end` から取る | B14 | 同上 | 2026-12-16 | 本文（直読） |
| 同ページ: 「Models that switch rapidly (relays, hysteresis controllers) currently run most robustly with `rk-like`; the implicit path can stall with a *step size too small* error near dense event cascades.」「All solvers cooperate with the event system: zero crossings from `when` conditions and if-expressions are located, the state is re-initialized (`reinit`), and integration restarts cleanly at the event instant. Sampled events (`sample(t0, period)`) are scheduled exactly, not detected.」 | B14 | 同上 | 2026-12-16 | 本文（直読） |
| CLI の表: 「`--solver <SOLVER>` | `auto`, `bdf`, or `rk-like`」「`--dt <DT>` | Optional fixed output interval; chosen automatically if omitted」（v0.10.4 と main で同じ）。`-o` の既定は `<MODEL>_results.html`（教材の CI は `-o Decay.csv`） | B15 | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/tools/cli.md | 2026-12-16 | 本文（直読） |
| Language Support Status: 「Event-heavy models with implicit solvers: the default (`auto`) solver currently selects an implicit method that can stall on rapidly switching models. Workaround: `--solver rk-like`」。高指数 DAE は一部で「structurally singular」として拒否される。大きなライブラリは「expect better results with explicit examples and pinned packages」。MSL の品質ゲートで追跡 | B16 | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/language/support-status.md | 2026-12-16 | 本文（直読。v0.10.4 の同じ文書と差分なし） |
| 設計文書 SPEC_0038: 「Rumoca's sole internal solver boundary is FMI 3 Model Exchange」「In-process simulation hosts FMI 3 ME with Diffsol」「Numerical plugins implement only `MeIntegratorBackend`」。ターゲット表: FMI 3 ME は「Host, including Diffsol」、FMI 3 CS は「Component, optionally Diffsol」、`rust-fixed-ode` は固定刻みの Rust カーネル | B19 | https://github.com/CogniPilot/rumoca/blob/main/spec/SPEC_0038_UNIFIED_FMI_EXECUTION.md | 2026-12-16 | 本文（直読） |
| `SimOptions` の既定: `rtol: 1e-6`、`atol: 1e-6`、`solver_mode: Auto`、`dt: None`、`t_end: 1.0`（v0.10.4 と main で `rtol`・`atol` は同じ値） | B20 | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca-solver/src/solver.rs | 2026-12-16 | 本文（直読。v0.10.4 は rtol・atol の行だけ照合） |
| `SimSolverMode` の列挙: Auto・Bdf・RkLike・VelImplicit（opt-in、MuJoCo 風の固定刻みの線形陰 Euler、1 ms、Jacobian 再利用 200）・FixedStep（opt-in、`rumoca-solver-rk45` の固定刻み、1 ms、既定は古典 4 次）。外部名のうち `rk`・`dopri`・`euler`・`rungekutta`・`midpoint` を含む名前は RkLike に分類（`from_external_name` は空文字を Bdf にするが、`parse_request` は未指定・空白だけを Auto にする。S119 の照合）（名前の可否の検査は別の関数） | B20 | 同上 | 2026-12-16 | 本文（直読） |
| `auto` の選び方（`select_auto_integrator`）: BDF の「capability」を調べ、Eligible なら BDF、`InitialLinearizationUnavailable`（方向微分が使えない）なら「auto selected rk-like because the initial BDF linearization is unavailable」。連続状態が 0 個のときは Eligible。一度選ぶと途中で切り替えない。v0.10.4 にも同じ `BdfCapability` がある | B21 | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca-sim/src/diffsol.rs | 2026-12-16 | 本文（直読。v0.10.4 は型と関数の存在まで照合） |
| `rumoca-solver-diffsol`: `diffsol = "0.13"`、方法は `DiffsolMethod::Bdf` 1 つ。`rumoca-solver-rk45`: 「the adaptive Dormand-Prince 5(4) pair and the fixed-step methods of order 1, 2 and 4」。`point_inspection.rs` のコメントは「the explicit `rk-like` (Dormand-Prince)」 | B25・B23・B68 | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca-solver-rk45/src/lib.rs | 2026-12-16 | 本文（直読、一部は検索の抜粋） |
| v0.10.4 は `vendor/diffsol`（公開 crate 0.13.2 に `bdf.rs` と `line_search.rs` だけ手を入れたもの）を使う。直した内容: 受理した状態と連続拡張の不一致、最小刻みの適用、後退 Newton の収束履歴。原作者とライセンスは保存（diffsol は MIT） | B22・B24 | https://github.com/CogniPilot/rumoca/blob/v0.10.4/vendor/diffsol/RUMOCA_PATCH.md | 2026-12-16 | 本文（直読） |
| コード生成の目標（built-in）: casadi-ode・jax-ode・rust-fixed-ode・rust-ode / c-ode・cuda-ode・wgsl-ode（実験的）・mlir・flat-modelica / base-modelica・dae-modelica・fmi2 / fmi3（ソースの ME・CS の FMU）・fmi-ls-wasm（実験的）・galec・galec-production・embedded-c-galec。表の readiness（0 = experimental … 2 = validated）が一次の根拠で「Treat the table — not this page — as the current source of truth」 | B18 | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/codegen/targets.md | 2026-12-16 | 本文（直読）。v0.10.4 時点の表は未照合【未確認】 |
| `rust-fixed-ode` の実行: `Simulator` が固定の通信刻みで進み、`do_step(h)` が `t + h` に正確に止まる（事象を適用） | B18 | 同上 | 2026-12-16 | 本文（直読） |

### 3.4 この教材（27 章・`src/Modelica/rumoca/`・CI の `rumoca` ジョブ）との突き合わせ

| 項目 | 教材の記述 | 今回の調査で分かったこと | 取り扱い |
| --- | --- | --- | --- |
| 版 | v0.10.4（2026-11-02）に固定、v0.11.0（2026-11-30）が出ているが未試験 [260] | v0.11.1（2026-12-09）が最新。v0.11.0 は NDF・疎 LU の修正を含む | 27 章の「制約と出典」に v0.11.1 を足す材料。実験は所有者の判断 |
| 積分法（27 章「積分法と許容差は記録に無い【未確認】」） | 未確認 | 既定は `auto`。ソースでは、方向微分が使えれば BDF（diffsol）、使えなければ陽 RK（Dormand-Prince 5(4)）。許容誤差の既定は rtol = atol = 1e-6 | 一部を確認済みにできる。CI が実際にどちらを選んだかはログに無く【未確認】（Decay は 1 状態で線形なので BDF が選ばれたと考えるのが自然だが、推測） |
| `--dt` の意味（27 章「公式の説明は【未確認】」） | 積分の刻みと読んだ誤りの切り分け | docs: 「sets the *output* interval — and the fixed step for the explicit solver path」 | 公式の説明が見つかった。陽の経路では固定刻み、それ以外は出力間隔 |
| 最大差 1.94e-7 と陽 Euler の差（誤差 1.85e-3、約 9500 倍） | CI の結果は刻み 0.1 s の陽 Euler ではない | 既定が BDF（rtol 1e-6）なら 1e-6 の局所許容の桁と整合する。ただし許容誤差は全体誤差の保証ではない | 数値例 2 の説明を補強できる |
| 実行の形 | `rumoca compile ... --emit solve-json`、`rumoca sim ... --t-end 10 --dt 0.1 -o Decay.csv` | CLI の docs と一致（`--emit` の段は `ast`・`flat`・`dae`・`solve`、`solve` は JSON だけ） | 変更不要 |
| 事象・MSL・FMU | 試していない | docs は FMU（ME・CS）を生成する目標（`fmi2`・`fmi3`）を載せ、MSL は品質ゲートで追跡と書く。CI は未実行 | 試すなら 1 節の実験案 |
| 「Rumoca の中の積分」と「外部のソルバーに渡す」 | 記述なし | 積分は内蔵（Rust、diffsol と自前の RK）。外部の SUNDIALS には渡さない。コード生成先は CasADi・JAX・Rust・C・CUDA・MLIR・FMU・eFMI など（上表） | 27 章の原理の節に 1 文足せる |
| ライセンス | Apache-2.0 | 一致（リポジトリと README）。diffsol は MIT で原作を保存 | 変更不要 |

CI の `rumoca` ジョブ（`ci.yml`）は版 `v0.10.4` と SHA-256 を固定し、`rumoca sim ... --t-end 10 --dt 0.1`（`--solver` は指定なし）で動く、と読んだ（直読）。

## 4. 節 C: 公式が名指しで注意するソルバー・設定（問い 3）

### 4.1 大学入学レベルの説明（外観）

- 「どの積分法でもよい」わけではなく、問題の性質（剛性、事象の多さ、DAE か）で向き不向きがある。
- ツールの手引きは、古くなった方法を「非推奨」にしたり、実験的な方法に「実験的」と書いたりして、利用者に注意する。
- 固定刻みの方法は誤差を見張らないので、刻みを小さくして結果が変わらないか利用者が確かめる。
- この教材では「公式がこう書いている」の場所を示して学ぶ。優劣は言わない。

### 4.2 掘り下げの案

もう少し詳しく: 以下の表の 3 種類（非推奨・実験的・向き不向き）に分けて、それぞれ 1 例ずつ見る（OpenModelica の非推奨、Julia の「実験用」、Simulink の固定刻み）。

実装・仕様まで: 「非推奨」の理由は公式の文では書かれていないことが多い（理由は【未確認】のまま）。OpenModelica が `rungekutta` の置き換えとして `-s=gbode -gbm=rungekutta -gbctrl=const` を示すように、移行先が示される場合は旧→新の対応を表にする。

### 4.3 公式の文言と場所

| ツール・版 | 公式の文言（短く） | 場所 | 補足 | 出典・取得状態 |
| --- | --- | --- | --- | --- |
| OpenModelica 1.27（手引き v1.27.2） | 「The following solvers are deprecated and will be removed in a future version of OpenModelica:」`rungekutta`（「Classic Runge-Kutta method RK4, explicit, fixed step-size」、置き換え「new: -s=gbode -gbm=rungekutta -gbctrl=const」）、`symSolver`、`symSolverSsc`、`qss`（「A QSS solver」） | Solving Modelica Models の「Deprecated」節 | 理由の説明は無い。1.26.0 も同じ 4 つ | B01・B04、要約経由 |
| OpenModelica 1.27 | `qss`: 「A QSS solver [experimental].」 | Simulation Runtime Flags の `-s` | 1.22 では `cvode` も「experimental implementation」、`rungekuttaSsc` も「[experimental]」 | B02・B05、要約経由 |
| OpenModelica 2.0.0-dev（「最新」） | 「DASSL is deprecated and will be removed in OpenModelica 2.0.0.」「Use IDA instead, which uses the same BDF methods.」 | Solving Modelica Models の DASSL の節 | 1.27 の手引きの DASSL は既定。同じ名前の記述が版で逆になる | B03、要約経由 |
| OpenModelica 1.27 | DASSL: 「Internal non-linear and linear equation systems are solved using dense methods.」「If the target model is known to have a sparse structure one of the sparse solvers might be a better alternative.」 | 同上の DASSL の節 | 大規模・疎な模型への注意 | B01、要約経由 |
| Simulink R2026b | 固定刻み: 「None of these solvers have an error control mechanism.」「As you decrease the step size, the results become more accurate, but the simulation takes longer.」 | Fixed-Step Solvers in Simulink | 固定刻みは刻みを小さくして結果を見比べる | B30、要約経由 |
| Simulink R2026b | 「When you deploy a model as generated code, you can use only a fixed-step solver.」 | Choose a Solver | 配備の制約 | B28、要約経由 |
| MATLAB R2026b | ode45: 「should be the first solver you try」。ode23s: 「computes the Jacobian in each step, so it is beneficial to provide the Jacobian via odeset」、質量行列は定数に限る | Choose an ODE Solver | 「not recommended」の語はページに無い | B33、要約経由 |
| SciPy 1.18.1 | 「'LSODA' can also be a good universal choice, but it might be somewhat less convenient to work with as it wraps old Fortran code.」「if multiple zero crossings occur within one step, events may be missed」 | `solve_ivp` の docstring | RK45 は失敗・発散・過剰な反復なら剛性を疑う | B26、直読 |
| Julia（DifferentialEquations.jl、stable） | SimpleDiffEq: 「They mostly exist for experimentation, but offer shorter compile times.」EPIRK: 「many of the methods are still at an experimental stage of development, and thus should be used with caution.」`Rodas4`: 「loses accuracy on discretizations of nonlinear parabolic PDEs, and thus it's suggested you replace it with `Rodas4P`」。ROS2PR: 「convergence behaviour is very poor」で ROS2S を勧める。一部は「Broken」「in development」 | ODE Solvers のページ | Euler・Midpoint に「not recommended」の語は無い（基本の方法としてだけ記述） | B47、要約経由 |
| Rumoca（docs、v0.10.4〜main） | 「the implicit path can stall with a *step size too small* error near dense event cascades.」「the default (`auto`) solver currently selects an implicit method that can stall on rapidly switching models.」WebGPU は「experimental」 | Solvers and Accuracy / Language Support Status / README | 公式が既知の制限として挙げる。回避は `--solver rk-like` | B14・B16・B12、直読 |
| Modelon Impact v10.27.0 | 「Simulation with analytical Jacobian, Note: all models can't generate an analytical Jacobian.」ExplicitEuler の `h` は「This setting is mandatory!」 | Dynamic Settings | 注意の文言 | B53、要約経由 |
| SUNDIALS 7.9.0 | 「we recommend GMRES as the best overall choice. However, users are encouraged to compare all options」。PCG は「only works for symmetric linear systems」。根探索は奇数重根だけ（「Generally, this rootfinding feature finds only roots of odd multiplicity」） | CVODE・IDA の Introduction・Mathematics | 向き不向きの注意 | B35・B36・B37、直読 |
| Wolfram System Modeler | 固定刻みは「suitable for real-time simulations」。「Note that the solver will output at least two data points for every event that is generated in the model.」「All solver steps: This can potentially lead to huge datasets.」 | Simulation Center: Experiment Settings | | B50、要約経由 |
| Dymola 系（Dassault ヘルプ） | 固定刻み 4 種は「intended for real-time simulations」 | Dymosim Integrators | Dymola 本体の文書か【未確認】 | B52、一部 |

「公式が書いていない」ことの記録（誤って補わないため）: OpenModelica の `heun`・`impeuler` 等を 1.27 の手引きは非推奨と書かない（そもそも一覧に無い）。Simulink の ode45 に「推奨しない」と書く公式ページは見つからなかった。Dymola・WSM・Modelon の「非推奨」語は見つからなかった。

## 5. 節 D: 実装の比較の材料（問い 4）

### 5.1 大学入学レベルの説明（外観）

- 同じ「DASSL」「BDF」という名前でも、プログラムとして別物になっていることがある。実装の違いで、結果の細部や、使える機能（根探索・疎行列）が違う。
- ソルバーは毎歩「いまの傾き」を計算する。陰的な方法はさらに「傾きが状態にどう依存するか（Jacobian）」を使う。Jacobian は、数値で近似する、式から記号で作る、変数のつながりを見て効率よく数える（色づけ）といったやり方がある。
- 変数同士のつながりが少ない大きな問題（疎）では、疎行列向けの線形ソルバーが速い。
- スイッチなどの事象は、「ある量が 0 を横切る時刻」を探して（根探索）、そこで一旦止めて式を切り替えて再開する。
- ソフトのライセンスで、中身を読める（BSD など）か、読めない（プロプライエタリ）かが分かれる。

### 5.2 掘り下げの案

もう少し詳しく: 同名の 4 組（DASSL、BDF、CVODE、DOPRI/RK45）で、原版・派生・各ツールの版を並べた表（5.3）。Jacobian の 3 つの与え方と、疎・色づけの効果を、OpenModelica の `-jacobian` の値で見せる。

実装・仕様まで: 根探索の実装（SUNDIALS の修正割線法・符号変化の検出・奇数重根だけ）、IDA の初期条件の整合計算、DASSL の `INFO` 配列、CVODE の Newton 行列（M ≈ I − γJ、修正 Newton と inexact Newton）、OpenModelica の `dassl.c` の設定（`info[4]` の Jacobian 関数・`rtol`/`atol` ベクトル・`jroot`）。

### 5.3 同じ名前の実装の違い

| 名前 | 実装の事実 | 出典 | 取得状態 |
| --- | --- | --- | --- |
| DASSL 原版 | `ddassl.f`（netlib、作者 Petzold、LLNL、改版履歴 830315〜000711）。BDF 1〜5 次、`G(T,Y,YPRIME)=0`。根探索はこのファイルに無く、別に `ddasrt.f`（root stopping）。netlib の目録は両方を「superseded by daskr.tgz」と注記 | B41・B42 | 一部（42 は先頭 10 万字）・直読（41） |
| DASKR / DASPK | netlib `daskr.tgz`: 「differential-algebraic system solver with rootfinding」、BDF と「direct and preconditioned Krylov linear solvers」、Brown・Hindmarsh・Petzold。`daspk.tgz` は「superseded by daskr.tgz」 | B41 | 直読 |
| OpenModelica の `dassl` | C のソース `dassl.c`（v1.27.2）は `DDASKR(...)` を呼ぶ（関数に Jacobian `jac`・前処理 `psol`・根の関数 `g`・根の数 `ng`・`jroot` を渡す）。状態ごとの `rtol[i] = tolerance`、`atol[i] = tolerance × max(|nominal|, 1e-32)`、`info[1] = 1`（ベクトル許容誤差）、`info[2] = 1`（1 歩ごとに戻る）、`info[4] = 1`（Jacobian を関数で与える）、Jacobian の既定は coloredNumerical。DDASKR の実体のソースは 1.27.2 のツリーの `OMCompiler` 直下に見つからず【未確認】（サブモジュールか別の配布物と推測） | B09 | 本文（直読） |
| Dymola・WSM の DASSL | 実装元（原版か DASKR か）の公式記述は見つからず【未確認】 | B50・B52 | — |
| IDA（SUNDIALS） | 「IDA is based on DASPK」で ANSI C。BDF 固定先頭係数 1〜5 次。Newton/直接法と inexact Newton/Krylov を選べる。「data-independent」（`N_Vector`・`SUNMatrix` の抽象）。根探索つき（奇数重根）。初期条件の整合計算あり | B37 | 直読 |
| CVODE（SUNDIALS） | VODE と VODPK の機能を C の CVODE にまとめた。Adams-Moulton 1〜12 次、BDF 1〜5 次 | B35・B36 | 直読 |
| SUNDIALS の版 | 公式の最新は 7.9.0（2026-09-03）、BSD-3-Clause。Assimulo は 2.7.0 準拠を目標とし、一部の機能は Modelon の改変版 2.7.0-1 に依存。FMPy は 7.5.0 を自前でビルド。OpenModelica 1.27.2 が同梱する版は【未確認】 | B40・B57・B59 | 直読 |
| BDF（NDF 修正） | SciPy の BDF は「the NDF modification」。Rumoca の v0.11.0 は「NDF error order」の修正を書く（diffsol の BDF が NDF 修正を含むかは本調査では【未確認】） | B26・B13 | 直読・要約経由 |
| DOP853 / RK45 | SciPy の DOP853 は Hairer の Fortran の Python 実装。MATLAB の ode45 は Dormand-Prince 系と書く公式の記述は取得できず【未確認】。Simulink ode5 = Dormand-Prince、ode8 = Dormand-Prince RK8(7)。Rumoca の `rk-like` は Dormand-Prince 5(4) | B26・B30・B23 | — |

### 5.4 Jacobian・疎行列・事象検出・初期化・ライセンス

| 観点 | 事実 | 出典 | 取得状態 |
| --- | --- | --- | --- |
| Jacobian（数値・記号・色づけ）: OpenModelica | `-jacobian` の値: coloredNumerical（dassl・ida の既定）、internalNumerical、coloredSymbolical、coloredSymbolicalAdjoint、numerical、symbolical。「colored」は疎パターンの色づけ（`sparsePattern->maxColors` 回の評価）。CVODE は「internal dense difference quotient」 | B02・B09・B01 | 要約経由・直読 |
| Jacobian: SciPy・MATLAB・SUNDIALS・DASSL | SciPy: `jac` 省略時は有限差分、「generally recommended to provide the Jacobian」。MATLAB: `Jacobian`・`JPattern`。SUNDIALS CVODE: 利用者関数か差分商 `J_ij = [f_i(t, y+σ_j e_j) − f_i(t, y)]/σ_j`。DDASSL: `INFO(5)`（0 数値、1 利用者）、「more reliable if you provide the derivatives」 | B26・B34・B36・B42 | 直読・要約経由 |
| Jacobian: Modelon・Julia・Rumoca | Modelon: `with_jacobian`（既定 False）。ModelingToolkit: 記号処理（Symbolics.jl）上にあるが Jacobian の生成の記述はトップページに無く【未確認】。Rumoca: `auto` は初期点の線形化（FMI の方向微分）の有無で BDF を選ぶ。SPEC_0051 は Modelica の `jacobian(f(a,b), a)` 呼び出しの前進モード微分（PROPOSED）で、積分器の Jacobian の仕様ではない | B53・B49・B21・B69 | 要約経由・直読 |
| 疎行列 | OpenModelica: GBODE は ODE の Jacobian の疎パターンを使い KINSOL（陰的 RK のとき）、IDA は KINSOL への接続、`-ls` の klu・umfpack。SciPy: `jac_sparsity`（Radau・BDF）。SUNDIALS: dense・band・sparse の `SUNMatrix`。Rumoca v0.11.0: 「reuse sparse LU factors」。ODEPACK: DLSODES が一般の疎 Jacobian | B01・B02・B26・B35・B13・B43 | 要約経由・直読 |
| 事象検出（根探索） | Modelica 仕様 8.5: 「A root finding mechanism is needed which determines a small time interval in which the expression changes its value」。SUNDIALS: 修正割線法、「finds only roots of odd multiplicity」。SciPy: 符号変化、見落としあり、`terminal`・`direction`。OpenModelica: `-noRootFinding`（dassl・ida）。MATLAB: `Events`。WSM: 固定刻みの「Accurate event detection」（切ると次の出力点で起きる）。Rumoca: zero crossings を検出して `reinit`・再開、`sample` は予定として厳密。DASSL 原版: 根探索なし（ddasrt.f 別） | B62・B36・B26・B02・B34・B50・B14・B42 | 直読・要約経由 |
| 初期化・初期条件 | Modelica 仕様 8.6: 「initialization takes place to assign consistent values for all variables」。IDA: 指数 1 の系に一貫した初期条件の routine。DDASSL: 初期の `T,Y,YPRIME` が `G=0` を満たす必要があり、`INFO(11)` で YPRIME を計算。OpenModelica 1.27.2 は初期条件が足りないと警告して `start` を fixed とみなす（手元の実行）。Rumoca は初期化方程式と `start` を扱うと書く | B62・B37・B42・B11・B16 | 直読・要約経由 |
| ライセンス | SUNDIALS: BSD-3-Clause。SciPy: BSD-3-Clause。Rumoca: Apache-2.0。diffsol: MIT。FMPy: 2 条項 BSD。OrdinaryDiffEq.jl: MIT。Sundials.jl: BSD-2（GitHub の表示）。Assimulo・PyFMI: LGPL-3.0（GitHub の表示）。OpenModelica: AGPL v3 か OSMC-PL 1.8 の選択（`OSMC-License.txt`）。ODEPACK: 「public domain」（LLNL のページ）。netlib の DDASSL のライセンスの記載は【未確認】。OMSimulator のライセンスは【未確認】（ファイル名は同じ `OSMC-License.txt` だが未読）。商用（Dymola・WSM・SimulationX・Modelon・MapleSim・Amesim・Simulink・Twin Activate）はソースが非公開で、ライセンスの条項は本調査の対象外 | B40・B26・B12・B63・B59・B10・B44 | 直読・要約経由 |

## 6. 節 E: ツール横断の対応表の材料（問い 5）

### 6.1 大学入学レベルの説明（外観）

- 方法の「系統」（陽 Runge-Kutta、BDF、Adams、陰 Runge-Kutta、…）で表を作ると、ツールが違っても「同じ種類の方法」が見える。名前はツールごとにばらばら。
- 表の空欄は「その系統が無い」のではなく、公開の公式記述で確認できなかったことを意味する。

### 6.2 掘り下げの案

もう少し詳しく: 系統を縦に、ツールを横に置き、まず「陽 RK」と「BDF」の 2 行だけ見せる。
実装・仕様まで: 各セルの名前に、次数・刻み制御・Jacobian の要否・事象対応を付けて展開する。

### 6.3 対応表（案。空欄は公式記述の確認なし。出典は 2 節）

| 系統 | OpenModelica 1.27.2 | Rumoca | Simulink / MATLAB | Julia | SciPy | SUNDIALS / ODEPACK / Hairer | WSM | Dymola（写し） | Modelon / Assimulo / PyFMI / FMPy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 陽 Euler（1 次、固定） | `euler` | `fixed-step`（opt-in、名前に euler を含めば RkLike 分類） | `ode1` | `Euler` | — | — | `Euler` | `Euler` | `ExplicitEuler`（Assimulo・Modelon）、`Euler`（FMPy） |
| 陽 RK（2〜4 次、固定） | `rungekutta`（非推奨）、`gbode` + gbm=heun 等 | `fixed-step`（1・2・4 次） | `ode2`・`ode3`・`ode4` | — | — | — | `Heun`・`RungeKutta` | `Rkfix2`・`3`・`4` | `RungeKutta4`（Assimulo） |
| 陽 RK（可変刻み、5 次前後） | `gbode`（陽の RK） | `rk-like`（Dormand-Prince 5(4)） | `ode45`・`ode23`・`ode5`（固定） | `Tsit5`・`Vern7` 等 | `RK45`・`RK23` | Hairer `DOPRI5`、ARKODE `ERKStep` | — | `Dopri45`・`Cerk45` | `Dopri5`・`RungeKutta34`（Modelon・Assimulo） |
| 陽 RK（高次） | `gbode`（dopri 系・gbm） | — | `ode78`・`ode89`・`ode8`（固定） | `Vern9` | `DOP853` | Hairer `DOP853` | — | `Dopri853` | — |
| BDF/NDF（多段、可変次数） | `dassl`（既定）・`ida`・`cvode`（BDF） | `bdf`（diffsol） | `ode15s`（NDF）、`daessc`（Simscape）、`ode15i`（MATLAB の完全陰） | `FBDF`・`QNDF`・`IDA`・`DFBDF` | `BDF` | CVODE（BDF）・IDA・DDASSL・DASKR・DLSODE（MF 21 等） | `DASSL`・`CVODES` | `DASSL` | `CVode`・`IDA`（Assimulo） |
| Adams（多段、非剛性） | `cvode`（`-cvodeLinearMultistepMethod=CV_ADAMS`） | — | `ode113` | — | `LSODA`（非剛性側） | CVODE（Adams-Moulton）・DLSODE（MF 10）・LSODA | — | `LSODAR`（1〜12 次） | `LSODAR`（Assimulo・Modelon） |
| 自動切替（剛性判定） | — | — | auto（Simulink の自動選択） | `AutoTsit5(Rosenbrock23())` | `LSODA` | LSODA | — | `LSODAR` | `LSODAR` |
| 陰 RK（Radau・ESDIRK など） | `gbode`（既定の ESDIRK4、radau・lobatto の gbm） | （`bdf` の分類に落とす名前もあるが選べるかは検査が別。【未確認】） | — | `radau`・`KenCarp4`・`TRBDF2` | `Radau` | Hairer `RADAU5`、ARKODE `ARKStep` | — | `Radau IIa`・`Esdirk23a/34a/45a`・`Sdirk34hw` | `Radau5ODE`（Assimulo・Modelon） |
| Rosenbrock | — | — | `ode23s` | `Rosenbrock23`・`Rodas5P` | — | Hairer `RODAS` | — | — | `RodasODE`（Assimulo・Modelon） |
| 台形則・陰 Euler | `gbode`（gbm = trapezoid・impl_euler）、1.27 より前は `trapezoid`・`impeuler` | `velimplicit`（固定刻みの線形陰 Euler、opt-in） | `ode23t`・`ode23tb`・`ode1be` | — | — | — | — | — | `ImplicitEuler`（Assimulo・PyFMI） |
| 固定刻みの陰解法 | `gbode`（固定刻み） | `velimplicit` | `ode14x`・`ode1be` | — | — | — | — | — | — |
| 事象つき根探索 | `dassl`・`ida`（`-noRootFinding` で止める） | 全 solver で zero crossing を検出 | `Events`・ソルバーの根探索 | コールバック | `events=` | CVODE・IDA・DASKR・LSODAR | 固定刻みの「Accurate event detection」 | 【未確認】 | CVode・IDA の根関数（Assimulo） |
| 特殊（QSS・最適化・記号 inline） | `qss`（非推奨・実験的）、`optimization`、`symSolver`（非推奨） | — | — | — | — | — | — | — | — |

セルの根拠は 2〜5 節の各行。Wolfram・Dymola・SimulationX・Amesim・MapleSim の欠けは「公式の公開記述が読めなかった」ことで、機能が無いという意味ではない。

## 7. 用語の対訳表

| 日本語 | 英語 | 1 行の意味 |
| --- | --- | --- |
| 積分法、ソルバー | integration method, solver | 状態を時間方向に進める計算の方法 |
| 固定刻み・可変刻み | fixed step, variable step | 刻みが一定か、誤差を見て変えるか |
| 許容誤差（相対・絶対） | relative / absolute tolerance | 1 歩あたりの誤差の目安 `atol + rtol·|y|`（SciPy の説明） |
| 剛性 | stiffness | 変化の速さが極端に違い、陽的な方法が小さな刻みを強いられる性質 |
| 陽的・陰的 | explicit / implicit | 次の状態を直接計算するか、連立方程式を解いて得るか |
| 多段法 | multistep method | 過去の複数の点を使う方法（Adams、BDF） |
| 後退微分公式 | backward differentiation formula (BDF) | 陰的多段法の代表。次数 1〜5 |
| 数値微分公式 | numerical differentiation formula (NDF) | BDF の修正版（MATLAB の ode15s、SciPy の BDF） |
| 微分代数方程式 | differential-algebraic equation (DAE) | 微分方程式と代数方程式が混じった系 |
| 指数（インデックス） | index | DAE を ODE に直すのに要る微分の回数の目安 |
| ヤコビ行列 | Jacobian | 傾きの関数の状態に関する偏微分の行列 |
| 色づけ | coloring | 疎な Jacobian を少ない回数の評価で作る技法 |
| 疎行列 | sparse matrix | ほとんどが 0 の行列 |
| 事象、根探索 | event, root finding | 量が 0 を横切る時刻の探索と、そこでの式の切替 |
| 一貫した初期条件 | consistent initial conditions | 方程式をすべて満たす開始時の値 |
| 質量行列 | mass matrix | `M y' = f(t, y)` の M |
| 連続拡張（稠密出力） | continuous extension, dense output | 刻みの途中の値を補間で出すこと |
| 刻み制御 | step size control | 誤差推定から次の刻みを決める仕組み |
| 埋め込み対 | embedded pair | 次数の違う 2 つの式で誤差を見積もる RK |
| 非線形ソルバー・線形ソルバー | nonlinear / linear solver | 陰解法の毎歩の連立方程式の解法 |

## 8. 実験の案（実行しない）

| 案 | 内容 | 道具 | メモ |
| --- | --- | --- | --- |
| E1 | 05 章の RC で、OpenModelica 1.27.2 の `-s dassl/ida/cvode/gbode/euler/rungekutta` を同じ許容誤差 1e-6・500 区間で動かし、解析解との最大差を表にする | omc 1.27.2・MSL 4.1.0（CI の `openmodelica` ジョブに足す形） | `-s auto` が受理されないこと（記録済み）も表に残す。`rungekutta` は非推奨の警告が出るかを見る |
| E2 | E1 を `-jacobian` の値（coloredNumerical・internalNumerical・coloredSymbolical・numerical・symbolical）で変え、`-lv=LOG_STATS` の Jacobian 評価回数と実行時間を比べる | omc | 要 `--generateDynamicJacobian=numeric|symbolic` の指定。小さな模型では差が出ない可能性 |
| E3 | Python（numpy のみ）で、陽 Euler・Heun・RK4・後退 Euler を自作し、`der(x)=-1000*x` で刻みと安定性を見る（05 章の延長） | numpy（`requirements-fmi.txt` に numpy==2.5.4。**scipy は `requirements*.txt` に無い**ので、`solve_ivp` との比較は手元の別環境か CI に scipy を足す判断が要る） | 数値は教材の Python の計算で、ツールの結果ではない |
| E4 | Rumoca v0.10.4 で Decay に `--solver bdf` と `--solver rk-like` を付けて、最大差と点数を比べる。さらに `--dt` を変えて「出力間隔」であることを確かめる（陽の経路は固定刻みにもなる） | CI の `rumoca` ジョブに step を足す | 27 章の「`--dt` の読み」の切り分けに使える。既定（`auto`）がどちらだったかは `RUST_LOG` 等のログで見られるか【未確認】 |
| E5 | Rumoca で `VanDerPolStiff`（公式の例）を `mu = 1000` で `bdf` と `rk-like` で動かし、実行時間を比べる（公式の「Try It」と同じ） | CI | 公式の主張（陽は小刻みになる）の再現。実行はローカルでなく CI を想定 |
| E6 | Rumoca v0.11.1 に版を上げ、Decay の結果が v0.10.4 と同じかを見る（SHA-256 は新たに取得） | CI | 版上げは所有者の判断 |
| E7 | C の熱 FMU を FMPy の `Euler` と `CVode` で動かし、刻みと許容誤差で結果を比べる。FMPy の ME は 2 つの solver だけ | `requirements-fmi.txt` の FMPy | FMU が ME か CS かの確認が要る（`fmi:test` の既存の形に合わせる） |
| E8 | 同じ模型を OMSimulator の `sc_cvode` と `sc_explicit_euler` で動かす | OMSimulator（CI で使えるかは【未確認】） | 既定の許容誤差 1e-4 の確認 |
| E9 | SciPy `solve_ivp` の事象の見落とし（1 歩に 2 回の零交差）を、2 つの零交差が近い模型で再現する | numpy だけで自作の事象検出の版も可（E3 の延長） | 公式の「events may be missed」の再現 |

## 9. 【未確認】の一覧と所有者の判断が要りそうな点

【未確認】（1 件 1 行）:

1. SimulationX（ESI）の積分法の名前・既定・許容誤差（公開の公式記述が見つからず）。
2. Simcenter Amesim の積分法（公式ドキュメントが見つからず。二次の Wikipedia のみ）。
3. MapleSim の設定画面の積分法（Maple の `dsolve,numeric` を隣接情報として記録したが、MapleSim が同じかは未確認）。
4. Altair Twin Activate の solver 名の一覧（Extended Definitions の PDF を取得したが本文を取り出せず）。
5. Dymola 本体の公式マニュアルの積分法の記述（Dassault 系の写しのみ。版不明、表の列見出し欠け）。
6. Dymola・WSM の DASSL が原版か DASKR 系かの実装元。
7. Simulink の相対許容誤差・絶対許容誤差の既定（取得したページに無く、`relative-tolerance.html` は 404）。
8. MATLAB の ode45・ode15s の内部の式（Dormand-Prince・NDF）の公式記述（本調査で未取得）。
9. Hairer の DOPRI5・DOP853・RADAU5 の原本（`unige.ch` が 403）。RADAU5 の DAE の指数 1・2・3 対応は【未確認（記憶）】。
10. ODEPACK の LSODA・LSODAR の公式の記述（`opkdmain.f` の先頭 10 万字は DLSODE と DLSODES だけ）。
11. `ddassl.f` の最後の約 1 万字（取得ツールが全体の約 9 割まで）。
12. OpenModelica 1.27.2 が同梱する SUNDIALS の版と、DDASKR のソースの置き場。
13. 1.27 の手引きが `heun`・`impeuler`・`trapezoid`・`imprungekutta`・`irksco` を `-s` の値から外した版（1.22 にはあり、1.26.0 の手引きの一覧は未確認）。
14. OMSimulator のライセンス（`OSMC-License.txt` のファイル名のみ確認）。
15. Rumoca: CI の Decay を `auto` が BDF と rk-like のどちらで解いたか（ログに無い）。`--dt` なしの内部刻み・実際の許容誤差が既定の 1e-6 のままか（CLI が上書きするか）。v0.10.4 時点の `rumoca targets` の表（main の表だけ読んだ）。`bdf` の diffsol が NDF 修正を含むか。
16. Rumoca の許容誤差が `experiment(Tolerance)` と `--dt` をどう扱うかの CLI の直接実行での詳細（docs は scenario とブラウザの実行で使うと書く）。
17. WSM の既定のソルバー、Simulation Center の許容誤差の既定。
18. MathWorks `ode14x`・`ode1be` の次数と式（取得ツールの要約のみ）。

所有者の判断が要りそうな点（1 件 1 行）:

1. Rumoca の固定版を v0.10.4 から v0.11.1 に上げるか（SHA-256 の更新と 27 章の修正が要る）。
2. `rumoca` の CI に `--solver bdf`／`rk-like` を足して、27 章の【未確認】（積分法）を実験で埋めるか。
3. SciPy を CI の任意群（または `requirements-*.txt`）に足して、`solve_ivp` の比較実験をするか（現在は numpy だけ）。
4. OMSimulator・FMPy・PyFMI を使う比較をどこまで教材に入れるか（FMI 章との分担）。
5. 商用ツール（SimulationX・Amesim・MapleSim・Twin Activate）の記述を読めない件を、教材では「公式のログイン後の資料を参照」と書くだけにするか（現案）。
6. OpenModelica の手引き「最新」（2.0.0-dev）と 1.27.2 の差（auto と DASSL の非推奨）を 05 章に書き足すか。05 章の 47 番の記述は 2.0.0-dev の内容で、1.27.2 の実行と食い違う。

## 10. 網羅性の点検（担当範囲で、所有者の列挙にも本調査の節にも無い話題）

- 固定刻みと可変刻みの「事象の扱いの違い」（固定刻みは事象を次のステップで処理する、といった実装の違い。WSM の「Accurate event detection」だけは記録した）。
- 疎行列の線形ソルバー（KLU・UMFPACK・SuperLU・LAPACK）の中身と、Jacobian の色づけの原理（Curtis-Powell-Reid 等）。OpenModelica の `-ls` の値は記録した。
- 非線形ソルバー（Newton、修正 Newton、固定点、Anderson 加速、KINSOL）と、OpenModelica の「nonlinear system」の tearing。
- 初期化（consistent IC）の方法: 指数 1 の DAE の初期の YPRIME、`homotopy` など。IDA と DASSL の記録のみ。
- DAE の指数と、各ソルバーが扱える指数の上限（DASSL・IDA は指数 1、Radau5 は 1〜3 と記憶。ModelingToolkit・Dymola・OpenModelica の index reduction は仕様側）。
- 質量行列つき ODE と陰的 DAE（`M y' = f`、`F(t,y,y')=0`）の形の違い。MATLAB の `ode15s`（質量行列）と `ode15i`（完全陰）は記録。
- 感度解析・随伴（CVODES・IDAS・Rumoca の随伴微分、WSM の CVODES の前進感度）。
- マルチレート・分割（GBODE の bi-rate、ARKODE の MRIStep、Simulink のローカルソルバー、Dymola の離散パーティション）。
- 共同シミュレーション側のマスターアルゴリズム（OMSimulator の `wc_ma`・`wc_mav`・`wc_mav2`）。これは別の担当の可能性がある。
- 積分法の数学そのもの（Butcher 表、安定領域、A 安定・L 安定）。別の担当の範囲と思われるが、ツールの名前（ESDIRK、Radau IIA、SDIRK、Rosenbrock）が指すものの説明が要る。
- 実時間・組み込み向けの固定刻みの実装（Rumoca の `rust-fixed-ode`、Simulink の配備、Dymola の inline integration）。
- 並列・GPU のソルバー（CUDA の Rumoca、SUNDIALS の GPU ベクトル）。
- 数値精度の評価の方法（グローバル誤差の見積もり、刻み半減法、`Tolerance` の感度）。教材の実験の方法として。
- ソルバーのログ・診断（OpenModelica の `-lv=LOG_SOLVER`・`LOG_STATS`、Rumoca の NaN tracing、DASSL の `IDID`）。
- Python の他のライブラリ（`scikits.odes`、`diffrax` など）、R の `deSolve`（`deTestSet` は検索の抜粋に出たのみ）、Modelica 系の他の実行系（JModelica・OPTIMICA の旧 PyModelica）。

## 11. 出典の一覧

台帳（`sources-solvers-2026-12-16-B-tools.json`）の番号を、使った URL と一緒に列挙する。取得状態の凡例は 0 節。

| 番号 | 文書 | URL | 状態 |
| --- | --- | --- | --- |
| B01 | OpenModelica User's Guide 1.27（v1.27.2）Solving Modelica Models | https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html | 本文（要約経由） |
| B02 | 同 Simulation Runtime Flags | https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html | 本文（要約経由） |
| B03 | 同 latest（v2.0.0-dev） | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html | 本文（要約経由） |
| B04 | 同 v1.26.0 Solving | https://openmodelica.org/doc/OpenModelicaUsersGuide/v1.26.0/solving.html | 本文（要約経由） |
| B05 | 同 1.22 Flags | https://openmodelica.org/doc/OpenModelicaUsersGuide/1.22/simulationflags.html | 本文（要約経由） |
| B06 | 同 1.19 Flags | https://openmodelica.org/doc/OpenModelicaUsersGuide/1.19/simulationflags.html | 本文（要約経由） |
| B07 | OpenModelica v1.27.2 `simulation_options.c` | https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c | 本文（要約経由） |
| B08 | 同 `solver_main.c` | https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/solver_main.c | 本文（要約経由） |
| B09 | 同 `dassl.c` | https://github.com/OpenModelica/OpenModelica/blob/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c | 本文（直読） |
| B10 | OpenModelica `OSMC-License.txt` | https://github.com/OpenModelica/OpenModelica/blob/master/OSMC-License.txt | 一部（先頭を直読） |
| B11 | この教材の `doc/research/omc-behaviour-2026-12-10.md` | （リポジトリ内） | 本文（直読） |
| B12 | Rumoca README | https://raw.githubusercontent.com/CogniPilot/rumoca/main/README.md | 本文（要約経由） |
| B13 | Rumoca Releases | https://github.com/CogniPilot/rumoca/releases | 本文（要約経由） |
| B14 | Rumoca docs Solvers and Accuracy | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/simulation/solvers.md | 本文（直読） |
| B15 | Rumoca docs CLI | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/tools/cli.md | 本文（直読） |
| B16 | Rumoca docs Language Support Status | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/language/support-status.md | 本文（直読） |
| B17 | Rumoca docs Troubleshooting | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/troubleshooting.md | 本文（直読） |
| B18 | Rumoca docs Targets and Templates | https://github.com/CogniPilot/rumoca/blob/main/docs/user-guide/src/codegen/targets.md | 本文（直読） |
| B19 | Rumoca SPEC_0038 | https://github.com/CogniPilot/rumoca/blob/main/spec/SPEC_0038_UNIFIED_FMI_EXECUTION.md | 本文（直読） |
| B20 | Rumoca `rumoca-solver/src/solver.rs` | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca-solver/src/solver.rs | 本文（直読） |
| B21 | Rumoca `rumoca-sim/src/diffsol.rs` | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca-sim/src/diffsol.rs | 本文（直読） |
| B22 | Rumoca `vendor/diffsol/RUMOCA_PATCH.md`（v0.10.4） | https://github.com/CogniPilot/rumoca/blob/v0.10.4/vendor/diffsol/RUMOCA_PATCH.md | 本文（直読） |
| B23 | Rumoca `rumoca-solver-rk45/src/lib.rs` | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca-solver-rk45/src/lib.rs | 本文（直読） |
| B24 | Rumoca `Cargo.toml`（v0.10.4） | https://github.com/CogniPilot/rumoca/blob/v0.10.4/Cargo.toml | 本文（直読の一部） |
| B25 | Rumoca `rumoca-solver-diffsol/src/options.rs` | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca-solver-diffsol/src/options.rs | 本文（直読） |
| B26 | SciPy `ivp.py`（`solve_ivp`） | https://github.com/scipy/scipy/blob/main/scipy/integrate/_ivp/ivp.py | 本文（直読） |
| B27 | SciPy のリリース | https://github.com/scipy/scipy/releases | 本文（API で版と日付を直読） |
| B28〜B34 | MathWorks の各ページ（9 節の表に URL） | https://www.mathworks.com/help/ | 本文（要約経由） |
| B35〜B39 | SUNDIALS v7.9.0 の rst（CVODE・IDA・ARKODE・KINSOL） | https://github.com/LLNL/sundials/tree/v7.9.0/doc | 本文（直読） |
| B40 | SUNDIALS のリリースとライセンス | https://github.com/LLNL/sundials/releases | 本文（API 直読） |
| B41 | netlib `ode/` の目録 | https://www.netlib.org/ode/ | 本文（直読） |
| B42 | netlib `ddassl.f` | https://www.netlib.org/ode/ddassl.f | 一部（先頭約 9 割、要約経由） |
| B43 | netlib `odepack/opkdmain.f` | https://www.netlib.org/odepack/opkdmain.f | 一部（先頭 10 万字） |
| B44 | LLNL ODEPACK | https://computing.llnl.gov/projects/odepack | 本文（要約経由） |
| B45 | Hairer のソフトのページ | https://www.unige.ch/~hairer/software.html | 取得できず（403） |
| B46 | DOP853 の現代化版 README | https://github.com/jacobwilliams/dop853 | 本文（直読、二次） |
| B47〜B48 | DifferentialEquations.jl のドキュメント | https://docs.sciml.ai/DiffEqDocs/stable/ | 本文（要約経由） |
| B49 | ModelingToolkit のドキュメント | https://docs.sciml.ai/ModelingToolkit/stable/ | 本文（要約経由） |
| B50〜B51 | Wolfram System Modeler の Experiment Settings と `SystemModelSimulate` | https://reference.wolfram.com/system-modeler/UserGuide/ExperimentSettings.html 、https://reference.wolfram.com/language/ref/SystemModelSimulate.html | 本文（要約経由） |
| B52 | Dymosim Integrators（Dassault 系の CATIA ヘルプ） | https://catiahelp.azurewebsites.net/English/DbmUserMap/svecommon-c-DymosimIntegrators.htm | 一部 |
| B53 | Modelon Impact Dynamic Settings | https://help.modelon.com/latest/articles/how_to_dynamic_settings/ | 本文（要約経由） |
| B54 | Altair Twin Activate Set Simulation Parameters | https://help.altair.com/twinactivate/help/en_us/topics/math_solutions/simulation_parameters_set_t.htm | 一部 |
| B55 | Maple `dsolve,numeric` | https://www.maplesoft.com/support/help/maple/view.aspx?path=dsolve%2Fnumeric | 本文（要約経由） |
| B57〜B60 | Assimulo・PyFMI・FMPy・OMSimulator のリポジトリ | https://github.com/modelon-community/Assimulo 、https://github.com/modelon-community/PyFMI 、https://github.com/CATIA-Systems/FMPy 、https://github.com/OpenModelica/OMSimulator | 本文（直読） |
| B62 | Modelica 言語仕様 3.6 の 8 章 | https://specification.modelica.org/maint/3.6/equations.html | 本文（要約経由、約 100,000 字まで） |
| B61 | Modelica 言語仕様 3.6 の 18 章（experiment 注釈） | https://specification.modelica.org/maint/3.6/annotations.html | 本文（要約経由、約 100,000 字まで） |
| B63 | GitHub API（リリース日・ライセンス表示） | https://api.github.com/repos/（各リポジトリ） | 本文（直読） |
| B65 | Modelon の OCT リファレンス（検索の抜粋） | https://help.modelon.com/latest/reference/oct/ | 要旨だけ |
| B66 | Altair Extended Definitions（PDF） | https://help.altair.com/twinactivate/extended_definitions.pdf | 取得できず（PDF の本文を取り出せず） |
| B67 | Simcenter Amesim（Wikipedia の写し、検索の抜粋） | https://www.wikiwand.com/en/articles/LMS_Imagine.Lab_Amesim | 要旨だけ（二次） |
| B68 | Rumoca `point_inspection.rs` のコメント（検索の抜粋） | https://github.com/CogniPilot/rumoca/blob/main/crates/rumoca/src/cli/point_inspection.rs | 要旨だけ |
| B69 | Rumoca SPEC_0051（Jacobian synthesis） | https://github.com/CogniPilot/rumoca/blob/main/spec/SPEC_0051_JACOBIAN_SYNTHESIS.md | 本文（先頭 40 行を直読） |
