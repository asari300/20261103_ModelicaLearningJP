# L3-12 追加のツール（SimulationX・Amesim・Scilab/Xcos・JModelica 系）

- 段: L3（実装・仕様・ツール別）
- 前提: [L3-2 ほかのツールのソルバー（商用を含む）](l3-2-other-tools.md)、[L1-6 刻み制御と許容誤差](l1-6-step-control.md)
- 読む時間: 約 25 分
- ここで分かること:
  - L3-2 に入れなかった 4 つ（SimulationX・Amesim・Scilab/Xcos・JModelica 系）が、公式の公開文書で挙げているソルバーの名前・種類・既定
  - Amesim は、公開の文書で確かめられた範囲が固定刻みの 3 系統までであること
  - JModelica の公開版の状況を、運営元（Modelon）の公式ページの記述で見ること

## 先に断ること

L3-2 と同じ形で、各ツールの公式の公開文書が書いていることだけを並べます。実行したツールは 1 つもありません（すべて未実行）。この教材に、数字の実験はありません。ログインが要る文書は読んでいません。文書がないときは「公開の文書では確かめられなかった」と書き、機能がない意味にはしません。取得できなかったページ（`jmodelica.org` と `www.simulationx.com` の入口は、取得時に 403 でした）は、回避せず未取得として扱います。ソルバーの一覧と既定は版で変わるので、版が分かるときは書きます。優劣はつけません。

## SimulationX（ESI ITI）

オンライン文書 `doc.simulationx.com` の 3 ページです（ソルバー設定の説明 [813]、時間領域の解析 [814]、CVODE（版 4.0）[815]）。

| 名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| BDF | 既定。DASSL の「quasi-extension」。コンパイルした C のコードを使う版もある。モデル作成の段階とデバッグに勧める | [813]・[814] |
| MEBDF | J. Cash の Modified Enhanced BDF。BDF は小さな数値減衰を起こすので、エネルギー保存が大事なとき（減衰や摩擦のある力学）に勧める | [813]・[814] |
| CVODE | SUNDIALS の積分器。BDF か Adams（`bStiff`）。BDF の最大次数の既定は 5、Adams は 12。コンパイルした C のコードに基づく。パラメータ掃引に勧め、`absTol = relTol = 1e-6` を「usually recommendable」とする | [813]・[815] |
| 固定刻み | 実時間の用途（HiL・SiL）向け。刻みの下限 `dtMin` が標本化定理を満たすこと。最終の計算用に固定刻みを、刻みの見積もり用に可変刻みを、2 つ使う助言 | [813] |

固有の規則が 2 つあります。剛体の端止め（Rigid End Stop）など構造の切り替わるモデルは、BDF か MEBDF だけで解けます [813]。Modelica の標準ライブラリの例のような「純粋な」Modelica モデルは、`experiment` の指定がなければ CVODE（`absTol = relTol = 1e-6`）に自動で切り替わります [813]。CVODE の `bParJac` は、ヤコビアンの並列計算です（L3-11）[815]。CVODE は、順序の制御が BDF より不利で、減衰の小さな振動で遅くなることがあると書かれています [813]。

## Amesim（Siemens）

製品の公開ページにはソルバーの記述を見つけられませんでした。取得できた公式の文書は Siemens の「仮想試運転（VC）にシステムシミュレーションを使う」応用例の文書（V1.0、2023 年 1 月、Amesim 2022.1）です [816]。ソルバーの手引きではなく、この文書が書くのは固定刻みだけです。

| 名前 | 公式の記述 | 出典 |
| --- | --- | --- |
| Euler 法 | 1 次の固定刻み。計算は速いが、安定領域が小さく、数値の振動が出やすい | [816] |
| Runge–Kutta 法 | 2〜4 次の固定刻み。計算は遅いが、安定で精度がよい。次数が高いほど時間がかかる | [816] |
| Adams–Bashforth 法 | 2〜4 次の固定刻み。Euler と同じ傾向 | [816] |
| 可変刻みの標準ソルバー | 例のモデルを、許容誤差 1e-4 の可変刻みの標準ソルバーで解いた結果を、固定刻みと比べている。名前と方法の一覧は、この文書にない | [816] |

固定刻みでは、モデルに陰的な状態（implicit states）があってはならないと書かれ、刻みの実用的な範囲は、Runge–Kutta で 0.05〜10 ms 程度です。モデルの固有値が、選んだ方法の安定領域に入ることを確認する手順があり、2 次の Runge–Kutta・刻み 1 ms で、約 300 Hz の固有振動数まで安定と書きます [816]。ただし 2 次の Runge–Kutta の虚軸の限界は 0 なので（L2-3）、減衰のない振動には当てはまりません。可変刻みの方法の一覧は、公開の文書では確かめられなかった。

## Scilab/Xcos

公式のオンラインヘルプ（Scilab 2027.0.0 の Comparisons [811]、`scicos_params` は 6.1.1 [812]）です。Comparisons は解法を 2 つの族に分けます。

| 名前 | 刻み | 種類（文書の分類） |
| --- | --- | --- |
| LSodar | 可変 | 陰的（助言で「自動」に勧められる） |
| CVode | 可変 | 陰的 |
| IDA | 可変 | 陰的 |
| Runge-Kutta 4(5) | 固定 | 陽的 |
| Dormand-Prince 4(5) | 固定 | 陽的 |
| Implicit Runge-Kutta 4(5) | 固定 | 陰的 |
| Crank-Nicolson 2(3) | 固定 | 陰的 |

このほか、`DDaskr`（Krylov 法と根の探索つきの DAE ソルバー）が節にあります [811]。ヘルプは、可変刻みの ODE ソルバーを「決定論的な実時間の用途には向かない」と書き、助言は「精度は CVode、予測できる時間は固定刻み、自動は LSodar」です [811]。`scicos_params` の `tol` ベクトルには、`solver`（0 が ODE、100 が DAE）と、実時間のスケール `scale`（0 は実時間と結びつけない）があります [812]。ヘルプの時間の比較は、機械で変わるので引きません。

## JModelica 系

JModelica.org は、運営元の Modelon の公式ページ [33] で次のように書かれています。Assimulo・PyFMI・FMI Library は GitHub に移す。「すべての他の部分（Modelica コンパイラと最適化の機能を含む）は、公開のオープンソースとしては終了する」。同じ文のあとに「プラットフォームは活発に開発されており、学術と商用には引き続き使える」とあります。後継の名前は、このページには書かれていません。

ソルバーの部品である Assimulo と PyFMI は、GitHub で公開が続いています。2026-12-17 に GitHub の API で見た最新の版は、Assimulo 3.9.0（2026-11-20、LGPL-3.0）[817]、PyFMI 2.24.0（2026-11-23、LGPL-3.0）[819] で、どちらもアーカイブされていません。Assimulo の README は陽的 Euler・可変刻みの RK4・RK4・CVode・IDA・Hairer の Radau5・Rodas・Dopri5 を挙げます [475]。JModelica 本体（コンパイラ）の公開版の番号と、最後の公開日は、公式の文書で確かめられませんでした【未確認】。

## ツールをまたぐ共通点

CVODE（SimulationX・Scilab）、DASSL 系の BDF（SimulationX）、固定刻みの Runge–Kutta（Amesim・Scilab・SimulationX の固定刻み）が、名前を変えて現れます。実時間には固定刻みを勧める点は、SimulationX の助言と Scilab のヘルプで一致します（Amesim の VC 文書は固定刻みだけを扱い、勧める記述は確かめていません）。中身は L2 のページ（[L2-4](l2-4-multistep.md)・[L2-1](l2-1-runge-kutta-butcher.md)）、固定刻みの注意は [L3-10](l3-10-fixed-realtime.md) です。

## 数値例（この教材で実行したもの）

実験なし。4 つのツールのどれも実行していません。文書は `curl -sL` で取得し、表の語句を grep で確かめました（確認日 2026-12-17）。

## よくある誤り

- 「公開の文書にないので、その機能はない」: 書いていないだけで、あるかどうかは分かりません。確認: 利用者の手引きの最新版を、ログインして読む。
- 「SimulationX の既定は、いつも BDF」: 純粋な Modelica モデルは CVODE に自動で切り替わります。確認: ソルバー設定を開いて、モデルごとに見る。
- 「Amesim のソルバーは、Euler と Runge–Kutta だけ」: この文書が書くのが固定刻みの 3 系統だけです。確認: 可変刻みの一覧を、公式の手引きで探す。
- 「JModelica は、使えなくなった」: 運営元の記述はコンパイラの公開の終了で、プラットフォームの開発の終了ではありません。確認: Modelon のページを読み直す。

## もっと深く

- 前のページ: [L3-11 並列・GPU・大規模系](l3-11-parallel-gpu.md)
- [L3-2 ほかのツールのソルバー](l3-2-other-tools.md)、[L3-3 外部のライブラリ](l3-3-libraries.md)（Assimulo の位置づけ）、[L2-8 方法ごとの特性](l2-8-comparison.md)
- まだ扱っていません: Amesim の公式の手引き（ログインが要る可能性があり、読んでいません）、SimulationX の最新版の文書との差、Xcos の各ソルバーの内部、JModelica の過去の版の文書、ほかのツール（Maple 以外の CAE、LabVIEW など）。

## 出典

- 確認日: 2026-12-17。実験なし。
- [33] [Modelon open source](https://www.modelon.com/open-source/)（確認日 2026-12-17。JModelica.org の変更の記述。本文を取得。[33] の台帳の確認日は 2026-12-03 で、今回再取得した）。
- [475] [Assimulo の README](https://raw.githubusercontent.com/modelon-community/Assimulo/master/README.md)（確認日 2026-12-17。ソルバーの一覧。本文を取得）。
- [811] [Scilab ヘルプ 2027.0.0: Comparisons（Xcos のソルバー）](https://help.scilab.org/docs/2027.0.0/en_US/Comparisons.html)（確認日 2026-12-17。族の分類、助言。本文を取得）。
- [812] [Scilab ヘルプ 6.1.1: scicos_params](https://help.scilab.org/docs/6.1.1/en_US/scicos_params.html)（確認日 2026-12-17。`tol` ベクトル。本文を取得）。
- [813] [SimulationX 4.3: Explanation of Solvers Settings](https://doc.simulationx.com/4.3/1033/Content/Simulation/SolverSettings.htm)（確認日 2026-12-17。ソルバー設定の規則と助言。本文を取得。ページの版の表示は 07/03/25）。
- [814] [SimulationX 4.3: Time Domain Simulation (Transient Simulation)](https://doc.simulationx.com/4.3/1033/Content/Simulation/TransientSimulationInTheTimeDomain.htm)（確認日 2026-12-17。BDF・MEBDF・CVODE・固定刻み。本文を取得）。
- [815] [SimulationX 4.0: CVODE](http://doc.simulationx.com/4.0/1033/Content/06_Computations/CVODE.htm)（確認日 2026-12-17。`bStiff`・`bParJac`。本文を取得。版は 4.0）。
- [816] [Siemens「Virtual Commissioning with Simcenter Amesim Models」（Entry-ID 109814061、V1.0、2023 年 1 月）](https://cache.industry.siemens.com/dl/files/061/109814061/att_1125959/v1/Manual_Amesim_VC_Example_V100.pdf)（確認日 2026-12-17。固定刻みの 3 系統、安定領域の手順。該当の節を読んだ）。
- [817] [GitHub API: modelon-community/Assimulo の最新の release](https://api.github.com/repos/modelon-community/Assimulo/releases/latest)（確認日 2026-12-17。Assimulo-3.9.0、2026-11-20。応答を取得）。
- [819] [GitHub API: modelon-community/PyFMI の最新の release](https://api.github.com/repos/modelon-community/PyFMI/releases/latest)（確認日 2026-12-17。PyFMI-2.24.0、2026-11-23。応答を取得）。
- 【未確認】`jmodelica.org` と `www.simulationx.com` の入口（403、未取得）。Amesim の公式の手引きのソルバーの一覧。SimulationX の現行版の記述（取得したのは 4.3 と 4.0 の文書）。JModelica の最後の公開版（`github.com/modelon-community/JModelica` は 404 でした）。
