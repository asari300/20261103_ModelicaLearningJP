# S277 `marimo-strict-single-omc-pass`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s277-marimo-strict-single-omc-pass` |
| worktree | `.git-worktree/s277-marimo-strict-single-omc-pass` |
| Phase | 本編の掘り下げ資料（言語と道具） |
| セッション文書 | `doc/sessions/S277-marimo-strict-single-omc-pass/` |
| セッション記録 | `log/sessions/` に親がコミットする |

## 依頼

S276 で見つけた無駄（CI の `openmodelica` ジョブで `tests.marimo_strict` の `MarkdownIndentTest` が全ノートを STRICT のまま再実行し、omc のセルが 2 度動く。step の約 46%）を、先に失敗する試験を書いて直す。

## 決めたこと

- (a) を選んだ。STRICT の omc のセルは 9 つ（章 4 本、言語 5 本）で、`mo.md` は 18 個。どれも 1 行ずつの文と固定の文で、字下げの落とし穴の形は無い。見なくなる範囲は解説書の 3 節に数字で書いた。
- `STRICT` は `_common` が import の時点で読むので、環境変数だけでなく `_common.STRICT` と `_dd_language.STRICT` も走査のあいだだけ外す（`mock.patch`。終われば元に戻る）。
- ノート（`src/marimo/*.py`）・`_dd_language.py`・`.github/` は変えていない。

## やったこと

- `tests/marimo_strict.py`: `MarkdownIndentTest.scan` を足し、既存の試験を呼び出しに直し、`test_the_scan_does_not_run_omc_even_when_strict_is_set` を足した。

## 検証

実行した（手元。omc 1.28.0-dev、marimo 0.26.0）と、未実行を分ける。

- 先に失敗する試験: 直す前は 1 件が error（`ch05_euler_stability.py` の omc の呼び出しで `RuntimeError`）。直したあとは通った。
- `tests.marimo_strict`（8 件）: 通った（79 s）。STRICT の環境変数と PATH 上の omc を付けた `MarkdownIndentTest`（2 件）は 78 s で通った（omc が動けば、言語の 5 本だけで数分かかる）。
- `MARIMO_VENV=… sh scripts/marimo_check.sh`（omc なし）: 終了コード 0、225 s、`ran` 83 行、`failed` 0 行。
- `MODELICALEARNING_STRICT_OMC=1 sh scripts/marimo_check.sh`: 未実行（omc。他の過程が omc を動かしており、空きメモリも 3000 MB に届かなかった）。CI の次の run で確かめる。
- `tests.marimo_strict`（8 件、main 取り込み後に再実行、98 s）、`tests.test_tooling`・`tests.test_marimo_check_runs_all`・`tests.test_entry_docs_counts` の 14 件が通った。`check_docs.py` は、リンク切れ 0（文書 1125 件、相対リンク 2383 件）。`validate_repository.py` は 0 件。
- CI: run の ID: S277 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: `tests/marimo_strict.py` の差分の全部を読んだ。変わったのは字下げの走査だけで、1 度目の通し（`scripts/marimo_check.sh` が各ノートを STRICT で実行し、omc の照合が落ちれば落ちる）は変わらない。STRICT を持つのは `_common.py:24` と、それを写す `_dd_language.py:23` の 2 つだけであること（`grep` で確かめた。ノートは `common.STRICT`・`dd.STRICT` を読む）、`mock.patch` が走査のあと元に戻すことを確かめた。親が回した試験: 新しい試験 1 件（環境変数 STRICT=1 を立てた状態で）OK、`test_tooling`・`test_marimo_check_runs_all`・`test_entry_docs_counts` は 14 件 OK。`tests.marimo_strict` の全体（8 件）と 83 本の通しは、親は回していない。**見なくなる範囲**（STRICT の枝の `mo.md` 18 個の字下げ）は、ワーカーの数えたままで、親は 9 つのセルを 1 つずつは読んでいない（ch05 と `dd_language_units` の入口の 2 行だけ見た）。STRICT と omc での通しは手元では未実行で、CI の次の run の step の所要で確かめる。ワーカーの逸脱（中身の無い標準入力の Python 1 回）は報告のとおり。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。
