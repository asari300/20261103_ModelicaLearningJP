# S280 `language-results`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s280-language-results` |
| worktree | `.git-worktree/s280-language-results` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S280-language-results/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の新しい持ち分 `data` の L1-7「結果ファイルの読み方と作図」と L2-11「時系列を入力にする」の 2 ページを、モデル・記録・Python・ノート・演習・試験とともに書く。手元の omc は 1.28.0-dev.beta.2、CI は 1.27.2。版で変わる形は必須にしない。

## 決めたこと

- 必須（STRICT）は、T の厳密解との最大誤差（全部の行）と、L1-7 の csv の式・変数の数、表を読んだ室では在れば `Tout`・`Q` の表との差。mat の中身、滑らか・周期・壊した表の診断、事象の数、L2-11 の式・変数の数は、常に ok の記録として `LANG-DIAG` に出す。omc の実行は 12 回。
- `.mat` は 2 つだけコミットした（2063 バイトと 12539 バイト。上限 200 kB の内）。
- `omc_run.py` に `output_format`・`variable_filter`・`inputs`・`result_bytes` を足し、`loadString` の修飾の引用符をエスケープした（既存の呼び方の文は変えない）。
- `MSL_BY_DESIGN` に `language-experiments/data/TableRoom.mo` を 1 ファイルだけ足し、件数の検査（3 → 4）と正規表現を直した（弱めていない）。
- 表は自作の合成データ。気象データは置かず、hvac L3-6 へリンクだけ。
- 出典は [1267]〜[1269] の 3 件と、[1217] への 1 項の追記。取得は 5 回（予算 6）。

## やったこと

- モデル 3 本（`src/Modelica/language-experiments/data/`）、表のファイル 2 つ、記録 `data/language-data/`（CSV・JSON・`.mat` 2 つ）、`src/Python/language/data_io.py`、図 `src/Python/figures/fig_language_data.py`（SVG 2 枚）、ノート `src/marimo/dd_language_data.py` と `_dd_language.py` の末尾の節、演習 `exercises/data.md`（6 問）、試験 `tests/test_language_data.py`。
- ページ 2 つ（字数 L1-7 3686、L2-11 3359。上限 3800）、`index.md`・台帳 L20・L33・用語集 6 件・出典 3 件（と [1217] の追記）・入口の数字（ページ 18、ノート 84・掘り下げ 48・言語 6）。
- `git merge main`（0c38c2c2、S275）。衝突 12 ファイルは、`omc_run.py` は `linearize_at` と自分の引数を両方残し、索引・出典の行は main の行の後ろに自分の行を足し、ノート・ページ・節の数を数え直した（ノート 85、掘り下げ 49、言語のノート 7、言語のページ 20、台帳の番号は [1267]〜[1269]、references は一部 137・合計 780・番号つき 748）。`tests/test_language_arrays_l12_l21.py` の題の検索が `language L2-11` を `L2-1` と取り違えたので、数字が続く題を数えない正規表現にした（弱めていない。期待は [1158, 1159] のまま）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、1.27.2（未実行）を分ける。

- `tests.test_language_data`: 75 件、OK（omc は動かさない）。
- 関連の試験（`test_deep_dive_shape`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_marimo_dd_language`・`test_curriculum_gaps`・`test_ch07_msl_usage`・`test_language_events_sm`・`test_language_data`）: 241 件、OK。
- `build_figures.py --check`: 差分 1（`l211_tables.svg`。凡例を直したあとの描き直し忘れ）→ 描き直して解消。
- 記録の更新（`refresh_language_data.py`、omc を実行した）: `ResultRoom` 22 行・csv 8 列・mat 14 列、`ThermoWhen` 232 行・csv 6 列・mat 12 列。
- ノートの STRICT（手元の omc 1.28.0-dev.beta.2、取り込みの前）: 終了コード 0、`LANG-DIAG` 204 行。`marimo check`: 終了コード 0（取り込みのあとも）。
- ブラウザの確認（`scripts/marimo_browser_check.py`）: 部品 5、変化を確かめた 5、不具合 0（omc のボタンは 36.1 秒、24 件の量を厳密解と比べ、合わなかったのは 0 件）。
- `validate_repository.py`: 0 件。`build_figures.py --check`: 差分 0・誤り 0（709 ファイル）。`check_docs.py`: 切れ 0 件（相対リンク 2417 件）。
- 全 core（`scripts/validate_all.py`。取り込み後）: 3659 件、1 件失敗（上の題の検索）。直して `test_language_arrays_l12_l21` 45 件を回し直した（OK）。直したあとの全体は回し直していない。
- 1.27.2 では未実行。main に入ったあとの run で確かめる。
- CI: S280 自身の CI の run ID は【親が記入】
