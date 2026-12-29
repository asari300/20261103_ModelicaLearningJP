# S253 `language-rangeprobe-1272`

| | |
| --- | --- |
| 日付 | 2026-12-29（ファイル名は依頼のとおり 2026-12-26） |
| ブランチ | `feature/s253-language-rangeprobe-1272` |
| worktree | `.git-worktree/s253-language-rangeprobe-1272` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S253-language-rangeprobe-1272/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。S252 の修正のあと、CI の run 51850642662（main f04c8b0、omc 1.27.2）で `dd_language_arrays.py`（STRICT）の 66 件のうち 65 件が通り、`RangeProbe` だけが `Failed to build model: RangeProbe` で結果が出なかった（`checkModel` は通る、`timeCompile` 0.28、ビルドのログは無い）。疑いは範囲の式に直接添字を付ける形。最小の直しで、1.27.2 で通りそうな書き方に直し、まだ落ちるときは原因が読める診断を足す。途中で API の停止があり、最初からやり直した。

## 決めたこと

- `RangeProbe` は範囲を配列の変数 `a[N - 1]`・`b[N]` に入れてから読む普通の形にする。値は 5・4・4・5・0 のまま。式と変数の数は 5 から 14。
- 元の形は `RangeSubscriptLast`・`RangeSubscriptFirst` の 2 モデルに分け、STRICT は要求しない。結果が出れば値（4 と 0）を照合し、出なければ ok の照合「この版では結果が出なかった」を足す。
- 結果が無いとき、`omc_run` が作業フォルダを消す前に `*.log` の末尾 40 行を `build_log` に残し、`say` が `--- build log ---` として `LANG-DIAG` に出す。
- ページは本文を変えない（字数 3992）。出典の【未確認】の行に、1.27.2 の run で元の形がビルドに失敗した 1 文を足した（出典の節は字数に数えない）。「1.27.2 で通った」とは書いていない。

## やったこと

- 変えた: `src/Modelica/language-experiments/arrays/RangeProbe.mo`、`src/Python/language/omc_run.py`（`_build_logs`・`build_log`）、`src/marimo/_dd_language.py`（`VERSION_DEPENDENT`・`arrays_live_version_dependent`・`say`）、`src/marimo/dd_language_arrays.py`（説明の 1 文）、`data/language-arrays/counts.csv`（RangeProbe の 1 行）と `provenance.json`（日付）、`tests/test_marimo_dd_language.py`・`tests/test_language_arrays.py`、ページ L1-1 の出典の 1 行、`book/deep-dive/README.md` と S249 の解説書（落とし穴を 1 行ずつ）。
- 新しく作った: `RangeSubscriptLast.mo`・`RangeSubscriptFirst.mo`、セッション文書、yomiyasu の記録、この記録。
- 変えていない: ページ L1-1 の本文、`arrayops.csv`・`errors.csv`・`steady.csv`・`styles.csv`・`profile.csv`・`diag.json`、図、`.github/`。

## 検証

- 先に落ちた: 足した試験 5 件（版で分かれるモデルは結果が無くても落とさない、結果があって値が違えば落ちる、書き直した `RangeProbe` は結果が無ければ落ちる、`build_log` を消す前に読んで `LANG-DIAG` に出す、結果が出たとき・ログが無いときは空）。直す前は `tests.test_marimo_dd_language` が 43 件中 14 件エラー（`VERSION_DEPENDENT` が無い、`build_log` が無い）。直したあと 43 件 OK。
- 手元の omc 1.28.0-dev.beta.2（実行した。CI の 1.27.2 では未実行）:
  - `refresh_language_arrays.py` を回し直した（約 3 分）: 変わったのは `counts.csv` の `RangeProbe` の行（5,5 から 14,14）と `provenance.json` の日付（2026-12-26 から 2026-12-29）だけ。`arrayops.csv` は同じ。
  - `dd_language_arrays.py` を `MODELICALEARNING_STRICT_OMC=1` で実行: rc 0。`LANG-DIAG` は 228 行。`RangeProbe` は 14 本の式・14 個の変数でバランスし、`RangeSubscriptLast`・`RangeSubscriptFirst` は 1 本ずつで検査が通った。STRICT の照合は 72 件（前は 70 件）。
  - `marimo check dd_language_arrays.py`: rc 0・出力なし。
- 試験（実行した）: `tests.test_marimo_dd_language` 43 件・`tests.test_language_arrays` 33 件・`test_marimo_prose_numbers`・`test_deep_dive_shape`・`test_entry_docs_counts`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_curriculum_gaps` を合わせて 162 件 OK（`test_language_arrays` の `RangeProbe` の式の数を 14 に直したあと）。`tests.marimo_strict` 7 件 OK（借りた marimo の venv の Python）。
- 字数: ページ L1-1 の prose_chars は 3992 のまま。
- core の全体とブラウザは回していない（親の指示。ノートのセルの中身は説明文の 1 文を除いて変えていない）。
- 外部の取得: 0 回。
- 漏洩検査: ステージした差分の絶対パス・ログイン名・ホスト名を grep（試験が絶対パスの伏せ字を確かめる文字列は除く）。
- yomiyasu: run と verify（解説書）。
- 権限の拒否: 0 回。逸脱 1 件: 空の `python3 -`（標準入力）を誤って 1 回実行し、固まったので自分で止めた（結果には影響しない）。/tmp は使わず `TMPDIR` を worktree の下にした。
- CI の run ID: S253 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: 書き直した `RangeProbe.mo` と新しい `RangeSubscriptLast.mo`、`arrays_live_version_dependent`、ページ L1-1 の差分（出典の節の 1 文だけ。本文の字数は 3992 のまま）を読んだ。記録で変わったのは `counts.csv` の RangeProbe の行（5 → 14）と `provenance.json` の日付だけ。1 つ目のコミットの件名「RangeProbe builds on omc 1.27.2 as plain arrays」は、1.27.2 で確かめた事実ではない（1.27.2 では未実行。履歴は書き換えないので件名は残る）。1.27.2 で通るかは、main に入れたあとの run で初めて分かる。`omc_run.py` の差分、試験 5 件の中身、`RangeSubscriptFirst.mo` は読んでいない。core の全体は手元で回していない（CI に回す）。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## 残したこと

- （S254 の訂正）run 52427415134 で `RangeSubscriptLast`・`RangeSubscriptFirst` は 1.27.2 でも結果が出た。下の「どちらが出なかったか」は起きなかった。
- 次の CI の run で、`LANG-DIAG|RangeProbe|` が通るか、`RangeSubscriptLast`・`RangeSubscriptFirst` のどちらが「この版では結果が出なかった」かを読み、S249 の解説書・`book/deep-dive/README.md`・ページ L1-1 の出典の原因欄を書き直す。落ちたときは `LANG-DIAG|RangeProbe|--- build log ---` を読む。
