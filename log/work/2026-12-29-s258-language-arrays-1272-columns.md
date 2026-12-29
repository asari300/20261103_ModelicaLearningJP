# S258 `language-arrays-1272-columns`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s258-language-arrays-1272-columns` |
| worktree | `.git-worktree/s258-language-arrays-1272-columns` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S258-language-arrays-1272-columns/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。S255 を入れた main（3c170e6）の CI（run 52436552114、omc 1.27.2）で `core` は通り（PASS 2829・FAIL 0）、`openmodelica` が `dd_language_arrays.py` の `arrays_l12_live_all` の `EnumProbe` で `KeyError: 'kSel'` で落ちた。1.27.2 の結果の csv に `kSel` の列が無い（`idx`・`back`・`earlier`・`isWood` は在った）。小さく・速く直す。

## 決めたこと

- 列が無いときは例外にせず、落ちる `Check`（在る列を並べる）にする。`say` は結果が出たとき `LANG-DIAG|<モデル>|columns: …`（30 個で切る）を出す。
- どの形が 1.27.2 で出るかは CI でしか分からないので、確信が無い変数は全部「在れば見る、無ければ落とさず記録」（(b)）。モデルは書き直さない（(a) は賭けになる）。必須のまま残したのは、CI の 1.27.2 で値まで合った NodeRecord の `a.T`・`a.q`、EnumProbe の `idx`・`back`・`earlier`・`isWood`、LayerTable・LayerFlat の列、および状態（`T[i]`・`room.T`）。
- ノートの 1 つのセルの 5 つの照合を `dd.guarded` で包み、想定外の例外でも残りの節を動かす。

## やったこと

- 変えた: `src/marimo/_dd_language.py`（`columns_of`・`need_columns`・`last_values`・`guarded`、`say`、`arrays_l12_live_all`・`arrays_l12_version_dependent`・`arrays_l21_live_all`・`arrays_l21_version_dependent`）、`src/marimo/dd_language_arrays.py`（照合のセル）、`tests/test_language_arrays_l12_l21.py`（試験 5 件）、`book/deep-dive/README.md`（落とし穴 1 行）、L1-2・L2-1 の出典の節の 1.27.2 の行、S255 の解説書に 1 行。
- 新しく作った: `doc/sessions/S258-language-arrays-1272-columns/`、この作業記録、`doc/yomiyasu/2026-12-29-S258-language-arrays-1272-columns.md`、索引と計画に 1 行。
- 変えていない: モデル（`.mo`）、`data/language-arrays/` の記録、`omc_run.py`、ページの値の文。

## 検証

手元の omc は 1.28.0-dev.beta.2。1.27.2 はこの機械に無い。

- 足した試験 5 件のうち 4 件は、直す前に落ちた（`KeyError`・失敗の形が無い）。直した後は `test_language_arrays_l12_l21` 45 件が OK。
- 関連の試験（`test_marimo_dd_language`・`test_language_arrays`・`test_language_arrays_l12_l21`・`test_marimo_prose_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_ci_run_numbers`・`test_references_status`・`test_curriculum_gaps`）: 234 件 OK。
- `tests.marimo_strict`: 7 件 OK。`marimo check`: 0 件。ブラウザ（`marimo_browser_check.py`、ボタンも押した）: 部品 9、変化を確かめた 9、不具合 0、147 件を照合して不一致 0（S255 と同じ件数）。
- ノートの STRICT（手元）: 約 3 分、例外なし。`columns:` の行 36 行（例: `EnumProbe` は `time, kSum, back, earlier, idx, isWood, kSel`）。
- CI の run: S258 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）。
- 親の確認（2026-12-29、統合の前）: ページ L1-2・L2-1 の差分（出典の節の 1 行ずつ。本文の字数は 3640 と 3835 のまま、run の番号は書かれていない）と `guarded` を読んだ（予想外の例外は落ちる照合 1 つになり、黙って通らない）。記録・モデル・`omc_run.py` は変わっていない。確信の無い変数（`EnumProbe` の `kSel`・`kSum`、`SliceProbe`・`SizeInferred` の全部）は「列が在れば値を見る、無ければ落とさない」になったので、1.27.2 でその値は確かめられないことがある（次の run の `columns:` の行を見て、出る変数は必須へ戻す）。L2-1 のモデルと L1-2 の壊した例は 1.27.2 で未実行で、次の run で初めて動く。`_dd_language.py` のほかの差分と試験 5 件の中身は読んでいない。core の全体は手元で回していない（CI に回す）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
- 通っていない・未実行: 1.27.2 での実行（`EnumProbe` より後ろ）、core 全体（CI に回す）。
