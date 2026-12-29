# S272 `language-state-machines`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s272-language-state-machines` |
| worktree | `.git-worktree/s272-language-state-machines` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S272-language-state-machines/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

(A) 言語の資料の L3-1「状態機械」を書く。同じサーモスタットを `when` と Integer、MSL の `Modelica.StateGraph`、仕様 17 章の状態機械で書き、厳密に決まる量（入切の時刻・暖房の時間・室温）と比べる。(B) CI の omc 1.27.2 の値（run 52487171643・52490696887）を L1-3 の `BrokenLoop`・`ThermoNoInit` と L2-4 の `BrokenFinalRedeclare` に反映し、2 つの run の台帳の行は S271・S270 が足した行を使う。

## 決めたこと

- 17 章の状態機械はクロックつきなので、`Clock(dt)`・`sample`・`hold` で連続の室温につなぐ。仕様 16 章は読んでいない（【未確認】）。
- 17 章の厳密解は「条件が成り立ったあとの最初の tick で切り替える」折れ線で、`language_events.clocked_*` に足した。`dt` = 1 s と 10 s の omc の切り替えの時刻と 0 s の差で一致した。
- `tests/test_ch07_msl_usage.py` の MSL の見張りは、名前を挙げた 3 ファイル（`SmStateGraph`・`BrokenSmNoRoot`・`BrokenSmNoInitial`）だけの許可表 `MSL_BY_DESIGN` を足して通した（見張りの目的は 07 章の「`package.mo` が使うクラスの数」を守ること。`StateGraph` を使うのがページの主題）。許可表が 3 ファイルを超えず、各ファイルが本当に MSL を引くことも試験にした。
- 1.27.2 では新しいモデルは未実行。ノートの必須は `SmWhen` の状態だけで、ほかは `LANG-DIAG` に出す。1.28.0-dev の値を 1.27.2 の値として書かない。
- L1-3 の 1.27.2 の最後の行は 500 s（手元の 1.28.0-dev は 600 s）。L2-4 は 1.27.2 が `final` を無視して置換が効いた（room.T 9.17915001）。「次の run」と【未確認】を事実に直した。L1-3 は 4000 字を超えないよう本文の 1 文を縮めた。
- `immediate` をパラメータにすると omc が切り替えを黙って落とした件は、ページの主張に入れていない。

## やったこと

- 新規: `book/deep-dive/language/l3-1-state-machines.md`（地の文 2909 字）、モデル 8 本と更新用の `refresh_language_sm.py`（`src/Modelica/language-experiments/events/sm/`）、記録 `data/language-events/sm_{runs,switches}.csv`・`sm_diag.json`・`sm_provenance.json`、試験 `tests/test_language_events_sm.py`（35 件）、演習 2 問（`exercises/events.md`）。
- 変更: L1-3・L2-4・L2-7、`index.md`、`book/deep-dive/README.md`・`README.md`・`FILES.md`・`HANDOFF.md`・`book/index.md`・`src/marimo/README.md`、用語集 3 行、出典 `[1242]`・`[1243]`（`references.md`・`sources-book.json`）、`coverage.csv` の L10 を有に、`language_events.py`、`_dd_language.py`、`dd_language_events.py`、固定していた試験 5 本、`validation_groups.json`、台帳は、S271・S270 が足した行を使った（`CiLedger` の試験で 2 run の 15 ジョブ全成功を確認）。
- 取得した出典は 2 件（仕様 17 章と MSL の `StateGraph.mo`。上限 6）。

## 検証

実行した（手元の omc 1.28.0-dev.beta.2）と、CI の写しだけを読んだ（1.27.2。手元に無い）と、未実行を分ける。

- 手元の omc の実行: 8 モデル 9 回の実行（`refresh_language_sm.py`）。`SmWhen`・`SmStateGraph` は入切の時刻が厳密な時刻と 1.3e-5 s 以内、`SmSpec` は `clocked_*` と 0 s の差。壊した形は 5 本のうち 4 本が診断なしか警告だけで通った。
- 新しい試験 35 件（`tests/test_language_events_sm.py`）。
- 関連の試験の束（main の 336121cf を取り込んだ後）: 401 件、失敗 0。その後の取り込み（S271・S270・S274・S276）のあとにも、関連の束 481 件・291 件が通った（`test_language_events_sm`・`test_language_events`・`test_language_events_audit`・`test_language_names`・`test_language_names_audit`・`test_marimo_dd_language`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_curriculum_gaps`・`test_deep_dive_shape`・`test_ci_run_numbers`・`test_entry_docs_counts`・`test_marimo_prose_numbers`・`test_fix_propagation_notebooks`・`test_cards`）。
- ページの字数: L3-1 2909、L1-3 3993、L2-4 3992、L2-7 3443（上限 4000）。
- `marimo check`（`ch*.py`・`dd_*.py`）: 終了コード 0。`dd_language_*.py` 5 本のスクリプト実行: 終了コード 0。`tests.marimo_strict`: 7 件、通った。ブラウザの確認（`marimo_browser_check.py`、`--skip-label omc`）: 部品 4、変化を確かめた 3、押さなかった 1、不具合 0。
- `check_docs.py`: リンク切れ 0（相対リンク 2362 件）、スライド OK。`validate_repository.py`: 0 件。`build_figures.py --check`: 65 モジュール・707 ファイル、差分 0・誤り 0。
- サイト（`npm ci` と build）: 239 ページ、`tests/test_site_build.py` 18 件が通った。
- 全 core（`scripts/validate_all.py`）: PASS 3419、失敗 1、スキップ 0（main の 2b5f1992 の 1 つ前までを取り込んだ木で 1705 秒。失敗した 1 件は S271 の `test_language_functions_audit` の「一部」の件数の正規表現 `12\d` が、出典の追加で 130 になって合わなくなったもの。`1[2-9]\d` に直し、その試験と、その後に取り込んだ main の差分の試験の束 291 件が通った。core の全体は、直したあとに回し直していない）
- 1.27.2: L3-1 の新しいモデルは未実行（CI の初回で分かる）。1.27.2 の `BrokenLoop`・`ThermoNoInit`・`BrokenFinalRedeclare` は CI の run のログから写した値。
- ステージした差分の漏洩検査: 追加行の検査で、決めた語の一覧（ログイン名・ホスト名・メール・トークン・金銭の語）は該当 0 件。メール様の文字列 3 件は marimo の `@app.cell`、絶対パス様 1 件は試験の `assertNotIn`（記録の中に絶対パスが無いことの検査）。`git log main..HEAD --format=%ae` は noreply だけ
- CI: S272 自身の CI は、マージ後に親が確かめる。run: S272 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L3-1 の前半（題材〜MSL の StateGraph）、L1-3・L2-4 の差分の全部、見張りの 2 つの試験と `test_language_functions_audit.py` の差分を読んだ。見張りの許可の表 `MSL_BY_DESIGN` は名前を決めた 3 ファイルだけで、フォルダごとは許しておらず、表の大きさ（3）と「同じフォルダの MSL を使わないモデルは見張りの中に残る」ことを試験が固定している。L1-3・L2-4 の 1.27.2 の値（`BrokenLoop` 8 行・500 s・1.175030973484919、`ThermoNoInit` 202 行・T max 0、`BrokenFinalRedeclare.Use` 9.17915001）は、親が取っておいた CI のログの行と同じ。**親の直し（1 件）**: L2-4 の出典の節は、`BrokenFinalRedeclare.Use|room.T last:` の行を「run 52487171643・52490696887 のログ」と書いていたが、この行を出す `print` は S267 が足したもので、52487171643 のログには無い（親のログで 0 行、52490696887 で在る）。「run 52490696887」だけに直し、試験のコメントも合わせた（依頼の書き方が 2 つの run を並べていたのが元。`BrokenLoop`・`ThermoNoInit` の行は両方の run に在るので、L1-3 はそのまま）。字数は 2909・3993・3992。台帳の新規は [1242]・[1243]。`test_language_functions_audit.py` の件数の正規表現を広げた 1 件（`12\d` → `1[2-9]\d`）は、件数そのものを `test_references_status` が厳密に見ているので受け入れた。親が回した試験: `test_ci_run_numbers`・`test_language_events`・`test_language_events_audit`・`test_language_events_sm`・`test_language_names`・`test_language_names_audit`・`test_language_diag_init`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_marimo_dd_language`・`test_entry_docs_counts`・`test_references_status`・`test_deep_dive_shape`・`test_language_functions_audit`・`test_cards` は 473 件 OK（直しのあと、関わる 5 つをもう一度回して 214 件 OK）。L3-1 の後半（仕様の状態機械・壊した 5 本）、演習、試験 35 件の中身、tick の厳密解は読んでいない。**core の全体は、ワーカーが 1 回回して FAIL 1（上の正規表現。直した）、直したあとは回していない**（CI に回す）。新しい 8 モデルは 1.27.2 で未実行。ワーカーの逸脱（中身の無い標準入力の Python 1 回、CPU の idle が低いときに core を始めて自分で止めた 1 回）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- 時計が無い形（室温が 0 のまま）と、`immediate` をパラメータにしたときの切り替えの消失は、原因を調べていない。
- 階層（`CompositeStep`）・並列・遅延遷移・`immediate = false` は動かしていない。
- 仕様 16 章（`sample`・`hold`）を読んでいない。
- 最初の CI のあと、`StateGraph` と 17 章のモデルを必須に上げるかを決める（既定: 上げる）。
