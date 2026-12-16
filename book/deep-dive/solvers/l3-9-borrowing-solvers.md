# L3-9 外部のソルバーを借りる

- 段: L3（実装・仕様・ツール別）
- 前提: [L3-5](l3-5-fmu-embedded-solvers.md)、[L3-6](l3-6-other-fmu-types.md)、[L3-7](l3-7-master-algorithm.md)
- 読む時間: 約 40 分
- ここで分かること:
  - 式をほかの道具の積分器に解かせる 5 つの経路と、経路ごとに借りられるものの違い
  - ME の FMU の導関数を自作の積分器に渡した結果と、FMPy の CVode との比較
  - 借りた積分器がイベントを見落とす例。切替の数のずれと 32 章の 0.0127 K の原因が同じ型だったこと

## 経路と、借りられるもの

経路によって、借りるものが違います。判断の軸は 3 つです。時間を握るのは誰か。式だけを渡すのか、積分器ごと渡すのか。積分器は、右辺の不連続を知っているか。

| 経路 | 渡すもの | 積分する者 | 時間を握る者 |
| --- | --- | --- | --- |
| 1. ME の FMU | 導関数と事象指標 | 取り込む側の積分器 | 取り込む側 |
| 2. 右辺関数 | f(t, x) | ライブラリの積分器 | 呼ぶ側 |
| 3. CS の FMU | モデルと積分器の組 | FMU の中 | マスター（通信刻み） |
| 4. 連成ライブラリ | 境界の値 | 各参加者が自分の積分器 | 各参加者（時間窓で同期） |
| 5. ツールの設定 | 選択（`-s` など） | ツールが同梱する積分器 | ツール |

## 経路 1: ME の FMU として渡す

FMI 2.0.5 は、ME の FMU が導関数と事象指標を返し、取り込む側の積分器が時間を進めると定めます [174]、[450]。FMPy の `CVode` は SUNDIALS の CVODE です [377]、[457]。同じ FMU を別のツールの積分器に解かせれば、積分器を借りたことになり、取り込み側の `relative_tolerance` が効きます（L3-6、表の FMPy CVode の行）。条件は、取り込む側がイベントを探し、積分を正しく再開することです。

## 経路 2: 右辺関数として渡す

ME の FMU の導関数を f(t, x) とみなし、自作の積分器に渡しました。FMPy の低水準の API で、`setTime`・`setContinuousStates` のあとに `getDerivatives` を呼ぶ関数を作ります。SUNDIALS・SciPy・Julia の類に渡す形も、f(t, x) を渡す点は同じです（ライブラリの比較は [入口の一覧](index.md)の L3-3）。

対象は ThermalPlant（600 s、解析解あり）です。前進 Euler は FMPy の Euler と、式を Python で書いた右辺と、どちらとも全桁同じでした（22 件の比較）。RK4 は 240 回で 1.666e-05 K ですが、剛くない 1 変数の線形な問題なので、優劣は示しません。後退 Euler は、FMU が方向微分を出さない（`providesDirectionalDerivative` は false、L3-6）ため差分のJacobianを使い、1 刻みに 5 回前後の呼び出しです。

| 積分器 | 設定 | 導関数の呼び出し | 最大差 K |
| --- | --- | --- | --- |
| Euler | h = 30 s | 20 | 3.178 |
| Euler | h = 10 s | 60 | 0.9601 |
| RK4 | h = 30 s | 80 | 0.001587 |
| RK4 | h = 10 s | 240 | 1.666e-05 |
| RK4 | h = 3 s | 800 | 1.273e-07 |
| Dormand-Prince 5(4) | rtol = 0.001, atol = 1e-06 | 37 | 0.04496 |
| Dormand-Prince 5(4) | rtol = 1e-06, atol = 1e-09 | 79 | 5.998e-05 |
| Dormand-Prince 5(4) | rtol = 1e-09, atol = 1e-12 | 265 | 6.633e-08 |
| Backward Euler | h = 30 s | 100 | 2.447 |
| Backward Euler | h = 10 s | 300 | 0.8832 |
| FMPy CVode（ME の FMU） | relative_tolerance = 0.001 | （数えていない） | 0.128 |
| FMPy CVode（ME の FMU） | relative_tolerance = 1e-06 | （数えていない） | 0.001483 |
| FMPy CVode（ME の FMU） | relative_tolerance = 1e-08 | （数えていない） | 7.595e-06 |

![呼び出し回数と最大差（log10）](../../../data/solver-borrow/borrowed_error_vs_calls.svg)

## 経路 3: CS の FMU として渡す（逆向き）

CS の FMU は、積分器ごと包んで渡します。借りるのは「モデルとソルバーの組」で、ソルバーだけは取り出せません（L3-5）。取り込み側の許容誤差も FMU の中の CVODE には届かず、L3-6 の表では 1e-3 でも 1e-10 でも最大差は 0.0005793 K でした。安定はマスターの仕事です（L3-7）。

## 経路 4: 連成ライブラリを介す

preCICE の公式の説明は、既存のソルバーを結ぶ「最小侵襲」の連成で、数値手法の詳細は文書に載せないというものです [602]。時間の進め方は参加者が持ち、時間窓より小さい刻み（サブサイクリング）も自由で、窓の終わりで同期します [544]。窓の途中の値を補間する waveform は公式にあり、`waveform-degree` で次数を選びます。serial-explicit で使えるのは 2 番目の参加者だけです [544]。Aitken や IQN-ILS の加速は、反復の収束を速めるものです [543]。

したがって preCICE については、「連成ソフトからソルバーを流用する」は正確ではありません。貸すのは境界の値の交換・補間・加速です。MpCCI など他の連成ソフトは【未確認】です。

## 経路 5: ツールの中で選ぶ

OpenModelica は SUNDIALS の CVODE・IDA を同梱し（L3-1）、Rumoca は diffsol の BDF を使います（L3-4）。ツールがすでに借りたものを、利用者は選ぶだけです。Modelica の `external "C"` は C89 と FORTRAN 77 の外部関数を呼ぶ仕組みで、状態を持つものは外部オブジェクトにします [604]。部品から外部の積分器を呼ぶ形は未実行です。

## 借りるときの落とし穴

**イベント。** SciPy の `solve_ivp` は `events` の符号変化を 1 刻みごとに見るので、1 刻みに複数回の零点があると見落とすと公式が書きます [603]。RoomControl の ME の FMU をイベント処理のない自作の RK4 に渡すと、切替は 0 回で、温度は暖房の定常（308.15 K）へ向かいました。刻みの終わりで事象指標を見る処理を足すと、1 s 刻みで 127 回、10 s 刻みで 124 回です。1 s 刻みでも、切替の遅れが積み上がり、最大の誤差は 137.6 s でした（L3-6）。

| 方法 | 刻み s | 切替 / 厳密 | 最後の温度 K |
| --- | --- | --- | --- |
| RK4、イベントの処理なし | 10 | 0 / 127 | 308.15 |
| RK4、刻みの終わりで事象指標を見る | 10 | 124 / 127 | 293.53 |
| RK4、刻みの終わりで事象指標を見る | 1 | 127 / 127 | 293.54 |

**再初期化（S135 の宿題）。** L3-6 の RoomControl は、FMPy 0.3.26 の CVode で 68 回しか切り替わりませんでした。切り分けた結果です。

- FMPy 0.3.26 は、イベントのあとに CVode を初期化し直すのを、FMU が状態値か公称値の変化を返したときだけにします [377]。RoomControl のイベントは離散変数 `heater` を変えて導関数を切り替えますが、状態は変えません。
- 初期化し直す包みを実行中に足すと（ライブラリは書き換えていません）127 回です。最大刻みを短くするだけでは、100 s で 106 回、10 s で 125 回にとどまります。
- FMPy 0.3.30 のリリースに「Always reset solver after event」があり [601]、0.3.32 は毎回初期化し直し [600]、手元で 127 回でした。

| FMPy | 変更 | 切替 / 厳密 |
| --- | --- | --- |
| 0.3.26 | そのまま | 68 / 127 |
| 0.3.26 | 最大刻みを 100 s にする | 106 / 127 |
| 0.3.26 | 最大刻みを 10 s にする | 125 / 127 |
| 0.3.26 | イベントのたびに CVode を初期化し直す（包みで足した） | 127 / 127 |
| 0.3.32 | そのまま | 127 / 127 |

SUNDIALS の手引きは、右辺に跳びがあるときは不連続点で止めて `CVodeReInit` で再開するのが普通で、再初期化は保存した解の履歴を捨てると書きます [361]。原因は、状態が変わらないイベントのあとに初期化し直さない版だったことと読めます。履歴が残るとなぜ根を見落とすのかは【未確認】です。不具合とは断定せず、版による違いとして書きます。

**同じ型の原因（S131 の宿題）。** 32 章の「CVODE 版 0.0127 K」は、OpenModelica 1.27.2 の CS の FMU（CVODE）の PID 閉ループを、C 製の FMU と比べた差です。`cvode_solver_fmi_step` は、イベントの直後か最初の呼び出しのときだけ CVODE を初期化し直し、入力が通信点で変わっても初期化しません [371]。FMU に同梱のソースの 1 行を書き換え、`fmi2DoStep` ごとに初期化し直す FMU を cmake で作ると、S017 の診断で −0.042 K だった切替の刻みの差は 0.00101 K、閉ループの最大差は 0.0005831 K に下がりました。32 章の本文に書きました。

| FMU（閉ループは C 製との最大差） | 閉ループ K | 6 刻み目の差 K | 20 刻み目の差 K |
| --- | --- | --- | --- |
| OpenModelica の CS（既定、前進 Euler） | 0.02391 | 0.103 | 0.752 |
| OpenModelica の CS（CVODE） | 0.01272 | -0.0421 | -0.0108 |
| OpenModelica の CS（CVODE、fmi2DoStep ごとに初期化し直す） | 0.0005831 | 0.00101 | -0.000827 |

**DAE。** `solve_ivp` は ODE の系を解きます [603]。ME の FMU は、導関数と代数的な局所変数をともに返す関数で書かれ [450]、積分器が見るのは導関数です。式だけを借りるなら、代数方程式を先に消します（L2-6）。

**Jacobian。** SciPy の文書は、Jacobianを渡すほうがよく、渡さなければ差分で近似すると書きます [603]。状態が n 個なら、差分のJacobianは導関数の呼び出し n + 1 回です。

**許容誤差と単位。** FMU は状態の公称値を返す関数を持ちますが [174]、自作の積分器は公称値を知らないので、`atol` は自分で決めます。温度を K で渡すと、20 ℃のとき `rtol` が掛かる値は ℃の約 15 倍（293.15 / 20）です（筆者の算術）。

**ライセンス。** SUNDIALS は BSD-3-Clause [374]、FMPy は BSD-2-Clause [605]、preCICE は LGPL-3.0 で、閉じたソルバーからも使えると公式が書きます [602]。法的な助言ではありません。

## 数値例（この教材で実行したもの）

表は、手元の OpenModelica 1.27.2 と FMPy 0.3.26・0.3.32（2026-12-17）で、FMU を一時フォルダに書き出して動かした結果です。自作の積分器は既存の関数を呼ぶだけです。SciPy・SUNDIALS を直接呼ぶ実行と、preCICE の実行は未実行です。

```bash
<FMPy 0.3.26 の python> src/Modelica/solver-experiments/refresh_solver_borrow.py     # omc、cmake、C コンパイラが要る
<FMPy 0.3.32 の python> src/Modelica/solver-experiments/refresh_solver_borrow.py --parts cvode
python3 src/Python/figures/fig_solver_borrow.py                                       # CSV から図と照合の表を作る
python3 -m unittest tests/test_solver_borrow_results.py
```

値は [`data/solver-borrow/`](../../../data/solver-borrow/rhs_borrow.csv) にあります。

## よくある誤り

- 「CS の FMU の CVODE も、取り込み側の許容誤差で決まる」: 決まるのは ME だけです。確認: 同じ許容誤差を ME と CS に渡します。
- 「導関数を渡せば、FMU のイベントも処理される」: 積分器は右辺しか見ません。確認: イベントのある FMU で切替の数を厳密解と比べます。
- 「切替の数が合わないのは、刻みが粗いから」: 0.3.26 の CVode は最大刻み 10 s でも 125 回です。確認: 刻みを縮めても合わなければ、再初期化を疑います。
- 「preCICE を使えば、相手の積分器を使える」: 積分は各参加者が行います [602]、[544]。

## もっと深く

- 前のページ: [L3-8](l3-8-solver-in-other-cae.md)、[L3-7](l3-7-master-algorithm.md)
- 関連: [L2-5](l2-5-implicit-newton.md)（Jacobian）、[L2-6](l2-6-dae-math.md)（DAE）、[L1-7](l1-7-dae-events.md)（イベント）
- ツール別: [L3-3](l3-3-libraries.md)

## 出典

- 確認日: 2026-12-17。omc 1.27.2、FMPy 0.3.26・0.3.32 は手元で実行（2026-12-17）。
- [174] [FMI 2.0.5 Model Exchange の API（`3_2_model_exchange_api.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_2_model_exchange_api.adoc)（確認日 2026-12-17。`fmi2GetNominalsOfContinuousStates`、`fmi2GetDirectionalDerivative`。本文を取得）。
- [361] [SUNDIALS v7.9.0 CVODE Usage（`Usage/index.rst`）](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Usage/index.rst)（確認日 2026-12-17。`CVodeReInit` と右辺の跳び。本文を取得）。
- [371] [OpenModelica v1.27.2 `cvode_solver.c`](https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/cvode_solver.c)（確認日 2026-12-17。`cvode_solver_fmi_step`、1020 行。本文を取得）。
- [374] [SUNDIALS v7.9.0 `LICENSE`](https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/LICENSE)（確認日 2026-12-17。BSD 3-Clause。本文を取得）。
- [377] [FMPy v0.3.26 `simulation.py`](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/simulation.py)（確認日 2026-12-17。イベント後の `reset_solver`。本文を取得）。
- [450] [FMI 2.0.5 Model Exchange の数式（`3_1_model_exchange_math.adoc`）](https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_1_model_exchange_math.adoc)（確認日 2026-12-17。ME の方程式 `f_sim`。本文を取得）。
- [457] [FMPy v0.3.26 `sundials/__init__.py`](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/sundials/__init__.py)（確認日 2026-12-17。公称値からの絶対許容誤差、`reset`。本文を取得）。
- [543] [preCICE 文書: Acceleration configuration](https://precice.org/docs/configuration/basics/acceleration/)（確認日 2026-12-17。加速の種類。本文を取得）。
- [544] [preCICE 文書: Waveform iteration for time interpolation of coupling data](https://precice.org/docs/couple-your-code/advanced/waveform/)（確認日 2026-12-17。サブサイクリング、`waveform-degree`、serial-explicit。本文を取得）。
- [600] [FMPy v0.3.32 `simulation.py`](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.32/src/fmpy/simulation.py)（確認日 2026-12-17。イベント後に毎回 `solver.reset`。本文を取得）。
- [601] [FMPy v0.3.30 のリリース（GitHub API）](https://api.github.com/repos/CATIA-Systems/FMPy/releases/tags/v0.3.30)（確認日 2026-12-17。「Always reset solver after event」。API の応答を取得）。
- [602] [preCICE 文書: The preCICE documentation（overview）](https://precice.org/docs/fundamentals/overview/)（確認日 2026-12-17。最小侵襲、既存のソルバーを結ぶ、LGPL3。本文を取得）。
- [603] [SciPy 1.18.0: `scipy.integrate.solve_ivp`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html)（確認日 2026-12-17。`events`、Jacobian、ODE の系。本文を取得）。
- [604] [Modelica 言語仕様 3.6: Functions（§12.9 外部関数）](https://specification.modelica.org/maint/3.6/functions.html)（確認日 2026-12-17。C89・FORTRAN 77、外部オブジェクト。本文を取得）。
- [605] [FMPy v0.3.26 `LICENSE.txt`](https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/LICENSE.txt)（確認日 2026-12-17。2-Clause BSD。本文を取得）。
- 【未確認】MpCCI・MUSCLE3・DACCOSIM など、preCICE 以外の連成ソフトの公式の記述。SciPy・SUNDIALS・Julia の積分器に FMU の導関数を渡す実行。`external "C"` から外部の積分器を呼ぶ実行。FMPy 0.3.27〜0.3.29 の実行（ソースの有無だけ確かめた）。CVode が履歴を残したまま根を見落とす数値的な仕組み。OpenModelica の CS の FMU が入力の変化で初期化し直さないことの、上流の意図。
