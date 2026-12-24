# L3-2 ほかのツールのソルバー（商用を含む）

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-6 刻み制御と許容誤差](l1-6-step-control.md)、[L2-7 「推奨されない」の根拠](l2-7-not-recommended.md)。Modelica か Simulink のツールを 1 つ使った経験
- 読む時間: 約 30 分
- ここで分かること:
  - Dymola（公式の文書で確かめられた範囲）・Wolfram System Modeler・Modelon Impact・MapleSim・Simulink と Simscape の公式文書が挙げるソルバーの名前・種類・既定
  - DASSL・CVODE・Dormand–Prince など、同じ名前がツールをまたいで現れること。方法の中身は L2 のページ
  - 公式の助言の書き方と、公開の文書が見つからなかったツール

## 先に断ること

このページは、各ツールの公式の公開文書が書いていることだけを並べます。公式と確かめられなかった文書（Dymosim の一覧）は、別の節に分けました。商用ツールは 1 つも実行していません（すべて未実行）。この教材で動かしたのは OpenModelica で、[L3-1](l3-1-openmodelica-solvers.md) にあります。Rumoca は [L3-4](l3-4-rumoca-solvers.md) です。このページに、この教材の実験の数字はありません。

文書は `curl -sL` で本文を取得し、表の語句があることを grep で確かめました（確認日は出典の節）。出典の欄の（本文）は、そのページの本文を取得して読んだ印です。ソルバーの一覧と既定は版で変わります。以下は「その文書では」の記述で、版の表示がない文書は「版は不明」と書きます。比べて優劣をつけることはしません。文書に項目がないときは「記述なし」と書きますが、機能がないという意味ではありません。

## Dymola（公式の文書で確かめられた範囲）

Dassault Systèmes の公式のドメイン（3ds.com）にある 2 つの文書だけを読みました。Dymola 2018 向けの解析の文書 [477] と、User Manual Volume 2（2020x、2019 年 9 月）[478] です。ソルバーの一覧の表（次数・剛さ）は、この 2 つにありません。Volume 1 は取得していません。

| 名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| DASSL | 解析の例で「the default」と書く。許容誤差の既定は記述なし | [477]（一部） |
| ESDIRK45A | 同じ例で、DASSL の棄却が多く次数が不規則なモデルに「より適切」とし、再実行で数が大きく減ったと書く | [477]（一部） |
| Lsodar・Dassl・Euler・Rkfix2・Rkfix3・Rkfix4 | 「traditional solvers」と呼ぶ。FMU を Dymola に取り込んだとき、結果ファイルが十分に作られるのはこの 6 つで、ほかのソルバーは結果の点が少なくなりがち | [478]（一部） |

## Wolfram System Modeler

Simulation Center の文書（版の表示なし）[461] と `SystemModelSimulate`（2018 年の 11.3 で導入、2022 年の 13.2 で更新）[462] です。

| 名前 | 刻み | 公式の説明 | 出典 |
| --- | --- | --- | --- |
| DASSL | 可変（刻みも次数も） | 後退微分公式。`SystemModelSimulate` は「DASSL DAE solver」 | [461]（本文）・[462]（本文） |
| CVODES | 可変（刻みも次数も） | 後退微分公式。前進感度解析に対応。SUNDIALS へのリンクあり。「CVODES ODE solver」 | [461]（本文）・[462]（本文） |
| Explicit Euler | 固定 | 1 次 | [461]（本文）・[462]（本文） |
| Heun | 固定 | 2 次 | [461]（本文）・[462]（本文） |
| Runge–Kutta（RK4） | 固定 | 4 次 | [461]（本文）・[462]（本文） |

許容誤差の既定は可変刻みで 10^-6、固定刻みの刻みの既定は 10^-3、区間数の既定は 2000 です [461][462]。`Method` の既定は Automatic で、その中身は書かれていません [462]。許容誤差は 1 歩ごとの局所誤差で、助言は「全体の許容誤差に 0.01 を掛けて使う」です [461]。固定刻みで「Accurate event detection」を切ると、イベントは次の出力点で起こります [461]。

## Modelon Impact

Help Center v10.27.0 の記述です [463]。

| 名前 | 文書の記述 | 出典 |
| --- | --- | --- |
| CVode | 既定で、推奨。`rtol` 1e-4（FMU の実験の許容誤差があればそれ）、`atol` は `rtol` の 0.01 倍に状態の公称値を掛けた値、`maxord` 5（BDF は最大 5、Adams は最大 12）、`discr` は BDF、`iter` は Newton | [463]（本文） |
| Radau5ODE | 名前と、オプションの表（`store_event_points`・`time_limit`・`rtol`・`atol`・`maxh`・`inith`）のみ | [463]（本文） |
| RungeKutta34・Dopri5・RodasODE・LSODAR | 名前のみ。種類・次数の記述なし | [463]（本文） |
| ExplicitEuler | 刻み `h` の既定 0.01、「mandatory」 | [463]（本文） |

共通の設定に `with_jacobian`（既定 False）があり、「all models can't generate an analytical Jacobian」と注意が付きます [463]。

## MapleSim

設定画面の文書（版の表示なし。ページの著作権表示は 2026）です [464]。刻みの種類を選び、種類ごとに方法を選びます。

| 名前 | 刻み | 公式の説明 | 出典 |
| --- | --- | --- | --- |
| CK45 | 可変 | semi-stiff の DAE ソルバー。ただし既定の欄は「CK45 (non-stiff)」と書く | [464]（本文） |
| RKF45 | 可変 | non-stiff の DAE ソルバー | [464]（本文） |
| Rosenbrock | 可変 | stiff の DAE ソルバー | [464]（本文） |
| Euler | 固定 | 前進 Euler | [464]（本文） |
| Implicit Euler | 固定 | 陰的。剛い系に向く | [464]（本文） |
| RK2・RK3・RK4 | 固定 | 2・3・4 次の Runge–Kutta | [464]（本文） |

既定は可変刻みの CK45 です。絶対・相対の許容誤差はどちらも 1e-5 で、可変刻みだけに効きます。刻みの既定は 0.0010 で、固定刻みだけに効きます。複雑なモデルは剛いソルバーで時間が減るかもしれない、とも書きます。固定刻みは、書き出したコードのものと同じだとされます [464]。

## Simulink・Simscape・MATLAB

R2026b の表示がある文書です [402][465][466][467]。新しいモデルの既定は auto で、モデルの性質から選びます [402]。

| 名前 | 刻み | 文書の語 | 出典 |
| --- | --- | --- | --- |
| auto | 可変（または固定） | 可変で ODE なら、剛ければ ode15s、剛くなければ ode45。DAE なら ode23t（Simscape のモデルは次の表の記述）。固定で ODE なら ode3、DAE なら ode14x | [402]（本文）・[466]（本文） |
| ode45 | 可変 | 陽的 Runge–Kutta (4,5)、Dormand–Prince 対。手で選ぶなら「最初の選択」 | [466]（本文）・[403]（本文） |
| ode23 | 可変 | 陽的 Runge–Kutta (2,3)、Bogacki–Shampine 対 | [466]（本文） |
| ode113 | 可変 | 陽・多段。Adams–Bashforth–Moulton の PECE。次数 1〜13 | [466]（本文）・[465]（本文） |
| ode15s | 可変 | 陰・多段。数値微分公式（NDF）。次数 1〜5。剛い問題向き。index 1 の DAE | [466]（本文）・[465]（本文）・[403]（本文） |
| ode23s | 可変 | 修正した 2 次の Rosenbrock 式 | [466]（本文） |
| ode23t | 可変 | 台形則。中程度の剛さで、数値減衰のない解が要るとき。index 1 の DAE | [466]（本文）・[403]（本文） |
| ode23tb | 可変 | TR-BDF2（台形則の段と 2 次の BDF の段） | [466]（本文） |
| daessc | 可変 | Simscape の DAE 用。Simscape 製品でだけ使える | [466]（本文） |
| ode1・ode2・ode3・ode4 | 固定 | Euler、Heun、Bogacki–Shampine、RK4（次数は 1・2・3・4） | [407]（本文） |
| ode5・ode8 | 固定 | Dormand–Prince（RK5）、Dormand–Prince RK8(7)（次数は 5・8） | [407]（本文） |
| ode14x・ode1be | 固定・陰的 | Newton 法と外挿の組。次数の記述なし | [407]（本文） |

固定刻みのソルバーに誤差制御の仕組みはなく、精度は刻みで決まります [407]。Simscape の文書は、Simscape のブロックと DAE を含み R2021a 以降に作ったモデルで auto が daessc を選び、それ以前は ode23t と書きます [467]。MATLAB 本体は、ode45 を最初に試し、剛ければ ode15s を試すと助言し、ode15i を完全陰の形 f(t, y, y') = 0 用とします [403]。許容誤差の既定は、この文書群では確かめていません。

## 公式の助言の書き方

助言は、方法の優劣でなく問題の性質と結びつけた形です。Modelon は推奨を 1 つ名指し、MapleSim は複雑なモデルに剛いソルバーを、Wolfram は許容誤差の掛け方を述べます。Simulink は「可変刻みは連続のモデル向き、スイッチの多いモデルは固定刻み」とし、書き出したコードは固定刻みだけです [402]。Simscape は、デスクトップでは可変刻み、ode15s は安定だが振動を減衰させがち、ode23t は振動をよく捉えるが安定性が下がる、と書きます [467]。文書は理由を書かないことがあり、その場合は書かれていないと受け取ります（L2-7）。

## 同じ名前がツールをまたぐ

| 名前 | 文書での現れ方 | 方法の説明 | 出典 |
| --- | --- | --- | --- |
| DASSL | Dymola の既定（公式の例）・Wolfram・OpenModelica の `dassl`。公式と未確認の写し [460] にも | [L2-4](l2-4-multistep.md)（BDF） | [477]（一部）・[461]（本文）・[323]（本文）・[460]（本文） |
| CVODE | Wolfram の CVODES、Modelon の CVode、OpenModelica の `cvode` | [L2-4](l2-4-multistep.md)（Adams と BDF） | [461]（本文）・[463]（本文）・[323]（本文） |
| Dormand–Prince | Simulink の ode45・ode5。公式と未確認の写し [460] の Dopri45（次数 5、1 段 RK）と Modelon の Dopri5（名前のみ）は、文書が Dormand–Prince と書かない | [L2-2](l2-2-dormand-prince.md) | [466]（本文）・[407]（本文）・[460]（本文）・[463]（本文） |
| Euler・Heun・RK4 | Wolfram（Euler・Heun・RK4）、MapleSim（Euler・RK2〜4）、Simulink の ode1・ode2・ode4 | [L2-1](l2-1-runge-kutta-butcher.md) | [461]（本文）・[464]（本文）・[407]（本文） |
| 陰 Euler | MapleSim の Implicit Euler、Simulink の ode1be | [L1-3](l1-3-explicit-implicit.md)、[L2-5](l2-5-implicit-newton.md) | [464]（本文）・[407]（本文） |
| Radau IIa | 公式と未確認の写し [460]。Modelon の Radau5ODE は名前のみ | [L2-3](l2-3-stability-regions.md)（A 安定・L 安定） | [460]（本文）・[463]（本文） |

名前が同じでも、実装が同じとは文書から言えません。同じ名前のソルバーでも、許容誤差の既定は Wolfram が 10^-6、Modelon が 1e-4 と違います（OpenModelica は 1e-6、L3-1。MapleSim が 1e-5 ですが、可変刻みの CK45・RKF45・Rosenbrock はこの表に出る名前ではありません）。絶対許容誤差も、Modelon は `rtol` の 0.01 倍に公称値を掛け [463]、MapleSim は固定の 1e-5 [464] と違います。同じモデルを別のツールで比べるときは、許容誤差を明示して揃えます（この教材の助言）。Modelon の Radau5ODE・RodasODE・Dopri5 が、Modelon の公開ライブラリ Assimulo の同名の解法 [475] と同じ実装かは【未確認】です。

## 公式と確かめられなかった文書（Dymosim の一覧）

「Dymosim Integrators」というページ [460] は、公式のドメインではないホスト（catiahelp.azurewebsites.net）に置かれた写しで、出どころも版も分かりません。ページは Dymola の名前を出さず、メタ情報は Copyright 2005 とあるだけです。公式の Dymola の文書と確かめられないので、上の公式の表と同列にしません。以下は参考です。ページは、可変刻みを 12 個、固定刻みを 4 個挙げます。

| 名前 | 刻み | 次数 | 剛い系 | A 安定 | 根探索 | 方法（文書の語） | 出典 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| LSODAR | 可変 | 1-12, 1-5 | 両方 | いいえ | あり | 多段（Adams 法） | [460]（本文） |
| DASSL | 可変 | 1-5 | はい | いいえ | あり | 多段（BDF） | [460]（本文） |
| Radau IIa（文書の表記は Radau Ila） | 可変 | 5 | はい | はい | あり | 1 段（Runge–Kutta） | [460]（本文） |
| Esdirk23a・34a・45a | 可変 | 3・4・5 | はい | はい | あり | 1 段（Runge–Kutta） | [460]（本文） |
| Sdirk34hw | 可変 | 4 | はい | はい | あり | 1 段（Runge–Kutta） | [460]（本文） |
| Dopri45・Dopri853 | 可変 | 5・8 | いいえ | N/A | あり | 1 段（Runge–Kutta） | [460]（本文） |
| Cerk23・34・45 | 可変 | 3・4・5 | いいえ | N/A | あり | 1 段（Runge–Kutta） | [460]（本文） |
| Euler | 固定 | 1 | いいえ | 記述なし | あり | Euler | [460]（本文） |
| Rkfix2・3・4 | 固定 | 2・3・4 | いいえ | 記述なし | なし | 1 段（Runge–Kutta） | [460]（本文） |


既定の積分法と許容誤差は、このページにありません。助言は、イベントが多くないとき、剛ければ LSODAR、剛くなければ DASSL。イベントが多いとき、剛ければ Radau IIa か Esdirk（許容誤差が厳しければ高次）、剛くなければ Cerk か Dopri です。固定刻みの 4 つは「real-time simulations」向けとされます。

## 入れられなかったもの

SimulationX（ESI）と Simcenter Amesim の公式文書は、このページを書いた時点では見つけられず、後の [L3-12](l3-12-more-tools.md) で取得して表にしました（S164 で直した）。Amesim の二次情報に出る LSODA・DASSL・DASKR などの名は、公式で確かめられないので、このページの表には入れていません。Dymola は、公式の文書でソルバーの一覧の表を取れませんでした（2026-12-17 に 3ds.com を検索し、上の 2 つを取得。Volume 1 は取得していません）。ログインが要る文書は取りに行きません。

## 数値例（この教材で実行したもの）

実験なし。表はすべて公式の文書の記述で、商用ツールは未実行です。方法の挙動は L2 の実験（[L2-2](l2-2-dormand-prince.md)、[L2-4](l2-4-multistep.md)）と、OpenModelica の実行（L3-1）にあります。

```bash
python3 -m unittest tests/test_solver_tools_libraries.py   # 表の行と出典の対応（通信しない）
```

## よくある誤り

- 「同じ名前なら同じ結果が出る」: 既定の許容誤差も実装も、文書ごとに違います。確認: 許容誤差と刻みを揃えて比べます。
- 「文書に書かれていない機能は、ない」: 「記述なし」は、そのページに書かれていないだけです。
- 「Dymosim の表は Dymola の公式の一覧」: 公式のドメインでない写しで、版も不明です。確認: 手元の版のマニュアルを読みます。

## もっと深く

- 前のページ: [L3-1 OpenModelica のソルバー](l3-1-openmodelica-solvers.md)、[L3-4 Rumoca のソルバー](l3-4-rumoca-solvers.md)
- 次のページ: [L3-3 ライブラリのソルバー](l3-3-libraries.md)（SUNDIALS・SciPy・Julia・Fortran の系譜）
- 助言の読み方: [L2-7 「推奨されない」の根拠](l2-7-not-recommended.md)

## 出典

- 確認日: 2026-12-17。商用ツールは実行していない。
- [460] [Dymosim Integrators](https://catiahelp.azurewebsites.net/English/DbmUserMap/svecommon-c-DymosimIntegrators.htm)（確認日 2026-12-17。可変刻み 12・固定刻み 4 の表と助言。本文を取得。公式のドメインではない写しで、Dymola の名も版もなく、出どころは不明）。
- [461] [Wolfram System Modeler: Experiment Settings](https://reference.wolfram.com/system-modeler/UserGuide/ExperimentSettings.html)（確認日 2026-12-17。5 つのソルバー、許容誤差の目安。本文を取得。版は不明）。
- [462] [Wolfram: SystemModelSimulate](https://reference.wolfram.com/language/ref/SystemModelSimulate.html)（確認日 2026-12-17。Method の名前と許容誤差・刻みの既定。本文を取得。2018 年導入、2022 年更新）。
- [463] [Modelon Impact: Dynamic settings](https://help.modelon.com/latest/articles/how_to_dynamic_settings/)（確認日 2026-12-17。7 つのソルバー、CVode の既定。本文を取得。Help Center v10.27.0）。
- [464] [MapleSim: Simulation Settings](https://www.maplesoft.com/support/help/maple/view.aspx?path=tasks%2Fsimulating%2FsimulationSettings)（確認日 2026-12-17。可変刻み 3・固定刻み 5、許容誤差の既定。本文を取得。版は不明）。
- [465] [Simulink: Compare Solvers](https://www.mathworks.com/help/simulink/ug/compare-solvers.html)（確認日 2026-12-17。ode113・ode15s の次数。本文を取得。R2026b の表示）。
- [466] [Simulink: Solver Pane](https://www.mathworks.com/help/simulink/gui/solver.html)（確認日 2026-12-17。可変刻みの solver の一覧、auto が既定。本文を取得。R2026b の表示）。
- [467] [Simscape: Making Optimal Solver Choices for Physical Simulation](https://www.mathworks.com/help/physmod/simscape/ug/making-optimal-solver-choices-for-physical-simulation.html)（確認日 2026-12-17。daessc、ode15s と ode23t の助言。本文を取得。R2026b の表示）。
- [477] [Dymola: Analyzing numeric integration（3ds.com）](https://www.3ds.com/fileadmin/PRODUCTS/CATIA/DYMOLA/PDF/Dymola-analyzing-numeric-integration.pdf)（確認日 2026-12-17。Dymola 2018 向け。DASSL が既定、ESDIRK45A の例。PDF から文字を抽出して読んだ。図は見ていない）。
- [478] [Dymola User Manual Volume 2（3ds.com、2020x、2019 年 9 月）](https://www.3ds.com/fileadmin/PRODUCTS/CATIA/DYMOLA/PDF/Dymola-user-manual-volume-2.pdf)（確認日 2026-12-17。traditional solvers の 6 つ。PDF（474 ページ）から文字を抽出し、ソルバー名の箇所だけ読んだ。図は見ていない）。
- [402] [Simulink: Choose a Solver](https://www.mathworks.com/help/simulink/ug/choose-a-solver.html)（確認日 2026-12-17。auto の選び方、スイッチの多いモデルに固定刻み。本文を取得。R2026b の表示）。
- [403] [MATLAB: Choose an ODE Solver](https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html)（確認日 2026-12-17。ode45 を最初に、剛ければ ode15s、ode15i。本文を取得。R2026b の表示）。
- [407] [Simulink: Fixed-Step Solvers in Simulink](https://www.mathworks.com/help/simulink/ug/fixed-step-solvers-in-simulink.html)（確認日 2026-12-17。ode1〜ode8、ode14x・ode1be。本文を取得。R2026b の表示）。
- [323] [OpenModelica 利用者の手引き 1.27: Solving Modelica Models](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html)（確認日 2026-12-17。`dassl`・`cvode` が `-s` の値であること。本文を取得）。
- [475] [Assimulo の README](https://raw.githubusercontent.com/modelon-community/Assimulo/master/README.md)（確認日 2026-12-17。Hairer の Radau5・Rodas・Dopri5 が使えると書く。本文を取得）。
- 【未確認】Dymola のソルバーの一覧（次数・剛さ）の公式の記述。Dymosim の表の出どころと版。Wolfram・MapleSim の版。MATLAB・Simulink の許容誤差の既定。SimulationX・Amesim の、L3-12 に載せた以外のソルバーの詳細。Modelon の Radau5ODE などの種類・次数。商用ツールの実行時の挙動（未実行）。
