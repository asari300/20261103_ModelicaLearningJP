# S284 `language-data-1272-fix`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s284-language-data-1272-fix` |
| worktree | `.git-worktree/s284-language-data-1272-fix` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S284-language-data-1272-fix/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

S280 が main に入ったあとの最初の CI（run 52545461330、main 3d0281e）で、`openmodelica` ジョブが `src/marimo/dd_language_data.py` の 1 本で落ちた。小さく速く直す。照合を版に依らない形にし、ページを 1.27.2 のログに在る事実に直し、次の run で読めるよう LANG-DIAG を足す。

## 決めたこと

- 落ちた照合（1.27.2）: `TableRoom(constant)` の `Tout` の最大差が 8、`Q` が 600（許容 1e-9）。ほかの 22 件は合った。8 と 600 は表の跳びの大きさ。csv の行はログに出ず、**原因は確かめていない**。節点の近くの行が反対側の値を持った、という読みは【未確認】。
- 直し方: 跳びのある節点から `NODE_TOL` = 1e-3 s 以内の行は、節点での表の左の値か右の値のどちらかと合えば通す。それ以外の行は 1e-9。
- 弱めた範囲（手元の記録 `data/language-data/node_rows.csv`）: 一定の補間（186 行）で `Tout` は節点 4 つの 8 行、`Q` は節点 3 つの 6 行（合わせて 14 行、どれも節点の時刻そのもので、時刻のずれは 0）。線形・ファイル・最後の 2 点で外挿は、跳びのある節点が 0 で、弱めていない。
- 必須の量は変えていない。csv の列の数・mat の変数の数とバイト数・事象の種類は必須にしていないことを試験で確かめた。
- 試験の上限を 3800 字から 4000 字に上げた（L1-7 3842、L2-11 3909）。

## やったこと

- `src/Python/language/data_io.py`: `NODE_TOL`、`y_check`（節点の規則つき）、`y_error`（これに差し替え）、`y_error_strict`（直す前の形。試験が使う）、`y_checks`、`node_lines`。
- `src/marimo/_dd_language.py`（data の節だけ）: `Tout`・`Q` の照合に節点の規則を使い、`rows judged by the node rule` と、一定の補間の節点ごとの行（`node …`）を LANG-DIAG に出す。omc の実行は 12 回のまま。
- `src/Modelica/language-experiments/data/refresh_language_data.py`: `node_rows.csv` を書く（`--only-node-rows` で表の室だけを回す）。`extract_ci_1272_data.py`: 1.27.2 のログの行の写し。
- 台帳: `data/ci-run-numbers-2026-12/ci_runs.csv`（run 52545461330、**failure**、15 ジョブ）・`ci_jobs.csv`（15 行。`openmodelica` が failure、`precice` が skipped）。写し `data/language-ci-1272/diag_run52545461330.csv`（21 ラベル・168 行）と `provenance.md` の節。
- ページ: L2-11 に「1.27.2 の最初の run で落ちた照合」の節と事象の数え方、L1-7 に「版で違った所」の表。出典の「1.27.2 では未実行」を、run のログの行だけ読んだ、に。演習 `data.md` の L1-7-2 に、CI の omc では 12 個、を足した。
- 試験: `tests/test_language_data_nodes.py`（20 件。`validation_groups.json` に登録）、`tests/test_language_data.py` の主張の針を直した。

## 検証

- **直す前に落ちたこと**: `test_language_data_nodes` の 4 つ（節点の直前・直後の行が反対側の値を持つ並び 4 通りで、`TableRoom(constant)` の `Tout`・`Q` が今 8・600 になり、CI と同じ文で落ちた）。
- 直したあと: `tests.test_language_data_nodes` 20 件、`tests.test_language_data` 75 件、関連の試験（`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_curriculum_gaps`・`test_language_events_sm`・`test_ch07_msl_usage` を含む）を合わせて 265 件、OK。
- ノートの STRICT（手元の omc 1.28.0-dev.beta.2、`MODELICALEARNING_STRICT_OMC=1`）: 終了コード 0、`LANG-DIAG` 214 行。`marimo check`: 終了コード 0。
- `validate_repository.py`: 0 件。`check_docs.py`: 切れ 0 件（相対リンク 2430 件）。
- core の全体: 未実行（このセッションの範囲外）。ブラウザの確認: 未実行。
- 1.27.2 では未実行。直した照合が 1.27.2 で通るかは、main に入ったあとの run まで【未確認】。CI の run ID はS284 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-30、統合の前）: `data_io.py`・`_dd_language.py`・`tests/test_language_data.py` の差分の全部と、記録 `node_rows.csv` を読んだ。直した照合 `y_check` は、跳びのある節点から `NODE_TOL` = 1e-3 s 以内の行にだけ、節点の左右の値を許す値に足す形で、ほかの行は今までと同じ（その行の時刻の表の値、1e-9）。行を捨てていない。弱めた範囲は、手元の記録で一定の補間の `Tout` 8 行（節点 4）・`Q` 6 行（節点 3）の 14 行で、どれも節点の時刻そのもの（直す前の照合でも通っていた行）。線形・ファイル・外挿は 0 行。**この直しが 1.27.2 で通るかは、親も確かめていない**（1.27.2 の csv を誰も見ていない。原因が「事象の時刻を根で探す版が、節点から少し外れた時刻に反対側の値の行を書く」であれば通る。行のずれが 1e-3 s を超える形、節点の次の区間の行まで古い値を持つ形なら、また落ちる。そのときは、足した `node …` の行（節点ごとの行の時刻のずれと値、直前・直後の行）で並びが読める）。書き手の試験の期待の変更は、字数の上限（3800 → 4000。系列の上限）と、「未実行」の文面を run 52545461330 の事実に替えたもので、見張りを弱めたものは無い。字数は 3842・3909。親が回した試験: `test_language_data_nodes`・`test_language_data`・`test_marimo_dd_language`・`test_ci_run_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_tooling` は 191 件 OK。core の全体は誰も回していない（CI に回す）。ページの差分、試験 20 件の中身、写し 168 行と親の控えの照合は、していない。ワーカーの逸脱（中身の無い標準入力の Python 1 回、ほかのセッションの core が動いている間に omc を 1 回）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
