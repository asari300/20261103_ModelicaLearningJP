# ソルバーの数学とアルゴリズム: 一次情報の調査（S119 担当 A、2026-12-16）

ソルバー教材（大学入学レベルから掘り下げる形）を書く前の一次情報集め。本文の章は書いていない。担当 A は「数学とアルゴリズム」で、Modelica のモデルが数学のどんな形になり、どうソルバーに渡るか、ソルバー自体の理論と系統、「推奨されない」と言われる根拠、比較表の材料を集めた。

S119 の統合役の照合（2026-12-16）: 要の事実を原文で読み直した結果は [solvers-2026-12-16.md](solvers-2026-12-16.md) の 2 節の表。この文書を直した箇所は、そこに「直した」と書いた。

## 0. 調べ方と取得状態の読み方

- 取得は WebFetch と WebSearch だけ。Python・Node・omc は動かしていない。確認日はすべて 2026-12-16。
- WebFetch は取得した本文を要約モデルに通してから返す。このため、**本文を自分の目で読めたものは 1 件も無い**。台帳（`sources-solvers-2026-12-16-A-theory.json`）の `read_level` は、要約を経由したものを `summary`（要旨）にしている。引用符で囲った語句は取得ツールが返した抜粋で、原文との照合はしていない。
- 表の「取得状態」の記号:
  - 要旨: ページを取得し、要約経由で読んだ（一次の公式文書・原典の書誌ページ）。
  - 要旨・二次: 同上で、Wikipedia など二次情報。根拠にする場合は「二次」と明記する。
  - 書誌のみ: Crossref、図書館目録、出版社の書誌ページなど。題名・著者・巻号・DOI だけ確認し、本文は読んでいない。
  - 記憶: 取得して確かめていない。【未確認（記憶）】と同義。
- PDF（Otter–Elmqvist 2017、Mattsson 他 2000、テアリングの概説）は取得できたが、テキスト層を読む手段が無く、内容は読めていない（台帳では `not_fetched`）。
- 教科書（Hairer 他、Ascher–Petzold、Brenan 他、Cellier–Kofman、Butcher）は Crossref と目録で書誌・DOI を確認しただけで、**本文は読んでいない**（書誌だけ確認）。

## 1. 要約

- Modelica の仕様 3.6（2023-03-09 版）は、モデルを付録 B で「ハイブリッド DAE」（連続の残差形 `0 = f_x(v, c)`、離散 Real、離散値、条件）として定め、イベントでの反復と積分の再開を定義する。Pantelides の算法で添え字（index）を下げる、と書く。ツールの内部手順（BLT、tearing、状態選択）は仕様に規定が無く、取得した範囲では言及も無い。
- ソルバーへ渡す形は、(1) 陽の ODE `der(x)=f(x,t)`（代数部分は順に解く。OpenModelica の既定）、(2) 半陽 DAE、(3) 残差形 DAE `F(t,y,y')=0`（OpenModelica の `--daeMode` と IDA）の 3 つ。index が 2 以上の DAE は、そのままでは多くの積分器に渡せず（MATLAB・IDA・Julia の DAE の文書は index 1 を前提に書く）、index 縮約（Pantelides、dummy derivative）が先に要る。
- 精度は次数、安定性は安定領域で決まる。Dahlquist の 2 つの障壁（多段法の次数の上限、A 安定な線形多段法は 2 次まで）と、「陽的 RK は A 安定になれない」が、陽解法 / 陰解法の使い分けの数学的な根拠。stiff は定義が 1 つに決まらず、「陽解法の刻みが精度でなく安定性で制限される」状況と言うのが公式文書に近い。
- ルンゲ＝クッタ法は Butcher 表で書く。陽的 RK は 5 次に 6 段、8 次に 11 段が要る（Butcher の障壁）。Dormand–Prince 5(4) は 7 段で FSAL（最後の段が次の第 1 段）により 1 歩 6 回の評価。MATLAB `ode45`、SciPy `RK45`、OpenModelica の GBODE・Dymola の Dopri45 などがこの組を載せている。
- 陰的な系統は、BDF（DASSL・IDA・CVODE。1〜5 次）、陰的 RK（Radau IIA、SDIRK・ESDIRK）、Rosenbrock、指数積分、IMEX。いずれも Jacobian と線形ソルバー（密・帯・疎 KLU・Krylov）が要り、使うほど Jacobian の用意が実行時間を左右する。
- 「推奨されない」を明記する公式の文は少ない。見つかったのは、CVODE の「reltol を 1e-3 より大きくするのは勧めない」、Julia の「Tsit5 を勧める（DP5 より効率が高い場合が多い）」、SciPy の「陽的 RK は non-stiff に使う」など。stiff × 陽解法、高次法 × 不連続、高 index × index 1 前提の積分器は、文書の記述から言えるが「推奨されない」と一語で書いたものは一次では見つからず、本文では「公式がこう書いている」の形に分ける。
- OpenModelica は版で既定が違う。v1.27.2 のソース（`simulation_options.c`）は既定が `dassl`。「latest」の手引き（v2.0.0-dev）は既定が `auto`（状態なしは Euler、`--daeMode` は IDA、それ以外は CVODE）で DASSL を非推奨にしている。本文で版を明記する必要がある（05 章の「`auto` がどの版からか【未確認】」の一部が、この調査で版の境として絞れた）。
- 取得できなかったもの: Hairer のソフトウェアのページと Wanner の書誌ページ（403）、SIAM の書籍ページ（403）、Springer の書籍ページ（認証にリダイレクト）、PDF 3 本の本文、OpenModelica v1.27.0 の手引き（404）。

## 2. 節 A. Modelica のモデルから、ソルバーが受け取る形まで

### 外観（大学入学レベル）

Modelica では、部品をつなぐと「変化の式」と「つり合いの式」の両方が生まれる。たとえば RC 回路では、コンデンサの電圧の変化の式と、電流の保存の式ができる。変化の式だけなら ODE、つり合いの式が混ざると DAE と呼ぶ。ツールは式を並べ替えて、できるだけ「左辺の未知数を右辺から順に計算できる形」に直し、残る連立（代数ループ）は繰り返し計算で解く。スイッチなどの不連続な動きは、ソルバーの積分を一度止め、時刻を探し出して再開することで扱う。

### もう少し詳しく（教える内容）

- ODE、半陽（semi-explicit）DAE `x'=f(x,y,t), 0=g(x,y,t)`、完全陰（fully implicit）DAE `F(t,y,y')=0` の 3 つの書き方と、`det(∂g/∂y)≠0` なら index 1、という定義。
- 微分 index は「DAE を ODE にするために拘束を微分する回数」。機械系のモデルは index 2〜3 になりやすい。05 章の例 `der(x)=-x+z; 0=x+z-1` は index 1。
- ツールの流れの外観: 平坦化 → 式と変数の対応づけ（マッチング）→ 必要なら index 縮約 → 並べ替え（BLT）→ 代数ループの縮小（tearing）→ コード生成。
- イベント（`when`・`if`・`sample`・`noEvent`・`smooth`）と、イベント反復（`pre`）、ゼロ交差の検出。
- ハイブリッド DAE の変数の分類: `x`（微分される状態）、`y`（連続の代数変数）、`z`（離散 Real）、`m`（離散値）、`c`（条件）。

### 実装・仕様まで（教える内容）

- 仕様 3.6 の付録 B（B.1a〜B.1d）の式を読む。
- Pantelides の算法（構造的な index 縮約。どの式を何回微分するかをグラフで決める）と、dummy derivative（Mattsson–Söderlind。微分した式のうち一部の `der` を代数変数に置き換え、状態を選び直す）、静的な状態選択と動的な状態選択（Dymola・OpenModelica の `dynamicStateSelection`）。
- マッチング（二部グラフの最大マッチング。OpenModelica の `--matchingAlgorithm`）、強連結成分（Tarjan。BLT 変換の基礎）、tearing（Elmqvist–Otter 1994。OpenModelica は Cellier 法が既定）。
- 初期化: `der` と `pre` を未知数にして方程式を立てる（仕様 8.6）。DAE では初期値が拘束を満たす必要がある。IDA の `IDACalcIC`。
- イベント位置の検出: 区間内の符号変化の検出（CVODE・IDA の rootfinding、SciPy の `events`、MATLAB の `Events`）、Park–Barton の方法、dense output を使った求根、偶数回の零点の見逃し。

### 根拠の事実

| 番号 | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 1-01 | 仕様 3.6 で DAE の表現は「Appendix B Modelica DAE Representation」。付録 C は「Derivation of Stream Equations」。仕様の版は 3.6、2023-03-09 版 | A-01、A-05 | https://specification.modelica.org/maint/3.6/modelica-dae-representation.html | 2026-12-16 | 要旨 |
| 1-02 | 変換器はまず階層を平坦化する。継承を展開し、connect を接続集合の式に、algorithm 節を式に、when 節を式の集合に置き換える | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-03 | 結果は微分・代数・離散の式の系で、「Such types of systems are called hybrid DAEs」。(B.1a) 連続の残差形 `0=f_x(v,c)`、(B.1b) イベントでだけ変わる離散 Real `z`、(B.1c) 離散値 `m := f_m(v,c)`、(B.1d) 関係式から作る条件 `c` | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-04 | 変数の分類は `p`（パラメータ・定数）、`t`（時間）、`x`（微分される Real の状態）、`y`（連続の代数 Real）、`z`、`m`、`c` | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-05 | 各イベント（初期イベントを含む）で、`pre(z)`・`pre(m)` を固定して式を解き、`z`・`m` が変わらなくなるまで反復し、変わるなら `pre` を更新して繰り返す | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-06 | イベントの間は `c`・`z`・`m` が一定で、連続の DAE を積分する。関係式を監視し、変わったら正確なイベント時刻を探し、積分を止め、イベントを処理して再開する | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-07 | `m` は、`m` を解くための式の間に循環がなければ前向きの評価列で計算できる。理想ダイオードやクーロン摩擦のような循環には専用の算法が要る | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-08 | 付録 B は Pantelides の算法を、DAE の index を下げるために一部の式を微分するのに「should be applied」と書く（原文の綴りは "should to be applied"）。「many Modelica models, like the mechanical ones, have a DAE index of 2 or 3」 | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-09 | 付録 B のページには「state selection」「dummy」の語が無い | A-01 | 同上 | 2026-12-16 | 要旨 |
| 1-10 | 8.4: 平坦化の後、変数と式の間に完全マッチングが存在しなければならない（旧 single assignment rule）。イベント時刻の計算は模擬時間を消費しない | A-02 | https://specification.modelica.org/maint/3.6/equations.html | 2026-12-16 | 要旨 |
| 1-11 | 8.5: イベント生成式が値を変えると積分が止まりイベントが起きる。イベント生成式は連続積分の間、最後のイベント時点の値を保つ。`noEvent`・`smooth` はイベントの生成を抑え、when 内の関係式と関数内の代入は暗黙に `noEvent` | A-02 | 同上 | 2026-12-16 | 要旨 |
| 1-12 | 8.6 初期化: `der` と `pre` は未知の代数変数として扱う。index 縮約のために式を微分する必要がある場合があり、式と未知数が増える。ODE（状態 n、出力 m）の初期化は 2n+m の未知数で、過渡解析の n+m より多い。高 index の DAE は最大 n 個の追加の式が要る | A-02 | 同上 | 2026-12-16 | 要旨 |
| 1-13 | 8.3.6: `reinit` を使う状態は `stateSelect=StateSelect.always` を意味する | A-02 | 同上 | 2026-12-16 | 要旨 |
| 1-14 | 取得した範囲の第 8 章に、dummy derivative・BLT・「hybrid DAE」の語は無い（ハイブリッドの挙動は 8.4・8.5 で書く）。StateSelect の定義本文（4.8.7.1）は取得が途中で切れ、読めていない | A-02、A-06 | https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html | 2026-12-16 | 要旨（一部） |
| 1-15 | `experiment` 注釈（18.4）は `StartTime`（既定 0.0）・`StopTime`・`Interval`・`Tolerance`（「default relative integration tolerance」）。仕様は解法を規定しない。ページは 153723 字のうち先頭 100000 字だけを読んだ | A-03 | https://specification.modelica.org/maint/3.6/annotations.html | 2026-12-16 | 要旨（一部） |
| 1-16 | `der(expr)` は式とその時間変化する部分式が連続で semi-differentiable であること（3.7.4）。`noEvent` は関係式を文字通りに取り、状態・時間イベントを起こさない。`smooth` は効率のために `noEvent` より先に使うべきで、イベントが出ないことの保証はしない（3.7.5） | A-04 | https://specification.modelica.org/maint/3.6/operators-and-expressions.html | 2026-12-16 | 要旨（一部） |
| 1-17 | `div`・`ceil`・`floor`・`integer` はイベント生成式。`mod`・`rem` は区間で連続に変わる間はイベントを生成しない（3.7.2）。`pre` の項: 積分は `pre(v)==v` になってから再開する | A-04 | 同上 | 2026-12-16 | 要旨（一部） |
| 1-18 | Pantelides, C. C. (1988), The Consistent Initialization of Differential-Algebraic Systems, SIAM J. Sci. Stat. Comput. 9(2), 213–231, DOI 10.1137/0909014。要旨: 初期値は元の式とその時間微分を満たす必要があり、微分が新しい拘束を足すかの判定基準と、どの式の部分集合を微分すべきかを見つけるグラフ理論的な算法を与える | A-50 | https://api.crossref.org/works/10.1137/0909014 | 2026-12-16 | 書誌のみ（要旨を含む） |
| 1-19 | Mattsson, S. E.; Söderlind, G. (1993), Index Reduction in Differential-Algebraic Equations Using Dummy Derivatives, SIAM J. Sci. Comput. 14(3), 677–692, DOI 10.1137/0914043。要旨: 系の一部を解析的に微分して元の式に足し、一部の導関数を新しい代数変数（dummy derivative）に置き換える。結果は index 1 以下で過剰決定でなく、数値試験は状態空間 ODE と同程度の精度を示し、後段で拘束の安定化は要らない | A-51 | https://api.crossref.org/works/10.1137/0914043 | 2026-12-16 | 書誌のみ（要旨を含む） |
| 1-20 | Mattsson, Olsson, Elmqvist (2000), Dynamic Selection of States in Dymola, Modelica Workshop 2000（Lund）、pp. 61–67。PDF は取得できたが本文を読めていない | A-90 | https://www.modelica.org/events/workshop2000/proceedings/Mattsson.pdf | 2026-12-16 | 書誌のみ（検索結果の記述）。本文は未読 |
| 1-21 | Elmqvist, H.; Otter, M. (1994), Methods for Tearing Systems of Equations in Object-Oriented Modeling, ESM'94, Barcelona, pp. 326–332。DLR のリポジトリに全文は無い（キーワード: object-oriented modeling, tearing, sparse matrix）。tearing の概説（Baharev, Schichl, Neumaier。Web 上の PDF）も取得したが本文を読めていない（A-91） | A-88、A-91 | https://elib.dlr.de/28159/ | 2026-12-16 | 書誌のみ |
| 1-22 | Otter, M.; Elmqvist, H. (2017), Transformation of Differential Algebraic Array Equations to Index One Form, 12th Int. Modelica Conf., Prague, DOI 10.3384/ecp17132565。要旨: DAE を標準の DAE 積分器が扱える特殊な index 1 形に変換する算法。線形・非線形の方程式を解かず、疎で、配列方程式を配列のまま保ち、構造的な index 縮約が失敗する一部の DAE も扱える。Modia（Julia）で評価 | A-89 | https://elib.dlr.de/117431 | 2026-12-16 | 書誌のみ（要旨を含む） |
| 1-23 | Cellier, F. E.; Elmqvist, H. (1993), Automated formula manipulation supports object-oriented continuous-system modeling, IEEE Control Systems 13(2), 28–38, DOI 10.1109/37.206983（Crossref に著者が無く、著者名は記憶） | A-87 | https://api.crossref.org/works?filter=doi:10.1109/37.206983 | 2026-12-16 | 書誌のみ |
| 1-24 | Tarjan, R. (1972), Depth-First Search and Linear Graph Algorithms, SIAM J. Comput. 1(2), 146–160, DOI 10.1137/0201010。Hopcroft, J.; Karp, R. (1973), An n^{5/2} Algorithm for Maximum Matchings in Bipartite Graphs, SIAM J. Comput. 2(4), 225–231, DOI 10.1137/0202019。Modelica ツールのマッチング・BLT の基礎とする説明は【未確認（記憶）】 | A-84、A-85 | https://api.crossref.org/works?filter=doi:10.1137/0201010 | 2026-12-16 | 書誌のみ |
| 1-25 | OpenModelica（手引き v2.0.0-dev）のコンパイラ旗: `--indexReductionMethod` の既定は `dynamicStateSelection`（他は `none`・`uode`・`dummyDerivatives`）。`--matchingAlgorithm` の既定は `PFPlusExt`。`--tearingMethod` の既定は `cellier`、`--tearingHeuristic` の既定は `MC3`。`--daeMode` の既定は false で、有効なら系全体を SUNDIALS/IDA に渡し、代数ソルバーは要らない | A-09 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/omchelptext.html | 2026-12-16 | 要旨 |
| 1-26 | OpenModelica の手引き（v2.0.0-dev）: 代数ループも含む全体を DAE 積分器に渡すのは `--daeMode`。シミュレーションは IDA と `-daeMode` が要り、開始時に自動で有効になる。tearing は大きさの上限を超えると自動で止まり、`__OpenModelica_tearingSelect` 注釈は「currently experimental」 | A-07 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html | 2026-12-16 | 要旨 |
| 1-27 | OpenModelica の既定の積分法は版で違う。v1.27.2 のソース（`simulation_options.c`）は `dassl (default)`、tolerance は「sets tolerance」「Specifies solver tolerance」で既定値の記述が無い。「latest」の手引き（v2.0.0-dev）は既定が `auto`（状態なしなら explicit Euler、`--daeMode` なら IDA、それ以外は CVODE）で、「DASSL is deprecated and will be removed in OpenModelica 2.0.0」 | A-11、A-07 | https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c | 2026-12-16 | 要旨 |
| 1-28 | v1.27.2 の `solving.rst`: 「DASSL is the default solver in OpenModelica」。この版の文書では非推奨にされているのは rungekutta・symSolver・symSolverSsc・qss。表: DASSL・IDA・CVODE（Adams-Moulton は 1–12 次・non-stiff、BDF は 1–5 次・stiff）・GBODE（陽的 RK 1–14 次、陰的 RK 1–12 次、multi-rate）・Euler（1 次・固定刻み） | A-10 | https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/doc/UsersGuide/source/solving.rst | 2026-12-16 | 要旨 |
| 1-29 | 一般形 `F(ẋ,x,t)=0`、半陽形 `ẋ=f(x,y,t); 0=g(x,y,t)`。index 1 は `det(∂g/∂y)≠0`。数値上の大きな課題は index 縮約と整合な初期値で、Pantelides の算法と dummy derivative が挙がる。Σ 法は構造解析の別法 | A-40 | https://en.wikipedia.org/wiki/Differential-algebraic_system_of_equations | 2026-12-16 | 要旨・二次 |
| 1-30 | Pryce, J. D. (2001), A Simple Structural Analysis Method for DAEs, BIT 41(2), 364–394, DOI 10.1023/A:1021998624799（Σ 法） | A-86 | https://api.crossref.org/works?filter=doi:10.1023/A:1021998624799 | 2026-12-16 | 書誌のみ |
| 1-31 | MATLAB の手引き: index は「DAE を ODE にするために要る微分の回数」。`ode15s`・`ode23t` は index 1 の DAE を扱い、`ode15i` は完全陰 `f(t,y,y')=0`（index 1 の DAE を含む）を扱う | A-26 | https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html | 2026-12-16 | 要旨 |
| 1-32 | SUNDIALS IDA は `F(t,y,ẏ)=0` を解く。`y0`・`ẏ0` は `t0` で残差を満たす必要がある。整合な初期値の計算は半陽の index 1 系が対象で、「index-one を仮定」する。一般の積分器に index の上限を課す記述は取得した範囲に無い | A-14 | https://sundials.readthedocs.io/en/latest/ida/Mathematics_link.html | 2026-12-16 | 要旨 |
| 1-33 | DDASSL（netlib `ddassl.f`）は `G(T,Y,YPRIME)=0` を 1〜5 次の BDF で解く。「DDASSL normally requires the initial T, Y, and YPRIME to be consistent」。取得した範囲（先頭 100000 字）に index の語が無い。著者 Petzold（LLNL）、記載の最初の日付は 830315 | A-18 | https://www.netlib.org/ode/ddassl.f | 2026-12-16 | 要旨（一部） |
| 1-34 | Petzold, L. R. (1982), Differential/Algebraic Equations are not ODE's, SIAM J. Sci. Stat. Comput. 3(3), 367–384, DOI 10.1137/0903023。Gear, C. W. (1971), Simultaneous Numerical Solution of Differential-Algebraic Equations, IEEE Trans. Circuit Theory 18(1), 89–95, DOI 10.1109/TCT.1971.1083221 | A-60、A-78 | https://api.crossref.org/works?filter=doi:10.1137/0903023 | 2026-12-16 | 書誌のみ |
| 1-35 | Julia DifferentialEquations.jl の DAE の文書は、Rosenbrock を「Stiff small-to-medium index-1 mass-matrix DAEs」と書き、初期化の方式は index 1 を対象にする。高 index は同ページの範囲外。一般の陰 DAE には IDA を勧める。変数質量行列は直接扱えない | A-24 | https://docs.sciml.ai/DiffEqDocs/stable/solvers/dae_solve/ | 2026-12-16 | 要旨 |
| 1-36 | Park, T.; Barton, P. I. (1996), State event location in differential-algebraic models, ACM TOMACS 6(2), 137–165, DOI 10.1145/232807.232809。要旨: BDF が作る不連続関数の補間多項式を各ステップで解いてイベントを検出（区間算術の階層的な求根。1 ステップ内に複数の遷移があっても検出できる）し、直後の整合な再初期化でイベントが誤って再起動する「discontinuity sticking」を防ぐ | A-66 | https://yoric.mit.edu/?p=412 | 2026-12-16 | 要旨 |
| 1-37 | CVODE・IDA の rootfinding: ユーザーの関数 `g_i` の符号変化を検出し、修正割線法で絞る。偶数重の零点は見逃される（IDA は一般に、CVODE は「probably」）。CVODE の許容は `τ=100·U·(|t_n|+|h|)` | A-14、A-15 | https://sundials.readthedocs.io/en/latest/cvode/Mathematics_link.html | 2026-12-16 | 要旨 |
| 1-38 | SciPy `solve_ivp` の `events`: 状態と時間の連続関数の零点で、求根で正確な時刻を探す。各ステップの符号変化を見るので、1 ステップに複数回零点があると見逃す。`terminal`・`direction` あり。MATLAB の `Events` も「Zeros are determined by sign crossings between steps」で、見逃しを避けるには `RelTol`・`AbsTol` を下げる、または `MaxStep` を設定する | A-19、A-29 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html | 2026-12-16 | 要旨 |
| 1-39 | Julia の `ContinuousCallback`: 零点を解の補間（dense output）に対する求根で探す。`DiscreteCallback` は各ステップの終わりでだけ条件を見るので、ちょうどの時刻を踏まないと効かない（`tstops` で時刻を指定する）。DAE ではコールバックの後に整合な初期化を走らせる必要がある | A-25 | https://docs.sciml.ai/DiffEqDocs/stable/features/callback_functions/ | 2026-12-16 | 要旨 |
| 1-40 | OpenModelica の `-noRootFinding` は「dassl と ida の内部の求根手順」を止める。Dymosim の積分器の表: 全積分器が Modelica のイベント（状態・時間・動的な状態選択）に対応と書く | A-08、A-12 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/simulationflags.html | 2026-12-16 | 要旨 |
| 1-42 | Shampine, L. F.; Thompson, S. (2000), Event location for ordinary differential equations, Comput. Math. Appl.。DOI は 10.1016/S0898-1221(00)00045-6（MaRDI の目録が検索結果に出たもの。巻・号・頁は未確認）。内容は未読 | A-67 | https://portal.mardi4nfdi.de/wiki/Publication:1570154 | 2026-12-16 | 書誌のみ（検索結果の記述） |
| 1-41 | ddassl.f の先頭には求根・イベントの機能が無い。止める機構は `TSTOP`（`INFO(4)`、`RWORK(1)`）だけ。取得した範囲での記述 | A-18 | https://www.netlib.org/ode/ddassl.f | 2026-12-16 | 要旨（一部） |

## 3. 節 B. 基礎の概念

### 外観（大学入学レベル）

数値積分は、いまの状態と変化率から少し先の状態を作る操作の繰り返し。1 歩の誤差は刻みの何乗かに比例し、その乗数が「次数」。刻みを小さくすると精度は上がるが、速く減衰する成分があると、大きな刻みでは計算そのものが発散する（安定性）。発散しない条件が安定領域、速い成分のせいで刻みが安定性だけで制限される問題が stiff。刻みを自動で変える方法では、「相対許容誤差と絶対許容誤差」という物差しで 1 歩の誤差を測り、大きすぎれば刻みを縮め、小さすぎれば伸ばす。

### もう少し詳しく（教える内容）

- 局所打ち切り誤差と大域誤差。p 次の方法は局所誤差 O(h^{p+1})、大域誤差 O(h^p)。05 章の Euler の導出と同じ筋道を、一般の p に広げる。
- 試験方程式 `y'=λy` と増幅率 `R(hλ)`、安定領域、A 安定・L 安定の定義。陰 Euler は刻みによらず安定、陽 Euler は `|1+hλ|≤1`。
- stiff の見分け方（Jacobian の固有値の実部の幅、陽解法で刻みが安定性で決まる、MATLAB・SciPy が書く運用上の目安）。
- 固定刻みと可変刻み、埋め込み対による誤差推定、rtol・atol の意味と重み付き RMS ノルム。
- 1 段法と多段法、dense output（連続拡張）、可変次数。

### 実装・仕様まで（教える内容）

- Dahlquist の 2 つの障壁（多段法の次数の上限、A 安定な多段法は 2 次まで）と、零安定性・根条件・等価定理（consistent + zero-stable ⇔ convergent）。
- BDF は 6 次まで零安定、1・2 次だけ A 安定。3〜5 次は A(α) 安定で、CVODE は安定限界を検出して次数を下げる（STALD）。
- 陽的 RK の安定関数は多項式なので A 安定になれない。Gauss–Legendre は Padé 近似で任意の高次の A 安定。
- 誤差制御の実装: 重み `W_i=1/(rtol|y_i|+atol_i)` の WRMS ノルム、ステップの拒否と刻みの再計算の係数、刻み・次数の選択、PI 制御（Söderlind）。
- Jacobian を作り直す頻度、刻みを変えたときの履歴データの扱い（可変係数の BDF と、準定数刻みの NDF）。

### 根拠の事実

| 番号 | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 2-01 | 陽 Euler の局所誤差は h² に比例、大域誤差は h に比例し 1 次。複数の高次法に進む動機は誤差が刻みに比例するだけで費用が高いため、と述べ HNW 1993 の p.40 を引く（Wikipedia の記述） | A-41 | https://en.wikipedia.org/wiki/Euler_method | 2026-12-16 | 要旨・二次 |
| 2-02 | 陽 Euler の安定領域は `{z:|z+1|≤1}`。「not often used, except as a simple example」は [citation needed] で、出典が付いていない。「不安定になりうる、特に stiff」と書き、y'=-2.3y で h=1 は振動して増え、h=0.7 は正しく減る例を挙げる | A-41 | 同上 | 2026-12-16 | 要旨・二次 |
| 2-03 | Dahlquist の試験方程式 `u'=λu` で安定領域 S（有界な解になる hλ の集合）を決める。A 安定は S が左半平面を含むこと。L 安定は A 安定で R(∞)=0。B 安定は非線形問題に対する縮小性。A 安定な線形多段法は 2 次まで、BDF は 5 次を超えるものは使われない（記述） | A-39 | https://en.wikipedia.org/wiki/Stiff_equation | 2026-12-16 | 要旨・二次 |
| 2-04 | stiff の定義は 1 つでない: Curtiss–Hirschfelder（1952）が最初の用語（刻み Δt に結びつけた定義）。stiffness ratio（Jacobian の固有値の実部の絶対値の最大と最小の比）は必要でも十分でもない。Shampine は散逸と不可逆性に結びつける。Hairer と Wanner の非形式な言い方は「Stiff equations are problems for which explicit methods don't work」 | A-39、A-68 | https://en.wikipedia.org/wiki/Stiff_equation | 2026-12-16 | 要旨・二次 |
| 2-05 | Curtiss, C. F.; Hirschfelder, J. O. (1952), Integration of Stiff Equations, PNAS 38(3), 235–243, DOI 10.1073/pnas.38.3.235 | A-68 | https://api.crossref.org/works?filter=doi:10.1073/pnas.38.3.235 | 2026-12-16 | 書誌のみ |
| 2-06 | MATLAB の手引き: 「異なる時間尺度で変わる成分が 2 つあれば stiff かもしれない」。非 stiff の解法が非常に遅いなら `ode15s` を試す。`ode45` は多くの問題で最初に試すもの | A-26 | https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html | 2026-12-16 | 要旨 |
| 2-07 | SciPy `solve_ivp`: 迷ったら RK45。反復が異様に多い・発散・失敗するなら stiff の可能性が高く、Radau か BDF に替える。陽的 RK（RK23・RK45・DOP853）は non-stiff に、陰的（Radau・BDF）は stiff に。LSODA は stiff を検出して Adams/BDF を切り替える | A-19 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html | 2026-12-16 | 要旨 |
| 2-08 | Simulink の solver 自動選択: 非 stiff の ODE では `ode45` と `ode15s` を stiffness check で選ぶ（`StiffnessThreshold` の既定は 1000）。連続状態が 1000 を超えるモデルは既定で `ode15s` | A-30 | https://www.mathworks.com/help/simulink/ug/choose-a-solver.html | 2026-12-16 | 要旨 |
| 2-09 | Simulink: 固定刻みは同じ刻みで通す。刻みを小さくすると精度が上がるが時間も増える。可変刻みはゼロ交差と急変で刻みを縮め、遅いときは伸ばす。スイッチが多いモデルでは、可変刻みのリセットのために「a fixed-step solver is recommended」。生成コードは固定刻みだけ | A-30 | 同上 | 2026-12-16 | 要旨 |
| 2-10 | SciPy `RK45`: 局所誤差を `atol + rtol*abs(y)` 以下に保つ。rtol は相対、atol は絶対の精度。既定は rtol=1e-3、atol=1e-6。成分で尺度が違うなら atol を配列にする。atol が `rtol*abs(y)` の最小値より大きいと正しい桁数は保証されない | A-20 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.RK45.html | 2026-12-16 | 要旨 |
| 2-11 | CVODE: 重み `W_i=1/[rtol·|y_i|+atol_i]` の WRMS ノルムで、局所誤差の検査は `‖Δ_n‖_WRMS≤ε`。失敗した刻みは安全係数 1/6 で縮める。助言: 「We do not recommend using reltol larger than 10^-3」、reltol は機械の丸め単位に近いほど小さくしない、abstol は問題ごとに決まり一般論は無い、「reduce the tolerances by a factor of .01 from the actual desired limits」 | A-15、A-16 | https://sundials.readthedocs.io/en/latest/cvode/Usage/index.html | 2026-12-16 | 要旨（Usage は先頭 100000 字） |
| 2-12 | IDA: WRMS ノルム。局所誤差の推定が 1 以下を要求。代数成分は検査から除ける。失敗した刻みは縮めて再試行し、10 回失敗で諦める。初期は刻みを倍にして次数を上げ、のちに導関数ノルムの単調性で次数を選ぶ | A-14 | https://sundials.readthedocs.io/en/latest/ida/Mathematics_link.html | 2026-12-16 | 要旨 |
| 2-13 | DDASSL: 局所誤差の検査は「roughly that ABS(LOCAL ERROR) .LE. RTOL*ABS(Y)+ATOL for each vector component」。RTOL・ATOL は両方スカラーか両方ベクトルで、すべて非負 | A-18 | https://www.netlib.org/ode/ddassl.f | 2026-12-16 | 要旨（一部） |
| 2-14 | 刻み制御の標準的な作り: 埋め込み対は次数 p と p−1 の 2 つの解が段を共有し、誤差推定が安く、推定を許容以下に保つよう刻みを変える。例は RKF45、Heun–Euler（2,1）、Bogacki–Shampine（3,2）、Cash–Karp・Dormand–Prince（5,4） | A-32 | https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods | 2026-12-16 | 要旨・二次 |
| 2-15 | dense output: SciPy `RK45` は 4 次の補間多項式（引用 Shampine 1986）、`RK23` は 3 次の Hermite。MATLAB の `ode45` は `deval` で区間のどこでも評価できる。Dymosim の表は積分器ごとに dense output と root finder の有無を書く（Euler・Rkfix は dense output が無い） | A-19、A-20、A-27、A-12 | https://catiahelp.azurewebsites.net/English/DbmUserMap/svecommon-c-DymosimIntegrators.htm | 2026-12-16 | 要旨 |
| 2-16 | Shampine, L. F. (1986), Some practical Runge-Kutta formulas, Math. Comp. 46(173), 135–150, DOI 10.1090/S0025-5718-1986-0815836-3。Horn, M. K. (1983), Fourth- and Fifth-Order, Scaled Runge–Kutta Algorithms for Treating Dense Output, SIAM J. Numer. Anal. 20(3), 558–568, DOI 10.1137/0720036 | A-76、A-77 | https://api.crossref.org/works?filter=doi:10.1090/S0025-5718-1986-0815836-3 | 2026-12-16 | 書誌のみ |
| 2-17 | ARKODE: 埋め込み解から誤差推定 `T_n=β(y_n−ỹ_n)`（既定の bias β=1.5）。`‖T_n‖_WRMS≤1` で受理、失敗は縮めて再計算し、7 回失敗でユーザーに戻す。刻みの伸びの既定の上限は 20。制御器は `SUNAdaptController` の形で差し替える。固定刻みモードは誤差制御を無効にする | A-17 | https://sundials.readthedocs.io/en/latest/arkode/Mathematics_link.html | 2026-12-16 | 要旨（一部） |
| 2-18 | Söderlind, G. (2006), Time-step selection algorithms: Adaptivity, control, and signal processing, Appl. Numer. Math. 56(3–4), 488–502, DOI 10.1016/j.apnum.2005.04.026（刻み制御を制御工学の観点から論じる）。内容は未読。PI 制御の説明そのものは【未確認（記憶）】 | A-80 | https://api.crossref.org/works?filter=doi:10.1016/j.apnum.2005.04.026 | 2026-12-16 | 書誌のみ |
| 2-19 | CVODE: Adams–Moulton は 1〜12 次で non-stiff、BDF（fixed-leading coefficient 形）は 1〜5 次で stiff。ともに可変次数・可変刻みの多段法。stiff は「at least one rapidly damped mode」があること。IDA は 1〜5 次の可変次数・可変係数の BDF | A-15、A-14 | https://sundials.readthedocs.io/en/latest/cvode/Mathematics_link.html | 2026-12-16 | 要旨 |
| 2-20 | Dymosim の表: LSODAR（Adams と BDF の多段法。「Not A-stable」）、DASSL（BDF の多段法・1〜5 次・「Not A-stable」）、Radau IIa（単段 RK・5 次・A 安定）、Esdirk23a・34a・45a（A 安定）、Dopri45（5 次）・Dopri853（8 次）は non-stiff、Cerk23・34・45 は non-stiff、固定刻みは Euler（1 次）・Rkfix2・3・4（実時間向け）。LSODAR の次数の欄の表記は元の表で崩れていた | A-12 | 同上 | 2026-12-16 | 要旨 |
| 2-21 | 線形多段法: 陽は `b_s=0`。Adams–Bashforth（陽）は s 段で次数 s、Adams–Moulton（陰）は s+1、BDF は陰で s 段の最大次数 s | A-37 | https://en.wikipedia.org/wiki/Linear_multistep_method | 2026-12-16 | 要旨・二次 |
| 2-22 | 零安定: 開始値の ε の摂動が数値解を Kε 以内にしか変えない（K は h によらない）。根条件（特性多項式の根が絶対値 1 以下、絶対値 1 は単根）と同値。Dahlquist の等価定理: 整合な方法は零安定のときかつそのときに限り収束し、次数 p なら大域誤差は O(h^p) | A-37 | 同上 | 2026-12-16 | 要旨・二次 |
| 2-23 | 第 1 障壁: 零安定な q 段の線形多段法の次数は、q が奇数で q+1、偶数で q+2 を超えない。陽は q を超えない。第 2 障壁: 陽の線形多段法に A 安定は無く、A 安定な陰的線形多段法の次数は最大 2。台形則が誤差定数が最小 | A-37 | 同上 | 2026-12-16 | 要旨・二次 |
| 2-24 | Dahlquist, G. (1963), A special stability problem for linear multistep methods, BIT 3(1), 27–43, DOI 10.1007/BF01963532。第 2 障壁を証明した論文という対応は【未確認（記憶）】（Wikipedia が出所とするのは別の文献の可能性がある。第 1 障壁の 1956 年の原論文は書誌を確かめていない） | A-59 | https://api.crossref.org/works?filter=doi:10.1007/BF01963532 | 2026-12-16 | 書誌のみ（一覧の取得 1 回で確認） |
| 2-25 | BDF: 6 段を超えると零安定でない（BDF1〜6 が使える次数）。高次の BDF は A 安定になれないが、安定領域は左半平面の大部分と負の実軸全体を覆う。A 安定は BDF1・2 だけ。CVODE は BDF 3〜5 次の安定限界を STALD で検出して次数を下げる（約 2〜7% の追加費用） | A-38、A-15 | https://en.wikipedia.org/wiki/Backward_differentiation_formula | 2026-12-16 | 要旨・二次（A-15 は要旨） |
| 2-26 | 陽的 RK の安定関数は多項式なので「explicit Runge–Kutta methods can never be A-stable」。Gauss–Legendre の安定関数は Padé 近似（m=n=s）で A 安定、「A-stable Runge–Kutta can have arbitrarily high order」。次数 p は局所打ち切り誤差 O(h^{p+1}) | A-32 | https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods | 2026-12-16 | 要旨・二次 |
| 2-27 | OpenModelica の旗: `-initialStepSize`・`-maxStepSize`（dassl・ida・gbode）、`-maxIntegrationOrder`（dassl・ida）、`-tolerance`（「Specifies solver tolerance」。`-rtol`・`-atol` はこのページに無い） | A-08 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/simulationflags.html | 2026-12-16 | 要旨 |
| 2-28 | Shampine, L. F.; Reichelt, M. W. (1997), The MATLAB ODE Suite, SIAM J. Sci. Comput. 18(1), 1–22, DOI 10.1137/S1064827594276424。Shampine, L. F.; Gear, C. W. (1979), A User's View of Solving Stiff Ordinary Differential Equations, SIAM Review 21(1), 1–17, DOI 10.1137/1021001 | A-58、A-79 | https://api.crossref.org/works/10.1137/S1064827594276424 | 2026-12-16 | 書誌のみ |
| 2-29 | 教科書の書誌（本文は未読）: Hairer, Nørsett, Wanner, Solving Ordinary Differential Equations I: Nonstiff Problems, Springer SSCM 8, 第 2 改訂版 1993、DOI 10.1007/978-3-540-78862-1。Hairer, Wanner, Solving ODE II: Stiff and Differential-Algebraic Problems, SSCM 14, 第 2 改訂版 1996、DOI 10.1007/978-3-642-05221-7。Ascher, Petzold (1998), Computer Methods for ODEs and DAEs, SIAM、DOI 10.1137/1.9781611971392。Brenan, Campbell, Petzold, Numerical Solution of Initial-Value Problems in DAEs, SIAM Classics 14（Crossref の年は 1995、目録は 1996）、DOI 10.1137/1.9781611971224。Cellier, Kofman (2006), Continuous System Simulation, DOI 10.1007/0-387-30260-3（Springer は Springer US、Crossref は Kluwer）。Butcher (2016), Numerical Methods for ODEs, DOI 10.1002/9781119121534 | A-100〜A-104、A-75 | https://api.crossref.org/works?filter=doi:10.1137/1.9781611971392,doi:10.1137/1.9781611971224,doi:10.1007/0-387-30260-3,doi:10.1007/978-3-642-05221-7 | 2026-12-16 | 書誌のみ。本文は読んでいない |
| 2-30 | SciPy `BDF` の引用: Byrne と Hindmarsh（1975、ACM TOMS）、Shampine と Reichelt（1997、準定数刻みと NDF）、Hairer と Wanner の Solving ODE I の III.2（誤差推定の方針）、Curtis・Powell・Reid（1974、疎な Jacobian の推定） | A-21 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.BDF.html | 2026-12-16 | 要旨 |

## 4. 節 C. ルンゲ＝クッタ法

### 外観（大学入学レベル）

Euler 法は区間の初めの傾きだけを使う。ルンゲ＝クッタ法は、区間の途中の傾きを何度か測り、重みを付けて平均する。古典的な 4 次の RK4 は傾きを 4 回測り、重み 1/6・1/3・1/3・1/6 で合わせる。刻みを半分にすると誤差は 1/16 になる。その係数の並べ方を表にしたのが Butcher 表。

### もう少し詳しく（教える内容）

- Euler（1 段・1 次）、Heun（2 段・2 次）、中点法、Ralston、古典 RK4（4 段・4 次）、3/8 則。
- Butcher 表の読み方（`c`、`A`、`b`）。整合性の条件 `Σb=1`、行和の条件 `c_i=Σ_j a_ij`。
- 次数条件の導き方（Taylor 展開との一致）。2 段 2 次の条件 `b1+b2=1, b2c2=1/2, b2a21=1/2`。
- 段数と次数の関係: 1〜4 次は段数 = 次数、5 次は 6 段、6 次は 7 段、7 次は 9 段、8 次は 11 段。
- 05 章の Euler の誤差表と同じやり方で、RK4 の次数が 4 に近づくことを確かめる（実験案）。

### 実装・仕様まで（教える内容）

- 根つき木による次数条件（1・2・4・8・17・37…個の条件）と、Butcher の簡約条件。
- 陽的 RK は A 安定になれない。安定関数が多項式なので、`|R(z)|≤1` の領域は有限。
- 陰的 RK の導入（`a_ij` の上三角以外が非零）、コロケーション法（Gauss 2s 次、Radau IIA 2s−1 次、Lobatto IIIA 2s−2 次）。節 E で続ける。
- 実装上の話題: 係数の丸め、固定刻みの Rkfix（dense output・root finder が無い）、`gbode` の `-gbm` で RK の名前を選ぶ。

### 根拠の事実

| 番号 | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 3-01 | 陽的 s 段の方法は係数 `a_ij`・重み `b_i`・節点 `c_i` を Butcher 表に並べる。整合性は `Σb_i=1` と同値。行和の条件 `Σ_j a_ij=c_i` は慣習で、単独では十分でも必要でもない | A-32 | https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods | 2026-12-16 | 要旨・二次 |
| 3-02 | 2 段 2 次の条件は `b1+b2=1`、`b2c2=1/2`、`b2a21=1/2`。RK4 は 4 つの拘束を解いて重み 1/6・1/3・1/3・1/6、節点 0・1/2・1/2・1。f が y によらないとき RK4 は Simpson 則になる | A-32 | 同上 | 2026-12-16 | 要旨・二次 |
| 3-03 | 2 段 2 次の 1 パラメータの族で、α=1/2 が中点法、α=1 が Heun 法、α=2/3 が Ralston 法。Heun 法は explicit trapezoid rule とも呼ばれる。Ralston は「minimum local error bound」。3/8 則と古典 RK4 は同じ 1901 年の論文で提案された、と一覧のページは書く | A-32、A-33 | https://en.wikipedia.org/wiki/List_of_Runge%E2%80%93Kutta_methods | 2026-12-16 | 要旨・二次 |
| 3-04 | 前進 Euler は整合な陽的 1 段法の唯一のもの | A-32 | 同上（A-32 の URL） | 2026-12-16 | 要旨・二次 |
| 3-05 | 陽的 s 段で次数 p なら `s≥p`、`p≥5` なら `s≥p+1`。次数 1〜8 の最小の段数は 1・2・3・4・6・7・9・11。Butcher は「p>6 で s=p+1 の陽的方法は存在しない」ことを示した | A-32 | 同上 | 2026-12-16 | 要旨・二次 |
| 3-06 | Butcher, J. C. (1964), On Runge-Kutta processes of high order, J. Austral. Math. Soc. 4(2), 179–194, DOI 10.1017/S1446788700023387。Butcher (2016) の書誌は 2-29 | A-74、A-75 | https://api.crossref.org/works?filter=doi:10.1017/S1446788700023387 | 2026-12-16 | 書誌のみ |
| 3-07 | 陰的 RK は和が s まで走り、1 歩で `m·s` 成分の代数方程式を解く。費用は高いが stiff に向く。後退 Euler（1 段）、台形則（collocation）、Gauss–Legendre（s 段で 2s 次）が例 | A-32 | 同上 | 2026-12-16 | 要旨・二次 |
| 3-08 | 一覧のページ: Heun 2 段 2 次、古典 RK4 4 段 4 次、Gauss–Legendre は 2 段 4 次・3 段 6 次、Radau IA/IIA は 2s−1 次（1・2・3 段で 1・3・5 次）、Lobatto IIIA・IIIB・IIIC は 2s−2 次、台形則（Crank–Nicolson）は A 安定、陰的中点は 1 段 2 次の simplectic。Lobatto IIIA・IIIB は A 安定だが L 安定・B 安定でない。Lobatto IIIC は L 安定・B 安定 | A-33 | 同上（A-33 の URL） | 2026-12-16 | 要旨・二次 |
| 3-09 | 固定刻みの RK: Dymosim の Rkfix2・3・4（2〜4 次）は dense output も root finder も無く、実時間向け。SciPy `RK23` は 3(2)、Julia は「For medium accuracy calculations, RK4 is a good choice」と書く（Julia の表では他に Tsit5 を既定の非 stiff としている） | A-12、A-19、A-22 | https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/ | 2026-12-16 | 要旨 |
| 3-10 | OpenModelica の GBODE: 任意の RK 表を扱う汎用ソルバー。`-gbm` に `rungekutta`・`heun`・`impl_euler`・`trapezoid`・`radauIA2`・`rungekuttaSsc` など。`-s=rungekutta`・`heun`・`impeuler`・`trapezoid`・`imprungekutta`・`irksco`・`rungekuttassc` は GBODE と対応する `-gbm` の略記。表に DOPRI45・Lobatto の RK も並ぶ。単率の既定は ESDIRK4 | A-07、A-08 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html | 2026-12-16 | 要旨 |
| 3-11 | 次数条件の個数（1・2・4・8・17・37 …）、根つき木との対応、簡約条件、Runge（1895）と Kutta（1901）の歴史的な位置づけ。取得した文書に無く、教科書（HNW I）に当たる必要がある | — | — | 2026-12-16 | 【未確認（記憶）】 |

## 5. 節 D. Dormand–Prince 法と、他の埋め込み対

### 外観（大学入学レベル）

「埋め込み対」は、同じ計算の途中の値から 5 次の答えと 4 次の答えを同時に作る仕組みで、2 つの差を誤差の目安にする。Dormand–Prince（DOPRI5）は 5 次の答えで進み、4 次の答えと比べて刻みを決める。7 つの段のうち最後の段が次の刻みの最初の段と同じなので、1 歩に 6 回の関数評価ですむ（FSAL）。MATLAB の `ode45` や SciPy の `RK45` が使う。

### もう少し詳しく（教える内容）

- 埋め込み対の考え方（次数 p と p−1、段の共有、差による誤差推定、刻み更新 `h_new=0.9·h·(ε/TE)^{1/(p)}` の形）。
- 局所外挿（高い方の解で進む）と、そうしない流儀の違い。
- FSAL。7 段・6 評価。拒否された刻みでは節約が効かないことは【未確認（記憶）】。
- 他の対との関係: Fehlberg（RKF45、1969、6 段）、Cash–Karp（1990、6 段）、Bogacki–Shampine（1989、3(2)・4 段・FSAL）、Tsitouras（2011、5(4)）、Dormand–Prince の 8 次 DOP853（8(5,3)）。
- Dormand–Prince 5(4) の Butcher 表を、行和 = `c`、重みの和 = 1 の検算つきで読む。

### 実装・仕様まで（教える内容）

- 1980 年の原論文の「族（family）」の位置づけ。係数を何で最適化したか（5 次の解の誤差項の最小化）。
- dense output: 4 次の連続拡張（Shampine 1986。SciPy の `RK45` が引用）。DOP853 の dense output は 7 次という記憶は【未確認（記憶）】。
- 実装: SciPy の `RK45`・`DOP853`、MATLAB の `ode45`・`ode23`、Julia の `DP5`・`Tsit5`、OpenModelica の GBODE（`DOPRI45`）、Dymosim の `Dopri45`・`Dopri853`・`Cerk23/34/45`。
- 刻みの選び方（初期刻み、許容誤差の混合規則、安全係数、伸び縮みの上下限、PI 制御）。

### 根拠の事実

| 番号 | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 4-01 | Dormand, J. R.; Prince, P. J. (1980), A family of embedded Runge-Kutta formulae, J. Comput. Appl. Math. 6(1), 19–26, DOI 10.1016/0771-050X(80)90013-3（Crossref に要旨が無い。内容は未読） | A-52 | https://api.crossref.org/works/10.1016/0771-050X(80)90013-3 | 2026-12-16 | 書誌のみ |
| 4-02 | Prince, P. J.; Dormand, J. R. (1981), High order embedded Runge-Kutta formulae, J. Comput. Appl. Math. 7(1), 67–75, DOI 10.1016/0771-050X(81)90010-3。DOP853 の原典かどうかは【未確認（記憶）】（SciPy は DOP853 を「Fortran DOP853 algorithm」に基づく 8 次としか書かない） | A-53 | https://api.crossref.org/works?filter=doi:10.1016/0771-050X(81)90010-3 | 2026-12-16 | 書誌のみ |
| 4-03 | Dormand–Prince 4(5): 7 段、1 歩に評価は 6 回（FSAL: 最後の段が次の刻みの最初の段に使える）。5 次と 4 次の差を 4 次の解の誤差の推定に使う。係数は 5 次の解の誤差を最小にするよう選んであり、高次の解で進む局所外挿に向く。MATLAB の `ode45` の既定、GNU Octave、Simulink の既定、SciPy、Julia が使う（Wikipedia の記述） | A-34 | https://en.wikipedia.org/wiki/Dormand%E2%80%93Prince_method | 2026-12-16 | 要旨・二次 |
| 4-04 | Wikipedia の表の係数（要旨から再構成。原典・分数の照合は未）: `c=(0,1/5,3/10,4/5,8/9,1,1)`。`a21=1/5`、`a31=3/40,a32=9/40`、`a41=44/45,a42=−56/15,a43=32/9`、`a51=19372/6561,a52=−25360/2187,a53=64448/6561,a54=−212/729`、`a61=9017/3168,a62=−355/33,a63=46732/5247,a64=49/176,a65=−5103/18656`、`a71=35/384,a72=0,a73=500/1113,a74=125/192,a75=−2187/6784,a76=11/84`。5 次の重み `b=a7*` と `b7=0`、4 次の重み `b̂=(5179/57600,0,7571/16695,393/640,−92097/339200,187/2100,1/40)`。教材に載せる前に、行和 = `c` と重みの和 = 1 を実験で検算する（9 節）。S119 の照合で直した（追記）: SciPy の `rk.py`（main の `RK45` の `C`・`A`・`B`・`E`）の分数と、この行の係数はすべて一致した（`E` は `b̂ − b`）。厳密な有理数の計算で、各行の和 = `c`、重みの和 = 1、第 7 行 = `b`（FSAL）、5 次の重みは次数条件 `Σ b_i c_i^k = 1/(k+1)`（k = 0〜4）を満たし、4 次の重みは k = 0〜3 を満たす（k = 4 は満たさない。4 次の組なので正しい）ことを確かめた。原典（Dormand–Prince 1980）とは照合していない | A-34 | 同上 | 2026-12-16 | 要旨・二次（原典未照合）。SciPy の実装とは一致（S119 の照合） |
| 4-05 | SciPy `RK45`: Dormand–Prince の 5(4) の陽的 RK。5 次の式で進み、誤差は 4 次の結果から推定（局所外挿）。dense output は 4 次の補間多項式（引用: Dormand と Prince 1980、Shampine 1986）。`DOP853` は 8 次で「recommended for solving with high precision」。既定の `method` は RK45 | A-19、A-20 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.RK45.html | 2026-12-16 | 要旨 |
| 4-06 | MATLAB `ode45`: 「based on an explicit Runge-Kutta (4,5) formula, the Dormand-Prince pair」。「single-step solver」。stiff か高精度が要る問題には別の solver がある、とだけ書く。Bogacki–Shampine の記述は `ode45` のページに無い。`ode23` の位置づけ（粗い許容、中程度の stiff では `ode45` より良いことがある）は選択表にある | A-27、A-26 | https://www.mathworks.com/help/matlab/ref/ode45.html | 2026-12-16 | 要旨 |
| 4-07 | Fehlberg, E. (1969), Low-order classical Runge-Kutta formulas with stepsize control and their application to some heat transfer problems, NASA TR R-315（1969-07-01、報告番号 NASA-TR-R-315）。要旨は NTRS のページに無く、PDF 未取得 | A-56 | https://ntrs.nasa.gov/citations/19690021375 | 2026-12-16 | 書誌のみ |
| 4-08 | RKF45: 4 次と 5 次の 6 段の埋め込み対。誤差推定は両者の差、新しい刻みは `h_new=0.9·h·(ε/TE)^{1/5}` で、`TE>ε` なら刻みをやり直す。係数は 2 通り（α2=1/3 と 3/8）。更新式は 5 次の側に見えるが、ページは明言しない。FSAL の記述なし。どちらの解で進むべきかは【未確認】（資料によって書き方が違うと記憶。本文では「実装による」としない） | A-35 | https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta%E2%80%93Fehlberg_method | 2026-12-16 | 要旨・二次 |
| 4-09 | Cash, J. R.; Karp, A. H. (1990), A variable order Runge-Kutta method for initial value problems with rapidly varying right-hand sides, ACM TOMS 16(3), 201–222, DOI 10.1145/79505.79507。要旨: 埋め込みの低次の式を持つ陽的 RK の族で、1 歩を終える前に鋭い前線や不連続を検出して低次の結果を受理する、またはステップを中止できる。DETEST で良好 | A-55 | https://api.crossref.org/works/10.1145/79505.79507 | 2026-12-16 | 書誌のみ（要旨を含む） |
| 4-10 | Wikipedia の一覧は Cash–Karp を「Fehlberg の考えを修正した」5(4)・6 段の対と書く。原典の要旨（4-09）は「可変次数の族」「不連続の検出」を主眼に書き、焦点が違う。本文では、どちらも二次または要旨からの記述だと断る | A-33、A-55 | https://en.wikipedia.org/wiki/List_of_Runge%E2%80%93Kutta_methods | 2026-12-16 | 要旨・二次 |
| 4-11 | Bogacki, P.; Shampine, L. F. (1989), A 3(2) pair of Runge-Kutta formulas, Appl. Math. Lett. 2(4), 321–325, DOI 10.1016/0893-9659(89)90079-7 | A-54 | https://api.crossref.org/works/10.1016/0893-9659(89)90079-7 | 2026-12-16 | 書誌のみ |
| 4-12 | Bogacki–Shampine: 3 次・4 段で 2 次の埋め込み。FSAL（`k4` が次の `k1`）で 1 歩に新しい評価は約 3 回。進むのは 3 次の解で、2 次は誤差推定と刻みの調整に使う。MATLAB の固定刻み `ode3` と可変刻み `ode23` | A-36 | https://en.wikipedia.org/wiki/Bogacki%E2%80%93Shampine_method | 2026-12-16 | 要旨・二次 |
| 4-13 | Tsitouras, Ch. (2011), Runge–Kutta pairs of order 5(4) satisfying only the first column simplifying assumption, Comput. Math. Appl. 62(2), 770–775, DOI 10.1016/j.camwa.2011.06.002。Julia の文書: 「For most non-stiff problems, we recommend Tsit5」、表では「Default non-stiff workhorse at medium tolerances (1e-3 - 1e-8)」。DP5 は `ode45` の対応で、「in most cases Tsit5() is more efficient」。1e-8〜1e-12 は Vern6/7/8、さらに高精度は Vern9 を勧める | A-57、A-22 | https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/ | 2026-12-16 | 書誌のみ（A-57）、要旨（A-22） |
| 4-14 | Tsit5 が 7 段で FSAL という点、DOP853 が 12 回前後の評価という点、DOP853 の dense output の次数、Cash–Karp が FSAL でないという点は取得した文書に無い | — | — | 2026-12-16 | 【未確認（記憶）】 |
| 4-15 | Dymosim の Cerk23・34・45（単段 RK、3〜5 次、non-stiff、dense output と root finder あり）の出どころ（どの係数表か）は文書に無い | A-12 | 同上（A-12 の URL） | 2026-12-16 | 要旨。出どころは【未確認】 |
| 4-16 | Hairer のソフトウェア（DOPRI5・DOP853・RADAU5 など）のページは 403 で取得できなかった。FORTRAN の原典コードの記述は未確認 | A-92 | https://www.unige.ch/~hairer/software.html | 2026-12-16 | 取得できず |

## 6. 節 E. 陰的な方法の系統と、必要な線形・非線形ソルバー

### 外観（大学入学レベル）

陰的な方法は「次の時刻の状態を使って、次の時刻の状態を決める」式を立てるので、1 歩ごとに連立方程式を解く。後退 Euler は `y_next = y + h·f(y_next)`。刻みを大きくしても発散せず、stiff な問題に向く。代わりに 1 歩の計算は重い。連立の解き方は Newton 法で、傾き（Jacobian）の行列が要り、大きなモデルでは疎行列の LU 分解や、行列を作らない Krylov 法を使う。

### もう少し詳しく（教える内容）

- 後退 Euler（1 次、L 安定）、台形則（2 次、A 安定、減衰が無い）。
- BDF: 過去の複数の値から導関数を作る多段法。DASSL・IDA・CVODE、MATLAB `ode15s`、SciPy `BDF`。次数は 1〜5。
- 陰的 RK: Radau IIA（5 次・3 段・stiff 向き）、SDIRK・ESDIRK（1 歩の連立が 1 段ずつ。ESDIRK は第 1 段が陽）。
- Rosenbrock 法: Newton を回さず、Jacobian を使う線形方程式を段ごとに解く（`ode23s`、Rodas 系）。
- 指数積分: 線形部分を行列指数で厳密に扱い、非線形部分だけ近似する。IMEX: 陽で扱える部分と陰で扱う部分を分ける。
- 線形・非線形ソルバーの選択: Newton・修正 Newton（Jacobian を使い回す）・固定点反復（non-stiff 用）。Jacobian の作り方（解析、差分、色分け差分、疎パターン）。線形ソルバー（密 LU、帯、疎 KLU、反復法 GMRES）。

### 実装・仕様まで（教える内容）

- Newton 行列 `M≈I−γJ`（`γ=h·β`）、Jacobian を再評価する条件（CVODE は 50 ステップ超など）、収束判定。
- 疎行列: 色分け差分（Curtis–Powell–Reid）、OpenModelica の `-jacobian`、`-ls klu`・`-ls lapack`・`-ls lis`、`-nls`。SciPy の `jac_sparsity`。
- Krylov（GMRES・BiCGStab・TFQMR・PCG）と前処理、inexact Newton、行列を作らない Jacobian-vector 積（差分）。
- 陰的 RK の費用: Radau IIA は 3 段が結合した 3n 元の系。SDIRK は各段が n 元で同じ行列を使い回せる。
- 次数低下（order reduction）、stiffly accurate、L 安定。
- DAE への拡張: 質量行列 `M ẏ=f`、完全陰形 `F(t,y,ẏ)=0`、整合な初期化。

### 根拠の事実

| 番号 | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 5-01 | 陰 Euler は Re λ<0 なら刻みによらず安定（Prothero–Robinson の例で、陽 Euler は `|1+hλ|≤1` が要り、総ステップは `T|λ|` に比例）。stiff には陰的な RK か BDF が要り、ソフトウェアの例に ode15s・ode23s・CVODE・LSODE・DASSL・RADAU5 | A-39 | https://en.wikipedia.org/wiki/Stiff_equation | 2026-12-16 | 要旨・二次 |
| 5-02 | 台形則（Crank–Nicolson）は A 安定の 2 次（Wikipedia の一覧）。A 安定な陰的線形多段法の中で誤差定数が最小（第 2 障壁）。MATLAB の `ode23t` は「numerical damping なしの解」が要る中程度の stiff に | A-33、A-37、A-26 | https://en.wikipedia.org/wiki/List_of_Runge%E2%80%93Kutta_methods | 2026-12-16 | 要旨・二次 |
| 5-03 | BDF1（後退 Euler）`y_{n+1}−y_n=h f(t_{n+1},y_{n+1})`、BDF2 `y_{n+2}−(4/3)y_{n+1}+(1/3)y_n=(2/3)h f(t_{n+2},y_{n+2})`。BDF は「especially used for the solution of stiff differential equations」。陰なので各ステップで非線形方程式を解く必要がある | A-38 | https://en.wikipedia.org/wiki/Backward_differentiation_formula | 2026-12-16 | 要旨・二次 |
| 5-04 | DASSL: Petzold（LLNL）の BDF（1〜5 次）による DAE ソルバー。刻みと次数を局所誤差で制御する。Ascher の Web ページが `dassl.f` を「stiff ODEs and DAEs」の初期値問題用として配布。OpenModelica の v1.27.2 の手引き: 「stable for a wide range of models」。「latest」では非推奨 | A-18、A-93、A-10、A-07 | https://www.cs.ubc.ca/~ascher/apbook.html | 2026-12-16 | 要旨 |
| 5-05 | IDA: 可変次数（1〜5）・可変係数の BDF（fixed-leading-coefficient 形）。1 ステップは非線形系 `G(y_n)=0` で、Newton が既定（行列ありの solver は修正 Newton、行列なしの反復法は inexact Newton）。Jacobian は必要なときだけ更新。収束判定は推定した線形収束率。既定で 1 試行 4 回の反復で、現在の Jacobian でも失敗したら刻みを既定で 0.25 倍に縮め、10 回失敗で停止 | A-14 | https://sundials.readthedocs.io/en/latest/ida/Mathematics_link.html | 2026-12-16 | 要旨 |
| 5-06 | IDA の線形ソルバー: 直接法は密・帯・疎（KLU・SuperLU_MT・SuperLU_DIST・cuSPARSE の接続）。反復法は SPGMR・SPFGMR・SPBCG・SPTFQMR・PCG（前処理は左のみ）。分散メモリのベクトルでは Krylov だけ。不等式の制約（正・負）を課せる。OpenModelica は IDA を「DASPK に基づき KINSOL と KLU に接続」と書く | A-14、A-13、A-07 | https://computing.llnl.gov/projects/sundials/ida | 2026-12-16 | 要旨 |
| 5-07 | Brown, P. N.; Hindmarsh, A. C.; Petzold, L. R. (1994), Using Krylov Methods in the Solution of Large-Scale Differential-Algebraic Systems, SIAM J. Sci. Comput. 15(6), 1467–1488, DOI 10.1137/0915088（DASPK）。Hindmarsh 他 (2005), SUNDIALS, ACM TOMS 31(3), 363–396, DOI 10.1145/1089014.1089020。Gardner 他 (2022), Enabling New Flexibility in the SUNDIALS Suite…, ACM TOMS 48(3), DOI 10.1145/3539801 | A-61、A-62、A-63 | https://api.crossref.org/works?filter=doi:10.1137/0915088,doi:10.1145/1089014.1089020,doi:10.1145/3539801 | 2026-12-16 | 書誌のみ |
| 5-08 | CVODE: 修正 Newton の行列 `M≈I−γJ`（`J=∂f/∂y`、`γ=h_nβ_{n,0}`）を使い回し、Jacobian は 50 ステップを超えたときや古い行列による収束失敗で再評価。J は利用者が与えるか差分近似。non-stiff では固定点反復（Anderson 加速を任意で）が使え、既定の Newton は stiff に推奨。`lmm` の推奨は non-stiff に `CV_ADAMS`、stiff に `CV_BDF` | A-15、A-16 | https://sundials.readthedocs.io/en/latest/cvode/Mathematics_link.html | 2026-12-16 | 要旨 |
| 5-09 | OpenModelica（v2.0.0-dev）の CVODE: 既定は stiff 向けの BDF と Newton、non-stiff は Adams–Moulton と固定点反復（`-cvodeNonlinearSolverIteration`）。ODE の Jacobian の疎パターンがあれば疎 KLU、なければ密の差分商の Jacobian。`-jacobian` は色分けの数値差分または解析で、dassl・ida の既定は `coloredNumerical`。`-ls`: lapack（既定は totalpivot へのフォールバックつき）・lis（反復）・klu（疎 LU）・totalpivot。`-nls`: hybrid（MINPACK）・kinsol・newton・mixed・homotopy | A-07、A-08 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/simulationflags.html | 2026-12-16 | 要旨 |
| 5-10 | SciPy `BDF`: 1〜5 次の可変次数、準定数刻みと NDF による精度向上。`jac` は定数の行列・`jac(t,y)`・`None`（有限差分）で、Jacobian を与える方を勧める。`jac_sparsity` は有限差分のパターンで、行ごとの非零が少ないと大きく速くなる | A-21 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.BDF.html | 2026-12-16 | 要旨 |
| 5-11 | Davis, T. A.; Palamadai Natarajan, E. (2010), Algorithm 907: KLU, ACM TOMS 37(3), DOI 10.1145/1824801.1824814（題名は Crossref では「Algorithm 907」のみ。「回路シミュレーション向けの疎な直接法」は記憶）。Saad, Y.; Schultz, M. H. (1986), GMRES, SIAM J. Sci. Stat. Comput. 7(3), 856–869, DOI 10.1137/0907058 | A-83、A-82 | https://api.crossref.org/works?filter=doi:10.1145/1824801.1824814,doi:10.1137/0907058 | 2026-12-16 | 書誌のみ |
| 5-12 | Radau IIA: SciPy `Radau` は 5 次の陰的 RK の Radau IIA 族で stiff 向き。Dymosim の Radau IIa は 5 次・A 安定。Radau 法は「A-stable, but expensive to implement」で、次数低下を起こしうる（一覧のページ）。Hairer, E.; Wanner, G. (1999), Stiff differential equations solved by Radau methods, J. Comput. Appl. Math. 111(1–2), 93–111, DOI 10.1016/S0377-0427(99)00134-X。Julia: 「Stiff problems needing high precision (1e-10+) or very stiff」（RadauIIA5 など） | A-19、A-12、A-33、A-81、A-22 | https://api.crossref.org/works?filter=doi:10.1016/S0377-0427(99)00134-X | 2026-12-16 | 要旨（A-81 は書誌のみ） |
| 5-13 | Radau IIA が L 安定であること、段が結合して `s·n` 元の系を解くこと、RADAU5 の実装の詳細は取得した文書に無い（「陰的 RK は s·m 成分の系」は 3-07 の一般論） | — | — | 2026-12-16 | 【未確認（記憶）】 |
| 5-14 | SDIRK（対角が同じ）: Alexander, R. (1977), Diagonally Implicit Runge–Kutta Methods for Stiff O.D.E.'s, SIAM J. Numer. Anal. 14(6), 1006–1021, DOI 10.1137/0714068。ESDIRK: Kværnø (2004), BIT 44(3), 489–502（NTNU の preprint 1/2004 が検索で見つかる。DOI は未確認）。Kennedy, C. A.; Carpenter, M. H. (2003), Additive Runge–Kutta schemes for convection–diffusion–reaction equations, Appl. Numer. Math. 44(1–2), 139–181, DOI 10.1016/S0168-9274(02)00138-1 | A-64、A-71 | https://api.crossref.org/works?filter=doi:10.1137/0714068,doi:10.1016/S0168-9274(02)00138-1 | 2026-12-16 | 書誌のみ |
| 5-15 | ESDIRK の実装例: OpenModelica の GBODE は単率の既定が埋め込みの ESDIRK4。Dymosim は Esdirk23a・34a・45a と Sdirk34hw（A 安定・dense output・root finder あり）。Julia は SDIRK/ESDIRK を「Stiff problems with cheap Jacobians; general stiff fallback」、中程度の許容誤差で Rodas5P・Rodas4P・Kvaerno5・KenCarp4 を挙げる | A-07、A-10、A-12、A-22 | https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/ | 2026-12-16 | 要旨 |
| 5-16 | ARKODE: `M(t) ẏ=f(t,y)` を、陽（ERKStep）、陰、加算型（ARKStep: `f=f^E+f^I`、陽・陰の表の段数は同じ）で扱う。1 ステップの段の方程式は既定で Newton（`A≈M−γJ`）、固定点反復も使える。行列あり solver は修正 Newton、行列なし Krylov は inexact Newton。Jacobian 更新の目安（`msbp=20`、`msbj=50`、`Δγmax=0.2`）。「stiffly accurate」・「explicit first stage」の記述はこの範囲に無い | A-17 | https://sundials.readthedocs.io/en/latest/arkode/Mathematics_link.html | 2026-12-16 | 要旨（一部） |
| 5-17 | Rosenbrock 法: Rosenbrock, H. H. (1963), Some general implicit processes for the numerical solution of differential equations, The Computer Journal 5(4), 329–330, DOI 10.1093/comjnl/5.4.329。MATLAB `ode23s` は「modified Rosenbrock formula of order 2」の単段法で、各ステップで Jacobian を評価し、Jacobian の指定が信頼性と効率に「critical」。質量行列は定数のみ。`ode15s` では効かない stiff 問題を解けることがあり、`ode15s` は「a good first choice for most stiff problems」 | A-65、A-28 | https://www.mathworks.com/help/matlab/ref/ode23s.html | 2026-12-16 | 要旨（A-65 は書誌のみ） |
| 5-18 | Julia の Rosenbrock: 「semi-implicit Runge-Kutta methods designed for small to medium-sized stiff systems」。Jacobian が得られる問題に向き、W 法の構造で不正確な Jacobian に強い。目安は 10〜1000 式で、1000 式を超えるなら BDF 系（QNDF・FBDF）、Krylov（行列なし）の線形ソルバーなら SDIRK か BDF を勧める。Rosenbrock23 は 2/3 次・L 安定で高い許容誤差（1e-2 超）に、Rodas5P は中程度（1e-8〜1e-2）に。Rosenbrock32 は「prone to instability in the presence of oscillations」。ページは Newton 反復や段ごとの LU の有無に触れない | A-23 | https://docs.sciml.ai/OrdinaryDiffEq/stable/semiimplicit/Rosenbrock/ | 2026-12-16 | 要旨 |
| 5-19 | Wikipedia の Rosenbrock 法の項は「single-step methods for solving ODEs」「Kaps–Rentrop 法とも」「related to the implicit Runge–Kutta methods」と書くだけで、線形陰、段ごとの 1 回の線形解、Jacobian への依存、次数には触れない。これらは MATLAB・Julia の文書の記述から読む（「Newton を回さない」は文書に明記が無く、【未確認（記憶）】） | A-43 | https://en.wikipedia.org/wiki/Rosenbrock_methods | 2026-12-16 | 要旨・二次 |
| 5-20 | 指数積分: 半線形 `u'=Lu+N(u)` で、変数変化の公式による線形部分の厳密な積分が stiff を和らげる。φ 関数 `φ_{k+1}(z)=(φ_k(z)−φ_k(0))/z`。ETDRK4（Cox–Matthews）は 4 次。素朴な ETDRK4 は φ1 の桁落ちで丸め誤差に不安定（周回積分や Padé で回避）。Krylov 部分空間と併用されることが多い。Cox, S. M.; Matthews, P. C. (2002), J. Comput. Phys. 176(2), 430–455, DOI 10.1006/jcph.2002.6995。Hochbruck, M.; Ostermann, A. (2010), Exponential integrators, Acta Numerica 19, 209–286, DOI 10.1017/S0962492910000048 | A-42、A-73、A-69 | https://en.wikipedia.org/wiki/Exponential_integrator | 2026-12-16 | 要旨・二次（A-73・A-69 は書誌のみ） |
| 5-21 | Julia: 指数積分は「Semilinear problems where the linear operator dominates」向きで、「many of the methods are still at an experimental stage of development, and thus should be used with caution」 | A-22 | https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/ | 2026-12-16 | 要旨 |
| 5-22 | IMEX: Ascher, U. M.; Ruuth, S. J.; Spiteri, R. J. (1997), Implicit-explicit Runge-Kutta methods for time-dependent partial differential equations, Appl. Numer. Math. 25(2–3), 151–167, DOI 10.1016/S0168-9274(97)00056-1。Pareschi, L.; Russo, G. (2005), J. Sci. Comput. 25(1), 129–155, DOI 10.1007/s10915-004-4636-4。ARKODE の ARKStep が `f^E+f^I` を扱う（5-16）。Julia の文書は IMEX の明示的な助言を持たない（KenCarp 系を「with splitting」と書く） | A-70、A-72、A-22 | https://api.crossref.org/works?filter=doi:10.1016/S0168-9274(97)00056-1,doi:10.1007/s10915-004-4636-4 | 2026-12-16 | 書誌のみ（A-22 は要旨） |
| 5-23 | Julia の stiff の助言: 非常に大きい系は QNDF・FBDF が最も効率的。CVODE_BDF・lsoda も候補。FBDF の Newton 反復は低い精度で失敗しうる。「BDF」の項で `ode15s`・vode の対応を `QNDF`・`FBDF` とし、`Rodas5P`・`KenCarp4`・`TRBDF2`・`RadauIIA5` の方が効率の高いことが多い、と書く。Sundials の多段法は、費用の小さい関数では刻みの管理の費用が利益を上回る | A-22 | 同上 | 2026-12-16 | 要旨 |
| 5-24 | Gear の BDF の原典は Gear (1971) の著書とされる（Numerical Initial Value Problems in ODEs）が、書誌は未確認【未確認（記憶）】。Gear の DAE 論文の書誌は 1-34 | — | — | 2026-12-16 | 【未確認（記憶）】 |

## 7. 節 F. 推奨されないソルバーと、その根拠

調べた限り、「この積分法を使うな」と公式の文書が一語で書いている例は少ない。ここでは、(a) 公式の文書が助言として書いていること、(b) 教科書が述べる一般論（二次経由）、(c) 一般論として導けるが一次が見つからなかったこと、に分ける。教材の本文でも「公式がこう書いている」の形に留める。

### 外観（大学入学レベル）

- 速く減衰する成分がある問題に、刻みを固定した陽 Euler を使うと、刻みが安定性の限界を超えて発散する（05 章の例）。
- 誤差の制御が無い固定刻みは、答えがどれだけ正しいかをソルバー自身が知らせてくれない。
- スイッチの切り替わりをまたぐと、高次の方法は誤差の見積もりが崩れ、刻みを極端に縮めたり、不正確な結果を出したりしうる。
- index が高い DAE（たとえば機械の拘束）を、index 縮約なしで積分器に渡すと、多くの積分器は収束しない・初期化に失敗する。

### もう少し詳しく（教える内容）

- 「推奨されない」は組み合わせで決まる（方法 × 問題の性質）。陽 Euler そのものが悪いのではなく、stiff な問題・精度が要る問題・イベントのある問題との組み合わせが問題になる。
- 公式が書く「選び方」の助言の読み方: SciPy・MATLAB・SUNDIALS・Julia・Dymola の文書の助言を比べる。
- 実時間・固定刻みが必要な場面（Simulink の生成コード、Dymosim の Rkfix は実時間向け）では固定刻みが推奨される側にもなる。

### 実装・仕様まで（教える内容）

- 高次法が不連続をまたぐと、誤差推定が崩れて刻みが縮み続ける仕組み（局所誤差の仮定は解が滑らかなこと）。イベント位置の検出、積分の再開（再初期化）が必要になる理由。
- BDF の次数を上げすぎると安定限界で不安定（STALD）、陰的 RK の次数低下。
- 許容誤差の選び方（CVODE の助言）と、丸め誤差の限界。
- 高 index の DAE は、BDF などの収束理論が index 1（と一部の index 2・3 の Hessenberg 形）に限られること【未確認（記憶）】。Brenan 他の本の書誌は 2-29。
- DASSL が OpenModelica の「latest」の手引きで非推奨になった理由は取得した文書に無い【未確認】。

### 根拠の事実

| 番号 | 事実 | 出典 | URL | 確認日 | 取得状態 |
| --- | --- | --- | --- | --- | --- |
| 6-01 | 【stiff × 陽解法】 Hairer と Wanner の言い方として「Stiff equations are problems for which explicit methods don't work」（Wikipedia 経由）。stiff では陽解法の刻みが、解が滑らかでも小さく保たれ、積分が非常に遅くなる。陰 Euler は Re λ<0 なら刻みによらず安定 | A-39 | https://en.wikipedia.org/wiki/Stiff_equation | 2026-12-16 | 要旨・二次 |
| 6-02 | 【stiff × 陽解法】 SciPy: 陽的 RK は non-stiff に使い、反復が異様に多い・発散・失敗なら stiff を疑い Radau か BDF へ。CVODE: Adams は non-stiff、BDF は stiff と推奨し、固定点反復は non-stiff、Newton は stiff と推奨。MATLAB: 非 stiff の solver が非常に遅いなら `ode15s` を試す | A-19、A-16、A-26 | https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html | 2026-12-16 | 要旨 |
| 6-03 | 【stiff × 陽解法】 05 章の手計算: `der(x)=-1000*x` の陽 Euler は `dt<0.002 s`（本リポジトリの教材、実験済みの値）。公式文書は「何 s」とは書かない | 既存 05 章 [44]・[45] | https://en.wikipedia.org/wiki/Euler_method | 2026-12-16 | 要旨・二次 |
| 6-04 | 【陽 Euler の使用】 Wikipedia は「not often used, except as a simple example」と書くが [citation needed]。精度の面では 3 桁に約 40 万ステップ（例）を要し、HNW p.40 を引く。「推奨されない」の公式の一語は見つからなかった。Julia の文書の Euler の項は「The canonical forward Euler method. Fixed timestep only.」だけで、推奨も非推奨も書かない。OpenModelica の `euler` は「explicit Euler, fixed step size, order 1」で、自動選択では状態なしのモデルにだけ使う | A-41、A-22、A-08、A-07 | https://en.wikipedia.org/wiki/Euler_method | 2026-12-16 | 要旨・二次（A-22・A-08・A-07 は要旨） |
| 6-05 | 【固定刻み・誤差制御なし】 Dymosim の文書: 固定刻み（Euler・Rkfix2/3/4）は「intended for real-time simulations」。Rkfix には dense output も root finder も無い。Euler は root finder があるが dense output は無い。文書は「推奨しない」とは書いていない。ARKODE: 固定刻みモードは誤差制御を無効にする。Simulink: 生成コードは固定刻みだけで、可変刻みで刻みを見つけてから固定刻みで使うことを勧める | A-12、A-17、A-30 | https://catiahelp.azurewebsites.net/English/DbmUserMap/svecommon-c-DymosimIntegrators.htm | 2026-12-16 | 要旨 |
| 6-06 | 【固定刻みが推奨される場合】 Simulink: スイッチが多い（インバーターの電力系統など）モデルでは、可変刻みのソルバーのリセットが多くなるので固定刻みを勧める。一般論と逆の助言も公式にある | A-30 | https://www.mathworks.com/help/simulink/ug/choose-a-solver.html | 2026-12-16 | 要旨 |
| 6-07 | 【不連続をまたぐ高次法】 Wolfram のチュートリアル: 不連続があると「solvers may get poor quality solutions or, in some cases, may not be able to find solutions at all」。許容誤差を満たすために刻みを小さくし、極端に小さくなったところで不正確な近似で不連続を越えることがある。既定の多段法でも同じで、高次 RK では効果がはっきりする例を示す。誤差が「several orders of magnitude」跳ぶ例。不連続を位置づけて片側で止め、反対側で再開するのを勧め、WhenEvent で位置を探す。ページは版が不明で、末尾 10268 字は未読 | A-31 | https://reference.wolfram.com/language/tutorial/NDSolveWhenEvents.html | 2026-12-16 | 要旨（一部） |
| 6-08 | 【不連続】 Julia: 大きな不連続の後は刻みを縮めることがある（`set_proposed_dt!`）。不連続を踏む時刻は `tstops` で指定。許容を変えたら `derivative_discontinuity!` で知らせる。Modelica 仕様は積分を止めてイベントを処理し再開する形を規定（1-06）。仕様は `smooth` を、イベントを避ける効率のために使えとする（1-16） | A-25、A-01、A-04 | https://docs.sciml.ai/DiffEqDocs/stable/features/callback_functions/ | 2026-12-16 | 要旨 |
| 6-09 | 【不連続】 MATLAB の `Events` のページは、不連続の一般の議論も、積分の停止と再開の議論も書かない（バウンドするボールの例で、イベントで積分を止めて新しい初期値で再開する）。Park–Barton: 再初期化の後にイベントが誤って再起動する現象に名前が付いている（1-36） | A-29、A-66 | https://www.mathworks.com/help/matlab/math/ode-event-location.html | 2026-12-16 | 要旨 |
| 6-10 | 【不連続】 Cash–Karp（1990）の要旨は、埋め込みの低次の式で 1 歩を終える前に鋭い前線や不連続を検出して低次の結果を受理する・ステップを中止できる、と書く | A-55 | https://api.crossref.org/works/10.1145/79505.79507 | 2026-12-16 | 書誌のみ（要旨を含む） |
| 6-11 | 【イベントの見逃し】 SciPy・MATLAB・CVODE・IDA はいずれも各ステップの符号変化で零点を探すので、1 ステップに複数回（偶数回）零点があると見逃す。MATLAB は許容誤差を下げるか `MaxStep` を設定する、と書く | A-19、A-29、A-14、A-15 | https://www.mathworks.com/help/matlab/math/ode-event-location.html | 2026-12-16 | 要旨 |
| 6-12 | 【高 index の DAE】 Modelica 仕様 付録 B: Pantelides の算法を適用して index を下げるべきで、機械系は index 2 や 3 になりやすい（1-08）。MATLAB の `ode15s`・`ode23t`・`ode15i` は index 1 を扱い、IDA の初期値計算は index 1 を仮定、Julia の DAE の助言は index 1 の範囲。OpenModelica の既定は `--indexReductionMethod=dynamicStateSelection`（1-25） | A-01、A-26、A-14、A-24、A-09 | https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html | 2026-12-16 | 要旨 |
| 6-13 | 【高 index の DAE】 Mattsson–Söderlind の要旨: 微分して dummy derivative に置き換えた結果は index 1 以下になり、拘束の安定化が要らない。index を縮約せずに積分したときの失敗の現象の記述は、取得した文書に無い | A-51 | https://api.crossref.org/works/10.1137/0914043 | 2026-12-16 | 書誌のみ（要旨を含む） |
| 6-14 | 【BDF の次数】 6 段を超える BDF は零安定でなく、3〜5 次は A 安定でない。CVODE は STALD で次数を下げる。CVODE・IDA・DASSL は 1〜5 次に制限 | A-38、A-15、A-14、A-18 | https://en.wikipedia.org/wiki/Backward_differentiation_formula | 2026-12-16 | 要旨・二次（一部は要旨） |
| 6-15 | 【許容誤差】 CVODE: reltol を 1e-3 より大きくするのは勧めない。丸め単位に近いほど小さくするのも不可。abstol に一般論は無い。実際に欲しい誤差の 0.01 倍に許容を縮める目安。SciPy: atol が `rtol*abs(y)` より大きいと桁数は保証されない | A-16、A-20 | https://sundials.readthedocs.io/en/latest/cvode/Usage/index.html | 2026-12-16 | 要旨 |
| 6-16 | 【低精度で不安定なもの】 Julia: Rosenbrock32 は「prone to instability in the presence of oscillations」。ROS2PR は中程度の stiff で収束が悪く ROS2S を勧める。FBDF の Newton 反復は低い精度で失敗しうる。RosenbrockW6S4OS は固定刻みのみ。「Rodas4 は非線形の放物型 PDE で精度が落ちるので Rodas4P を勧める」 | A-22、A-23 | https://docs.sciml.ai/OrdinaryDiffEq/stable/semiimplicit/Rosenbrock/ | 2026-12-16 | 要旨 |
| 6-17 | 【ツール版の非推奨】 OpenModelica v2.0.0-dev の手引き: 「DASSL is deprecated and will be removed in OpenModelica 2.0.0」、`-s=dassl` は「deprecated, use ida」。v1.27.2 の手引きで非推奨は rungekutta・symSolver・symSolverSsc・qss。理由はこの文書に無い | A-07、A-08、A-10 | https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/simulationflags.html | 2026-12-16 | 要旨 |
| 6-18 | 【Julia の助言】 Rosenbrock と Radau など、方法ごとの推奨の許容誤差の範囲を持つ。Tsit5 を非 stiff の既定に勧め、DP5 より効率が高いことが多い、と書く。非 stiff の問題に「native OrdinaryDiffEq.jl algorithms are vastly more efficient than the other choices」。stiff かどうか分からないときは `AutoTsit5(Rosenbrock23())` | A-22 | https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/ | 2026-12-16 | 要旨 |
| 6-19 | 【DASSL とイベント】 ddassl.f は求根を持たず、`TSTOP` で止められるだけ（取得した範囲）。Modelica ツールが DASSL・IDA でイベントを扱うには、ソルバーの外側で求根を作る（OpenModelica は `-noRootFinding` を持つ）。この外側の作りは取得した文書に無い | A-18、A-08 | https://www.netlib.org/ode/ddassl.f | 2026-12-16 | 要旨（一部） |
| 6-20 | 高 index の DAE を BDF にそのまま渡したときの収束の失敗、陽 Euler の誤差の累積、index 縮約をしないときの「拘束のドリフト」などの現象の理論は、Hairer–Wanner II、Brenan–Campbell–Petzold の本文に当たる必要がある（本文未読） | — | — | 2026-12-16 | 【未確認（記憶）】 |

## 8. 節 G. 特性・アルゴリズムの比較表の材料

下の表は教材の比較表の素材。各欄の根拠は節 3〜7 の事実の番号を付ける。「1 歩のコスト」は、関数評価の回数（f または残差）と、線形・非線形ソルバーの仕事に分けて書く。

| 方法 | 陽・陰 | 次数 | 刻み | stiff 向きか | イベントの扱い | 1 歩のコスト | 根拠 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 陽 Euler | 陽 | 1 | 固定（OpenModelica の `euler`、Dymosim の Euler）。可変刻みの実装も作れるが取得した文書に無い | 向かない | Dymosim の Euler は root finder あり、dense output なし | f 1 回 | 2-01、2-02、3-04、2-20 |
| Heun（陽的台形則） | 陽 | 2 | 固定か可変（埋め込みなら Heun–Euler 2(1)） | 向かない | 実装による | 2 段（f 2 回） | 3-03、2-14 |
| 古典 RK4 | 陽 | 4 | 固定（Rkfix4）。GBODE の `rungekutta` は可変の組もある | 向かない | Rkfix は root finder なし・dense output なし | 4 段（f 4 回） | 3-02、3-09、3-10 |
| RKF45（Fehlberg） | 陽 | 4(5) | 可変 | 向かない | — | 6 段 | 4-08 |
| Cash–Karp | 陽 | 5(4) | 可変 | 向かない | 要旨は不連続の検出を主張 | 6 段 | 4-09、4-10 |
| Dormand–Prince DOPRI5（`ode45`・`RK45`） | 陽 | 5(4) | 可変、dense output は 4 次 | 向かない | SciPy の `events`、MATLAB の `Events`、Dymosim の root finder あり | 7 段・FSAL で 6 回 | 4-03、4-05、4-06 |
| DOP853 | 陽 | 8 | 可変 | 向かない | Dymosim の Dopri853 は dense output・root finder あり | 約 12 回【未確認（記憶）】 | 4-05、2-20、4-14 |
| Bogacki–Shampine（`ode23`） | 陽 | 3(2) | 可変、SciPy RK23 は 3 次の Hermite | 粗い許容では中程度の stiff も（MATLAB の表） | 同上 | 4 段・FSAL で 3 回 | 4-12、2-15 |
| Tsitouras Tsit5 | 陽 | 5(4) | 可変 | 向かない | Julia の callback | 段数は【未確認】 | 4-13 |
| 後退 Euler | 陰 | 1 | 固定・可変 | 向く（L 安定は【未確認（記憶）】） | 実装による | 1 回の非線形方程式（Newton、Jacobian） | 5-01、5-03 |
| 台形則 | 陰 | 2 | 同上 | A 安定、減衰なし | `ode23t` | Newton が要る | 5-02 |
| BDF（DASSL・IDA・CVODE-BDF・`ode15s`・SciPy `BDF`） | 陰（多段） | 1〜5 | 可変（刻み・次数とも） | 向く。3〜5 次は A 安定でない | CVODE・IDA は rootfinding あり。DASSL 本体は無し。OpenModelica は外側に実装 | f 1 回＋Newton（既定 4 反復まで）。Jacobian と行列分解は使い回す | 5-04、5-05、5-08、2-25、6-19 |
| Adams–Moulton（CVODE の `CV_ADAMS`。`ode113` も Adams 系と記憶するが【未確認（記憶）】） | 陰（多段、固定点反復で解く） | 1〜12 | 可変 | 向かない（non-stiff 用） | CVODE は rootfinding あり | f 数回（固定点反復） | 2-19、5-08 |
| Radau IIA（SciPy `Radau`・Dymosim Radau IIa） | 陰（RK） | 5（3 段） | 可変 | 向く | dense output・root finder あり（Dymosim） | 3 段が結合した系の Newton、Jacobian と大きな行列 | 5-12、2-20 |
| SDIRK・ESDIRK（GBODE の既定・Dymosim Esdirk） | 陰（RK） | 3〜5（Dymosim）、GBODE は 1〜12 | 可変 | 向く（L 安定は【未確認（記憶）】） | dense output・root finder あり（Dymosim） | 段ごとの Newton、同じ行列を使い回せる（記憶） | 5-14、5-15 |
| Rosenbrock（`ode23s`・Rodas 系） | 線形陰 | 2〜5（Rodas） | 可変 | 向く（小〜中規模） | 実装による（取得した文書に記述なし） | 段ごとの線形方程式。Jacobian が毎ステップ | 5-17、5-18 |
| LSODA（`LSODAR`） | 陰・陽の自動切り替え | Adams 1〜12、BDF 1〜5 | 可変 | 切り替えで両方 | Dymosim の LSODAR は root finder あり | 切り替え先で変わる | 2-07、2-20 |
| 指数積分 | 陰でも陽でもない（行列関数） | 2 次以上（Wikipedia の項は stiff の次数条件を 6 次まで挙げる） | 可変・固定 | 半線形の stiff | — | 行列指数または Krylov による φ 関数の評価 | 5-20、5-21 |
| IMEX（ARKStep） | 陽・陰の併用 | 表による | 可変 | 一部だけ stiff | — | 陽の部分は f、陰の部分は Newton | 5-16、5-22 |

## 9. 用語の対訳表

| 日本語 | 英語 | 1 行の意味 |
| --- | --- | --- |
| 常微分方程式 | ordinary differential equation（ODE） | 状態の時間微分だけで書いた式 |
| 微分代数方程式 | differential-algebraic equation（DAE） | 微分の式と代数の拘束が混じった式 |
| ハイブリッド DAE | hybrid DAE | 連続の DAE に離散の変数・イベントが加わった系（Modelica の付録 B） |
| 半陽の DAE | semi-explicit DAE | `x'=f(x,y,t)`、`0=g(x,y,t)` の形 |
| 完全陰（残差形）の DAE | fully implicit (residual) DAE | `F(t,y,y')=0` の形 |
| 微分 index | differential index | DAE を ODE にするために拘束を微分する回数の最小値 |
| index 縮約 | index reduction | 式を微分して index を下げる操作 |
| Pantelides の算法 | Pantelides algorithm | 構造だけから、微分すべき式を見つける算法 |
| dummy derivative 法 | dummy derivative method | 微分した式の一部の `der` を代数変数に置き換えて状態を選ぶ方法 |
| 状態選択（静的・動的） | state selection (static / dynamic) | どの変数を積分する状態にするかを決める |
| 平坦化 | flattening | 階層モデルを 1 つの式の集合にする |
| 完全マッチング | perfect matching | 各式に未知数を 1 つずつ割り当てること |
| BLT 変換 | block lower triangular (BLT) | 式の並べ替えで、順に解ける小さなブロックにする |
| 強連結成分 | strongly connected component | 互いに依存して同時に解くしかない式の集まり |
| 代数ループ | algebraic loop | 連立して解く必要がある代数式の循環 |
| tearing | tearing | ループの一部の変数を「切って」反復の次元を減らす方法 |
| 整合な初期値 | consistent initial values | 拘束を満たす初期値 |
| イベント | event | 離散の状態が変わる時刻。積分が一度止まる |
| 状態イベント・時間イベント | state event / time event | 状態の条件で起きる、予定の時刻で起きる |
| ゼロ交差・零点検出 | zero-crossing / root finding | 関数の符号変化を見て、イベントの時刻を求める |
| 局所打ち切り誤差 | local truncation error | 1 歩で生じる誤差 |
| 大域誤差 | global error | 区間の終わりまでの積み上がり |
| 次数 | order | 大域誤差が `h^p` に比例するときの p |
| 一貫性・零安定・収束 | consistency / zero-stability / convergence | 多段法の収束に要る性質（Dahlquist の等価定理） |
| 安定領域 | region of absolute stability | `hλ` が数値解を有界に保つ領域 |
| A 安定 | A-stable | 安定領域が左半平面を含む |
| L 安定 | L-stable | A 安定で `R(∞)=0` |
| A(α) 安定 | A(α)-stable | 角度 α の扇形の領域で安定（高次の BDF） |
| stiff（剛性） | stiff | 陽解法の刻みが精度でなく安定性で制限される状況 |
| 刻み（ステップ幅） | step size | 1 歩で進める時間 |
| 固定刻み・可変刻み | fixed step / variable (adaptive) step | 刻みを変えない・誤差で変える |
| 相対許容誤差・絶対許容誤差 | relative tolerance (rtol) / absolute tolerance (atol) | 局所誤差の物差し `rtol·|y|+atol` |
| 重み付き RMS ノルム | weighted RMS (WRMS) norm | 誤差を許容で割って測る量 |
| 埋め込み対 | embedded pair | 同じ段から次数の違う 2 つの解を作る RK |
| FSAL | first same as last | 最後の段が次の第 1 段になる性質 |
| 局所外挿 | local extrapolation | 高次の解で進める |
| dense output（連続拡張） | dense output / continuous extension | 刻みの内部の値を補間で出す |
| 1 段法・多段法 | one-step / multistep method | 直前だけを使う・過去の複数を使う |
| 可変次数 | variable order | ステップごとに次数を変える |
| ルンゲ＝クッタ法 | Runge–Kutta method | 区間内の傾きを複数回測って合わせる |
| Butcher 表 | Butcher tableau | RK の係数表 |
| 後退微分公式 | backward differentiation formula（BDF） | stiff 向きの陰的な多段法 |
| Adams 法 | Adams method（Bashforth / Moulton） | non-stiff 向きの多段法 |
| 陰的 RK | implicit Runge–Kutta | 1 歩で連立方程式を解く RK |
| 対角陰的 RK | diagonally implicit RK（DIRK / SDIRK / ESDIRK） | 段ごとに順に解ける陰的 RK |
| Rosenbrock 法 | Rosenbrock (Rosenbrock–Wanner) method | Jacobian を使う線形方程式を段ごとに解く方法 |
| 指数積分 | exponential integrator | 線形部分を行列指数で厳密に扱う |
| IMEX | implicit-explicit | 陽と陰を部分ごとに使い分ける |
| Newton 法・修正 Newton 法 | Newton / modified Newton | Jacobian を使い回す Newton 法 |
| Jacobian（ヤコビ行列） | Jacobian | `∂f/∂y` |
| 色分け差分 | colored finite differences | 疎な Jacobian を少ない評価で差分近似する |
| 疎 LU（KLU） | sparse LU (KLU) | 疎行列の直接法 |
| Krylov 法（GMRES） | Krylov method (GMRES) | 行列を作らず積だけで解く反復法 |
| 質量行列 | mass matrix | `M ẏ=f(t,y)` の `M` |
| 打ち切りと丸め | truncation and round-off error | 方法の誤差と、有限桁による誤差 |

## 10. この教材で、手元や CI で確かめられそうな実験の案（実行していない）

環境: OpenModelica 1.27.2・MSL 4.1.0（`dassl` が既定。`-s=euler`・`rungekutta`・`ida`・`cvode`・`gbode` の切り替えと、`-lv LOG_STATS` で積分器の統計）、Python（`requirements-fmi.txt` に `numpy==2.5.4` があり、`scipy` は `requirements*.txt` に**無い**。numpy だけで書く）、Rumoca、C の熱 FMU。

| 案 | 内容 | 使う道具 | 確かめること |
| --- | --- | --- | --- |
| E1 | RC（05 章）で Euler・Heun・RK4・DOPRI5 の誤差を刻み別に測り、傾き（次数）を出す | Python（numpy） | 1・2・4・5 次。05 章の表の拡張 |
| E2 | Butcher 表の検算: 各行の和 = `c`、重みの和 = 1、次数条件（1〜4 次）を数値で確かめる。DOPRI5 の係数（4-04）を検算する | Python | 係数の写し間違いの検出 |
| E3 | 試験方程式で各方法の安定領域（`|R(z)|≤1`）を複素平面で描く。Euler・RK4・DOPRI5・後退 Euler・台形・BDF2 | Python | 陽的 RK は有限領域、A 安定の違い |
| E4 | `der(x)=-1000*x` を陽・陰で解く（05 章を RK4・DOPRI5・後退 Euler・BDF2 に拡張）。固定刻みの限界を表にする | Python | stiff の見分け方と刻みの限界 |
| E5 | Robertson か Van der Pol（μ 大）を、numpy 自作の後退 Euler（Newton と有限差分 Jacobian）と DOPRI5 で解き、ステップ数を比べる | Python | stiff な系で陽解法が刻みを縮め続けること |
| E6 | 同じ RC・熱容量・ばね質点の Modelica モデルを `-s=euler`・`rungekutta`・`dassl`・`ida`・`cvode`・`gbode`（`-gbm` を変える）で実行し、解析解との最大誤差とステップ数（`LOG_STATS`）を表にする | OpenModelica 1.27.2 | 積分法による差、05 章の「記録済み」の値との比較 |
| E7 | `-tolerance` を 1e-3〜1e-9 で変え、誤差とステップ数・関数評価数の関係を測る | OpenModelica | 許容誤差は局所誤差の物差しで、大域誤差の保証でない |
| E8 | バウンドするボール・サーモスタットで、イベントの数、`-noRootFinding` の有無、`-s=euler`（イベントの扱い）の差を比べる | OpenModelica | ゼロ交差の検出と積分の再開 |
| E9 | 振り子（index 3 の拘束）を `--indexReductionMethod=none`・`dummyDerivatives`・`dynamicStateSelection` で変換し、`checkModel` と `simulate` の成否と、ログの index 縮約の記述を読む | OpenModelica | Pantelides、dummy derivative、状態選択 |
| E10 | 代数ループのあるモデル（非線形抵抗を含む RC）で `--tearingMethod`・`-nls`・`-ls` を変え、ループの大きさと反復回数を `LOG_NLS` などで見る | OpenModelica | BLT・tearing・非線形ソルバー |
| E11 | `--daeMode` のモデルを IDA で実行し、`-s=cvode`（既定の ODE 形）と結果を比べる | OpenModelica | 残差形 DAE と ODE 形の違い |
| E12 | 熱 FMU の co-simulation（25 章）で、FMU の内部の刻みと通信刻みを分けて誤差を測り、固定刻みの Euler の限界を見る | C の熱 FMU・Python | 固定刻みの外側の安定条件 |
| E13 | Rumoca の `sim` の積分法・刻みの扱い（27 章の【未確認】）を、ソースの調査と合わせて確かめる（担当 B・C の範囲） | Rumoca | 出力の間隔と積分の刻みの区別 |
| E14 | numpy だけで DOPRI5（FSAL・dense output 付き）と、イベント検出（符号変化と二分法）を書き、ステップを縮めない場合・縮める場合の誤差を見る | Python | 不連続をまたぐ高次法の挙動 |

## 11. 【未確認】の一覧と、所有者の判断が要りそうな点

### 【未確認】

1. 教科書（HNW I・II、Ascher–Petzold、Brenan 他、Cellier–Kofman、Butcher）の本文。書誌だけ確認。
2. 原論文（Dormand–Prince 1980、Prince–Dormand 1981、Fehlberg 1969、Bogacki–Shampine 1989、Cash–Karp 1990、Tsitouras 2011、Dahlquist 1963、Pantelides 1988 ほか）の本文。書誌と、あれば要旨だけ。
3. PDF 3 本（Otter–Elmqvist 2017、Mattsson 他 2000、テアリングの概説）の本文。
4. DOP853 の原典・段数・dense output の次数、Tsit5 の段数と FSAL、Cash–Karp が FSAL かどうか。
5. RKF45 のどちらの解で進むかの資料間の違い。
6. Radau IIA・後退 Euler・ESDIRK の L 安定性の一次確認（Lobatto IIIC だけは Wikipedia の一覧に記述あり）。
7. Pantelides の算法の具体的な手順、BLT と Tarjan・Hopcroft–Karp の関係、Modelica ツールの実装。
8. BDF の収束理論と DAE の index（BDF が index 1・Hessenberg 2・3 で収束する、という記憶）。
9. PI 刻み制御の式（Söderlind 2006 の中身）。
10. Kværnø 2004 の DOI。
11. Dymosim の Cerk の係数表の出どころ、Dymosim のページが Dassault の公式のミラーかどうか（ホストは第三者名のドメイン）。
12. ddassl.f の index への言及の有無（取得した範囲は先頭 100000 字）。
13. OpenModelica の `auto` と DASSL の非推奨化が入った版（1.27.2 のソースは dassl 既定、「latest」は v2.0.0-dev）。05 章の【未確認】の一部が、版の境（1.27.2 と 2.0.0-dev の間）として絞れたが、どの版からかは未確認（S119 の照合で、「latest」の `-s` の記述は `auto (default)`、`dassl - deprecated, use ida`、本文は「DASSL was the solver that auto chose for most models up to version 1.27」と確かめた。1.27.2 の `-s` は `dassl (default)`）。
14. 仕様 3.6 の StateSelect の定義本文（4.8.7.1）、`experiment` の `Tolerance` を使った solver ごとの扱い（ページの後半は未読）。
15. SciPy・MATLAB・Julia・Wolfram の文書の版（ページに版が出ていない）。Julia は Documenter 1.17.0、2026-06-24 構築、Julia 1.12.6、OrdinaryDiffEq v7 との記述あり。

### 所有者の判断が要りそうな点

1. 「推奨されない」の書き方: 公式が一語で「推奨しない」と書く例が少ないので、本文は「公式の助言」「教科書の一般論」「導けるが一次なし」を分けて書く方針でよいか。
2. OpenModelica の既定の記述を、1.27.2 に固定して書くか、「latest」（auto、DASSL 非推奨）にも触れるか。
3. Wikipedia を二次の根拠としてどこまで使うか（Butcher の障壁、Dahlquist の障壁、Dormand–Prince の係数など）。教科書の本文に当たれないので、実験（E2）で係数を検算する案を採るか。
4. numpy だけで陰解法（Newton、線形ソルバー）を自作する範囲。`scipy` を依存に足すか、numpy 自作に留めるか。
5. Dymosim（Dymola）のページを根拠にして良いか（出どころの確認）。
6. 教科書の購入・閲覧の可否。本文を読めなければ、教材は「書誌だけ確認」の注意を残す。

## 12. 網羅性の点検（所有者の列挙にも、上の節にも無い話題）

担当の範囲で、スペシャリストに必要と思われる話題:

- 刻み制御の理論（PI 制御、刻みの安全係数、初期刻みの決め方）。節 B に事実を少しだけ足した。
- 精度と費用の関係（work–precision 図、関数評価の回数の数え方、`LOG_STATS`）。
- 丸め誤差と、許容誤差を厳しくしすぎたときの限界、浮動小数点の扱い（01 章との接続）。
- 線形安定性を超える非線形の安定性（B 安定、代数安定、AN 安定）。
- 次数低下（order reduction）、stiffly accurate、構造保存の積分（シンプレクティック）。ばね質点のエネルギーの数値減衰（08 章）に対応する。
- 剛性の検出と、stiff 検出つきの自動切り替え（LSODA、Simulink の stiffness check、Julia の `AutoTsit5`）。
- Jacobian の取り扱い（解析、自動微分、差分、色分け、疎パターン、Jacobian の使い回しの方針）。
- 質量行列つきの形 `M ẏ=f`、ODE と DAE の変換の可否。
- 初期化の算法（整合な初期値の計算、IDACalcIC、ホモトピー法）と、非線形ソルバー（Newton の収束、ホモトピー、KINSOL）。
- DAE 特有の話題: index の種類（微分、摂動、tractability）、Σ 法、拘束のドリフトと安定化（Baumgarte）、dummy derivative の動的な選び直し。
- 不連続の扱い: 時間イベントと状態イベント、`smooth` の意味、チャタリング（Zeno）、スライディングモード（Filippov）、イベントの同時発生、再初期化。
- 多段法の起動（開始値の作り方）、再開時の履歴の扱い、次数の下げ方。
- 実時間・固定刻み向けの手法（インライン積分、ステップ分割、Modelica の `inline` 積分）。Elmqvist–Otter–Cellier の 1995 年の論文を未取得。
- 並列・マルチレート・co-simulation の数学（25 章と 34 章の接続）。本調査は担当 B・C と範囲が重なるので、名前だけ挙げる。
- 高次の問題: 振動系（シンプレクティック、位相誤差）、DAE の高 index の数値解法（直接 collocation、Radau 5 の DAE への拡張）。
- 感度解析（CVODES・IDAS）、最適化・同定との接続（19・30 章付近）。
- 検証の方法論: 厳密解のあるテスト問題（試験方程式、Robertson、Van der Pol、Brusselator）、収束の次数の測り方、DETEST の位置づけ。
- 非ホロノミックな拘束や、確率微分方程式（SDE）など、ODE・DAE の外側。範囲外として明記する。
- ソルバー選択のフローチャート（stiff か、イベントはあるか、index は、規模は、精度は）。教材の終盤に置く価値がある。

## 13. 出典の台帳

`sources-solvers-2026-12-16-A-theory.json` に 100 件弱（取得できなかったものを含む）を載せた。`id` は `A-NN` の形で、本文の「出典」の欄と対応する。
