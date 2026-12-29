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
