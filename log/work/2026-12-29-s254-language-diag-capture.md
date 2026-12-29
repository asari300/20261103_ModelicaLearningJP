# S254 `language-diag-capture`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s254-language-diag-capture` |
| worktree | `.git-worktree/s254-language-diag-capture` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S254-language-diag-capture/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。S253 を入れた CI の run 52427415134（main d39562e、omc 1.27.2）は、`openmodelica` を含む 14 ジョブが成功し、`core` の 1 件だけが落ちた。(1) `tests/test_ci_run_numbers.py` が、教材が引く run 51850642662 が `ci_runs.csv` に無いことで落ちた。(2) 1.27.2 では壊した 4 モデルの診断の文が 1 行も取れていない。(3) 元の `RangeProbe` の 2 つの添字の式を 1 本ずつ分けたモデルは、1.27.2 でも結果が出た（S253 の見立ては事実と違った）。小さく・速く、3 点を直す。

## 決めたこと

- `ci_runs.csv` に 51850642662 と 52427415134 を、`ci_jobs.csv` にその 30 ジョブを足した（`gh run view --json` で読んだ）。skipped のジョブは `jobs_not_success` に数え、`first_step_not_success` は success と skipped を除く。試験の `RUN` を `5[0-2]` まで広げた（既存の文で落ちるものは無し）。
- `omc_run._mos` は、各段（load・wrap・checkModel・check・simulate）のあとに、目印の文字列・`getErrorString();`・終わりの目印を標準出力へ出す。`writeFile` の形も残す。`_stages` が標準出力から段ごとの文字列を読み、`\n`・`\"` を戻す。`diag` は段ごとに標準出力 → ファイルの順で、同じ段落は 1 回にそろえる。`check.txt` が空なら、標準出力の checkModel の文を使う。
- 原因を絞るモデルを 3 つ足した: `RangeSizeA`（`size(1:N - 1, 1)`）、`RangeSizeB`（`size((1:N) .- 1, 1)`）、`RangeProbeOriginal`（元の 5 本）。`VERSION_DEPENDENT` に入れ、STRICT は要求しない。
- 事実の訂正: `book/deep-dive/README.md`、S249・S253 の解説書、S253 の作業記録、ページ L1-1 の出典の行、`RangeSubscript*.mo` の説明、`_dd_language.py` のコメント。「1.27.2 で通る」とは書かない。原因は【未確認】のまま。

## やったこと

- 変えた: `src/Python/language/omc_run.py`、`src/marimo/_dd_language.py`（`VERSION_DEPENDENT` とコメントのみ）、`src/marimo/dd_language_arrays.py`（説明の 1 文）、`tests/test_ci_run_numbers.py`（正規表現）、`tests/test_marimo_dd_language.py`・`tests/test_language_arrays.py`（モデルの一覧）、`data/ci-run-numbers-2026-12/`、ページ L1-1 の出典の 1 行、上の文書。
- 新しく作った: `RangeSizeA.mo`・`RangeSizeB.mo`・`RangeProbeOriginal.mo`、セッション文書、yomiyasu の記録、この記録。
- 変えていない: ページ L1-1 の本文（字数 3992）、`data/language-arrays/` の記録（回し直して差が無かった）、`.github/`。

## 検証

- 先に落ちた: 足した試験 3 件のうち 2 件（`_mos` が各段の目印と `getErrorString()` を出す、標準出力にだけ診断がある代役の omc で `diag`・`check`・`LANG-DIAG` に出る）は、直す前に FAIL。残り 1 件（標準出力とファイルの同じ診断を 1 回にそろえる）は、直す前も通る（重複しないことの見張り）。`test_ci_run_numbers` は、台帳に run が無いときに落ちる既存の試験（直す前は 51850642662 で落ちる状態）。
- 手元の omc 1.28.0-dev.beta.2（実行した。CI の 1.27.2 では未実行）:
  - `refresh_language_arrays.py` を回し直した: `data/language-arrays/` に差は無かった（`diag.json` も同じ）。
  - `dd_language_arrays.py` を `MODELICALEARNING_STRICT_OMC=1` で実行: rc 0。STRICT の照合は 79 件（前は 72 件）、不一致 0。`LANG-DIAG` は 316 行。`marimo check`: rc 0。
- 試験: `test_ci_run_numbers` 17 件、`test_marimo_dd_language` 46 件ほか、合わせて 161 件 OK（`test_language_arrays`・`test_marimo_prose_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_ch07_msl_usage`・`test_hvac_hx`）。
- 外部の取得: `gh run view` を 4 回（読むだけ）。
- 権限の拒否: 0 回。
- CI の run ID: S254 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: `tests.test_ci_run_numbers` を自分で回した（17 件 OK。S253 を入れた run で落ちた試験）。`ci_runs.csv` の 2 行（51850642662 は `openmodelica:failure;precice:skipped`、52427415134 は `core:failure`）は、親が見た run の結果と合う。`book/deep-dive/README.md` の落とし穴の行は、分かっている事実（元の 5 本の形は失敗、1 本ずつ分けた 2 つは結果が出た、原因は未確認）だけになっている。ページ L1-1 の本文の字数は 3992 のまま。`omc_run.py`・`_dd_language.py` の差分、試験 3 件、新しい 3 モデルの中身は読んでいない。1.27.2 で診断が取れるかは、main に入れたあとの run で初めて分かる。core の全体は手元で回していない（CI に回す）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- 次の run で、壊した 4 モデルの診断の文が `LANG-DIAG` に出るか、`RangeSizeA`・`RangeSizeB`・`RangeProbeOriginal` のどれが結果を出さないか、`--- build log ---` に理由が出るかを読む。
