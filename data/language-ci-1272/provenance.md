# CI の omc 1.27.2 の診断の文面の写し

教材が引く 1.27.2 の診断の文面を、コミットする記録として置く。CI のログは 90 日で消える（保持期間の上限、`data/ci-run-numbers-2026-12/provenance.md`）ので、必要な行だけをここに写した。

## 出どころ

| 項目 | 値 |
| --- | --- |
| run | 52433045849（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・5294536（S254 のマージ） |
| 日付 | 2026-12-29（run の作成 02:26 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162197131834）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2（各モデルの先頭の行に印字される） |
| 元の行 | ノートの `LANG-DIAG|<モデル>|<行>` の形で標準出力に出る診断（996 行） |

## 取り方

- ログのうち `LANG-DIAG|` で始まる行（996 行）を集めた（ジョブのログの全文は保存しない）。
- ノートは、ブラウザの検査が例外と数えないよう、`Error:` を `Error -` に替えて出している。写しでは `Error:` に戻した。
- モデルごとに、最初のブロック（先頭の `omc OpenModelica 1.27.2` の行から、最初の `--- ` の見出しまで）を写した。見出しのあとは、`Failed to build model` と、clang の `error:` の行（ビルドの失敗）だけを写した。
- clang のコマンドの行（`clang -Os ...`）は写していない。220 字を超える行は、220 字で切って ` ...` を付けた。
- パスは、ノートが `<REPO>`・`<MSL>`・`<TMP>` に置き換えたまま。ログイン名・ホスト名・ランナーの内部のパスが無いことを、試験（`tests/test_language_diag.py`）が見る。

## 列

| 列 | 意味 |
| --- | --- |
| model | モデルの名前（`WallDirect(N=8)` のように、派生クラスの修飾がつく） |
| line | 元のブロックの中の行の順番（写さなかった行の番号は飛ぶ） |
| text | 行の文字列 |

## 使い方

- ファイル名に run の番号を入れた（`diag_run52433045849.csv`）。ほかの run の分は、同じフォルダに別のファイルとして足す。
- 写しているのは `arrays` の持ち分のモデルと、1.27.2 のコード生成の不具合（`RangeSizeB` など）の行。この資料の新しい `diag` のモデルの文面は、main に入ったあとの run まで【未確認】で、ここには無い。
- 試験は、ページが引く鍵の語（`Too few`・`Too many`・`out of bounds`・`Cannot resolve type`）が、この写しにあることを見る。

## run 52441958705（S259、2026-12-29）

ファイル: `diag_run52441958705.csv`（列は上と同じ。48 モデル、260 行）。`arrays` の持ち分の全モデル（L1-1・L1-2・L2-1。壊したモデルも、`columns:` の行も）を写した。

| 項目 | 値 |
| --- | --- |
| run | 52441958705（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・335b9c6（S258 のマージ） |
| 日付 | 2026-12-29（run の作成 03:34 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162226928925）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `LANG-DIAG|<モデル>|<行>`（1898 行）。同じモデルのブロックが 2〜8 回出る（ノートの節ごとに動かすため）。写すのは最初のブロック |

取り方（`data/language-arrays-audit-2026-12/extract_ci_1272.py`）:

- 上の run と同じ規則（`Error -` を `Error:` に戻す。最初のブロックだけ。320 字で切る）。
- 結果が出たモデルは、結果の csv の列を 1 行で出す `columns: …` の行がある（S258 が足した。30 個で切る）。最初のブロックが検査だけの実行（結果なし）のとき、同じモデルの後のブロックの `columns:` の行を 2 行目に足した（続く行の番号は 1 つずつずれる）。
- ビルドの失敗（`RangeSizeB`・`RangeProbeOriginal`）は、`Error: Error building simulator. Build log:` の見出しの行（その後ろの clang のコマンドの行は写さない）と、コンパイラの出力のうち `error:`・`note:`・`errors generated`・引用された 1 行とその下の `^` の行・`make:` の行だけを写した。
- ログイン名・ホスト名・ランナーの内部のパスが無いことを、試験（`tests/test_language_arrays_audit.py`）が見る。

読み取れること:

- 式と変数の数: 前の run と同じ（壁・`WallFaceFlux`・`WallSteady`・`WallSlice`・`WallIfN`・`CondLoad`・`SliceProbe`・`SizeInferred`・`SliceEnd`・`LayerTable`・`LayerFlat`・`NodeRecord`・`EnumProbe`・`BrokenRecordHalf`）。
- 壊したモデル 11 と、`WallDirect` の N = 1 のうち、1.27.2 の checkModel が `completed successfully` と式・変数の数を返すのは 5 つ（`BrokenMissingEq`・`BrokenExtraEq`・`BrokenRecordHalf`・`BrokenIfVarying`・`BrokenCondRef`（`withGain=false`））。このうち式の数が合わない 4 つの `Too few equations`・`Too many equations` は、実行の段で出る。名前・型・添字・大きさの誤り（残りの 6 つと N = 1）は、数が出る前に検査の段で止まる。
- `size((1:N) .- 1, 1)` のビルドの失敗は、宣言の無い関数 `add_alloc_integer_array_scalar` の呼び出し（`RangeSizeB`・`RangeProbeOriginal`）。
- 結果の csv に列が出なかった変数は `kSel`・`y`・`col`・`row`・`tail`、`SliceEnd` の全部。出たのは、状態と `der`、式で計算した変数（`kSum`・`sCol`・`sTail`・`b[1..3]`・`total`・`a.T`・`a.q`）。パラメータ（やその要素・スライス）にそのまま等しい変数が出ないという見え方だが、原因（別名の除去か、出力の絞りか）は【未確認】。

## run 52452157985（S262、2026-12-29）

ファイル: `diag_run52452157985.csv`（列は上と同じ。19 モデル、129 行）。`diag` の持ち分の全モデル（L1-5・L2-8。壊したモデルも、`columns:` の行も）を写した。`arrays` の分は上の節の run 52441958705。

| 項目 | 値 |
| --- | --- |
| run | 52452157985（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・e4b41bc（S261 のマージ） |
| 日付 | 2026-12-29（run の作成 04:53 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162260647830）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `LANG-DIAG|<モデル>|<行>`（3176 行）。同じモデルのブロックが数回出る（ノートの節ごとに動かすため）。写すのは最初のブロック |

取り方（`data/language-diag-audit-2026-12/extract_ci_1272.py`。S259 の同名の道具を読んで、`diag` の 19 モデルだけを通す形に直した）:

- 上の run と同じ規則（`Error -` を `Error:` に戻す。最初のブロックだけ。320 字で切る。`columns:` の行を足す）。
- 位置に入る開発版のビルドのパス（`[/var/lib/jenkins/...:writable]`）は `[<OMC-SRC>:writable]` に置き換えた（`data/language-diag/` と同じ）。
- ログイン名・ホスト名・ランナーの内部のパス・jenkins のパス・clang のコマンド行が無いことを、試験（`tests/test_language_diag_audit.py`）が見る。

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない）:

- 式と変数の数は、手元の記録（`data/language-diag/counts.csv`）と同じ（14 モデル）。
- 式の数が合わない 6 モデル（`Grow3`・`ReduceFull`・`ReduceHalf`・`ReduceMin`・`SingFew`・`SingMany`）は、checkModel が `completed successfully` と数の行だけを返し、`Too few equations`・`Too many equations` は実行（simulate）の段で出る。omc の標準出力に出る段の目印（`@@LANGERR:check@@` と `@@LANGERR:sim@@`）で確かめた。検査の最後の `Error: The model has 1 equation(s) too few.` の行は無い（手元の 1.28.0-dev にはある）。
- `ConnDoubleFix` は `structurally singular` の語が無く、`Found equation without time-dependent variables: right2.T0 = right.T0` と `Found empty set of continuous equations` で止まる。手元の 1.28.0-dev の文も同じで（`structurally singular` の語は無い）、2 つの版で違いは無い。`SingSquare` は 2 つの版とも `System is structurally singular`。
- `BrokenAssert` は結果が出た（列は `time, T, der(T)`）。ログに `The following assertion has been violated` は無いが、ノートは結果が出たモデルの simulate の messages を出さない（手元の 1.28.0-dev で同じ記録を取ってもこの文は出ない）ので、1.27.2 が出したかは分からない。結果が何行目で止まったかもログに無い（ノートの照合「最後の時刻が StopTime より前」と「`T < 5`」は通った）。次の run で読めるよう、ノートが `LANG-DIAG|BrokenAssert|rows: …, last time: …` の行を出すようにした。
- 結果の csv に列が出なかった変数（値がパラメータ 1 つにそのまま等しい）: `SingFixed` の `TA`・`TB`、`ConnOk` の `wall.a.T`・`wall.b.T`、`ConnForgot` の `wall.b.T`。出た列は `SingFixed` が `time, QA, QB`。原因は【未確認】。

## run 52464546783（S265、2026-12-29）

ファイル: `diag_run52464546783.csv`（列は上と同じ。`events` の持ち分の 18 モデルの 19 ラベル、105 行。壊したモデルも、`columns:` と `stats:` の行も）。`arrays` の分は run 52441958705、`diag` の分は run 52452157985 の節。

| 項目 | 値 |
| --- | --- |
| run | 52464546783（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・5520a69 |
| 日付 | 2026-12-29（run の作成 06:27 UTC） |
| 結論 | **failure**。15 ジョブのうち `openmodelica` が failure、`precice` が skipped、ほかは success |
| 落ちた所 | `openmodelica` ジョブの、marimo のノートの omc のセルを STRICT で動かす step。落ちたのは `dd_language_names.py` の 1 件（`BrokenFinalRedeclare.Use は結果を出さない`）。ノートは `arrays`・`diag`・`events`・`names` の順に動き、`ran src/marimo/dd_language_events.py` の行が出て（rc 0）から `names` で落ちた |
| ジョブ | `openmodelica`（ジョブ ID 162301256364） |
| omc | OpenModelica 1.27.2 |
| 元の行 | `LANG-DIAG|<モデル>|<行>`。同じモデルのブロックが数回出る（ノートの節ごとに動かすため）。写すのは最初のブロック |

取り方（`data/language-events-audit-2026-12/extract_ci_1272.py`。S262 の同名の道具を読んで、`events` の 18 モデル（帯を変えたラベル `ThermoWhen(Tlow=4,Thigh=5)` を含む）だけを通す形に直した）:

- 規則は上の run と同じ（`Error -` を `Error:` に戻す。最初のブロックだけ。320 字で切る。`columns:` の行を足す。clang の行は写さない）。
- ログイン名・ホスト名・ランナーの内部のパス・jenkins のパス・clang のコマンド行が無いことを、試験（`tests/test_language_events_audit.py`）が見る。

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない。`say` は結果が出たモデルの `simulate` の messages を出さないので、ログに無いことは出さなかった証拠にならない）:

- `events` のノートは STRICT で最後まで動いた（`ran src/marimo/dd_language_events.py`）。ノートの照合は、列が在る離散の変数（`heater`・`nOn`・`nSwitch`・`nReset`）も含めて、1 件も落ちなかった。値の許容は 0（個数）なので、値が合った。
- 式と変数の数: 手元の記録（`data/language-events/counts.csv`）と同じ（壊した `BrokenTwoWhens` は 3・2）。
- 離散の変数の列: `ThermoWhen`・`ThermoIfPre`・`ThermoStartOn`・`ThermoNoInit` に `heater`、`ThermoCount` に `nOn`・`nSwitch`・`heater`、`ThermoReinit` に `E`・`nReset`・`heater`、`BrokenLoop` に `Tsensor`・`heater`。**`events` は、値がパラメータにそのまま等しい変数を持たないので、列が欠けたものは無かった**。
- 統計の行（`stats:`）: `ThermoWhen`・`ThermoIfPre`・`ThermoStartOn`・`ThermoCount` は 15 状態事象・661 刻み・9 棄却、`ThermoWhen`（帯 4〜5 度）は 45・1370・14、`ThermoReinit` は 17・838・0、`ThermoNoInit` は 0・18・0、`Ramp*` と手元の記録は同じ。`StepTimeIf` は 1 状態事象・0 時間事象（手元の 1.28.0-dev は 0・1）、`StepTimeNoEvent` は 324 刻み・22 棄却（手元は 318・21）、`StepTimeSmooth` は 344 刻み・18 棄却（手元は 342・18）。
- 壊したモデル: `BrokenTwoWhens` は checkModel が `completed successfully` と `Class BrokenTwoWhens has 3 equation(s) and 2 variable(s).` を返し、実行の段で `Error: Too many equations, over-determined system. The model has 3 equation(s) and 2 variable(s).`。`BrokenDerInWhen` は `Invalid left-hand side of when-equation: C * der(T).`（手元は `C*der(T)`）、`BrokenNoEventWhen` は `When-condition 'noEvent(T > Thigh)' is not a discrete-time expression.`（手元と同じ）。3 本とも結果が出ない。
- `BrokenLoop`: 検査は `Class BrokenLoop has 3 equation(s) and 3 variable(s).`、結果の列は `time, T, der(T), Tsensor, heater`。統計の行も診断の行も無い。結果が何行目で止まったかはログに無い（次の run で読めるよう、ノートが `LANG-DIAG|BrokenLoop|rows: …` の行を出すようにした）。
- `ThermoCount` は実行の段で警告 `The initial conditions are not fully specified.` を出した（手元の 1.28.0-dev も同じ）。

## run 52470382787（S267、2026-12-29）

ファイル: `diag_run52470382787.csv`（列は上と同じ。36 モデル、178 行）。`names` の持ち分の全モデル（L2-3・L2-4。正しいモデル 25 本と、壊したモデル 11 本。`columns:` の行も）を写した。

| 項目 | 値 |
| --- | --- |
| run | 52470382787（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・a26de6c（S264 のマージ） |
| 日付 | 2026-12-29（run の作成 07:09 UTC） |
| 結論 | 15 ジョブすべて success（`precice` は 07:25 UTC に開始） |
| ジョブ | `openmodelica`（ジョブ ID 162320368658）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `LANG-DIAG|<モデル>|<行>`。同じモデルのブロックが数回出る（ノートの節ごとに動かすため）。写すのは最初のブロック |

取り方（`data/language-names-audit-2026-12/extract_ci_1272.py`。S262 の同名の道具を読んで、`names` の 36 モデルだけを通す形に直した）: 上の run と同じ規則（`Error -` を `Error:` に戻す。最初のブロックだけ。320 字で切る。`columns:` の行を足す。開発版のビルドのパスは `[<OMC-SRC>:writable]`）。ログイン名・ホスト名・ランナーの内部のパス・jenkins のパス・clang のコマンド行が無いことを、試験（`tests/test_language_names_audit.py`）が見る。

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない）:

- 壊したモデル 10 本（`BrokenFinalRedeclare` 以外）は、診断の鍵の語も、診断の行・列の位置も、手元の 1.28.0-dev.beta.2 と同じ。`BrokenAmbiguous`・`BrokenQualifiedClash` は、誤りの前に `Notification: From here:`（先の import の位置）が付く（手元の版も同じ）。`BrokenEachOrder` は文法の誤りで、続けて package の読み込みの失敗と `Class … not found in scope <top>.`。
- `BrokenFinalRedeclare` は止まらなかった。検査は診断なしで `completed successfully`、式 4・変数 4、列は `time, room.T, der(room.T), room.wall.Q, room.wall.Ta`。`simulate` の messages はログに出ない（結果が出たモデルでは出さない）ので、警告が出たかは分からず、`room.T` の値もログに無い。ノートが次の run から `LANG-DIAG|BrokenFinalRedeclare.Use|room.T last: …` の行を出す。
- 正しいモデルの式と変数の数は、手元の記録と同じ。列は、状態 `Iy` などに加えて `y`・`z`・`yp`・`yc` も出た（このモデルでは、定数に束縛した変数も列に出た）。部屋のモデルの列は `room.T`・`der(room.T)`・`room.wall.Q`・`room.wall.Ta`（`wall.Tb` は出ない）。
- 値はログに出ない。ノートの STRICT が、結果が出たモデルの値を厳密解と比べ、合わなければ run が落ちる。run は成功したので、版で変わる形（`ImportMulti`・`ImportClash`・`InnerOuterBare`・`InnerOuterOffset`・`NoInner`・`DeclModifier`・`ConstrModifier`・`UseInsulated`）は、列が在り、値が許容内で合った。`BrokenFinalRedeclare` だけは、値を照合していない（結果が出れば落とさない形）。
- `NoInner` は `Warning: An inner declaration for outer component site could not be found and was automatically generated.` を出し、結果が出た。
## run 52475830341（S269、2026-12-29）

ファイル: `diag_run52475830341.csv`（列は上と同じ。25 モデル、106 行）。`arrays` の持ち分の L2-2 のモデル全部（`Fn*`・`BrokenFn*`・`WarnFnImpure`。`columns:` の行も）を写した。

| 項目 | 値 |
| --- | --- |
| run | 52475830341（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・fa31e77（S263 のマージ） |
| 日付 | 2026-12-29（run の作成 07:47 UTC） |
| 結論 | failure（`openmodelica` ジョブが failure、`precice` が skipped、残りの 13 ジョブは success） |
| ジョブ | `openmodelica`（ジョブ ID 162338215169）。marimo のノートの omc のセルを STRICT で動かす step が落ちた |
| omc | OpenModelica 1.27.2 |
| 落ちた理由（ジョブのログの `AssertionError` の行） | `1 / 190 件が合わない`: `FnHoldExt の Q（= C der(T)）の厳密解との最大誤差（この版で結果が出たとき）: 記録 0、今 112.259、許容 1e-07` |
| 元の行 | `LANG-DIAG|<モデル>|<行>`（1404 行）。写すのは最初のブロック |

取り方（`src/Modelica/language-experiments/arrays/extract_ci_1272_l22.py`。S262 の `extract_ci_1272.py` を読み込み、モデルの一覧だけ替えた）:

- 上の run と同じ規則（`Error -` を `Error:` に戻す。最初のブロックだけ。320 字で切る。`columns:` の行を足す）。
- `112.259` はログに出る行（`AssertionError`）の値で、写しの csv には無い。`LANG-DIAG` の行は次の run から `FnHoldExt|rows: …`（`Q` の最大誤差・最大・最小）が出る。

読み取れること（この run のログに在ること）:

- 必須の 4 モデルと `BrokenFnType`、結果が出た版で変わる形の値の照合は合った。落ちたのは `FnHoldExt` の 1 件だけ（190 件のうち）。
- `FnHoldExt`（`external "C"` の erf、`derivative` なし）は、checkModel が `completed successfully`・式 2・変数 2 で、結果が出た（列 `time, der(T), Q, T`）。手元の 1.28.0-dev.beta.2 は simulate で `... w.r.t. "time" is non-existent` と `Pantelides failed` で止める。1.27.2 が `Q` をどう作ったかは【未確認】。
- 壊した 8 モデルは、1.27.2 でも全部、結果が出なかった（`columns:` の行が無い）。`BrokenFnEq` は先に `Function double has more than one algorithm section or external declaration.` が出る。`BrokenFnSlot` の文は `Slot Tc already filled in a function call in component .`。
- `WarnFnImpure` は手元と同じ警告が出て、結果も出た。`FnRecord`・`FnRecordOut`・`FnRecordCopy` の列は `time, T, Tt, der(T), der(Tt), C, Ct, G, Gt`（関数の戻り値を束縛した `G`・`C` も出た）。`FnArrayOut` は `time, T, der(T), R[1], R[2], R[3]`。

## run 52487171643（S270・S271、2026-12-29）

ファイル: `diag_run52487171643.csv`（列は上と同じ。25 モデル、107 行）。run 52475830341 と同じ L2-2 のモデル全部。写しとして足したのは、前の写しとの差が 1 行（`FnHoldExt` の `rows: …`）あるため。ほかの 106 行は前の写しと同じ文面。

S270 も同じ run から、別の写しを足した。`values_run52487171643.csv`（列は上と同じ。4 行）。ノートが `LANG-DIAG|<モデル>|rows: …` の形で出した、結果の行数・最後の時刻・誤差の行だけを写した。診断の文面の写しではない。

| 項目 | 値 |
| --- | --- |
| run | 52487171643（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・d731e01（S269 のマージ） |
| 日付 | 2026-12-29（run の作成 09:03 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162375980435）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `LANG-DIAG|<モデル>|<行>`（5788 行）。写すのは最初のブロック |

取り方は run 52475830341 と同じ（`src/Modelica/language-experiments/arrays/extract_ci_1272_l22.py`）。

読み取れること:

- `FnHoldExt|rows: 242, max |T - exact|: 7.10543e-15, max |Q - exact|: 112.259 (rows measured 242), Q min: -111.111, Q max: 111.111, exact Q min: 1.14817, exact Q max: 62.6877`。`T` は厳密解と一致し、`Q` の値は ±111.111 W（= C × 4 K / 3600 s、C = 1e5 J/K）の範囲にあって、厳密解の範囲（1.148〜62.69 W）の外にも出る。
- この `rows:` の行は、ノートが `Q` の最大・最小だけを出した版のもの。`Q` の符号・値の種類・標本は、S271 が足した行（`Q rows:`・`Q samples`・`max |C der(T) - Q|`）が次の run から出す。`FnRecordCopy` の値も、S271 が足した行が次の run から出す。

S270 の写し `values_run52487171643.csv` の分:

取り方（`src/Modelica/language-experiments/diag/extract_ci_1272_values.py`）: ジョブのログから `LANG-DIAG|` で始まる行（5788 行）を集め（`Error -` は `Error:` に戻す）、`BrokenAssert`・`BrokenLoop`・`ThermoNoInit`・`FnHoldExt` の `rows:` の行を 1 回ずつ写した。同じ行がノートの 2 つの節から 2 回ずつ出る。

読み取れること（この run のログに在ること）:

- `BrokenAssert`: 結果は 14 行で、最後の時刻は 2600.0 s、最後の T は 4.779542230744856。手元の 1.28.0-dev.beta.2 の記録（14 行・2600 s・4.77954223）と、行数と時刻が同じで、T の差は 2e-9 未満。`assert` の文は、結果が出たモデルの `simulate` の messages なので、このログには無い。
- `BrokenLoop`: 結果は 8 行で、最後の時刻は 500.0 s、最後の T は 1.175030973484919。手元の版は 600 s の行まで出た（`data/language-events/counts.csv`）。
- `ThermoNoInit`: 202 行・最後の時刻 20000.0 s・T の最大 0.0。
- `FnHoldExt`: 242 行。`T` の最大誤差 7.10543e-15、`Q` の最大誤差 112.259（厳密解の `Q` は 1.14817〜62.6877、結果は -111.111〜111.111）。

## run 52490696887（S270、2026-12-29）

ファイル: `values_run52490696887.csv`（列は上と同じ。5 行）。取り方は run 52487171643 と同じ（`extract_ci_1272_values.py`）。この run は、`BrokenFinalRedeclare.Use` の最後の室温の行（`room.T last:`）を足した。

| 項目 | 値 |
| --- | --- |
| run | 52490696887（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・06be1e6（S267 のマージ） |
| 日付 | 2026-12-29（run の作成 09:24 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162387823314） |
| omc | OpenModelica 1.27.2 |

読み取れること:

- `BrokenFinalRedeclare.Use`: `room.T last: 9.17915001, redeclare took effect: 9.17915001, redeclare ignored: 9.93262053`。1.27.2 は `final` を無視して置換を効かせた（最後の室温は、置換が効いた値）。手元の 1.28.0-dev.beta.2 は検査で止める。
- 前の 4 行（`BrokenAssert`・`BrokenLoop`・`ThermoNoInit`・`FnHoldExt`）は run 52487171643 と同じ。

## run 52495073518（S270、2026-12-29）

ファイル: `values_run52495073518.csv`（列は上と同じ。6 行）。取り方は run 52487171643 と同じ（`extract_ci_1272_values.py`）。この run は、`UnitBadOff` の検査の段の単位の警告の行を足した（`annot` の持ち分のモデル。S266 のマージ）。

| 項目 | 値 |
| --- | --- |
| run | 52495073518（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・8fe8538（S266 のマージ） |
| 日付 | 2026-12-29（run の作成 09:51 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162402586872） |
| omc | OpenModelica 1.27.2 |

読み取れること:

- `UnitBadOff`: 旗を付けないモデルでも、1.27.2 は検査の段で `Warning: The following equation is INCONSISTENT due to specified unit information: Q = Kp * (Tset - T) + Tset` を出した。手元の 1.28.0-dev.beta.2 も同じ警告を出す（式は `Kp*(Tset - T)` と空白の書き方が違う）。旗なしで出る理由は【未確認】。
- 前の 5 行は run 52490696887 と同じ。

## run 52495073518 の annot の 21 モデルの写し（S273、2026-12-29）

ファイル: `diag_run52495073518.csv`（列は上と同じ。23 のラベル、190 行）。S266 の annot の 21 モデルと、`-override` を付けた 2 つのラベル（`AnnotPlain+override`・`AnnotEval+override`）。

| 項目 | 値 |
| --- | --- |
| run | 52495073518（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・8fe8538（S266 のマージ） |
| 日付 | 2026-12-29（run の作成 09:51 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162402586872）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `LANG-DIAG|<モデル>|<行>`（6272 行） |

取り方は `src/Modelica/language-experiments/annot/extract_ci_1272_annot.py`（S262 の `extract_ci_1272.py` の規則を引く）。違いは 2 つ。ノートが各 run のあとに書く行（`defaults:`・`HideResult:`・`T max error`・`unit warning:`）は、その run のブロックの行なので、1 つのラベルの全部のブロックを順に写す（各ブロックは最初の `--- ` の見出しまで。前に写したブロックと同じものは省く）。行の番号はラベルの中で通す。

読み取れること（この run のログに在ること）:

- 21 モデルとも、手元の 1.28.0-dev.beta.2 と同じ列が出た（`AnnotHide` だけ `Qloss` が無い。`-ignoreHideResult` を付けると出る）。単位の部屋の列は `time, T, der(T), Q`、`UnitCheckDot`・`UnitCheckString` は `Qw` も出る（式 3・変数 3）。
- 引数なしの `simulate` は注釈の値（終了 2e4・100 区間・許容 1e-10）、`stopTime = 1e4` だけ渡すと終了だけが 1e4、`tolerance = 1e-6` だけ渡すとそこだけが変わった。`AnnotNoExp` は終了 1.0・500 区間・許容 1e-6。手元と同じ。
- `AnnotEval` への `-override=Q=1000` は警告 `It is not possible to override the following quantity: Q`（`It seems to be structural, final, protected or evaluated or has a non-constant binding.`）つきで無視された。`AnnotPlain` の `-override` には警告が無い。手元の記録（`data/language-annot/diag.json`）の通常の run の `sim_messages` には `Integration method dassl is deprecated ...` の行があるが、この run の `-override` の run の `sim_messages` には無い（手元の `-override` の run の `sim_messages` は記録していないので、比べられない）。
- `AnnotFlags` は `simflags = '-lv=\'LOG_STATS\' -s=\'euler\''` が渡り、統計が出て（`statistics in messages: True`）、T の最大誤差は 9.394e-02（手元は 9.39e-02）。`AnnotVendor`・`AnnotUsesOld`・`AnnotUsesNone` の T の最大誤差は 4.759e-09（手元は 4.774e-09）。
- `uses` の警告 2 つは、手元と同じ文。
- `BrokenAnnot` は `[...BrokenAnnot.mo:13:42-13:43:writable] Error: No viable alternative near token: ,` と `Class BrokenAnnot not found in scope <top>.`。結果は出なかった。手元との違いは、`Failed to load package BrokenAnnot (default) using MODELICAPATH <OMLIB>/.`（手元は `using OPENMODELICALIBRARY (MODELICAPATH in the language specification) <OMLIB>/.`）。
- 単位の警告: `UnitCheckBad` は `Warning: The following equation is INCONSISTENT due to specified unit information: Q = Kp * (Tset - T) + Tset`（手元は `Kp*(Tset - T)`）と、`W` と `K` の 2 つの部分式の組が、**3 回**出た（`Warning:` の行は 6 行。手元は 1 組・2 行）。出た段は `check` と `sim`（手元と同じ）。**旗を付けない `UnitBadOff` も、同じ警告の組が 3 回、`check` の段だけに出た**（手元と同じ形で、1.27.2 でも）。`UnitCheckGood`・`UnitCheckTrap`・`UnitCheckDot`・`UnitCheckString` は警告なし（`W/(m2K)` も警告なし）。
- `Check of <モデル> completed successfully.`・`Class <モデル> has 2 equation(s) and 2 variable(s).` の文は 1.27.2 の言い方で、手元の `The model is globally balanced with 2 equation(s) and variable(s).` とは違う。`UnitCheckBad` の検査の文に `with N warning(s)` は付かない。
- 写しに無いこと: 警告 3 回のうち、どれがどの段か（段ごとの文は写していない）、`Qloss`・`Q` の値（ログは列名だけ）。

## run 52511427736（S278、2026-12-29）

ファイル: `diag_run52511427736.csv`（列は上と同じ。21 ラベル、153 行）。`diag` の L2-9・L3-2 の `Init*` の 5 モデルと、その修飾つきの形（`InitFew(TW(fixed=true))`・`InitOver(T(start=10))`・`InitOver(T(fixed=false))`・`InitAlg(Qh(fixed=false))`・`InitStart(T(fixed=true))`・`InitNonlin(T(start=-300))`・`InitNonlin(Q=-1000)`）と、旗を付けた 3 回の実行の行。

| 項目 | 値 |
| --- | --- |
| run | 52511427736（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・7e27bbe（S270 のマージ） |
| 日付 | 2026-12-29（run の作成 11:31 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162457901479）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `openmodelica` ジョブの `LANG-DIAG|<ラベル>|<行>`（7084 行）。この run ではノートの omc のセルが 2 回動いたので、同じ行が 2 回出る。写すのは 1 回目 |

取り方（`data/language-diag-init-audit-2026-12/extract_ci_1272_init.py`）:

- `Error -` を `Error:` に戻した。ログの行頭の時刻とジョブ・step の名前は写していない。
- モデルのブロックは、`omc OpenModelica 1.27.2` の行から、最初の `--- omc stdout` の見出しの前の行まで。`--- simulate messages ---` 以下（実行の `LOG_INIT`・`LOG_ASSERT` の行）を含む。同じラベルのブロックが複数あるときは `#2`・`#3` を付けた（`InitFew#2` は `-d=initialization` を付けた実行、`InitFew#3` は `-lv=LOG_INIT` の実行、`InitNonlin(Q=-1000)#2` は `-lv=LOG_NLS` の実行の、翻訳の診断）。
- 小文字のラベル（`few`・`over_start10`・`nl_neg` と、旗の 3 回 `few -d=initialization`・`few -lv=LOG_INIT`・`nl_none -lv=LOG_NLS`）の行はそのまま。
- ログイン名・ホスト名・ランナーの内部のパス・jenkins のパス・clang のコマンド行が無いことを、試験（`tests/test_language_diag_init_audit.py`）が見る。

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない）:

- 5 モデルとも検査は `completed successfully` で、式と変数の数は手元と同じ（`InitFew` と `InitAlg` が 2・2、残りが 1・1）。文は 1.27.2 の言い方（`Class X has N equation(s) and N variable(s).`）。
- 診断の鍵の語は手元と同じ: `InitFew` は `not fully specified`、`InitOver`・`InitAlg`・`InitStart(T(fixed=true))` は `over specified` に続いて実行で `inconsistent due to the following equation`（`0 != -10 = $START.T - T`・`0 != -20 = $START.T - T`・`0 != 3 = T`）、結果なし。`InitOver`・`InitAlg`・`InitStart(T(fixed=true))` は、`over specified` の前に `It was not possible to determine if the initialization problem is consistent, because of not evaluable parameters/start values during compile time` の警告も出る（手元の版も同じ）。`InitNonlin(Q=-1000)` は診断が空で、実行が `Solving non-linear system 3 failed at time=0.`・`simulation terminated by an assertion at initialization`。
- 値（ノートが出した行）: `few` は 102 行、最初が `TA=3, TW=8`、最後が `TA=15.0576853, TW=10.385337`。`over_start10` は最初も最後も `T=10`。`nl_neg` は最初も最後も `T=-324.933238`。手元の記録と同じ。診断の出ない形（`InitFew(TW(fixed=true))`・`InitOver(T(fixed=false))`・`InitAlg(Qh(fixed=false))`・`InitStart`・`InitNonlin`）の値は、ノートの STRICT の照合が通った（run が success）こと以外、ログに出ない。`InitAlg(Qh(fixed=false))` の列は `time, T, der(T), Qh`。
- 旗: `few -d=initialization`（`InitFew#2`）は `Assuming fixed start value for the following 1 variables:` に `TW:VARIABLE(start = 8.0 fixed = true ) ...` を挙げた。`few -lv=LOG_INIT` は初期化の開始・終わりなど 7 行の `LOG_INIT`。`nl_none -lv=LOG_NLS` は反復 4418 回・`FAILED`・最後の T が -107.7376。
- 手元との違い: 検査の数の行の言い方、`LOG_NLS` の関数評価の回数（手元 6415 回、1.27.2 は 6421 回。反復 4418 回・ヤコビアンの評価 2749 回は同じ）、手元だけが `LOG_STDOUT` の `Integration method dassl is deprecated ...`（旗を付けた 3 回の実行のメッセージを全部出しているので、1.27.2 のこの 3 回には無いと言える）。
- 写しに無いこと: 旗なしで結果が出た実行の `simulate` のメッセージ、`-lv=LOG_INIT_V`・`-d=initialization` の `redundant` の文（CI は実行していない）。

## run 52516679096 の L3-1 の 8 モデルと FnHoldExt・FnRecordCopy の写し（S279、2026-12-29）

ファイル: `diag_run52516679096.csv`（列は上と同じ。11 のラベル、128 行）。`events` の L3-1 の 8 モデル（`SmWhen`・`SmStateGraph`・`SmSpec`・`SmSpec(dt=10)` と、壊した 5 本）と、L2-2 の `FnHoldExt`・`FnRecordCopy`。

| 項目 | 値 |
| --- | --- |
| run | 52516679096（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・6b4dac1（S277 のマージ） |
| 日付 | 2026-12-29（run の作成 12:04 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162475528260）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `openmodelica` ジョブの `LANG-DIAG|<モデル>|<行>`（3762 行）。omc のセルは 1 回だけ動いた（S277 から）ので、同じ行が重ならない |

取り方（`src/Modelica/language-experiments/events/sm/extract_ci_1272_sm.py`）: 規則は S262 の `data/language-diag-audit-2026-12/extract_ci_1272.py` のとおり（`Error -` を `Error:` に戻す。最初のブロックだけ。320 字で切る。clang のコマンド行は写さない）。違いはモデルの一覧だけ。ジョブのログから `LANG-DIAG|` の行を、`openmodelica` ジョブのものだけ集めて渡した（`core` ジョブのログにも、試験の出力として同じ形の行が出る）。ログイン名・ホスト名・ランナーの内部のパスが無いことを、試験（`tests/test_language_events_sm.py`）が見る。

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない）:

- `SmStateGraph`: 式 57・変数 57、232 行、`T` の最大誤差 2.14e-08、暖房の時間 10380.6 s（ログは 6 桁）、切り替え 7 回、時刻の最大誤差 1.28e-05 s。`SmSpec`（`dt` = 1 s）: 式 35・変数 35、60005 行、9.81e-09、10383 s、7 回。`SmSpec(dt=10)`: 6005 行、1.33e-07、10410 s、7 回。どちらも tick の解との時刻の差は 0。`SmWhen`: 式 3・変数 3、状態事象 7、切り替え 7 回（`T` の誤差はログに出ない。STRICT が許容 1e-6 で見て、合った）。手元の 1.28.0-dev.beta.2 の記録（`data/language-events/sm_runs.csv`）と、この 4 本は同じ値。
- 壊した 5 本: `BrokenSmNoRoot` は式 56、`inner` を自動で足した警告（と、その説明の Notification）が同じ文で 3 回（手元は 1 回）、結果は `StateGraph` と同じ（10380.55 s）。`BrokenSmNoInitial` は警告 0、`T` の最高 0、暖房の時間 0。`BrokenSmSamePriority` は警告 0、10383 s。`BrokenSmNoInitialState` は検査が通って式 6、C のビルドで `use of undeclared identifier 'BrokenSmNoInitialState_Heating'` などの誤りが 14 件出て、結果なし。`BrokenSmNoClock` は式 31、結果が **3 行**・ステップ 2・`T` の最高 0・暖房の時間 0（手元は 40004 行・ステップ 20001・暖房の時間 20000 s）で、手元と違う。原因は【未確認】。この行の「警告 0」はノートが数えた `Warning:` の行の数で、`Inferred clock` のような simulate の messages の警告は、結果が出たモデルではログに出ない。
- `FnHoldExt`: 242 行、`T` の最大誤差 7.10543e-15、`Q` の最大誤差 112.259（run 52487171643 と同じ）。`Q` は正 121 行・負 120 行・0 が 1 行で、12 行おきの 21 点は 0 s の -111.1 から 720 s ごとに約 11.11 ずつ増えて 14400 s の 111.1 に至る直線の上。`C der(T)` と `Q` の差は最大 8.52651e-14、`der(T)` の最小・最大は ±0.00111111。`T` の列の差分から求めた `C dT/dt` は 1.18719〜62.6819。`FnHoldExt` の `Q` の標本が 2u/3600 の C 倍（u = (time − 7200)/3600）に一致することは、試験（`tests/test_language_arrays_l22.py`）が 21 点で確かめた。
- `FnRecordCopy`: 62 行、`G` 14・`Gt` 14・`Ct` 188160、最後の行の `T - Tt` は 0（書き換えが効けば `Gt` は 28）。列は `time, T, Tt, der(T), der(Tt), C, Ct, G, Gt`、式 6・変数 6。

## run 52521479302 の L3-4（Documentation）の 9 のラベルの写し（S281、2026-12-29）

ファイル: `diag_run52521479302.csv`（列は上と同じ。9 のラベル、91 行）。`annot` の L3-4 のモデル `DocRoom`・`DocPkg.Room`・`BrokenDoc` と、API の戻り値を出した `DocPkg`・`DocPkg.UsersGuide`・`DocPkg.UsersGuide.Overview`・`DocPkg.UsersGuide.ReleaseNotes`・`DocPkg.Nope`、`AnnotPlain(doc)`（`AnnotPlain` の `Documentation` の行だけ）。

| 項目 | 値 |
| --- | --- |
| run | 52521479302（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・7fc973f（S273 のマージ） |
| 日付 | 2026-12-29（run の作成 12:33 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162491739358）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `openmodelica` ジョブの `LANG-DIAG|<ラベル>|<行>`（3862 行）から、上の 9 のラベルの行だけ |

取り方（`data/language-annot-audit-2026-12/extract_ci_1272_doc.py`）: 規則は S262 の `data/language-diag-audit-2026-12/extract_ci_1272.py` のとおり（`Error -` を `Error:` に戻す。320 字で切る。`time…` の結果の行は写さない）。ログイン名・ホスト名・ランナーの内部のパスが無いことは、`tests/test_language_annot_audit.py` が見る。

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない）:

- `DocRoom`・`DocPkg.Room`: 式 2 本・変数 2 個、列は `time, T, der(T), Qloss`。API が返した `info` と `revisions` は `.mo` に書いた文字列と同じ（`DocRoom` 511 と 83 文字、`DocPkg.Room` 169 と 36 文字）。タグの数は手元と同じ。
- `DocPkg`（91 文字）・`Overview`（128）・`ReleaseNotes`（53 と 62）・`UsersGuide`（0）・`DocPkg.Nope`・`AnnotPlain`（0。空）も、文字数が全部 `.mo` と同じ。クラスのコメントと `Documentation` の名前の一覧は手元の記録と同じ。`list` は `DocumentationClass = true` を `DocPkg`・`UsersGuide`・`Overview`・`ReleaseNotes` に出し、`DocRoom`・`DocPkg.Room`・`AnnotPlain`・`Nope` には出さない。
- `BrokenDoc`: `BrokenDoc.mo:14:54-14:54` で `Missing token: ')'`、続けて `Failed to load package BrokenDoc (default) using MODELICAPATH` と `Class BrokenDoc not found in scope <TOP>.`、結果なし。手元の 1.28.0-dev は `<top>` で、`<TOP>` の行が 1 行少ない。omc の標準出力では、`getErrorString` が 1 回目に 3 行、2 回目に 6 行（同じ 3 行が 2 回）、実行の段で 2 行。
- 写しに無いこと: `getDocumentationAnnotation` の 3 つ目の文字列（`infoHeader`）、`figures`・`<html>` で始まらない `info` の返り値、`__OpenModelica_infoHeader`。これらは 1.27.2 では確かめていない。

## run 52532929014 の analysis の 7 モデルの写し（S283、2026-12-29）

ファイル: `diag_run52532929014.csv`（列は上と同じ。10 のラベル、107 行）。`analysis` の L1-6・L2-10 の 7 モデル（`LinRoom1`・`LinRoom2`・`LinLoopP`・`LinLoopPI`・`LinLoopPID`・`LinRad`・`LinNoIO`）を、ノートが出したラベルのまま写した。`LinRad(T0=300)`・`LinRad(T0=350)`、20000 s で線形化した `LinRad(T0=350)@20000`、記号の線形化の `LinLoopPID symbolic` を含む。

| 項目 | 値 |
| --- | --- |
| run | 52532929014（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・0c38c2c（S275 のマージ） |
| 日付 | 2026-12-29（run の作成 13:40 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162530776835）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `openmodelica` ジョブの `LANG-DIAG|<ラベル>|<行>`（3972 行）。omc のセルは 1 回だけ動いたので、同じ行が重ならない |

取り方（`src/Modelica/language-experiments/analysis/extract_ci_1272_analysis.py`）: `gh run view 52532929014 --log --job 162530776835` を保存し（コミットしない）、`LANG-DIAG|Lin` で始まる行だけを写した。ほかの写しと違い、先頭のブロックだけでなく、ラベルの全部の行を順に写した（`linearize:` の行と行列の行は、検査の文のあとに続くため）。ログイン名・ホスト名・ランナーの内部のパスが無いことを、試験（`tests/test_language_analysis.py`）が見る。`core` ジョブのログにも試験の出力として似た行が出るので、使っていない。

手元の omc（1.28.0-dev.beta.2）で同じノートを STRICT で 1 回動かし（終了コード 0）、標準出力の `LANG-DIAG|Lin` の行（107 行）と、この写しを、ラベルと行の順で 1 行ずつ比べた。同じ行が 84 行、違う行が 23 行だった。

| 違う行 | 行数 | 中身 |
| --- | --- | --- |
| omc の版の行（`omc OpenModelica 1.27.2` と `omc v1.28.0-dev.beta.2+cmake`） | 10 | 言い方だけ |
| 検査の文 | 10 | `Class X has N equation(s) and N variable(s).` と `The model is globally balanced with N equation(s) and variable(s).`。数は同じ |
| `LinRoom2` の A | 1 | 2 行 2 列の要素が `-0.0002999999973449848`（1.27.2）と `-0.0003000000005988919`（手元）。相対 1.1e-8 |
| `LinRad(T0=350)@20000` の A | 1 | `-6.403268834756969e-05`（1.27.2）と `-6.403268672579176e-05`（手元）。相対 2.5e-8 |
| `LinNoIO` の結果の列 | 1 | 1.27.2 は `time, T, der(T), u, y`、手元は `time, T, der(T), u, der(y), y` |

読み取れること（この run のログに在ること）:

- 7 モデルの式と変数の数は手元と同じ（3・4・4・6・7・3、`LinRad` は 3）。状態の並びは名前の順（`LinRoom2` は `Tbedroom Tliving`）。入力と出力の名前は `u`・`y`（ループは `r`・`y`）。`LinNoIO` は `m=0`・`p=0`、B・C・D は空で、A だけ `-9.999999911499492e-05`。
- 線形化した点は手元と全桁同じ（0 s は 0、`LinRad` は 300・350 K、20000 s で線形化した `LinRad(T0=350)` は 313.3467873206858 K）。つまり 1.27.2 も、`linearize` の時刻に `stopTime` を使った。
- 手計算の行列との要素ごとの最大の相対差（ログの行）: `LinRoom1` 8.850e-09、`LinRoom2` 8.850e-09、`LinLoopP` 1.877e-09、`LinLoopPI` 1.596e-06、`LinLoopPID` 9.250e-06、記号の線形化 1.765e-16。手元の値と同じ（上の 2 つの要素を除き、全部の要素が全部の桁で同じ）。
- 写しに無いこと: 結果の行数と最後の時刻（この run のノートはまだ出していない。S283 が `rows:` の行を足したので、次の run から読める）、時間応答の最大誤差の値（必須の照合は通った＝許容以内、値はログに出ない）、`linearized_model.mo` のファイルそのもの、`Linearization will be performed at point of time` のメッセージ（`linearize` の返り値の文。ノートは出していない）。

## run 52545461330 の data（L1-7・L2-11）の 21 のラベルの写し（S284、2026-12-30）

ファイル: `diag_run52545461330.csv`（列は上と同じ。21 のラベル、168 行）。ノート `dd_language_data.py` が出した `ResultRoom`・`ThermoWhen`・`TableRoom` のラベルの行だけ（`ThermoWhen` は events のノートも使うので、data のノートの範囲の行だけ）。

| 項目 | 値 |
| --- | --- |
| run | 52545461330（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・3d0281e（S280 のマージ） |
| 日付 | 2026-12-29（run の作成 14:50 UTC） |
| 結論 | **failure**（15 ジョブのうち `openmodelica` が failure、`precice` が skipped、ほか 13 が success） |
| 落ちた step | `openmodelica` ジョブ（ジョブ ID 162573888683）の「marimo のノートブックで omc のセルを動かし、記録した値と照合（S053）」。落ちたノートは `dd_language_data.py` の 1 本だけ（ほかのノートは通った） |
| omc | OpenModelica 1.27.2 |
| 元の行 | `openmodelica` ジョブの `LANG-DIAG|<ラベル>|<行>` から、上のラベルの行だけ |

取り方（`src/Modelica/language-experiments/data/extract_ci_1272_data.py`）: 規則は S281 の `extract_ci_1272_doc.py` のとおり（`Error -` を `Error:` に戻す。320 字で切る。`time…` の結果の行は写さない）。ログイン名・ランナーの内部のパスが無いことは、`tests/test_language_data_nodes.py` が見る。

落ちた照合（ログの文。この 2 件だけ。24 件のうち 22 件は合った）:

- `TableRoom(constant) の Tout の表との最大差（全部の行）: 記録 0、今 8、許容 1e-09`
- `TableRoom(constant) の Q の表との最大差（全部の行）: 記録 0、今 600、許容 1e-09`

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない。csv の行そのものはログに出ない）:

- `TableRoom` の `stats` は、線形・一定・ファイルが **4 state events・0 time events**、`LastTwoPoints`（既定の外挿、28800 s）が 5 state events、`Periodic` が 7 state events、滑らか（`ContinuousDerivative`）が 0・0（手元の 1.28.0-dev.beta.2 の記録は、線形・一定・ファイルが time events 4・state events 0）。事象の数は同じで、数え方（種類）が違う。
- `TableRoom` の列は `time, T, der(T), Q, Tout, tab.y[1], tab.y[2]`。式 8・変数 8（検査の文は手元と同じ）。滑らかは 182 行・`T` の最後は 6.122844698033759、周期は 304 行・`T` の最大誤差 7.894240816597176e-09。
- 壊した表 2 つ（`nonmonotone`・`missing_file`）は、検査が通り（式 8）、結果なし。
- `ResultRoom` の csv の列は `time, T, der(T), Qloss, Tcopy, Tneg`（6 列。手元は別名の微分の列 `der(Tcopy)`・`der(Tneg)` が加わって 8 列）。mat は 1903 バイト、変数 12（手元は 2063 バイト・14）、`data_1` 7 × 2・`data_2` 4 × 22、`dataInfo` は `Tcopy:2,2`・`Tneg:2,-2`（負の番号は符号を反転した別名。手元と同じ）。行数 22・同じ時刻が 2 回ある時刻 1（手元と同じ）。csv と mat の最大の相対差は 2.15e-16（`Qloss`）。
- `ThermoWhen` の csv は 232 行・同じ時刻が 2 回ある時刻 16（手元と同じ）、列 6。mat は 12575 バイト（手元 12539）・変数 12・`data_2` 6 × 232、csv と mat の最大の相対差は 3.6e-16（`onTime`）。
- 手元の記録との違いのうち、**節点の時刻の行の並び（行の数と `Tout`・`Q` の値）はこのログから読めない**。原因は確かめていない。S284 が、次の run で読めるように一定の補間の節点ごとに `LANG-DIAG|TableRoom(constant)|node …` の行を足した。

## run 52555870175 の表の節点の行（S285、2026-12-30）

写し: `diag_run52555870175.csv`（10 行。`TableRoom(constant)` の節点ごとの行 6 つと、`rows judged by the node rule` の 4 つ）。

| 項目 | 値 |
| --- | --- |
| run | 52555870175（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・04fa9fb（S284 のマージ） |
| 日付 | 2026-12-29（run の作成 15:45 UTC） |
| 結論 | success（15 ジョブとも success。`openmodelica` ジョブ ID 162610017059） |
| omc | OpenModelica 1.27.2 |
| 元の行 | `gh run view 52555870175 --log` の `openmodelica` ジョブの `LANG-DIAG|TableRoom(…)|node …` と `rows judged by the node rule` |

取り方: `src/Modelica/language-experiments/data/extract_ci_1272_nodes.py`（時刻とジョブ名は写さない）。ログは写さない。同じ作業で、台帳 `ci_runs.csv`・`ci_jobs.csv` に 52548849513（failure、main 4b58cc9、S280 の次の run。`openmodelica` が failure、`precice` が skipped）と 52555870175 の行を足した。

読み取れること（この run のログに在る行だけ）:

- 一定の補間の節点 3600・7200・10800・14400 s は、どれも行が 3 つ。節点の時刻そのもの（ずれ +0）に 1 行（左の値）、**約 1e-10 s 後に 2 行（左の値、右の値の順。同じ時刻）**。ずれは +1.091e-10・+8.185e-11・+1.801e-10・+1.892e-10 s。
- 節点 0 s は 1 行。終わりの 18000 s は節点の時刻そのものに 2 行（左の値 `Tout=0 Q=0`、右の値 `Tout=6 Q=300`）。
- 節点の規則が見た行は、`Tout` 11 行（跳びのある節点 4 つ）・`Q` 8 行（3 つ）。手元の記録は 8・6。線形・ファイル・最後の 2 点で外挿は、跳びのある節点が 0。
- この並びの代役（`tests/test_language_data_nodes.py` の `plus_pair`）を、節点の許容なしで表と比べると、`Tout` の最大差が 8、`Q` が 600 になる。S280 の最初の run（52545461330）で落ちた 2 件と同じ値。ただし、これは代役での再現で、52545461330 の csv の行を見たものではない。
- 【未確認】なぜ 1.27.2 が節点を状態事象として探し、事象の行を節点より後に書くのか。ほかの表（別の節点・別の `Tolerance`）で同じずれになるか。

## run 52568212029 の analysis の行数（S289、2026-12-30）

写し: `diag_run52568212029.csv`（10 のラベル、115 行）。S283 が足した `rows:` の行が初めて出た run。取り方は上の run 52532929014 と同じ（`extract_ci_1272_analysis.py`）。

| 項目 | 値 |
| --- | --- |
| run | 52568212029（`data/ci-run-numbers-2026-12/ci_runs.csv` に行がある） |
| ブランチ・SHA | main・2116fd2 |
| 日付 | 2026-12-29（run の作成 16:51 UTC） |
| 結論 | 15 ジョブすべて success |
| ジョブ | `openmodelica`（ジョブ ID 162653040360） |
| omc | OpenModelica 1.27.2 |

読み取れること（この run のログに在る行だけ）:

- 結果を書く 8 回の実行（`LinRoom1`・`LinRoom2`・`LinLoopP`・`LinLoopPI`・`LinLoopPID`・`LinRad(T0=300)`・`LinRad(T0=350)`・`LinNoIO`）は、どれも `rows: 102, last time: 20000.0`。手元の記録（`data/language-analysis/response.csv` の 5 モデル）の 102 行と同じ。
- 前の写し（`diag_run52532929014.csv`）との違いは、この `rows:` の 8 行が増えただけ。ほかの行は同じ文面で、順も同じ（`tests/test_language_analysis_audit.py` が見る）。
- 【未確認】`Linearization will be performed at point of time` の文（ノートは出していない）。1.27.2 で `--linearizationDumpLanguage` を付けないときの動き。
## run 52575472434（S288、2026-12-30）

ファイル: `diag_run52575472434.csv`（列は上と同じ。`data/ext` の持ち分の 7 モデル、78 行）。L3-3（外部関数）の動く 4 つ（`ExtLoss`・`ExtLossH`・`ExtInterp`・`ExtObject`）と壊した 3 つ（`BrokenExtType`・`BrokenExtName`・`BrokenExtC`）の、最初のブロックを写した。

| 項目 | 値 |
| --- | --- |
| run | 52575472434（`data/ci-run-numbers-2026-12/ci_runs.csv` と `ci_jobs.csv` に行がある） |
| ブランチ・SHA | main・dea3cea（S285 のマージ） |
| 日付 | 2026-12-29（run の作成 17:30 UTC） |
| 結論 | 15 ジョブすべて success（`precice` は 17:43 UTC に開始） |
| ジョブ | `openmodelica`（ジョブ ID 162678372490、所要 779 s）。marimo のノートの omc のセルを STRICT で動かす step |
| omc | OpenModelica 1.27.2 |
| 元の行 | `LANG-DIAG|<モデル>|<行>`（4484 行のうち、この 7 モデルは 366 行）。同じモデルのブロックが 2 回出る（ノートの節ごとに動かすため）。写すのは最初のブロック |

取り方（`src/Modelica/language-experiments/data/ext/extract_ci_1272_ext.py`。S262 の `extract_ci_1272.py` を読み込み、モデルの一覧だけ替えた）:

- ログは `gh run view 52575472434 --job 162678372490 --log`（読み取りだけ）で取り、`LANG-DIAG|` の行を集めた（ジョブのログの全文は保存しない）。規則は上の run と同じ（`Error -` を `Error:` に戻す。最初のブロックだけ。320 字で切る。clang のコマンドの行は写さない）。
- ログイン名・ホスト名・ランナーの内部のパス・jenkins のパスが無いことを、試験（`tests/test_language_ext.py` の `CI1272`）が見る。

読み取れること（この run のログに在ること。1.27.2 のふるまいの全部ではない）と、手元の記録（`data/language-data/ext/`、omc 1.28.0-dev.beta.2）との行ごとの比較:

| 項目 | 手元の記録 | CI の 1.27.2（この写し） | 同じか |
| --- | --- | --- | --- |
| 式・変数・行・列（動く 4 つ） | 4・4・22・7（`ExtLoss`・`ExtLossH`）、6・6・182・9（`ExtInterp`・`ExtObject`） | 同じ | 同じ |
| `T` と `Tmo` の最大差 | 0 | 0 | 同じ |
| `ExtLoss`・`ExtLossH` の `T` の最大誤差 | 4.75767692e-09 | 4.7446e-09 | **違う**（3 桁目から。許容 1e-7 の内） |
| `ExtInterp`・`ExtObject` の `T` の最大誤差 | 1.27681883e-08 | 1.27682e-08 | 同じ（印字の 6 桁まで） |
| `ExtObject` の constructor・destructor | 6 6 points・966 966 evaluations | `constructed with [6, 6] points, destroyed after [966, 966] evaluations` | 同じ |
| `BrokenExtType` | c-compile。`run_functions.c:27:31: error: passing 'double' to parameter of incompatible type 'const double *'` | c-compile。`run_functions.c:21:29: error: passing 'double' to parameter of incompatible type 'const double *'` | 段と文は同じ、位置が違う |
| `BrokenExtName` | link。記録した最初の行は `run_functions.c:(.text+0x71): undefined reference to` `ext_missing` | link。`(.text+0x1)` と `(.text+0x16)` の 2 か所（`omc_BrokenExtName_lossC` と `boxptr_BrokenExtName_lossC`） | 段と文は同じ、番地が違う（手元は最初の行だけを記録したので、参照の数は比べていない） |
| `BrokenExtC` | c-compile。`./run_includes.h:9:22: error: expected ')'` | 同じ文・同じ位置 | 同じ |
| `checkModel` | 壊した 3 つとも通り、式 4・変数 4 | 同じ | 同じ |

- コンパイラは `clang -Os`（手元の 1.28.0-dev は `-O2`）。壊した 3 つは、`checkModel` が通ったあと、`simulate` の `Error: Error building simulator.` の中で止まる。
- `ExtLossH`（`IncludeDirectory` でヘッダを読む形）は結果が出て、`ExtLoss` と同じ数字だった。解決の規則は 1 つの配置の観察で、別の配置・読み込み方は【未確認】。
- 診断の位置（行・列・`.text` の番地）は、ビルドの出力の並びで変わる。教材と試験は文の鍵の語（`incompatible type`・`undefined reference`・`expected`）だけを見る。
