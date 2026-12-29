# S286 `language-blocks-complex`

| | |
| --- | --- |
| 日付 | 2026-12-30 |
| ブランチ | `feature/s286-language-blocks-complex` |
| worktree | `.git-worktree/s286-language-blocks-complex` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S286-language-blocks-complex/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

言語の資料の持ち分 `events` に、L3-8「Blocks と Complex の部品選び」を 1 ページ書く。モデル（`src/Modelica/language-experiments/events/blocks/`）、手元の omc の記録（`data/language-events/blocks/`）、`language_events.py` と `_dd_language.py` の関数、既存ノート `dd_language_events.py` への節（対話 3 つ以上。ノートは 86 本のまま）、演習 3 問、主張の試験 `tests/test_language_blocks.py`、出典（[1310]〜[1319] の枠）。ページは `prose_chars` 4000 以下で「1.27.2 では未実行」と書く。

## 決めたこと

- 必須にする量は、室温・積算時間の厳密解との差、Complex の値（列が在るとき）、壊した 3 本が結果を出さないことだけ。式と変数の数・事象・刻み・切り替えの回数と時刻・初期の入切は LANG-DIAG に出すだけ（S284 の決まり。1.27.2 で動いたことのないモデル）。STRICT の omc は 10 回。
- Complex は、列が無い・結果が無いときは見るだけにした。既定は「最初の 1.27.2 の run のあとで必須に上げる」。
- `ThermoWhen` との比べ方は、main に入った `analysis.compare_results`・`jump_time_errors`（L2-12。親の連絡）を使い、自分では書かない。
- `tests/test_ch07_msl_usage.py` の見張りの表は、8 ファイルを名前で足した（4 から 12）。許す MSL の語はファイルごとの正規表現で絞り、`BlkMinMax` は MSL を引かないことを試験で見る。見張りは弱めていない。
- `tests/test_language_events.py` の `matches` に、負の数は値も負のときだけ合う条件を足した（大きさだけでなく向きも見る。L3-8-1 の虚部 −0.4 のため。強めた）。
- `Hysteresis` の状態事象が `ThermoWhen` の約半分（7 と 15）になる理由と、`Limiter` の事象が 0 になる理由は調べておらず、書かない。
- 出典は 4 件（[1310]〜[1313]、v4.1.0 の `.mo`）を足した。仕様 14 章は既存の [1159]。取得は 6 回（仕様 14 章の 404 の 1 回を含む）。

## やったこと

- ページ `book/deep-dive/language/l3-8-blocks-complex.md`（字数 3822）、演習 `exercises/events.md` に 3 問（events は 11 問）。
- モデル 9 本、`refresh_language_blocks.py`（omc の起動 21 回）、記録 7 ファイル。
- `language_events.py`: `on0` 引数、P 制御・Complex・MSL の部品を数える関数。`_dd_language.py`: events/blocks の節。
- 試験 `test_language_blocks`（43 件）、`test_language_events` の演習の登録と `matches`、`tests/validation_groups.json` に登録。
- ノート `dd_language_events.py` に節（スライド 2 つ、対話 3 つ、照合、STRICT の呼び出し）。
- 共有の行: README・FILES・HANDOFF・`book/index.md`・`book/deep-dive/README.md`・`book/deep-dive/language/index.md`・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`・`src/marimo/README.md`・`coverage.csv`（L21・L31 を「有」に）・`references.md`（一部 143→147、合計 786→790、番号つき 754→758）・`sources-book.json`。書いたページは 25（main の 24 に足した）。
- 推敲: yomiyasu の lint の候補 3 件のうち文章は直さなかった（`doc/yomiyasu/2026-12-30-S286-language-blocks-complex.md`）。

## 検証

- 新しい試験 `test_language_blocks`: 43 件 OK（実行した）。
- 関連の試験（実行した）: `test_language_events` 61 件、`test_ch07_msl_usage` 12 件、`test_hvac_hx` 21 件、`test_language_events_sm` 41 件、`test_deep_dive_shape` 24 件、`test_entry_docs_counts` 3 件、`test_marimo_dd_language` 47 件、`test_marimo_prose_numbers` 6 件、`test_fix_propagation_notebooks` 13 件、`test_curriculum_gaps` 21 件、`test_references_status` 7 件、すべて OK。
- 手元の omc 1.28.0-dev.beta.2 の起動は合計約 100 回（探索を含む。記録の書き直しは 21 回を 4 回）。1.27.2 では未実行。
- `check_docs.py`: 切れ 0 件（文書 1170 件・相対リンク 2459 件）、S286 のスライド OK（main の dea3cea2 の取り込み後）。
- `validate_repository.py`: 0 error。
- `build_figures.py --check`: 67 modules、710 files、差 0、誤り 0（main の dea3cea2 の取り込み後）。
- サイト: `npm ci` と `npm run build`（254 ページ。main の dea3cea2 の取り込み後）、`tests/test_site_build.py` 18 件 OK。
- ノート（main の取り込み後）: `marimo check` 問題 0、スクリプトとして実行 OK、`tests.marimo_strict` 8 件 OK。ブラウザの検査は取り込みの前に 1 回だけ実行した（取り込み後は、他のセッションの core が回っていて「ブラウザは機械で 1 つ」の枠が使えず、回していない。ノート本体は取り込みで変わっていない）。その結果（`scripts/marimo_browser_check.py`、ほかの worktree の `.venv-marimo` と `.venv-browser` を読むだけで使った。omc のボタンは押さない）は部品 8、変化を確かめた 7、押さなかった 1、不具合 0。omc のボタン（STRICT の 10 回）はローカルで押していない（1.27.2 の CI に任せる）。
- `validate_all.py`（core。main の dea3cea2 を取り込んだあと。実行した）: PASS=3865 FAIL=0 SKIP=0 EXPECTED_FAIL=0。FMI・SSP・protocols・lang・site・browser の群は回していない（site は別に、ビルドと `test_site_build` 18 件を実行した）。
- ステージした差分の漏洩検査: コミットごとに `/home/` を確認（試験の文字列だけ）。
- 字数: L3-8 が 3822（上限 4000）。
- 取得: 6 回（仕様 14 章 2 回（404 を含む）・`Logical.mo`・`Nonlinear.mo`・`Complex.mo`・`ComplexMath.mo`）。
- セッション記録の `--check`: 親が行う。
- CI の run ID: S286 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-30、統合の前）: `_dd_language.py` の events/blocks の節の全部、見張りの試験 `tests/test_ch07_msl_usage.py` と `tests/test_language_events.py` の差分の全部、モデル `BrokenBlkBand.mo`、記録 `blocks_runs.csv` の頭と `blocks_diag.json` の壊した 3 本を読んだ。見張りの表は 4 → 12（名前で 8 ファイル。ファイルごとの正規表現が、そのファイルの `Modelica.` で始まる名前を全部見る。フォルダごと許していない。MSL を引かない `BlkMinMax.mo` は表の外で、引いていないことを試験が見る）。**MSL の写しの数を親が別の数え方（`grep`）で数え直した**: `Blocks/Logical.mo` の block は 29、`Nonlinear.mo` は 7、`Math.mo` は 84 で、記録 `msl_blocks.csv` と同じ。必須の照合は事実の 29 のとおり、連続な状態（`T` の厳密解との差 1e-6・`onTime` の最後 1e-2。L1-3 が 1.27.2 で通している測り方と同じ）と、P 制御の `T`（1e-7。手元の最大 1.8e-9）、`Complex` の値（結果が出て列が在るときだけ。1e-12）、壊した 3 本が結果を出さないこと。台帳は 749 件がそのままで 4 件（[1310]〜[1313]）。字数は 3822。親が回した試験: `test_language_blocks`・`test_language_events`・`test_language_events_sm`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_marimo_dd_language`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_references_status`・`test_curriculum_gaps`・`test_tooling` は 286 件 OK。core の全体はワーカーが main dea3cea2 を取り込んだあとに PASS 3865・FAIL 0・SKIP 0。**CI の omc 1.27.2 でこの 9 モデルは未実行で、通るかは親も確かめていない**: 落ちうる所は、(1) 帯の中から始めて `pre_y_start=true` にした `BlkHyst` の最初の入切が 1.27.2 で違う形（`T` の差が大きく出る）、(2) `BrokenBlkBand`（MSL の `Hysteresis` の assert。手元は初期化で止まり結果なし）が 1.27.2 で結果のファイルを書く形。落ちたら `LANG-DIAG` の `on at start`・`has result` の行で読める。ページの本文、試験 43 件の中身、演習、`language_events.py` の `on0` の引数の実装、ThermoWhen との比較の数字は読んでいない。ワーカーの逸脱（中身の無い標準入力の Python を 3 回打ち、3 回とも自動モードに拒否された。手元の omc の起動は探索を含めて約 100 回で、ブリーフの目安 10 回を大きく超えた）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- Complex の値を必須に上げる時期（最初の 1.27.2 の run のあと）。
- `Hysteresis` の事象 7 と `ThermoWhen` の 15、`Limiter` の事象 0 の理由は未調査。
- `BlkMinMax`・`BlkPBlocks` は見張りの表に入れていない。
- 自動モードの確認で、標準入力で Python を渡す呼び出し（中身は空）が 3 回拒否された。どれも打ち間違いで、実行されていない。
