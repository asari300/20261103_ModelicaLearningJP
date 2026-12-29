# S285 `language-external-functions`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s285-language-external-functions` |
| worktree | `.git-worktree/s285-language-external-functions` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S285-language-external-functions/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の持ち分 `data` で、L3-3「外部関数」を 1 ページ書く。あわせて、S284 が入れた LANG-DIAG（run 52555870175、main 04fa9fb）の 10 行を読み、L2-11・L1-7 の「節点の行の原因は未確認」を確かめた事実に置き換える。

## 決めたこと

- 外部関数のモデルは 7 つ（動く 4、壊した 3）。C は関数ごとの `Include` に書く（`Include` の無い関数には `extern` の宣言が作られ、別の `static` の定義とぶつかった）。
- STRICT の必須は、`ExtLoss`・`ExtInterp`・`ExtObject` の `T` の厳密解との最大誤差と、`T` と `Tmo` の最大差（許容 1e-7）だけ。式・変数の数、コンパイラの文面、止まる段、ExternalObject の回数、`ExtLossH` は LANG-DIAG に出すだけ。
- 節点の行の原因: 1.27.2 は節点の事象の行を節点の約 1e-10 s あとに 2 行（左、右の順）書く。理由は【未確認】。`NODE_TOL`（1e-3 s）は変えない。締めるかは所有者の判断（既定は変えない）。
- 1.27.2 では 7 モデルを未実行と書く。CI の run 52555870175 のログに `clang` を apt で入れる行と `clang -Os` の呼び出しの行があることだけを、C のコンパイラが在る根拠にした。

## やったこと

- L3-3 のページ（地の文 3334 字）、7 モデルと C のヘッダ（`src/Modelica/language-experiments/data/ext/`）、記録（`data/language-data/ext/`）、`src/Python/language/ext.py`、ノート `dd_language_data.py` に対話 3 つ（モデル・型の対応・配列の添字）と必須・観察の omc のセル、演習 3 問（L3-3-1〜3）、出典 [1300]、試験 `tests/test_language_ext.py`。
- L2-11・L1-7 に run 52555870175 の原因を足し、10 行の写し（`data/language-ci-1272/diag_run52555870175.csv`）、台帳（run の 2 行）、`provenance.md`、代役の試験を足した。
- 一覧・件数の行（language の索引、README.md・book/index.md・FILES.md・HANDOFF.md・`book/deep-dive/README.md` の「書いたページ」22 → 23、`coverage.csv` の L15）。

## 検証

- omc の実行（手元、1.28.0-dev.beta.2）: 調べに 2 回、記録に 7 回で 9 回。そのあと、ブラウザの検査が「omc で data のモデルを実行する」ボタンを押し、`ext` の 7 モデルをもう一度動かした（34 件の量、合わなかった 0 件。ページの「実行は 9 回」は記録を作るまでの回数）。ブリーフの上限 10 回を、この検査で超えた。
- 自分の試験: `test_language_ext` 40 件、`test_language_data` と `test_language_data_nodes` と `test_marimo_dd_language` を合わせて 184 件が通った（ほかに `test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_deep_dive_shape`・`test_ch07_msl_usage` など 96 件が通った。ch07 の見張りには当たらなかった）。
- `check_docs.py`: 文書 1161 件、相対リンク 2445 件、切れ 0 件。`validate_repository.py`: 0 件。`build_figures.py --check`: 66 モジュール、709 ファイル、差 0。`build_slides.py`・`build_catalog.py build`: 差なし。
- main を取り込んだあとの検査: `check_docs.py` は文書 1166 件、相対リンク 2452 件、切れ 0 件。`validate_repository.py` は 0 件。`build_figures.py --check` は 67 モジュール、710 ファイル、差 0。`site:check` は 18 件が通った。
- `mise run site:check`: 18 件が通った（最初は題の引用符で 1 件落ちたので、題から引用符を外した）。
- `marimo check`（`dd_language_data.py`）: 指摘なし。スクリプトとして実行: 終了コード 0。`tests.marimo_strict`: 8 件。
- marimo のブラウザ検査（`dd_language_data.py`）: 部品 11、変化を確かめた 11、不具合 0。
- 照合の STRICT の実行: ノート全体を `MODELICALEARNING_STRICT_OMC=1` で動かしてはいない（omc の回数の上限のため）。ブラウザ検査のボタンの結果が上の 34 件。
- 1.27.2: 未実行（【未確認】）。CI の run: S285 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-30、統合の前）: モデル `ExtObject.mo`・`ExtInterp.mo` の全部（C の本体を含む）、`_dd_language.py` の ext の節の全部、L2-11 の直した行、記録 `runs.csv`・`generated.txt` を読んだ。C のコードは標準の C と `ModelicaUtilities.h` だけで、constructor が確保した 2 つ（構造体と配列 1 本）を destructor が解放する。コンパイルした物はコミットされていない（`.o`・`.so`・`.a` は 0）。必須の照合は事実の 29 のとおり、Include に本体を書いた 3 つの連続な状態 `T` の厳密解との差と `T` − `Tmo` だけ（許容 1e-7 K。手元の最大は 1.3e-8 と 0）。L2-11 の原因の文（1.27.2 は事象の行を節点の +8.2e-11〜+1.9e-10 s 後に 2 行、左・右の順。節点の規則が見た行は 11・8、手元 8・6）は、親が run 52555870175 から取った控えの行と同じ。台帳は 748 件がそのままで [1300] が 1 件。字数は L3-3 3334・L2-11 3977・L1-7 3968・L2-12 3874（上限 4000・3900。L2-11 と L1-7 は余りが 23・32 字）。親が回した試験: `test_language_ext`・`test_language_data`・`test_language_data_nodes`・`test_language_analysis`・`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_ch07_msl_usage`・`test_tooling` は 356 件 OK。core の全体はワーカーが main の取り込みの前に PASS 3785・FAIL 0・SKIP 0（取り込みのあとは回していない。CI に回す）。**CI の omc 1.27.2 でこの 7 モデルは未実行で、通るかは親も確かめていない**: 落ちうる所は、(1) 1.27.2 が `Include` を持つ外部関数にも `extern` の宣言を書く形（`ExtObject` の `static` の定義とぶつかってコンパイルで止まる。手元の版は `Include` が在れば宣言をコメントにする）、(2) `clang -Os` での丸めの違い（`T` − `Tmo` が 0 でなくなる。許容 1e-7 の内のはず）。落ちたら `LANG-DIAG` の `stage:`・`compiler:`・`line:` の行で読める。ページの L3-3 の本文、試験 40 件の中身、演習、`ExtLoss`・壊した 3 つのモデルは読んでいない。ワーカーの逸脱（omc の実行が上限 10 を超えて 16 回前後。ブラウザの検査がノートの omc のボタンを押したため）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
- コア（`validate_all.py`、main を取り込む前の 1 回）: PASS 3785、FAIL 0、SKIP 0。main（2116fd2a、S283 の取り込み）を取り込んだあとは、関係する 11 本の試験（`test_language_ext`・`test_language_analysis`・`test_language_data`・`test_language_data_nodes`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_ci_run_numbers`・`test_curriculum_gaps`・`test_deep_dive_shape`・`test_marimo_prose_numbers`）の 365 件が通った。
- ステージした差分の漏洩検査: `/home/` は試験の文字列だけ（検出の規則）。作者メールは noreply のみ。

## 残したこと

- `NODE_TOL` を締めるか、`ExtLossH` を必須にするか、図解を作るか（既定は、変えない・観察のみ・作らない）。
- `Library`・`LibraryDirectory` は動かしていない。1.27.2 の 7 モデルの結果は、次の CI の LANG-DIAG を読んで書く。
- main の取り込みで、書いたページ数の行は 23 から 24（L2-12 と L3-3）に合わせた。S286 が先に入るときは、親が 25 に合算する。L2-12 の出典の節の run の並びに 52555870175 を足した（親の依頼。本文は触っていない）。
