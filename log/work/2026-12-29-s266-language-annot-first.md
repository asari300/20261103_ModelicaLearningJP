# S266 `language-annot-first`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s266-language-annot-first` |
| worktree | `.git-worktree/s266-language-annot-first` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S266-language-annot-first/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の `annot` の持ち分、L1-4「annotation の読み方」と L2-5「単位と displayUnit」の 2 ページを、モデル・記録・Python・ノート・演習・試験とともに書く。手元の omc は 1.28.0-dev.beta.2、CI は 1.27.2。版で変わる形は必須にしない。

## 決めたこと

- 必須（STRICT）は、式と変数の数、室温の厳密解との差、注記だけが違うモデルどうしの最大差、構文の誤りが結果を出さないことだけ。`HideResult` の列、`Evaluate` と `-override`、`experiment` の既定、旗、`uses`、単位の警告は、常に ok の記録として `LANG-DIAG` に出す。
- `omc_run.py` の `run_language_model` に `defaults=False` を足した（引数なしの `simulate` を動かすため）。既存の呼び方の `simulate` 文は変えない。試験（`OmcRunDefaults`）で確かめた。
- 単位の部屋の許容は 1e-5（約 294 K の値で dassl の誤差が 1.4e-7 になり、既定の 1e-7 を超える）。
- 旗なしの検査でも単位の警告が出たことは、起きたことと書き、原因は【未確認】。
- ノートのファイル名は `dd_language_units.py`（`openmodelica` ジョブは `dd_*.py` を名前の順に回して最初に落ちたノートで止まるので、`names` の後ろに回る名前にした）。
- 出典は [1212]〜[1216] の 5 件、取得は 5 回（予算 8）。

## やったこと

- モデル 21 本（`src/Modelica/language-experiments/annot/`）、記録 `data/language-annot/`、`src/Python/language/annot.py`、ノート `src/marimo/dd_language_units.py` と `_dd_language.py` の末尾の節、演習 `exercises/annot.md`（6 問）、試験 `tests/test_language_annot.py`（57 件）。
- ページ 2 つ（字数 3413・3319）、`index.md`・台帳 L11・L14・用語集 4 件・出典 5 件、入口の数字（ページ 12、ノート 83・掘り下げ 47・言語 5）。
- `git merge main`（fa31e773、S263）の衝突 8 件は main 側を取り、自分の行を入れ直した。取り込みのコミットの件名が、直前の試験の修正の件名になった（`git commit -a` を回したため。履歴は書き換えない）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、1.27.2（未実行）を分ける。

- `tests.test_language_annot`: 57 件、OK。
- 関連の試験（`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_references_status`・`test_deep_dive_shape`・`test_fix_propagation_notebooks`・`test_marimo_dd_language`・`test_curriculum_gaps`・`test_language_arrays*`・`test_book_commands`・`test_ci_run_numbers`・`test_site_build`）: マージ後に 311 件、OK。
- ノートの STRICT（手元の omc）: 終了コード 0。必須の照合 39 件・失敗 0、記録の照合 71 件・失敗 0、版で変わる形の記録 18 件（常に ok）。`marimo check`: 終了コード 0。
- ブラウザの確認（`scripts/marimo_browser_check.py`）: 部品 3、変化を確かめた 3、不具合 0（omc のボタンは 111 秒、57 件の量を照合、合わなかったのは 0 件）。
- ページの字数: L1-4 3413、L2-5 3319（上限 4000）。
- `validate_repository.py`: 0 件。`build_figures.py --check`: 差分 0・誤り 0（707 ファイル）。`check_docs.py`（`.claude/skills/session-docs/`）: 切れ 0 件（相対リンク 2327 件）。
- サイト（`npm ci` と build）: 238 ページ、`tests/test_site_build.py` 18 件を含め OK。
- 全 core（`scripts/validate_all.py`。main の 6a74f819（S265）まで取り込んだ状態）: 3218 件、失敗 0、スキップ 0（1556 秒）。そのあと d731e013（S269）を取り込み、関連の試験だけを回し直した。
- 1.27.2 では未実行。main に入ったあとの run で確かめる。
- CI: S266 自身の CI の run ID は、マージ後にS266 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L2-5 の本文（単位は属性〜よくある誤り）と `UnitTrapWrong.mo`、`_dd_language.py` の `annot` の節の全部、`omc_run.py` の差分を読んだ。手で計算し直して合ったもの: 単位の部屋の Tinf = (1000 × 295.15 + 50 × 273.15) / 1050 = 294.1024 K、τ = 2e5 / 1050 = 190.5 s、2000 s 後 294.1018 K。罠（Tset = 22）の Tinf = 33.9595 K、2000 s 後 33.9661 K、ヒーターの出力 −11966 W、最後の室温の差 260.136 K。L1-4 の部屋は 10 (1 − exp(−5)) = 9.93262（Q = 1000 なら 19.8652）。`omc_run.py` の変更は、引数が全部在るときの `simulate` の文を変えない（`k=v, ` を並べてから `outputFormat` を続ける形で、前と同じ文字列になる）ことを差分で確かめた。必須の照合の「同じ式のモデルどうしの差」の許容は 0 ではなく Tolerance の 1000 倍の 2 倍で、`Evaluate` の畳み込みの丸めでは落ちない。版で変わる形の 5 つの節は `guarded` の中で、結果が出ない枝が在る。ノートの名前 `dd_language_units.py` は、`scripts/marimo_check.sh` が `dd_*.py` を名前の順に回すこと（`dd_language_names.py` の次）を確かめた。名前を替えたあとに親が回したもの: `marimo check`（指摘なし）、omc なしのスクリプト実行（rc 0）、`test_language_annot`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_ci_run_numbers` は 173 件 OK。**名前を替えたあとの STRICT（omc）とブラウザの確認は未実行**（親が回そうとした時点で、ほかのワーカーの omc と core が動いていて、空きメモリが 2877 MB で 3000 MB に足りなかった）。台帳の新規は [1212]〜[1216] の 5 件、既存の変更は無し。字数は 3413・3319。L1-4 の本文、演習、試験 57 件の中身、記録の csv は読んでいない。core の全体はワーカーが main 6a74f819 の時点で回した（PASS 3218）。そのあとの取り込みの分は CI に回す。**21 モデルは 1.27.2 で未実行**で、統合の run で初めて動く。古い解説書（S248）に計画のときの名前 `dd_language_annot.py` が残る（当時の記録なので直さない）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- 21 モデルの 1.27.2 の動き、旗なしの検査で単位の警告が出る原因は【未確認】。
- `Documentation` 注釈の書き方は L3-4。
- 判断を待つ事項は解説書の「次回」に 1 件 1 行で書いた。
