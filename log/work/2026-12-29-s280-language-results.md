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
- CI: S280 自身の CI の run ID はS280 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L1-7 の前半（csv と mat の形の表まで）、L2-11 の前半（題材・補間）、`omc_run.py` の差分の全部、見張りの試験 `test_ch07_msl_usage.py`・`test_language_events_sm.py`・`test_language_arrays_l12_l21.py` の差分の全部を読んだ。**親が手で確かめたもの**: (1) `ResultRoom.mat` の大きさ。ページの表の行列の寸法から、文字 44 + 154 + 658、int32 224、double 112 + 704、ヘッダ 20 × 6、行列の名前 47 を足すと 2063 バイトで、ファイルの大きさと合う。(2) L2-11 の厳密解の式（入力が直線 u0 + s (t − t0) の 1 次系の解 T = u − s/K + (T(t0) − u0 + s/K) exp(−K (t − t0))）は、dT/dt = K (u − T) を満たす。時定数は 200000 / 50 = 4000 s。(3) 20 区間で 22 行（21 時刻と終わりの行の重複）は、S278 の監査の事実と合う。**`omc_run.py` の変更**: 引数 4 つ（既定は前と同じ動き）と、修飾の中の `\\` と `"` の escape。既存の呼び出しの修飾に引用符・逆斜線を含むものが無いことを `grep` で確かめた。**見張り**: `MSL_BY_DESIGN` は 3 → 4（`language-experiments/data/TableRoom.mo` を名前で 1 件。表の大きさと、ファイルごとに使う MSL の部品を試験が固定している）。`Modelica.` の名前を書く新しい `.mo` は `TableRoom.mo` だけ。`test_language_arrays_l12_l21.py` の直しは、題の検索が `L2-11` を拾わないようにする正規表現で、期待値は変わっていない。バイナリ 2 つ（2063・12539 バイト）の中の文字列に、パス・ログイン名は無い。台帳の新規は [1267]〜[1269]、[1217] に追記。字数は 3686・3359。親が回した試験: `test_language_data`・`test_language_analysis`・`test_language_arrays_l12_l21`・`test_language_events_sm`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_marimo_dd_language`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_language_annot`・`test_language_documentation`・`test_language_diag_init`・`test_tooling`・`test_cards`・`test_book_figures` は OK（図の試験が長く、8 分を超えた）。L1-7 の後半、L2-11 の外挿・ファイル・壊した表、演習、試験 75 件の中身、表の誤差の数字は読んでおらず、数え直していない。**core の全体は、ワーカーが取り込みのあとに回して 3659 件中 FAIL 1（上の題の検索。直した）。直したあとは回していない**（CI に回す）。新しい 3 モデルと `.mat` の読み手は 1.27.2 で未実行。ワーカーの報告のとおり、標準入力に Python を渡す形を 2 回使った（1 回は自動モードに止められてファイルの形に切り替え、1 回は中身が空）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
