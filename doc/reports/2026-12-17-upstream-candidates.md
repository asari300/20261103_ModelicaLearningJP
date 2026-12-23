# 上流への報告の候補（まとめだけ。外部へは送っていない）

- 日付: 2026-12-17（S158）
- 所有者の判断: 「まとめるだけ」。OpenModelica・Rumoca・FMPy の issue の作成・コメント・メール・フォーラムへの投稿はしていない。既存の issue の検索と読み取り（GitHub の API の GET と `curl -sL`）だけをした。
- 対象: 掘り下げ資料（ソルバー L3-1・L3-4・L3-5・L3-9、最適化 L3-1・L3-2）の手元の実行で見つけた、上流の挙動と文書の食い違い 6 件と、直っている 1 件（S165 で 7 を足した。最適化 L1-15）。
- 手元の版: OpenModelica 1.27.2（リリース 2026-10-30）、Rumoca 0.10.4、FMPy 0.3.26。上流の最新は OpenModelica の master（v2.0.0-dev、2026-12-01、v1.28.0-dev.beta.1、2026-12-04）、Rumoca v0.11.1（2026-12-09）、FMPy 0.3.32（2026-09-09）。

## 先に読むところ

| # | 候補 | 1.27.2（手元）で | master で | 報告するなら |
| --- | --- | --- | --- | --- |
| 1 | CVODE の旗の値が逆に働く | 今回もう一度実行して再現 | ソースが直っている（PR #16425、2026-08-25）。実行は未 | 不要（直っている）。1.27.x への修正の取り込みを聞く余地だけ |
| 2 | CS FMU が入力の変化で CVODE を初期化し直さない | 2026-12-17 に実行（同梱ソースの書き換えで差が縮む） | 該当の関数が消えた（PR #17800、2026-11-04）。実行は未 | 不要に近い。最新版での実行の確認が先 |
| 3 | `-override` と `-overrideFile` の説明と実装 | 今回もう一度実行して再現 | 説明文が同じまま（`simulation_options.c` 666 行） | 文書だけの小さな報告になりうる |
| 4 | `fmi2SetFMUstate` の後にパラメータが壊れる | 2026-12-17 に実行（再現） | 保存の書き方が変わっている（ソースを読んだだけ） | 最新版での実行の確認が先 |
| 5 | 方向微分が true なのに「not implemented」 | 2026-12-17 に実行（再現） | 関連の修正が複数あるが、同じ症状かは未確認 | 最新版での実行の確認が先 |
| 6 | Rumoca の文書の不整合 | 0.10.4 を 2026-12-16 に実行 | 文書が同じ（main、2026-12-17 に取得） | 文書だけの小さな報告になりうる |
| 7 | 前進感度（IDA）がイベントのたびに 0 に戻る（S165） | 2026-12-17 に実行（再現。別実装の差分で裏づけ） | 同じ処理がある（ソースを読んだだけ） | 文書の制限の追記か要望。まだ送らない |
| 8 | OMNotebook の手引きのプロットの記述（Ptplot）とソース（OMPlot）（S172） | 手引きとソースを 2026-12-17・12-23 に読んだ（GUI は未実行） | 未確認（master のソースは読んでいない） | 文書だけの小さな報告になりうる。まだ送らない |
| 9 | `-s=euler`・`-s=rungekutta` の歩数の統計が、state event のたびに累積を足し直す（S178） | 2026-12-23 に実行（6 本で式が一致） | 未確認（ソースを読んでいない） | 統計の表示だけの小さな報告になりうる。まだ送らない |
| 付 | FMPy 0.3.26 のイベント後の再初期化 | 0.3.26 で再現 | 0.3.30 で直っている | 不要 |

どの候補も、実行体の入手・書き出した FMU・FMPy の実行をこの文書の作成のために全部やり直してはいない。今回もう一度動かしたのは、手元の omc だけで済む 1 と 3 の 2 件（数秒）。残りは、記録（`data/` の CSV と `provenance.json`、2026-12-16・17 の実行）を根拠にしている。

## 1. OpenModelica 1.27.2: CVODE の旗の値が、指定と逆に働く

- 何が起きるか: `-cvodeLinearMultistepMethod=CV_ADAMS` を渡すと BDF が、`CV_BDF` を渡すと Adams-Moulton が選ばれる。`-cvodeNonlinearSolverIteration` も同様で、`CV_ITER_NEWTON` を渡すと固定点反復が選ばれ、「BDF と固定点の組は勧めない」という警告が出る。
- 版と環境: OpenModelica 1.27.2（Linux x86_64）、MSL 4.1.0、`-s=cvode`。
- 原因の読み: 1.27.2 の `cvode_solver.c` の 363・367・393・397 行が `if (strcmp(旗の値, 名前))` と書かれている。`strcmp` は一致したとき 0 を返すので、条件が逆になる（読み。今回の実行の挙動と合う）。
- 最小の再現手順:
  1. `SolverExperiments.Stiff2`（`src/Modelica/solver-experiments/SolverExperiments.mo` の 5〜12 行）を `buildModel` する。
  2. `./SolverExperiments.Stiff2 -s=cvode -cvodeLinearMultistepMethod=CV_ADAMS -lv=LOG_SOLVER`
  3. ログの「CVODE linear multistep method」の行を見る。
  - 記録を作る側の手順は `src/Modelica/solver-experiments/refresh_solver_om.py` の 223〜226 行（4 つの旗の組）。
- 期待と実際: 期待は指定した名前（CV_ADAMS）が印字される。実際は CV_BDF（今回の実行、手元の omc 1.27.2）。`CV_BDF` を渡すと CV_ADAMS と印字され、Stiff2 の歩数が 581 から 9419 に増える。
- 根拠のデータ: `data/solver-om/flags.csv` の 12〜15 行（歩数・f 評価・最大誤差と、印字された方法）。教材の記述は `book/deep-dive/solvers/l3-1-openmodelica-solvers.md` の 143〜154 行と 179 行。
- 付随の観察: 同じソースの 441 行は、ログの「CVODE maximum integration order」に反復法の名前（CV_ITER_NEWTON など）を出す（今回のログで確認）。次数でなく反復法を出す文言のずれに見えるが、意図は未確認。master にも同じ文言がある（`cvode_solver.c` の 536 行）。
- 上流の既存の報告: 検索語 `cvodeLinearMultistepMethod`・`cvodeNonlinearSolverIteration`・`CVODE strcmp`（2026-12-17、GitHub の issue 検索）。この不具合そのものを述べた issue は見つからなかった。ただし PR #16425「wasm-jit: symSolver and the CVODE method flags」（2026-08-25 に master へマージ）の説明に「`cvodeGetConfig` compared those values with `strcmp(...)` and no `== 0`, so `CV_BDF` selected CV_ADAMS」と書かれている（https://github.com/OpenModelica/OpenModelica/pull/16425）。
- 最新版で直っているか: master の `cvode_solver.c`（2026-12-17 に取得）は 458・462・488・492 行が `== 0` になっている（ソースを読んだ。master の実行体は動かしていない）。v1.27.2 のタグは修正前の形。1.27 系の保守の版（1.27.3 など）に入るかは【未確認】。
- 確からしさ: 高い。ソースの読みと、手元の実行（ログの印字）と、上流の PR の説明の 3 つが一致する。私たちの使い方の誤りの可能性は低い。
- 報告先: OpenModelica/OpenModelica（ただし master で直っているので、新規の報告は不要）。

## 2. OpenModelica 1.27.2: CS の FMU が、入力の変化で CVODE を初期化し直さない

- 何が起きるか: `--fmiFlags=s:cvode` で書き出した Co-Simulation の FMU は、`fmi2DoStep` の前に入力が変わっても CVODE を初期化し直さない。初期化し直すのは、イベントの直後と最初の呼び出しだけ。入力が刻みの途中の通信点で跳ぶ閉ループでは、跳びの前の履歴を持ち越す。
- 版と環境: OpenModelica 1.27.2、書き出しは `buildModelFMU(..., fmuType="cs")` と `--fmiFlags=s:cvode`、取り込みは FMPy 0.3.26、ThermalPlant の PID 閉ループ。
- 原因の読み: 1.27.2 の `cvode_solver.c` の 1020 行 `if (solverInfo->didEventStep || !cvodeData->isInitialized)    // TODO Save if we have had an event`。関数は 1005 行の `cvode_solver_fmi_step`。
- 最小の再現手順:
  1. `python3 src/Modelica/solver-experiments/refresh_solver_borrow.py --parts cs`（omc・cmake・C コンパイラと FMPy が要る）。
  2. このスクリプトは、書き出した FMU の同梱ソースの 1 行（上の 1020 行の条件に `1 ||` を足す。`PATCH_OLD`・`PATCH_NEW` は同スクリプトの 51〜52 行）を書き換え、`reinit_fmu`（299〜319 行）が cmake で作り直し、元の FMU と閉ループを比べる。
- 期待と実際: 期待は、入力が跳ぶ通信点の前後で、C 製の厳密な FMU に近い。実際は、閉ループの最大差が CVODE の FMU で 0.01272 K、毎回初期化し直す書き換えで 0.0005831 K。入力が変わる直後の刻み（5〜7 刻み目）の差は -0.0421 K から 0.00101 K に縮む。
- 根拠のデータ: `data/solver-borrow/cs_reinit.csv` の 3〜5 行、`data/solver-borrow/provenance.json` の `cs_patch`。教材は `book/deep-dive/solvers/l3-9-borrowing-solvers.md` の 91〜97 行と、32 章の【未確認】の行。
- 上流の既存の報告: 検索語 `FMU cvode reinit input`・`fmi2DoStep CVODE input change`（2026-12-17）。同じ症状の issue は見つからなかった。近い話は次のとおり。
  - PR #17800「[RT] Use the CVODE step of the simulation in FMUs」（2026-11-04 マージ）は、`cvode_solver_fmi_step` を消してシミュレーションと同じ `cvode_solver_step` を使うようにした。説明は「FMU stops CVODE at the communication point, because its inputs can change there」。
  - Issue #17749「C FMUs do not use the same solver code as the simulation」（open、2026-11-03）。
  - PR #17808「[RT] Restart CVODE after FMI 3.0 CS Event Mode」（2026-11-04）。
- 最新版で直っているか: `cvode_solver_fmi_step` は master のソースにない（2026-12-17 に確認）。master の `fmu_model_interface.c` は `fmi2DoStep` の先頭で `didEventStep` を立てる条件が `_step_event || _tunable_dirty || _tunable_applied` などで、入力の変化だけで初期化し直すのかは読み切れていない。実行して差を測っていないので【未確認】。
- 確からしさ: 中。1 行の書き換えで差が 20 分の 1 になったことは再現するが、「毎回初期化し直す」は刻み幅の履歴も毎回捨てるので、改善のすべてが入力の跳びへの対応かは切り分けていない。入力を通信点で跳ばす使い方自体は FMI の想定内だが、`canInterpolateInputs` を宣言した FMU がどう扱うべきかは仕様の読み次第で、設計の意図は未確認。
- 報告先: OpenModelica/OpenModelica（master で作り直されているので、報告の前に master の FMU で同じ差が出るかの確認が先）。

## 3. OpenModelica: `-override` と `-overrideFile` の説明と実装の食い違い

- 何が起きるか: 説明文は「`-overrideFile` は `-override` と一緒に使えない」と言うが、実行体は両方を受け付け、同じ名前はファイルの値が勝つ。同じ名前を 2 回指定したという警告は出る。
- 版と環境: OpenModelica 1.27.2、`OptimizationExperiments.OverrideProbe`（`src/Modelica/optimization-experiments/OptimizationExperiments.mo` の 40 行から）。
- 最小の再現手順:
  1. `OverrideProbe` を `buildModel` し、`printf 'a=4\ng=3\n' > ov.txt` を作る。
  2. `./OptimizationExperiments.OverrideProbe -override=a=5 -overrideFile=ov.txt -r=o.csv -outputFormat=csv`
  3. 警告「You are overriding variable: a=5 again with a=4.」が出て、終了コードは 0、`y_a` が 4 になる（今回の実行、手元）。
  - 記録を作る側は `src/Modelica/optimization-experiments/refresh_optimization_om.py` の 126 行（`both`）。
- 期待と実際: 説明文（`simulation_options.c` の 629 行、「Note that: -overrideFile CANNOT be used with -override.」）では併用不可。実際は併用でき、ファイルが勝つ。実行体のソースは 1091〜1093 行で両方の旗を読んで `doOverride` に渡す（`simulation_input_xml.c`）。
- 根拠のデータ: `data/optimization-om/override_probe.csv` の 15 行。教材は `book/deep-dive/optimization/l3-1-omc-override-sweep.md` の 64 行。
- 上流の既存の報告: 検索語 `overrideFile`・`"-override" "-overrideFile" combine`（2026-12-17）。Issue #5696「[RUNTIME] Allow to combine -override and -overrideFile as otherwise it won't work from OMEdit」（closed、2020-06-27）が、併用を許す変更を求めている。併用は意図された挙動で、説明文が古いだけと読める。説明文の食い違いを指す issue は見つからなかった。
- 最新版で直っているか: master の `simulation_options.c` の 666 行に同じ文言が残っている（2026-12-17 に取得）。直っていない。
- 確からしさ: 高い（文書だけの問題）。実装の挙動は 2020 年の issue で意図されたものと見えるので、不具合ではなく説明文の更新の提案になる。別の観察として、数値でない値（`a=abc`）や存在しない名前が警告だけで終了コード 0 になるのは、設計の選択かもしれず、不具合とは扱わない。
- 報告先: OpenModelica/OpenModelica（説明文の 1 行の修正の提案）。

## 4. OpenModelica 1.27.2: `fmi2SetFMUstate` の後にパラメータが壊れる

- 何が起きるか: `fmi2GetFMUstate` で取った状態を `fmi2SetFMUstate` で戻すと、パラメータ `C`・`G` が 1e-300 未満の値になり、CS では次の `fmi2DoStep` が `fmi2Error` を返す。`-d=fmuExperimental` で能力フラグを true にした FMU でも同じ。
- 版と環境: OpenModelica 1.27.2、`ThermalPlant` を CS と ME で書き出し、FMPy 0.3.26 から呼ぶ。
- 原因の読み（確定していない）: 1.27.2 の `fmu2_model_interface.c` の 1364〜1365 行は、保存するパラメータを実行時の値でなく `attribute.start.data` から写す。1406 行以降の `fmi2SetFMUstate` はその値でパラメータを上書きする。
- 最小の再現手順: `<FMPy を入れた python> src/Modelica/optimization-experiments/refresh_optimization_fmi.py`（omc と cc が要る）。呼び出しの部分は同ファイルの 270〜280 行。
- 期待と実際: 期待は、戻した直後に `C`・`G` が保存時の値（1000・10）。実際は 1e-300 未満。能力フラグが false の FMU でも `fmi2GetFMUstate` は `fmi2OK` を返す（仕様は true のときだけサポート）。
- 根拠のデータ: `data/optimization-fmi/fmi_calls.csv` の 5〜9 行と ME の行、`data/optimization-fmi/mpc_replay.csv` の 4 行（1 候補目の終端が 2.65e+07 K、2 候補目で `fmi2DoStep` が失敗）と 5 行（`fmi2SetReal` で入れ直すと流し直しと一致）。教材は `book/deep-dive/optimization/l3-2-fmi-flags.md` の 66〜77 行、117 行。
- 上流の既存の報告: 検索語 `fmi2SetFMUstate`（2026-12-17）。近い issue・PR がある。
  - Issue #15216「FMU State Restoration fails」（closed）と PR #15915「preserve init-time parameter values through fmi2SetFMUstate」（master に 2026-06-26 マージ）。こちらは「戻したとき、初期化で設定した新しいパラメータが保存値で上書きされる」問題で、私たちの症状（値が 0 に近くなる）とは別に見える。
  - PR #16027「Reinitialize solver after fmi2SetFMUstate」（master に 2026-07-14 マージ）。
  - Issue #18177「FMI 2.0 CS: getFMUstate/setFMUstate does not reproduce trajectory after restore (CVODE)」（open、2026-11-18）。CVODE の履歴が状態に入るかを聞いている。
  - 私たちの症状（保存時の値が開始値の属性から写される）をそのまま述べた issue は見つからなかった。
- 最新版で直っているか: v1.27.2 のソースは 15915 と 16027 の変更を含まない（1406 行以降に再初期化も再適用もない）。master の `fmu_model_interface.c` の 2580 行は、保存するパラメータを `simulationInfo->realParameter[i]`（実行時の値）から写す形になっている（ソースを読んだだけ。master の実行体は動かしていない）。実行して確かめるまで【未確認】。
- 確からしさ: 中。1.27.2 で値が壊れることは実行で再現しているが、原因の読み（開始値の属性から写す）は確定していない。`fixed` のパラメータを初期化の後に触る使い方や、`-d=fmuExperimental` の実験的な機能の範囲かもしれない。
- 報告先: OpenModelica/OpenModelica（master で直っている可能性が高く、報告の前に master の FMU での確認が先）。

## 5. OpenModelica 1.27.2: 方向微分が `modelDescription.xml` で true なのに「Function not implemented」

- 何が起きるか: `-d=fmuExperimental` で書き出した CS の FMU は `providesDirectionalDerivative="true"` と宣言するが、`fmi2GetDirectionalDerivative` を呼ぶと `fmi2Error`（ログ「Function not implemented.」）が返る。
- 版と環境: OpenModelica 1.27.2、`ThermalPlant` の CS（`-d=fmuExperimental`）、FMPy 0.3.26。
- 原因の読み: `fmu2_model_interface.c` の 1749〜1750 行 `if (!comp->_has_jacobian) return unsupportedFunction(...)`。`_has_jacobian` は 683〜690 行で、`initialPartialFMIDER` が非 NULL で成功したときだけ 1 になる。この FMU には Jacobian が生成されていない。宣言（書き出しのテンプレート）と、実行時の Jacobian の有無が別々に決まる。
- 最小の再現手順: `src/Modelica/optimization-experiments/refresh_optimization_fmi.py`（252〜262 行で呼び、`-d=fmuExperimental` を足した書き出しは同ファイルの 94 行）。
- 期待と実際: 期待は、宣言が true なら値か、少なくとも宣言と合う振る舞い。実際は `fmi2Error`。`--generateDynamicJacobian=symbolic` を足しても同じだった（教材の記述。この文書のためにはやり直していない）。
- 根拠のデータ: `data/optimization-fmi/fmi_calls.csv` の 7 行（CS、宣言 true、error 3）と 4 行・10 行（宣言 false でも同じ応答）、`data/optimization-fmi/capability_flags.csv`。教材は `book/deep-dive/optimization/l3-2-fmi-flags.md` の 29 行・89 行・117 行。
- 上流の既存の報告: 検索語 `providesDirectionalDerivative`・`fmi2GetDirectionalDerivative`・`"Function not implemented" fmi2`（2026-12-17）。同じ症状の issue は見つからなかった。関連は次のとおり。
  - Issue #7371「Directional Derivatives - FMUs for Co-Simulation」（open、2021-04-12）。コメントに「OpenModelica does only support directional derivatives for model exchange FMUs at the moment」とあり、CS の対応が要望として残っている。
  - Issue #18896（closed、2026-12-16）。初期化モードで 0 を `fmi2OK` で返す件で、別の問題。
  - PR #17913（2026-11-09）。Jacobian にない変数の方向微分の件。
- 最新版で直っているか: master の `fmu2_model_interface.c` は 346 行に縮み、実装は `fmu_model_interface.c` に移っている（`_has_jacobian` の設定は 1819〜1826 行）。同じ呼び出しが成功するかは実行していないので【未確認】。
- 確からしさ: 中から低い。`-d=fmuExperimental` は実験的な旗で、宣言が true になることを保証していないかもしれない。方向微分に必要な旗が `--generateDynamicJacobian` 以外にあり、私たちの使い方が足りない可能性も残る。別のモデルで値が返るかも未確認。
- 報告先: OpenModelica/OpenModelica（#7371 へのコメントの形が自然。ただしコメントもしない）。

## 6. Rumoca: 文書の不整合

- 何が起きるか: 文書の中で、直接の CLI の実行が `experiment(StopTime=...)` を使うかの記述が食い違う。実行は使う。
  - `docs/user-guide/src/language/support-status.md` の 44 行は「Direct CLI runs ignore `experiment` stop time」と書く。
  - 同じ文書集の `docs/user-guide/src/tools/cli.md` の 42 行は、`--t-end` の既定が「model's `experiment(StopTime)`、なければ開始の 1 時間単位後」と書き、`docs/user-guide/src/simulation/solvers.md` は「native direct CLI runs take end time from `--t-end`, else `StopTime`, else 1.0 s」と書く。
- 版と環境: Rumoca 0.10.4（リリースの実行体、SHA-256 が CI のピンと一致、Linux x86_64）。
- 最小の再現手順:
  1. `experiment(StopTime=5)` を持つモデル（`src/Modelica/solver-experiments/SolverExperiments.mo` の `Stiff2`）で、`rumoca sim <モデル> --dt 0.01`（`--t-end` なし）を動かす。
  2. 出力の最後の時刻が 5 になる（`StopTime` を使った）。
  - 記録を作る側は `src/Modelica/solver-experiments/refresh_solver_rumoca.py` の 227〜232 行。実行体は手元にないので、今回はやり直していない（2026-12-16 の記録を使う）。
- 期待と実際: 期待は文書どうしが同じことを言う。実際は `support-status.md` だけが逆。実行は `cli.md` と `solvers.md` の側と合う。
- 付随の食い違い（小）: `--rtol`・`--atol` は `--help` にあるが、`cli.md` の表にない（v0.10.4 と main で確認）。
- 根拠のデータ: `data/solver-rumoca/flags.csv` の 8 行（annotation StopTime=5、`--t-end` なし、501 行、最後の時刻 5）。教材は `book/deep-dive/solvers/l3-4-rumoca-solvers.md` の 53 行。
- 上流の既存の報告: 検索語 `StopTime`・`support-status`・`rtol atol`・`documentation inconsistent`（CogniPilot/rumoca、2026-12-17）。この食い違いを述べた issue は見つからなかった。
- 最新版で直っているか: main の `support-status.md` は v0.10.4 と同じ本文（`diff` で差なし。2026-12-17 に取得）。v0.11.0・v0.11.1 の実行体の挙動は動かしていないので【未確認】（文書だけが残っている可能性）。
- 確からしさ: 高い（文書の字面の食い違い）。実行の挙動は 0.10.4 の記録で確かめた。
- 報告先: CogniPilot/rumoca。

## 7. OpenModelica 1.27.2: 前進感度（IDA、`-idaSensitivity`）が、イベントのたびに 0 に戻る（S165）

- 何が起きるか: イベント（サーモスタットの切り替え）を持つモデルで `$Sensitivities.<p>.<x>` を出すと、イベントより前の感度は捨てられ、直近のイベントから積分し直した値になる。イベントの時刻が `p` に依存する分も含まれない。手引きにこの制限の記述があるかは確かめていない【未確認】。
- 版と環境: OpenModelica 1.27.2、`-s=ida -idaSensitivity`、`--calculateSensitivities`。`ExtraExperiments.mo` の `Thermostat`（1R1C、下限 20・上限 21 °C、`Qmax` 3000 W、21600 s）。
- 原因の読み: v1.27.2 の `OMCompiler/SimulationRuntime/c/simulation/solver/ida_solver.c` の 781〜783 行で、イベントの後に `setInitialSolution = 0` とし、続く再初期化（786 行から）の 825〜833 行が、感度 `yS`・`ySp` を 0 に書いて `IDASensReInit` を呼ぶ。master にも同じ処理がある（844〜848 行付近。確認日 2026-12-17）。
- 最小の再現手順: `src/Modelica/optimization-experiments/refresh_optimization_extra_b.py` の `Thermostat`。omc で `--calculateSensitivities` つきにビルドし、`-s=ida -idaSensitivity` で 21600 s まで走らせ、`$Sensitivities.G.T` を `-override=G=<値>` の中心差分と比べる。
- 期待と実際: 期待は、イベントを越えても感度が経路の傾きに近いこと（または、越えられないという警告）。実際は、`G` の 3024 s で IDA が -3.93e-5、差分が +0.0091507（符号が逆）。21600 s で -0.0086053 対 -0.0247724。`Tlow` は IDA が 0、差分は 30.2（21600 s）。
  - 差分が正しいことは、切り替えの時刻を厳密に解く別の実装（標準ライブラリだけの Python）の差分が 6〜7 桁合うことで確かめた（`tests/test_optimization_new_pages_audit.py`）。
  - IDA の値は、切り替えの時刻を固定し、切り替えのたびに感度を 0 に戻して感度方程式を積分した値（-3.92e-5、-0.008605）と合う。戻さなければ -0.0405 と -0.137 で、IDA の値に合わない。許容誤差（`-tolerance` 1e-6〜1e-12）にも依らない。
- 根拠のデータ: `data/optimization-extra-b/omc_event_sens.csv`。教材は `book/deep-dive/optimization/l1-15-noise-events.md`。
- 上流の既存の報告: 検索語 `idaSensitivity`・`calculateSensitivities` と event・`IDASensReInit`（OpenModelica/OpenModelica の issue、2026-12-17）。同じ症状の issue は見つからなかった。関連は、#7280（`der(x)=a*x` で IDA の感度が 0。2021 年に closed）と #9403（MultiBody で感度が失敗。open）で、どちらも別の問題。
- 最新版で直っているか: master のソースに同じ 0 の書き込みがある（読んだだけ）。実行は未。
- 確からしさ: 事実（値の食い違いと、0 に戻すコード）は高い。ただし、再初期化で感度を 0 に戻すのは、ジャンプ条件を使わない実装の意図的な単純化かもしれない。バグでなく「未対応」の可能性がある。
- 報告先: OpenModelica/OpenModelica（文書の制限の追記か、機能の要望の形）。まだ送っていない。

## 8. OpenModelica 1.27.2: OMNotebook の手引きはプロットを Ptplot とするが、ソースは OMPlot を使う（S172）

- 何が起きるか: 利用者の手引き（OMNotebook の章、2026-12-17 に取得。この教材の `book/appendix/notebooks/omnotebook.md` の [870]）は、プロットを Ptplot で描くと読める記述を含む。v1.27.2 の `OMNotebook/OMNotebook/OMNotebookGUI/graphcell.cpp` は `OMPlot.h` を読み込み（61 行）、`PlotWindow` を作る（846 行）。Ptplot は出てこない。
- 版と環境: OpenModelica v1.27.2 のソース（raw.githubusercontent.com、確認日 2026-12-23）。GUI は実行していない。
- 最小の再現手順: 手引きの該当の節と `graphcell.cpp` を並べて読む。
- 期待と実際: 期待は、手引きがソースと合うこと。実際は、描画部品の名前が違う。手引きが古い記述を残しているだけで、挙動への影響は小さいと見られる。
- 根拠のデータ: `book/references.md` の [925]、`book/appendix/notebooks/omnotebook.md`。
- 上流の既存の報告: 検索していない【未確認】。
- 最新版で直っているか: 未確認（master のソースは読んでいない）。
- 確からしさ: ソースの事実は高い。手引きの文の読み方は中（「古い記述が残る可能性」と書いたのはこの教材で、手引きの全文の照合は 1 回）。
- 報告先: OpenModelica/OpenModelica-doc（文書の小さな修正）。まだ送っていない。

## 9. OpenModelica 1.27.2: `-s=euler` と `-s=rungekutta` の歩数の統計が、state event のたびに累積を足し直す（S178）

- 何が起きるか: `-s=euler` で RoomControl（86400 s、500 区間、state event 257 回）を解くと、統計の歩数が 99212 になる。メインループの「call solver from」の行は 757 回で、実際の歩数はこちら。`-s=rungekutta` も同じで、統計は 98237、実際は 755。
- 版と環境: OpenModelica 1.27.2（Linux x86_64）、MSL 4.1.0。2026-12-23、手元の omc（CI ではない）。
- 原因の読み（ソース。取得は 2026-12-23）: `perform_simulation.c.inc` の `saveIntegratorStats`（368〜374 行）が、state event のたびに `solverStatsTmp` を `solverStats` に足す。`euler_ex_step`（`solver_main.c` の 772〜795 行）は `solverStatsTmp` を増やすだけで、`resetSolverStats` は初期化（192・193 行）でしか呼ばれない。このため、足される値が累積のまま重なる。
- 確かめたこと: 6 本の実行（euler・rungekutta × 50・500・5000 区間）で、「イベントごとの累積呼び出し数の和 + 呼び出し数」が統計の歩数と完全に一致した（`data/open-causes-2026-12/euler_steps.csv`、`predicted_steps` と `reported_steps`）。
- 上流の既存の報告: 検索していない【未確認】。master で直っているかも読んでいない【未確認】。
- 報告: 統計の表示だけの小さな食い違い（解の値には影響しない）。まだ送らない。最新版での確認が先。

## 10. OpenModelica 1.27.2: `objective=` の式が最適化の問題に入っていないように見えた（1.28.0-dev.beta.2 では効く）（S194）

- 何が起きるか: 1.27.2 で `optimization` クラスの `objective=-x2`（反応器）と `objective=J`（部屋）を解くと、Ipopt の目的関数が 0.0000 のまま、または `isLagrange` の値と違った。同じファイルと手順を 1.28.0-dev.beta.2 で動かすと、反応器は -0.5578（`isMayer` の注釈と同じ）、部屋は 14.3191（`isLagrange` と同じ）になった（`data/open-causes-2026-12b/objective_forms.csv`）。
- 版と環境: 1.27.2 は S157 前後の記録（手元で再実行できない）。1.28.0-dev.beta.2+cmake は 2026-12-23 の手元の omc（CI ではない）。
- 読み: 1.27.2 から 1.28.0-dev の間に直った可能性が高い。1.27.2 での再実行は未で、手順の誤りが 1.27.2 に残っていた可能性は完全には消えない。
- 確からしさ: 1.28.0-dev で効くことは高い。原因の特定は【未確認】。
- 上流の既存の報告: 検索していない【未確認】。
- 報告: 直っているなら不要。まだ送らない。

## 11. OpenModelica 1.28.0-dev.beta.2: `-jacobianThreads` を実行体が受け付けない（S194）

- 何が起きるか: 1500 状態の鎖（`dassl`）の実行体に `-jacobianThreads=2` を渡すと、「invalid command line option」と使い方を出して終わる（2・4・8 のどれでも）。`-help` が挙げるスレッド関連の旗は `parmod*` だけ（`data/open-causes-2026-12b/jacobian_threads.csv`）。
- 版と環境: 1.28.0-dev.beta.2+cmake、MSL 4.1.0。2026-12-23、手元の omc。
- 注意: 教材のページ（L3-11）が引く手引きの旗の一覧に `-jacobianThreads` がある。手引きの記述が古いのか、この開発版で外されたのか、1.27.2 の実行体が受け付けたのかは【未確認】。
- 上流の既存の報告: 検索していない【未確認】。
- 報告: 小さな文書の食い違いの確認。まだ送らない。

## 12. OpenModelica 1.28.0-dev.beta.2: `-ls=umfpack` を渡すと、代数方程式のないモデルでも実行が失敗する（S194）

- 何が起きるか: 200 状態の ODE（代数方程式なし）と 40 未知数の線形ループの実行体に `-ls=umfpack` を渡すと、どちらも「Execution failed!」で終わる。`lapack`・`klu`・`totalpivot`・`lis` は動く（`data/open-causes-2026-12b/ls_scope.csv`）。旗は起動時に読まれ、選んだ解法が使えないと、使う場面がなくても失敗する。
- 版と環境: 1.28.0-dev.beta.2+cmake。2026-12-23、手元の omc。この配布物に UMFPACK が入っているかは調べていない【未確認】。
- 上流の既存の報告: 検索していない【未確認】。
- 報告: 構成の問題か、仕様かの確認が先。まだ送らない。

## 付. FMPy 0.3.26: 状態の変わらないイベントのあとで CVode を初期化し直さない（直っている）

- 何が起きたか: FMPy 0.3.26 は、イベントのあとに CVode を初期化し直すのを、FMU が状態値か公称値の変化を返したときだけにする（`simulation.py` の 1152・1176・1183 行）。RoomControl（離散変数だけが変わる）は、厳密な 127 回の切替のうち 68 回しか見つからなかった。
- 直っている: v0.3.30（2026-07-03）のリリースに「Always reset solver after event」（PR #870）。v0.3.32 の `simulation.py` はイベントのたびに `solver.reset(time)`（1204 行）で、手元で 127 回だった。
- 根拠のデータ: `data/solver-borrow/cvode_events.csv`、`book/deep-dive/solvers/l3-9-borrowing-solvers.md` の 75〜89 行。
- 関連の既存の報告: Issue #882「CVode ME simulation regressed in 0.3.30: `CV_TOO_CLOSE` on models with time events」（open、2026-07-07）。この修正の副作用の報告で、私たちの記録とは別。
- 報告: 不要。

## 全体の所見と、判断のための材料

- 12 件（S158 の時点の件数に、S165 で候補 7、S172 で候補 8、S178 で候補 9、S194 で候補 10〜12 を足した）のうち、1.27.2 の挙動が最新の master で直っていることが確かなのは 1 件（候補 1。PR #16425）と、FMPy の付の 1 件。候補 2・4 は master で該当のコードが作り直されており、直った見込みが高いが、実行で確かめていない。
- 今も残っていると確かめたのは、文書の 2 件（候補 3 の `simulation_options.c` の説明文、候補 6 の `support-status.md`）。どちらも小さく、実際の挙動への影響はない。
- 候補 5 は、最新版で同じ呼び出しが成功するかを確かめるまで、報告の価値を判断できない。
- 最新版の実行体（OpenModelica の nightly か v1.28.0-dev.beta.1、Rumoca v0.11.1）を手元に入れて、候補 2・4・5・6 を確かめ直すと、報告するかどうかを決められる。入れるかは所有者の判断。
- 検索は GitHub の issue 検索の API（2026-12-17 に実行。結果の件数は日々変わる）。「見つからなかった」は、その検索語の範囲でのこと。
- 出典（確認日 2026-12-17）: OpenModelica v1.27.2 と master の `cvode_solver.c`・`fmu2_model_interface.c`・`fmu_model_interface.c`・`simulation_options.c`・`simulation_input_xml.c`（raw.githubusercontent.com）。OpenModelica の PR #16425・#17800・#15915・#16027 と issue #5696・#7371・#17749・#18177・#18896（GitHub の API）。Rumoca の v0.10.4 と main の `support-status.md`・`cli.md`・`solvers.md`。FMPy v0.3.26 と v0.3.32 の `simulation.py`、v0.3.30 のリリースと issue #882。

## 付 2. OpenModelica 1.28.0-dev.beta.2: LOG_SOLVER の CVODE の設定の行で、次数の欄に反復の名前が出る（S196）

- 何が起きるか: `-lv=LOG_SOLVER` で `-s=cvode`（`-s=auto` でも同じ）を動かすと、「CVODE maximum integration order CV_ITER_NEWTON」という行が出て、少し後に「CVODE maximum integration order 5」が出る。前者は次数でなく、非線形反復の名前を印字している（`data/omc-version-drift-2026-12/logs/solver_defaults_head.txt` の 23 行と 31 行）。
- 版と環境: 1.28.0-dev.beta.2+cmake、MSL 4.1.0、`ModelicaLearningJP.RC`。2026-12-23、手元の omc。
- 注意: 1.27.2 の実行体で同じ行が出るかは確かめていない【未確認】。表示だけの食い違いで、結果の数字には影響しない見込み。
- 上流の既存の報告: 検索していない【未確認】。
- 報告: 表示の小さな食い違い。まだ送らない。

## S196 の追記（2026-12-23）

- 1.28.0-dev.beta.2 の実行（`doc/reports/2026-12-23-omc-1.28-drift.md`）で、候補 1（CVODE の旗の値）は実行で直っていた。候補 9 は euler の歩数の統計が直っていて、rungekutta は gbode の別名に替わっていた。候補 3 の `-override` の挙動（`override_probe.csv`）は 1.28.0-dev でも全桁同じ。候補 10 は S194 の確認のとおり。
- 候補 2・4・5（FMU）は FMPy が無く未実行。FMU の宣言（`canGetAndSetFMUstate` など）は 1.28.0-dev で変わっている。
- 送っていない。
