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

- 上の run と同じ規則（`Error -` を `Error:` に戻す。最初のブロックだけ。220 字で切る）。
- 結果が出たモデルは、結果の csv の列を 1 行で出す `columns: …` の行がある（S258 が足した。30 個で切る）。最初のブロックが検査だけの実行（結果なし）のとき、同じモデルの後のブロックの `columns:` の行を 2 行目に足した（続く行の番号は 1 つずつずれる）。
- ビルドの失敗（`RangeSizeB`・`RangeProbeOriginal`）は、`Error: Error building simulator. Build log:` の見出しの行（その後ろの clang のコマンドの行は写さない）と、コンパイラの出力のうち `error:`・`note:`・`errors generated`・引用された 1 行とその下の `^` の行・`make:` の行だけを写した。
- ログイン名・ホスト名・ランナーの内部のパスが無いことを、試験（`tests/test_language_arrays_audit.py`）が見る。

読み取れること:

- 式と変数の数: 前の run と同じ（壁・`WallFaceFlux`・`WallSteady`・`WallSlice`・`WallIfN`・`CondLoad`・`SliceProbe`・`SizeInferred`・`SliceEnd`・`LayerTable`・`LayerFlat`・`NodeRecord`・`EnumProbe`・`BrokenRecordHalf`）。
- 壊したモデル 11 と、`WallDirect` の N = 1 のうち、1.27.2 の checkModel が `completed successfully` と式・変数の数を返すのは 5 つ（`BrokenMissingEq`・`BrokenExtraEq`・`BrokenRecordHalf`・`BrokenIfVarying`・`BrokenCondRef`（`withGain=false`））。このうち式の数が合わない 4 つの `Too few equations`・`Too many equations` は、実行の段で出る。名前・型・添字・大きさの誤り（残りの 6 つと N = 1）は、数が出る前に検査の段で止まる。
- `size((1:N) .- 1, 1)` のビルドの失敗は、宣言の無い関数 `add_alloc_integer_array_scalar` の呼び出し（`RangeSizeB`・`RangeProbeOriginal`）。
- 結果の csv に列が出なかった変数は `kSel`・`y`・`col`・`row`・`tail`、`SliceEnd` の全部。出たのは、状態と `der`、式で計算した変数（`kSum`・`sCol`・`sTail`・`b[1..3]`・`total`・`a.T`・`a.q`）。パラメータ（やその要素・スライス）にそのまま等しい変数が出ないという見え方だが、原因（別名の除去か、出力の絞りか）は【未確認】。
