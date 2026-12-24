# L2-8 特性・アルゴリズム・実装の比較表

- 段: L2（アルゴリズムの中身）
- 前提: [L2-1](l2-1-runge-kutta-butcher.md) から [L2-7](l2-7-not-recommended.md) のうち、読み返したいもの。表の「読むページ」から戻れます
- 読む時間: 約 35 分（表を引く使い方）
- ここで分かること:
  - 10 の方法を、陽・陰、段、次数、安定領域、1 刻みの費用、剛い系・DAE・イベントとの相性で 1 枚に並べた表と、各行の根拠のページと出典の番号
  - 同じ方法が、OpenModelica・Rumoca・FMU・ほかのツール・ライブラリで、どの名前で現れるか
  - RC・剛い系・イベントのあるモデルを方法ごとに解いた既存の数字を 1 か所に集めた表。条件が違うので、順位はつけない

## このページの使い方

このページは、L2-1〜L2-7 と L3-1〜L3-5 の記述と数字を、方法を行にして並べ直したものです。新しい主張はありません。Radau IIA・Rosenbrock の行は L2-11 の実行で、`gbode` の名前は 1.27.2 のソースと手元の実行 [926] で埋めました。表の最後の列に、根拠の区分を書きました。「実」はこの教材で動かした実験・計算（手元）、「公」は公式の文書の記述、「未」はこの教材で実装も実行もしていない方法で、出典の記述だけを引いたものです。「未」の行は、動かして確かめたものではありません。確かめていないことは【未確認】、動かしていない項目は「測定なし」「未扱い」と書きます。優劣は断定しません。

## 特性表 1: 形と安定領域

| 方法 | 陽・陰 | 段・多段 | 次数 | 刻み | 負の実軸の限界 | A 安定・L 安定 | 区分 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 前進 Euler | 陽 | 1 段 | 1 | 固定（自作） | 2.0000 | A 安定でない | 実 |
| RK4 | 陽 | 4 段 | 4 | 固定（自作） | 2.7853（虚軸 2.8284） | A 安定でない | 実 |
| Dormand–Prince 5(4) | 陽 | 7 段（評価は 6 回、FSAL）[317] | 5（埋め込みは 4） | 可変 | 3.3066（虚軸 0.9972） | A 安定でない | 実・公 |
| 後退 Euler | 陰 | 1 段 | 1 | 固定（自作） | 限界なし | A 安定、L 安定 | 実 |
| 台形則 | 陰 | 2 段 | 2 | 固定（自作） | 限界なし | A 安定、L 安定でない | 実 |
| BDF 1〜6 | 陰 | 多段 | k | 可変次数・可変刻み（DASSL・CVODE）。自作は固定 | 限界なし（k = 1、2） | 1・2 次は A 安定。3〜6 次は A(α) で、角は 86.03 度から 17.84 度。7 次は零安定でない [363] | 実・公 |
| Adams（AB・AM） | AB は陽、AM は陰 | 多段 | 1〜4（CVODE は 1〜12） | CVODE は可変 | AB1〜4 は -2.0000、-1.0000、-0.5455、-0.3000。AM3 は -6.0000、AM4 は -3.0000 | AM1・AM2 は後退 Euler・台形則と同じ | 実・公 |
| Radau IIA | 陰 | 陰的 RK（自作は 2・3 段、L2-11） | 3・5（SciPy は 5 [309]） | 固定（自作）、可変（SciPy） | 限界なし | A・B・L 安定（Julia の文書）[471]。自作は R(-1e6) がほぼ 0（L2-11） | 実・公 |
| Rosenbrock の類 | 線形陰的（Newton 反復なし。L2-11） | 自作は ROS2 の 2 段 | 2（ROS2）。Julia は 2/3 次、5 次（Rosenbrock23・Rodas5P） | 固定（自作）、可変（MapleSim [464]・Simulink [466]） | 限界なし（ROS2 は虚軸でも R の絶対値が 1 以下） | ROS2 は L 安定（R(-1e6) = 8.3e-7、L2-11）。Julia は Rosenbrock23 を L 安定、Rodas5P を A 安定と書く [471] | 実・公 |
| DASSL・IDA | 陰 | 多段 | 1〜5 | 可変次数・可変刻み | BDF に同じ | BDF に同じ | 実・公 |

陽的な Euler・RK4・Dormand–Prince は、次数を上げても、負の実軸の限界が 2.0000、2.7853、3.3066 にとどまります。陽的 RK の安定関数は多項式で、左半平面の全体は覆えず、A 安定にはなれません [328]。限界の値は段数と係数の選び方で決まり、この 3 つでは 2〜3.3 の範囲でした。陰的な後退 Euler と台形則は、倍率が左半平面の全体で 1 以下の A 安定です。`z` が -1000 のときの倍率は、後退 Euler が 0.000999 で L 安定、台形則が 0.996 で、速い成分がほとんど消えません。BDF は 1・2 次が A 安定で、3〜6 次は A(α) 安定です [363]。AB 法の実軸の限界は、次数を上げると 2.0000 から 0.3000 に縮みます [364]。

## 特性表 2: 費用と相性

| 方法 | 1 刻みの費用 | 剛い系 | DAE | イベント | 密出力 | 区分 |
| --- | --- | --- | --- | --- | --- | --- |
| 前進 Euler | f 1 回 | 刻み 0.0025 s で発散（36 歩目） | index 低減後なら陽的な RK も使える（仕様 [315]） | omc の euler は切替 128 回（厳密は 127）、最大誤差 0.9992 K | 未扱い | 実・公 |
| RK4 | f 4 回 | omc の rungekutta は Stiff2 で inf | 同上 | 切替が歩の中: 0.004465、歩を切る: 4.811e-08（刻み 0.0625 s） | 未扱い | 実・公 |
| Dormand–Prince 5(4) | f 6 回（最初に 1 回） | λ×刻みが 3.26 に張りつく（λ = 500、604 歩）。rtol 1e-3 のとき | 同上 | 切替を無視: 223 回、止めて再開: 98 回（rtol 1e-6） | SciPy の RK45 は 4 次の補間多項式 [318] | 実・公 |
| 後退 Euler | 例の系で、反復 5 回・f 6 回・ヤコビアン 5 回・LU 5 回 | 刻み 0.02 s でも発散せず、最大誤差 0.001824 | index 3 の振り子を整合な開始値から積分できた。条件数は刻みを半分にするごとに約 4 倍 | 測定なし | 未扱い | 実 |
| 台形則 | 後退 Euler と同じく 1 歩ごとに方程式を解く | 倍率 0.996 で、速い成分が消えにくい | Simulink の ode23t は index 1 の DAE [403] | 測定なし | 未扱い | 実・公 |
| BDF 1〜6 | Newton 反復（ヤコビアンと LU）。n = 100 の BDF2 は f 24 回、LU 2 回 | CVODE は BDF を剛性向きと書く [361] | 線形の index 2 で k 次、index 3 の BDF2 の y3 は始動の歩を含めると 1 次（始動の後は 2 次。自作の 1 例） | 測定なし（自作の BDF） | 未扱い | 実・公 |
| Adams（AB・AM） | AM は陰、AB は陽 | CVODE は Adams を非剛性向きと書く [361] | 測定なし | 測定なし | 未扱い | 公 |
| Radau IIA | Newton 反復は最悪 26・23 回（2・3 段）、ヤコビアンと LU は 1 歩に 1 回（L2-11） | 自作は 1e-8 で 2 段、1e-10 で 3 段が最安（L2-11）。SciPy は剛い問題に挙げる [309] | 【未確認】（L2-11 は ODE だけ） | 測定なし | 未扱い | 実・公 |
| Rosenbrock の類 | ヤコビアン 1・LU 1・解 2・f 2。反復なし（L2-11） | 自作の ROS2 は緩い目標（1e-4・1e-6）で最安（L2-11）。MapleSim は stiff の DAE ソルバーと書く [464] | Julia は Rodas5P が DAE を扱えると書く [471] | 測定なし | 未扱い | 実・公 |
| DASSL・IDA | omc の dassl は f 90 回（RC）、202 回（Stiff2）、2329 回（RoomControl）。線形ソルバーは dassl が密、IDA は既定が疎 | omc の dassl は Stiff2 で 160 歩、最大誤差 1.899e-06 | 残差形 F(t, y, y') = 0。IDA の整合な初期値は index 1 の系が対象 [360] | omc の dassl は切替 127 回で最大誤差 0.0122 K。`-noRootFinding` で 0.03754 K | 未扱い | 実・公 |

1 刻みの費用は、陽的な方法では `f` の評価回数で数えます。陰的な方法は、そこに Newton 法の反復ごとのヤコビアンと LU 分解が加わります。ただし、陰的だから高い、陽的だから安い、とは言えません。n = 100 の熱伝導の鎖（L2-5）では、演算の合計が RK4 で 1040400、後退 Euler は密行列で 1880900、三重対角で 131306 でした。剛い系で陽的な方法の刻みを縛るのは安定性で、陰的な方法は安定性では縛られませんでした（L1-5）。イベントでは、固定刻みの RK4 は、切替が歩の中にあると 4 次の利点が消え、歩を切ると戻ります（L1-7）。BDF の `dassl` は、根探索を止めると歩数が 2021 から 3277 に増え、最大誤差が 0.0122 K から 0.03754 K になりました（L3-1）。DAE と BDF 以外の陰的な方法の相性、密出力は、この教材ではほとんど測っていません。表の「測定なし」「未扱い」がその箇所です。

## 各行の根拠

| 行 | 根拠のページ | 出典の番号 | 未実装・未実行 |
| --- | --- | --- | --- |
| 前進 Euler | L1-3、L1-5、L2-1、L2-3 | [328] | なし |
| RK4 | L1-4、L1-7、L2-1、L2-3、L3-1 | [328] | なし |
| Dormand–Prince 5(4) | L1-7、L2-2、L2-3 | [317]、[318]、[315] | なし |
| 後退 Euler | L1-3、L1-5、L2-3、L2-5、L2-7 | [328] | なし |
| 台形則 | L2-1、L2-3 | [328]、[403] | 可変刻みは未実装 |
| BDF 1〜6 | L2-4、L2-5 | [363]、[359]、[361] | 次数と刻みの自動選択は未実装 |
| Adams | L2-4 | [364]、[359]、[361] | 自作の積分器はなし |
| Radau IIA | L2-11、L3-2、L3-3 | [309]、[471]、[926] | SciPy・Julia は未実行 |
| Rosenbrock の類 | L2-11、L3-2、L3-3 | [464]、[466]、[471]、[921] | 自作は ROS2 だけ。可変刻みは未実装。Julia は未実行 |
| DASSL・IDA | L2-4、L3-1、L3-3 | [311]、[360]、[323]、[359] | 実行は omc の dassl・ida だけ |

## 同じ方法の名前

OpenModelica の `-s` は、BDF の `dassl`・`ida`・`cvode`、汎用の RK の `gbode`、`euler`、`rungekutta` などを選びます [323]。ツールをまたぐと、同じ BDF が DASSL・CVODE・`ode15s`・`BDF` の名前で現れます。名前が同じでも、実装が同じとは文書から言えません。許容誤差の既定も、OpenModelica が 1e-6、Modelon が 1e-4、MapleSim が 1e-5 と違います（L3-2）。ただし MapleSim の 1e-5 は相対と絶対の両方で、可変刻みの CK45・RKF45・Rosenbrock だけに効き、この節の表に出る名前の値ではありません。`dassl` について、手引きは DASPK2.0 を C に変換したものと書き [323]、1.27.2 のソースは DDASKR を呼びます [362]。両者の関係は L3-3 にあります（DDASKR は DASPK の変種で、版の対応は【未確認】）。FMU の中の方法は、OpenModelica の CS の FMU が Euler か CVODE で、ME の FMU は取り込む側（FMPy の `CVode` と `Euler`）が決めます（L3-5、L3-6）。

| 方法 | OpenModelica の `-s` | Rumoca | FMU の中・取り込み側 | ほかのツール | ライブラリ |
| --- | --- | --- | --- | --- | --- |
| 前進 Euler | `euler` [323] | v0.10.4 では選べない | OpenModelica の CS の既定 [372]、FMPy の `Euler` [377] | Wolfram の Explicit Euler [461]、MapleSim の Euler [464]、Simulink の ode1 [407] | なし |
| RK4 | `rungekutta`（非推奨）[323]。`gbode` にも `rungekutta`・`heun` がある [926] | v0.11.x の `fixedstep` が古典的 4 次（未実行）[448] | なし | Wolfram の RK4 [461]、MapleSim の RK4 [464]、Simulink の ode4 [407] | なし |
| Dormand–Prince 5(4) | `gbode` の `dopri45`（実行: Stiff2 で 1557 歩、最大誤差 2.145e-06）[926] | `rk-like` [446] | なし | Simulink の ode45 [466]、ode5 [407] | SciPy の `RK45` [309] |
| 後退 Euler | `symSolver`（`--symSolver=impEuler`、非推奨）[323] | `velimplicit`（線形陰的 Euler）[352] | なし | MapleSim の Implicit Euler [464]、Simulink の ode1be [407] | なし |
| 台形則 | `-s=trapezoid` は 1.27.2 にない [376]。`gbode` の `trapezoid` はある [926] | なし | なし | Simulink の ode23t [466]、ngspice（既定）[553] | なし |
| BDF | `dassl`・`ida`・`cvode` [323] | `bdf`（diffsol）[442] | OpenModelica の CVODE の FMU、FMPy の `CVode` [377] | Wolfram の DASSL・CVODES [461]、Modelon の CVode [463]、Simulink の ode15s [466] | SciPy の `BDF` [309]、SUNDIALS の CVODE [359] |
| Adams | `cvode`（旗と逆に選ばれた。L3-1） | なし | なし | Simulink の ode113 [466] | CVODE の Adams–Moulton [359]、SciPy の `LSODA` [309]、ODEPACK [473] |
| Radau IIA | `gbode` の `radauIIA2`〜`7`（L2-11）[926] | なし | なし | Modelon の Radau5ODE（名前のみ）[463] | SciPy の `Radau` [309]、Julia の `radau` [471] |
| Rosenbrock の類 | なし（`-gbm` に名前がない）[926] | なし | なし | MapleSim の Rosenbrock [464]、Simulink の ode23s [466]、Modelon の RodasODE（名前のみ）[463] | Julia の Rosenbrock23・Rodas5P [471] |
| DASSL・IDA | `dassl`（既定）・`ida` [323] | なし | なし | Dymola の DASSL（公式の例で既定）[477]、Wolfram の DASSL [461] | netlib の DDASSL [311]・DASKR [474]、SUNDIALS の IDA [360] |

## 同じ問題を方法ごとに解いた数字

RC、固有値が -1 と -1000 の剛い系、切替のあるモデルを、方法ごとに解いた既存の数字です。新しい実行はなく、`data/solver-summary/summary.csv` に集めた値をそのまま写しました。条件は行ごとに違います。omc は `tolerance` 1e-6 と 500 区間、Rumoca は許容誤差 1e-6 と出力の刻み、自作の Python は刻みか `rtol` を決めて測っています。許容誤差の意味は道具で違い（L1-6）、最大誤差を測る出力点も違うので、列を縦に比べて順位をつけることはしません。剛い系は 2 種類で、固有値は同じですが別の系です。omc と Rumoca は Stiff2（`a' = -a`、`b' = -1000(b - a)`）、自作の Python は 2 蓄熱体と熱伝導の鎖です。切替は、ヒーター（自作）と RoomControl（86400 s、厳密は 127 回）です。

### RC（`der(v) = 1 - v`、5 s、最大誤差は V）

| 方法 | 道具・版 | 条件 | 費用 | 最大誤差 | 出どころ |
| --- | --- | --- | --- | --- | --- |
| Euler | Python（標準ライブラリ、手元） | 最大誤差 1e-3 V 以下で最大の刻み 0.00390625 s | f 評価 1280 | 0.0007197 | solvers/work_for_error.csv、order_slopes.csv |
| Heun | Python（標準ライブラリ、手元） | 最大誤差 1e-3 V 以下で最大の刻み 0.0625 s | f 評価 160 | 0.0002511 | solvers/work_for_error.csv、order_slopes.csv |
| RK4 | Python（標準ライブラリ、手元） | 最大誤差 1e-3 V 以下で最大の刻み 0.5 s | f 評価 40 | 0.0002914 | solvers/work_for_error.csv、order_slopes.csv |
| Dormand-Prince 5(4) | Python（標準ライブラリ、手元） | 可変刻み rtol 0.001、atol 1e-06 | f 評価 121 | 0.0005187 | solvers/adaptive_tolerance.csv |
| Dormand-Prince 5(4) | Python（標準ライブラリ、手元） | 可変刻み rtol 1e-06、atol 1e-09 | f 評価 397 | 2.959e-07 | solvers/adaptive_tolerance.csv |
| Dormand-Prince 5(4) | Python（標準ライブラリ、手元） | 可変刻み rtol 1e-09、atol 1e-12 | f 評価 1477 | 2.468e-10 | solvers/adaptive_tolerance.csv |
| dassl | omc 1.27.2 | tolerance 1e-6、500 区間 | f 評価 90 | 2.719e-06 | solver-om/methods.csv |
| ida | omc 1.27.2 | tolerance 1e-6、500 区間 | f 評価 90 | 2.719e-06 | solver-om/methods.csv |
| cvode | omc 1.27.2 | tolerance 1e-6、500 区間 | f 評価 511 | 8.957e-07 | solver-om/methods.csv |
| gbode | omc 1.27.2 | tolerance 1e-6、500 区間 | f 評価 198 | 2.074e-07 | solver-om/methods.csv |
| euler | omc 1.27.2 | tolerance 1e-6、500 区間 | f 評価 500 | 0.001847 | solver-om/methods.csv |
| rungekutta | omc 1.27.2 | tolerance 1e-6、500 区間 | f 評価 2500 | 3.091e-11 | solver-om/methods.csv |
| bdf（auto と同じ出力） | Rumoca 0.10.4 | 許容誤差の既定 1e-6、--dt 0.01 | — | 2.52e-06 | solver-rumoca/runs.csv |
| rk-like | Rumoca 0.10.4 | 許容誤差の既定 1e-6、--dt 0.01 | — | 3.537e-07 | solver-rumoca/runs.csv |
| velimplicit | Rumoca 0.10.4 | 許容誤差の既定 1e-6、--dt 0.01 | — | 0.0001839 | solver-rumoca/runs.csv |

### 剛い系（固有値 -1 と -1000、5 s、最大誤差は無次元）

| 方法 | 道具・版 | 条件 | 費用 | 最大誤差 | 出どころ |
| --- | --- | --- | --- | --- | --- |
| 後退 Euler（陰） | Python（標準ライブラリ、手元）、2 蓄熱体 | 刻み 0.02 s | 歩数 250 | 0.001824 | solvers/two_mode.csv |
| 前進 Euler（陽） | Python（標準ライブラリ、手元）、2 蓄熱体 | 刻み 0.0025 s | 歩数 2000 | 発散（36 歩目） | solvers/two_mode.csv |
| 前進 Euler（陽） | Python（標準ライブラリ、手元）、2 蓄熱体 | 刻み 0.0016 s | 歩数 3125 | 0.0001472 | solvers/two_mode.csv |
| 後退 Euler（陰） | Python（標準ライブラリ、手元）、2 蓄熱体 | 刻み 0.0016 s | 歩数 3125 | 0.0001471 | solvers/two_mode.csv |
| RK4（陽） | Python（標準ライブラリ、手元）、熱伝導の鎖 n=100 | 最大誤差 1e-3 以下の最小の方法。演算（密）1040400、（三重対角）1040400 | f 評価 3468 | 1.064e-13 | solvers/explicit_vs_implicit.csv |
| 後退 Euler（陰） | Python（標準ライブラリ、手元）、熱伝導の鎖 n=100 | 最大誤差 1e-3 以下の最小の方法。演算（密）1880900、（三重対角）131306 | f 評価 292 | 0.0009426 | solvers/explicit_vs_implicit.csv |
| BDF2（陰） | Python（標準ライブラリ、手元）、熱伝導の鎖 n=100 | 最大誤差 1e-3 以下の最小の方法。演算（密）793800、（三重対角）11172 | f 評価 24 | 0.0008012 | solvers/explicit_vs_implicit.csv |
| dassl | omc 1.27.2、Stiff2 | tolerance 1e-6、500 区間 | f 評価 202 | 1.899e-06 | solver-om/methods.csv |
| ida | omc 1.27.2、Stiff2 | tolerance 1e-6、500 区間 | f 評価 202 | 1.899e-06 | solver-om/methods.csv |
| cvode | omc 1.27.2、Stiff2 | tolerance 1e-6、500 区間 | f 評価 607 | 5.523e-07 | solver-om/methods.csv |
| gbode | omc 1.27.2、Stiff2 | tolerance 1e-6、500 区間 | f 評価 414 | 1.607e-07 | solver-om/methods.csv |
| euler | omc 1.27.2、Stiff2 | tolerance 1e-6、500 区間 | f 評価 500 | inf | solver-om/methods.csv |
| rungekutta | omc 1.27.2、Stiff2 | tolerance 1e-6、500 区間 | f 評価 2500 | inf | solver-om/methods.csv |
| bdf | Rumoca 0.10.4、Stiff2 | 許容誤差の既定 1e-6、--dt 0.01 | — | 1.283e-06 | solver-rumoca/runs.csv |
| rk-like | Rumoca 0.10.4、Stiff2 | 許容誤差の既定 1e-6、--dt 0.01 | — | 1.855e-06 | solver-rumoca/runs.csv |
| velimplicit | Rumoca 0.10.4、Stiff2 | 許容誤差の既定 1e-6、--dt 0.01 | — | 0.0009271 | solver-rumoca/runs.csv |

### 切替のあるモデル（最大誤差は、ヒーターが無次元、RoomControl が K。切替は 見つけた回数 / 厳密）

| 方法 | 道具・版 | 条件 | 費用 | 最大誤差 | 切替 | 出どころ |
| --- | --- | --- | --- | --- | --- | --- |
| RK4（固定刻み）、切替が歩の中 | Python（標準ライブラリ、手元）、ヒーター | 刻み 0.0625 s、48 歩 | f 評価 192 | 0.004465 | — | solvers/heater_fixed.csv |
| RK4（固定刻み）、切替で歩を切る | Python（標準ライブラリ、手元）、ヒーター | 刻み 0.0625 s、48 歩 | 歩数 48 | 4.811e-08 | — | solvers/heater_fixed.csv |
| Dormand-Prince 5(4)、切替を無視 | Python（標準ライブラリ、手元）、ヒーター | 可変刻み rtol 1e-06 | f 評価 223 | 1.73e-06 | — | solvers/heater_adaptive.csv |
| Dormand-Prince 5(4)、切替で止めて再開 | Python（標準ライブラリ、手元）、ヒーター | 可変刻み rtol 1e-06 | f 評価 98 | 3.992e-08 | — | solvers/heater_adaptive.csv |
| dassl | omc 1.27.2、RoomControl | tolerance 1e-6、500 区間 | f 評価 2329 | 0.0122 | 127 / 127 | solver-om/methods.csv |
| ida | omc 1.27.2、RoomControl | tolerance 1e-6、500 区間 | f 評価 2405 | 0.01219 | 127 / 127 | solver-om/methods.csv |
| cvode | omc 1.27.2、RoomControl | tolerance 1e-6、500 区間 | f 評価 3075 | 0.04011 | 127 / 127 | solver-om/methods.csv |
| gbode | omc 1.27.2、RoomControl | tolerance 1e-6、500 区間 | f 評価 5107 | 1.555e-05 | 127 / 127 | solver-om/methods.csv |
| euler | omc 1.27.2、RoomControl | tolerance 1e-6、500 区間 | f 評価 99212 | 0.9992 | 128 / 127 | solver-om/methods.csv |
| rungekutta | omc 1.27.2、RoomControl | tolerance 1e-6、500 区間 | f 評価 491185 | 0.04945 | 127 / 127 | solver-om/methods.csv |
| dassl（`-noRootFinding`） | omc 1.27.2、RoomControl | tolerance 1e-6、500 区間 | f 評価 3642 | 0.03754 | — | solver-om/flags.csv |
| bdf（auto と同じ出力） | Rumoca 0.10.4、RoomControl | 許容誤差の既定 1e-6、--dt 60 | — | 0.0002786 | 127 / 127 | solver-rumoca/runs.csv |
| rk-like | Rumoca 0.10.4、RoomControl | 許容誤差の既定 1e-6、--dt 60 | — | 2.169e-05 | 127 / 127 | solver-rumoca/runs.csv |
| velimplicit | Rumoca 0.10.4、RoomControl | 許容誤差の既定 1e-6、--dt 60 | — | 6.64e-06 | 127 / 127 | solver-rumoca/runs.csv |
| FMPy の CVode | FMPy 0.3.26（ME の FMU） | 出力間隔 60 s | — | — | 68 / 127 | solver-fmu-types/me_events.csv |
| FMPy の CVode | FMPy 0.3.26（ME の FMU） | 出力間隔 60 s、relative_tolerance 1e-8 | — | — | 106 / 127 | solver-fmu-types/me_events.csv |
| FMPy の Euler | FMPy 0.3.26（ME の FMU） | 出力間隔 1 s | — | — | 127 / 127 | solver-fmu-types/me_events.csv |
| FMPy の CVode | FMPy 0.3.32（ME の FMU） | 既定（毎回初期化し直す） | — | — | 127 / 127 | solver-borrow/cvode_events.csv |
| 自作の RK4、イベントの処理なし | 自作の積分器（Python）＋ ME の FMU | 刻み 10 s | — | — | 0 / 127 | solver-borrow/events_borrow.csv |
| 自作の RK4、刻みの終わりで事象指標を見る | 自作の積分器（Python）＋ ME の FMU | 刻み 1 s | — | — | 127 / 127 | solver-borrow/events_borrow.csv |

読み取れることを、順位をつけずに書きます。RC では、同じ `tolerance` 1e-6 の指定でも、刻みを自動で決める 4 つ（dassl・ida・cvode・gbode）の間で、最大誤差が 2.719e-06（dassl）から 2.074e-07（gbode）まで、評価回数が 90（dassl）から 511（cvode）まで開きました。許容誤差を揃えても、結果と費用は揃いません。剛い系では、omc の固定刻みの euler と rungekutta が inf になり、自作の前進 Euler も刻み 0.0025 s で発散しました。omc の固定刻みは 0.01 s で、安定の限界（euler は 2/1000 s、rungekutta は 2.785/1000 s）を超えるためです。自作の前進 Euler の 0.0025 s も、限界 2/1000 s の外です。RoomControl では、切替の回数が合うものと合わないものがあります。omc の euler は 128 回、FMPy 0.3.26 の `CVode` は 68 回でした。後者は L3-9 が、イベントのあとに積分器を初期化し直すかどうかの違いと切り分けています。omc の euler と rungekutta の評価回数（99212・491185）は、統計が状態イベントのたびに累計を足した値で、実際の積分は 757 回と 755 回です（L3-1）。

## 数値例（この教材で実行したもの）

このページのための新しい実行はありません。上の 3 つの表の行は、`src/Python/figures/fig_solver_summary.py` が既存の CSV を読んで作り、`data/solver-summary/summary.csv` に 51 行を書きます。入力の CSV が変わると出力が変わるので、`build_figures.py --check` が見つけます。この図のモジュールは、omc・Rumoca・FMPy を呼びません。特性表の数字は、L2-1〜L2-7 の実験の値です。

```bash
python3 src/Python/figures/fig_solver_summary.py
python3 -m unittest tests/test_solver_summary.py
```

試験は、表の数字・ページの名前・出典の番号が、まとめの CSV・`index.md`・`references.md` と一致することと、表の「根拠のページ」の行き先があることを確かめます。実行したのは手元の Python だけです。商用ツールと、Radau IIA・Rosenbrock の類は未実装・未実行です。

## よくある誤り

- 「横並びの表の最大誤差の列を縦に比べれば、方法の優劣が分かる」: 条件の列が違います。確認: 許容誤差・刻み・出力点を揃えて、同じ道具で測り直します。
- 「名前が同じなら同じ実装」: 許容誤差の既定も実装も文書ごとに違います（L3-2）。確認: 手元の版の手引きを読みます。
- 「Radau IIA・Rosenbrock の行は、SciPy や Julia を動かして確かめた」: 自作（L2-11）と omc の `gbode` の実行です。SciPy・Julia は未実行です。
- 「A 安定なら、剛い系の速い成分が消える」: 台形則は A 安定でも、`z = -1000` の倍率が 0.996 で消えません。L 安定が要ります。

## もっと深く

- 前のページ: [L2-7 「推奨されない」の根拠](l2-7-not-recommended.md)（避ける理由）
- 選ぶ道筋: [L1-8 ソルバーの選び方（早見）](l1-8-choosing.md)
- 道具ごとの実際: [L3-1 OpenModelica](l3-1-openmodelica-solvers.md)、[L3-2 ほかのツール](l3-2-other-tools.md)、[L3-3 ライブラリ](l3-3-libraries.md)、[L3-4 Rumoca](l3-4-rumoca-solvers.md)、[L3-5 FMU](l3-5-fmu-embedded-solvers.md)

## 出典

- 確認日: 2026-12-17。このページは原文を取り直していません。各行の確認日は、引いた先のページが原文を読んだ日です。
- [309] [SciPy `solve_ivp` の実装](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py)（確認日 2026-12-17。`method` の一覧と助言）
- [311] [netlib `ddassl.f`](https://www.netlib.org/ode/ddassl.f)（確認日 2026-12-17。DDASSL の冒頭の説明）
- [315] [Modelica 仕様 3.6: Appendix B Modelica DAE Representation](https://specification.modelica.org/maint/3.6/modelica-dae-representation.html)（確認日 2026-12-16。index 低減後は陽的な RK も使えること）
- [317] [Dormand–Prince method](https://en.wikipedia.org/wiki/Dormand%E2%80%93Prince_method)（確認日 2026-12-16。7 段で評価 6 回（FSAL）。二次情報）
- [318] [SciPy `rk.py`](https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/rk.py)（確認日 2026-12-16。RK45 の 4 次の補間多項式）
- [323] [OpenModelica 利用者の手引き 1.27: Solving Modelica Models](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html)（確認日 2026-12-17。`-s` の値の一覧。`dassl` の説明）
- [328] [Runge–Kutta methods](https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods)（確認日 2026-12-16。陽的 RK の安定関数、段数の表。二次情報）
- [352] [Rumoca: SimOptions の既定](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver/src/solver.rs)（確認日 2026-12-16。Rumoca の `velimplicit`）
- [359] [SUNDIALS v7.9.0 CVODE Mathematics Considered](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Mathematics.rst)（確認日 2026-12-17。CVODE の Adams 1〜12 次、BDF 1〜5 次）
- [360] [SUNDIALS v7.9.0 IDA Mathematics Considered](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst)（確認日 2026-12-17。IDA の次数と、整合な初期値の対象）
- [361] [SUNDIALS v7.9.0 CVODE Usage](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Usage/index.rst)（確認日 2026-12-17。CVODE の助言（Adams は非剛性、BDF は剛性））
- [362] [OpenModelica v1.27.2 dassl.c](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c)（確認日 2026-12-16。`dassl.c` が DDASKR を呼ぶこと）
- [363] [Backward differentiation formula](https://en.wikipedia.org/wiki/Backward_differentiation_formula)（確認日 2026-12-16。BDF の定義、7 次以上は零安定でないこと。二次情報）
- [364] [Linear multistep method](https://en.wikipedia.org/wiki/Linear_multistep_method)（確認日 2026-12-16。Adams–Bashforth・Adams–Moulton。二次情報）
- [372] [OpenModelica v1.27.2 fmu2_model_interface.c](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu2_model_interface.c)（確認日 2026-12-16。CS の FMU の既定が Euler であること）
- [376] [OpenModelica 利用者の手引き 1.22 Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.22/simulationflags.html)（確認日 2026-12-16。1.22 の手引きの `-s`（`trapezoid`））
- [377] [FMPy v0.3.26 src/fmpy/simulation.py](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/simulation.py)（確認日 2026-12-16。FMPy の ME のソルバーは CVode と Euler）
- [403] [MATLAB: Choose an ODE Solver](https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html)（確認日 2026-12-17。ode23t は index 1 の DAE。ode45 を最初に試すこと）
- [407] [Simulink: Fixed-Step Solvers in Simulink](https://www.mathworks.com/help/simulink/ug/fixed-step-solvers-in-simulink.html)（確認日 2026-12-17。Simulink の固定刻みソルバーの一覧）
- [442] [Rumoca v0.10.4 rumoca-solver-diffsol me_integrator.rs](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-diffsol/src/me_integrator.rs)（確認日 2026-12-16。Rumoca の `bdf` は diffsol）
- [446] [Rumoca v0.10.4 rumoca-solver-rk45 me_integrator.rs](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-rk45/src/me_integrator.rs)（確認日 2026-12-16。Rumoca の `rk-like` は Dormand–Prince 5(4) 組）
- [448] [Rumoca v0.11.1 solver.rs](https://raw.githubusercontent.com/CogniPilot/rumoca/v0.11.1/crates/rumoca-solver/src/solver.rs)（確認日 2026-12-16。v0.11.1 の `fixedstep`（読んだだけ））
- [461] [Wolfram System Modeler: Experiment Settings](https://reference.wolfram.com/system-modeler/UserGuide/ExperimentSettings.html)（確認日 2026-12-17。Wolfram の方法の一覧）
- [463] [Modelon Impact: Dynamic settings](https://help.modelon.com/latest/articles/how_to_dynamic_settings/)（確認日 2026-12-17。Modelon の方法の一覧（名前のみ））
- [464] [MapleSim: Simulation Settings](https://www.maplesoft.com/support/help/maple/view.aspx?path=tasks%2Fsimulating%2FsimulationSettings)（確認日 2026-12-17。MapleSim の方法の一覧）
- [926] [OpenModelica v1.27.2 `simulation_options.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c)（確認日 2026-12-23。`GB_METHOD_NAME`（1062〜1113 行）の名前。`dopri45`・`heun`・`rungekutta`・`trapezoid`・`radauIIA2〜7`・`esdirk*` があり、Rosenbrock・IMEX はない。実行は `data/unknowns-2026-12/gbode_methods.csv`。本文を取得）。
- [921] [OrdinaryDiffEq.jl `rosenbrock_tableaus.jl`（コミット 325eb20e）](https://raw.githubusercontent.com/SciML/OrdinaryDiffEq.jl/325eb20e932902b0e9e88e719704d1fcd0feb303/lib/OrdinaryDiffEqRosenbrockTableaus/src/rosenbrock_tableaus.jl)（確認日 2026-12-23。ROS2 の係数が自作と一致。L2-11 の出典と同じ。本文を取得）。
- [466] [Simulink: Solver Pane](https://www.mathworks.com/help/simulink/gui/solver.html)（確認日 2026-12-17。Simulink の Solver Pane（ode23s・ode23t・ode15s・ode113・ode45））
- [471] [DifferentialEquations.jl: ODE Solvers](https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/)（確認日 2026-12-17。Julia の方法の一覧（Radau・Rosenbrock の安定性の語））
- [473] [LLNL: ODEPACK](https://computing.llnl.gov/projects/odepack)（確認日 2026-12-17。ODEPACK の Adams と BDF）
- [474] [netlib: ode/ の目録](https://www.netlib.org/ode/)（確認日 2026-12-17。netlib の目録（DASKR））
- [477] [Dymola: Analyzing numeric integration](https://www.3ds.com/fileadmin/PRODUCTS/CATIA/DYMOLA/PDF/Dymola-analyzing-numeric-integration.pdf)（確認日 2026-12-17。Dymola の例で DASSL が既定（一部））
- [553] [Ngspice User’s Manual](https://ngspice.sourceforge.io/docs/ngspice-manual.pdf)（確認日 2026-12-17。ngspice の台形則（一部））
- 【未確認】Radau IIA の DAE の扱い、Rosenbrock の類の ROS2 以外（自作なし）。BDF の高 index への収束は線形の 1 例（index 2・3）だけ。商用ツールは未実行。
