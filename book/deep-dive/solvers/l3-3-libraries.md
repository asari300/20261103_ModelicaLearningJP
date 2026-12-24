# L3-3 ライブラリのソルバー（SUNDIALS・SciPy・Julia・Fortran）

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-4 多段法](l2-4-multistep.md)、[L2-2 Dormand–Prince 5(4) と埋め込み対](l2-2-dormand-prince.md)、[L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)
- 読む時間: 約 35 分
- ここで分かること:
  - SUNDIALS（CVODE・IDA・ARKODE）、SciPy の `solve_ivp`、Julia の OrdinaryDiffEq、古典の Fortran が挙げる方法と、公式の選び方の助言
  - 古典の Fortran のコードが、いまのツールの中にどう入っているか（系譜）
  - ライブラリの名前と、この教材の自作の実装の対応。対応しない部分

## 先に断ること

このページの表は、公式文書とソースの記述です。SciPy と Julia はこの教材の依存に入れていないので、ライブラリは実行していません（未実行）。Fortran のコードも、組み立てていません。実行した数字は 2 種類だけで、どちらも既存のものです。1 つは手元の OpenModelica 1.27.2 に入っている CVODE と IDA の結果（[L3-1](l3-1-openmodelica-solvers.md)）、もう 1 つは標準ライブラリだけで書いたこの教材の実装の結果（L2 の各ページ）です。

文書は `curl -sL` で本文を取得して、表の語句を確かめました。SciPy の記述は main のソースで、版を固定していません（調査時の最新は 1.18.1 [470]）。優劣は書きません。

## SUNDIALS

版は 7.9.0 で、BSD 3-Clause です [374]。CVODE・IDA・ARKODE は同じ部品（ベクトル・行列・線形ソルバー）を共有する一族です [468]。

| 名前 | 対象 | 方法（公式の説明） | 公式の助言 | 出典 |
| --- | --- | --- | --- | --- |
| CVODE | ODE | Adams–Moulton 1〜12 次（非剛性）、BDF 1〜5 次（剛性、固定先頭係数）。VODE と VODPK を C にまとめた | 非剛性に Adams と固定点反復、剛性に BDF と Newton 反復。`reltol` を 1e-3 より大きくするのは勧めない | [359]（本文）・[361]（本文）・[367]（本文） |
| IDA | DAE | BDF 1〜5 次、固定先頭係数。DASPK に基づき C で書き直した。Newton と直接法、または Inexact Newton と Krylov を選ぶ | 初期値の整合を計算する関数は、index 1 の系が対象 | [360]（本文）・[468]（本文） |
| ARKODE | ODE | ARKStep（陽・陰を組む加法的 RK）、ERKStep、SPRKStep、MRIStep。内蔵の表は陽が 2〜9 次、陰が 2〜5 次、ImEx が 2〜5 次 | 記述なし | [469]（本文） |

Krylov 法のなかで GMRES を「best overall choice」とし、ただし収束しなければ比べるよう勧めます [367]。

## SciPy の `solve_ivp`

`method` は 6 つで、既定は `RK45`、許容誤差の既定は `rtol` が 1e-3、`atol` が 1e-6 です [309]。

| 名前 | 公式の説明 | 出典 |
| --- | --- | --- |
| RK45（既定） | 陽的 Runge–Kutta 5(4) 次。誤差は 4 次で見積もり、歩は 5 次で進める（局所外挿） | [309]（本文） |
| RK23 | 陽的 Runge–Kutta 3(2) 次 | [309]（本文） |
| DOP853 | 陽的 Runge–Kutta 8 次。Fortran の DOP853 の Python 実装。高精度に勧める | [309]（本文） |
| Radau | 陰的 Runge–Kutta、Radau IIA 族の 5 次。誤差は 3 次の埋め込み式 | [309]（本文） |
| BDF | 陰的・多段、可変次数 1〜5。NDF 修正と準定数刻み | [309]（本文） |
| LSODA | Adams と BDF を剛性の検出で自動に切り替える。ODEPACK の Fortran のラッパー | [309]（本文） |

助言は、陽的 RK は非剛性、陰的（Radau・BDF）は剛性。迷ったらまず RK45 を試し、反復が異様に多い・発散・失敗するなら剛い可能性が高く、Radau か BDF にします。LSODA は万能の候補だが、古い Fortran のラッパーなので扱いにくいかもしれない、とも書きます [309]。

## Julia の OrdinaryDiffEq

文書は DifferentialEquations.jl v8（OrdinaryDiffEq v7）の版です（ページの生成日 2026-06-24）[471]。許容誤差の既定は `abstol` 1e-6、`reltol` 1e-3（決定論的な方程式）です [472]。

| 名前 | 公式の説明 | 助言の場面 | 出典 |
| --- | --- | --- | --- |
| Tsit5 | 陽的 Runge–Kutta 5/4（Tsitouras） | 非剛性の多くで推奨。1e-3〜1e-8 | [471]（本文） |
| Vern9 | 陽的 Runge–Kutta 9/8 | 高精度の非剛性（BigFloat、1e-12 未満） | [471]（本文） |
| Rosenbrock23 | 2/3 次、L 安定の Rosenbrock-W | 許容誤差が緩い剛い系（>1e-2?）。小さな系 | [471]（本文） |
| TRBDF2 | 2 次、A-B-L-S 安定の ESDIRK | 許容誤差が緩い剛い系。大きな系 | [471]（本文） |
| Rodas5P | 5 次、A 安定の Rosenbrock | 中程度の許容誤差（>1e-8?）の剛い系 | [471]（本文） |
| radau | 文書は「low tolerances (<1e-9)」で勧める。RadauIIA は A-B-L 安定の完全陰的 RK | 低い許容誤差（Float64） | [471]（本文） |
| QNDF・FBDF | NDF 法（ode15s に似る）、固定先頭係数の BDF（ode15i・CVODE_BDF に似る） | 最も大きな系・`f` が重いとき | [471]（本文） |
| IDA・DFBDF | ode15i の置き換え | DAE。ただし多くは Rodas5P が DAE を扱え、効率がよい | [471]（本文） |
| AutoTsit5(Rosenbrock23()) | 剛性を検出して切り替える | 剛性が分からないとき。「default tolerances」の良い選択 | [471]（本文） |

同じ文書は、`lsoda` と `CVODE_BDF`（別の拡張）も、大きな系の候補に挙げます [471]。`dopri5`・`dop853`・`radau`・`seulex`・`rodas` は、Hairer・Wanner の Fortran を呼ぶ別パッケージ（ODEInterfaceDiffEq）にあります [471]。

## 古典の Fortran

| 名前 | 公式の説明 | 出典 |
| --- | --- | --- |
| DDASSL | `G(T,Y,YPRIME) = 0` を解く。BDF 1〜5 次。作者は Petzold（LLNL）。先頭に、DDASPK への移行を勧める注記 | [311]（本文） |
| DASPK・DASKR | BDF に直接法と前処理つき Krylov 法。DASKR は根探索つき。netlib は DASSL と DASPK を「superseded by daskr.tgz」と注記 | [474]（本文） |
| LSODE と ODEPACK | 9 つのソルバー（LSODE と LSODES・LSODA・LSODAR など 8 つ）。非剛性は Adams、剛性は BDF（LSODE）。public domain | [473]（本文） |
| RADAU5・DOPRI5・DOP853・RODAS・SEULEX | Hairer・Wanner のコード。原本のページは取得できず（403。回避しない） | [476]（未取得） |

RADAU5 などの原本は読めていないので、二次の記述だけを引きます。SciPy は DOP853 を原本の Python 実装と書き [309]、Julia の文書は `dopri5`・`dop853`・`radau`・`seulex`・`rodas` を Hairer・Wanner の Fortran と書きます [471]。次数や刻み制御の細部は【未確認】です。

## いまのツールの中のコード

| 源 | いまのツール | 出典 |
| --- | --- | --- |
| VODE・VODPK | SUNDIALS の CVODE | [367]（本文） |
| DASPK | SUNDIALS の IDA | [468]（本文） |
| DASPK2.0 を C に変換したもの | OpenModelica の `dassl`（手引きの記述。1.27.2 のソースは DDASKR を呼ぶ [362]。`dassl.c` の 125 行で宣言、647 行ごろで呼ぶ。実体は DASKR を C にした `Cdaskr` [934]） | [323]（本文）・[362]（本文）・[934]（本文） |
| ODEPACK の LSODA | SciPy の `LSODA`。Julia では `lsoda`（LSODA.jl の拡張） | [309]（本文）・[471]（本文） |
| Hairer の DOP853 | SciPy の `DOP853`（Python 実装） | [309]（本文） |
| Hairer の Radau5・Rodas・Dopri5 | Assimulo が「使える」と書く | [475]（本文） |
| SUNDIALS の CVODES | Wolfram System Modeler の `CVODES`（SUNDIALS へのリンクあり、[L3-2](l3-2-other-tools.md)） | [461]（本文） |

OpenModelica の `dassl` が呼ぶ DDASKR は、3rdParty の `Cdaskr`（DASKR の 2011 年 6 月 8 日版を、最初は f2c で C にし、f2c への依存を除いたもの）です [934]、[935]。DASKR の README は DASKR を DASPK の変種で、DASPK の機能に根探索を足したものと書き、DASSL との違いに、Krylov 法の選択、整合な初期値の計算、代数成分を誤差制御から外す選択を挙げます [934]。`ddaskr.c` は、引数の説明を「DDASPK の前置き」に回しています（3833・3868 行ほか）。手引きの「DASPK2.0」がこの DASKR の元の版を指すかは、これらの文書に書かれておらず【未確認】です。

手元の omc 1.27.2（apt の `libomcsimulation`）が読み込む SUNDIALS は、共有ライブラリの版が CVODE・IDA・KINSOL 5.4.0、ARKODE・IDAS 4.4.0 で、SUNDIALS 5.4.0 の組です（`data/unknowns-2026-12/omc_libs.csv`、2026-12-23）。上の引用の文書は v7.9.0 なので、細部は版の差に注意します。FMU の中の版は L3-5 にあります。

## 手元の SUNDIALS（既存の実行結果）

L3-1 の実行（手元の omc 1.27.2、許容誤差 1e-6、出力 500 区間）から、`dassl` と、SUNDIALS の `ida`・`cvode` を並べます。Stiff2 は固有値 -1 と -1000 の線形系です。

| 方法 | 歩数 | f 評価 | 最大誤差 |
| --- | --- | --- | --- |
| dassl | 160 | 202 | 1.899e-06 |
| ida | 161 | 202 | 1.899e-06 |
| cvode | 581 | 607 | 5.523e-07 |

`dassl` と `ida` は同じ BDF 法で、数字もほぼ同じです。`cvode` の歩数は出力の区間数に追随しました（RC で 50・500・5000 区間が 89・507・5004 歩）。理由は、`cvode` が出力の区間ごとに終点を決めて呼ばれるためと読めます（L3-1）。

## この教材の実装との対応

SciPy・Julia・SUNDIALS を動かさずに、同じ名前の方法をこの教材の自作で確かめた範囲です。実装は [`src/Python/solvers/`](../../../src/Python/solvers/rk.py)（標準ライブラリだけ）にあります。

| ライブラリの名前 | この教材の実装 | 同じ点・違う点 | 実験のページ |
| --- | --- | --- | --- |
| `RK45`（SciPy）、Dopri5 | `adaptive.py` の `integrate`、`rk.py` の `DOPRI5` | 係数と刻みの規則を SciPy に合わせた（最初の刻み `h0` は呼び出し側が与える。L2-2）。許容誤差 1e-3・1e-6・1e-9 で `f` の評価は 121・397・1477 回。SciPy 自体は未実行 | [L2-2](l2-2-dormand-prince.md) |
| `BDF`（SciPy）、CVODE・IDA・DASSL の BDF | `multistep.py` の `bdf_run` | 固定刻み・固定次数の BDF1〜6。A(α) は BDF3 で 86.03 度、BDF6 で 17.84 度。次数と刻みの自動選択はなし | [L2-4](l2-4-multistep.md) |
| Adams（CVODE・LSODA の非剛性側） | `multistep.py` の `adams` | Adams–Bashforth と Adams–Moulton の重み。実軸の安定限界を計算した | [L2-4](l2-4-multistep.md) |
| 陰的な方法（`Radau`、`BDF` の Newton 反復） | `implicit.py` の `implicit_run` | 後退 Euler と BDF2 の固定刻み、Newton 法と差分のヤコビアン。Radau IIA は未実装 | [L2-5](l2-5-implicit-newton.md) |
| 陽的な RK（`RK23`・Simulink の ode2〜ode4 など） | `rk.py` の `EULER`・`HEUN`・`RK4`（ode1・ode2・ode4 に当たる。`RK23` と ode3 の Bogacki–Shampine は未実装） | Butcher 表と次数の検算。可変刻みは Dormand–Prince だけ | [L2-1](l2-1-runge-kutta-butcher.md) |

対応は名前と方法の系統までで、同じ入力から同じ数字が出るかは確かめていません。

## 数値例（この教材で実行したもの）

新しい実験はありません。上の 2 つの表の数字は、既存の実行結果（`data/solver-om/methods.csv`、`data/solvers/adaptive_tolerance.csv`、`data/solvers/bdf_stability.csv`）を引いたものです。ライブラリの記述は公式文書で、SciPy・Julia・Fortran のコードは未実行です。

```bash
python3 -m unittest tests/test_solver_tools_libraries.py   # 表の行と出典の対応、引いた数字の一致（通信しない）
```

## よくある誤り

- 「SciPy の `BDF` と CVODE の BDF は同じ」: どちらも BDF 1〜5 次ですが、SciPy は NDF 修正と準定数刻み [309]、CVODE は固定先頭係数 [359] で、実装が違います。
- 「DASSL は今も標準」: netlib は DASKR に置き換えられたと注記し [474]、DDASSL の先頭も DDASPK を勧めます [311]。OpenModelica latest の DASSL 非推奨は L2-7。
- 「ライブラリの既定の許容誤差は共通」: SciPy は `rtol` 1e-3・`atol` 1e-6、Julia も同じ値ですが [472]、Modelon は 1e-4（L3-2）です。

## もっと深く

- 前のページ: [L3-2 ほかのツールのソルバー](l3-2-other-tools.md)、[L3-4 Rumoca のソルバー](l3-4-rumoca-solvers.md)
- 方法の中身: [L2-4 多段法](l2-4-multistep.md)、[L2-5 陰解法の中身](l2-5-implicit-newton.md)
- FMU の中の SUNDIALS: [L3-5 FMU Co-Simulation に同梱するソルバー](l3-5-fmu-embedded-solvers.md)
- 借りる側: [L3-9 外部のソルバーを借りる](l3-9-borrowing-solvers.md)

## 出典

- 確認日: 2026-12-17（[374] は 2026-12-16）。ライブラリは実行していない。手元の omc の数字は L3-1 の既存の結果（2026-12-16）。
- [359] [SUNDIALS v7.9.0: CVODE Mathematics（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Mathematics.rst)（確認日 2026-12-17。Adams–Moulton 1〜12 次、BDF 1〜5 次。本文を再取得）。
- [360] [SUNDIALS v7.9.0: IDA Mathematics（`Mathematics.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst)（確認日 2026-12-17。BDF 1〜5 次、index 1 の初期値の計算。本文を再取得）。
- [361] [SUNDIALS v7.9.0: CVODE Usage（`Usage/index.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Usage/index.rst)（確認日 2026-12-17。`lmm`・反復の助言、`reltol`。本文を再取得）。
- [367] [SUNDIALS v7.9.0: CVODE Introduction（`Introduction.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Introduction.rst)（確認日 2026-12-17。VODE・VODPK の統合、GMRES の推奨。本文を再取得）。
- [362] [OpenModelica v1.27.2: `dassl.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c)（確認日 2026-12-17。`DDASKR` の呼び出し。本文を取得）。
- [468] [SUNDIALS v7.9.0: IDA Introduction（`Introduction.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Introduction.rst)（確認日 2026-12-17。DASPK に基づく、C で書いた。本文を取得）。
- [469] [SUNDIALS v7.9.0: ARKODE Introduction（`Introduction.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/arkode/guide/source/Introduction.rst)（確認日 2026-12-17。4 つの時間積分モジュール、内蔵の表の次数。本文を取得）。
- [374] [SUNDIALS v7.9.0: `LICENSE`](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/LICENSE)（確認日 2026-12-16。BSD 3-Clause。本文を取得）。
- [309] [SciPy: `ivp.py`（`solve_ivp`、main）](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py)（確認日 2026-12-17。`method` の 6 つ、既定、助言。本文を再取得）。
- [470] [PyPI: scipy の JSON](https://pypi.org/pypi/scipy/json)（確認日 2026-12-17。最新の版が 1.18.1。本文を取得）。
- [471] [DifferentialEquations.jl: ODE Solvers](https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/)（確認日 2026-12-17。推奨の方法、v8 / OrdinaryDiffEq v7。本文を取得。ページの生成日 2026-06-24）。
- [472] [DifferentialEquations.jl: Common Solver Options](https://docs.sciml.ai/DiffEqDocs/stable/basics/common_solver_opts/)（確認日 2026-12-17。`abstol` 1e-6・`reltol` 1e-3。本文を取得）。
- [473] [LLNL: ODEPACK](https://computing.llnl.gov/projects/odepack)（確認日 2026-12-17。9 つのソルバー、public domain。本文を取得）。
- [311] [netlib: `ddassl.f`](https://www.netlib.org/ode/ddassl.f)（確認日 2026-12-17。DDASSL の目的と DDASPK への注記。本文を再取得）。
- [474] [netlib: `ode/` の目録](https://www.netlib.org/ode/)（確認日 2026-12-17。daskr・daspk の説明と「superseded by daskr.tgz」。本文を取得）。
- [475] [Assimulo の README](https://raw.githubusercontent.com/modelon-community/Assimulo/master/README.md)（確認日 2026-12-17。Hairer の Radau5・Rodas・Dopri5 が使えると書く。本文を取得）。
- [476] [Hairer のソフトのページ（unige.ch）](https://www.unige.ch/~hairer/software.html)（確認日 2026-12-17。HTTP 403 で取得できず。回避しない）。
- [323] [OpenModelica 利用者の手引き 1.27: Solving Modelica Models](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html)（確認日 2026-12-17。DASSL の説明。本文を取得）。
- [461] [Wolfram System Modeler: Experiment Settings](https://reference.wolfram.com/system-modeler/UserGuide/ExperimentSettings.html)（確認日 2026-12-17。CVODES から SUNDIALS へのリンク。本文を取得。版は不明）。
- 【未確認】RADAU5・DOPRI5・RODAS・SEULEX の原本の記述。SciPy の特定の版（main のソースを読んだ）。Julia のコードの実行結果（未実行）。LSODA・LSODAR の ODEPACK の原文の説明（目録の名前だけ）。
- [934] [OMCompiler-3rdParty: `Cdaskr/README`（DASKR のもとの README）](https://raw.githubusercontent.com/OpenModelica/OMCompiler-3rdParty/dfc66f9ee9ab081c79a33bcb208e3b307f48f16f/Cdaskr/README)（確認日 2026-12-23。OpenModelica v1.27.2 が固定する 3rdParty のコミット。「DASKR is a variant of the DASPK package」「In addition to all the capabilities of DASPK, DASKR includes the ability to find the roots」、DASSL との違い。`solver/ddaskr.c` の「REFER TO DDASPK」の行。本文を取得）。
- [935] [OMCompiler-3rdParty: `Cdaskr/README.md`](https://raw.githubusercontent.com/OpenModelica/OMCompiler-3rdParty/dfc66f9ee9ab081c79a33bcb208e3b307f48f16f/Cdaskr/README.md)（確認日 2026-12-23。「Translation of the DASKR Package to ANSI C」「Initially started with a translation by f2c」。本文を取得）。
