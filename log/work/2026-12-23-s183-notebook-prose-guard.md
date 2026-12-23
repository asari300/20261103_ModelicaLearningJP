# S183 `notebook-prose-guard`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s183-notebook-prose-guard` |
| worktree | `.git-worktree/s183-notebook-prose-guard` |
| Phase | 掘り下げ資料 |
| セッション文書 | `doc/sessions/S183-notebook-prose-guard/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

`src/marimo/` のノート 62 本の文（`mo.md`）に直に書いた数字と理由の文が、ページ・CSV・関数と合っているかを洗い出す。合わないものは文の最小の直しで直し、ページが誤りならページは直さず報告する。数字の食い違いが戻らない試験（`tests/test_marimo_prose_numbers.py`、core）と、監査報告（`doc/audit/2026-12-23-notebook-prose.md`）を足す。

## 決めたこと

- 抜き出しは `ast`（標準ライブラリ）。f 文字列の `{...}` の中は計算値なので見ない。直に書いた数字を、有効数字 3 桁以上・指数つき・単位つきに分けた。
- 照合先はノートが挙げたページ・`data/` の CSV・コードの定数・ALLOW の表（数字 + 単位 → 根拠の計算 1 行）。単位つきは同じ種類の単位まで照合する（時間は s に、電力は W に換算）。この厳しさで 13 章の 0.01 % と 0.1 % を見分けられた。
- 範囲は、掘り下げ 26 本と `_dd_*` の部品 4 本、章 36 本のすべてに同じ関数を当てた。ALLOW が 23 行で収まったので、章を「できるだけ」に落とさなかった。
- 理由の文は機械で守れないので、ページが消した古い言い方 17 断片（STALE の表）が戻らないことだけを見る。
- ページが誤りの 1 件（L1-12 の 86 行目）は直さず報告のみ。ユーザーと決めたことは無い（既定で進めた）。

## やったこと

- 新規: `tests/test_marimo_prose_numbers.py`（6 件）、`doc/audit/2026-12-23-notebook-prose.md`、`doc/sessions/S183-notebook-prose-guard/{slides.html,解説書.md}`、`doc/yomiyasu/2026-12-23-S183-notebook-prose-guard.md`。
- 変更: ノート 4 本の文（`ch13_aixlib_order_and_uses.py`・`dd_optimization_identify.py`・`dd_optimization_stop_start.py`・`dd_optimization_mpc.py`）、`tests/validation_groups.json`（試験の登録）、`src/marimo/README.md`（試験の表に 1 行）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`（索引）。
- 触っていない: `book/`・`catalog/`・`data/`・`src/Python/`・`src/Modelica/`・`.github/`・`.claude/`・`scripts/marimo_browser_check.py`。

## 検証

- 洗い出し（実行した、手元）: 67 ファイル（ノート 62 本、部品 5 本）。文に出る数字 3970 個、照合した数字 1168 個（掘り下げと部品 635、章 533）。ALLOW 23 行。食い違い 4 件（数字 2、理由の文 2）、ページ側の誤り 1 件。
- `tests/test_marimo_prose_numbers.py`（実行した、手元）: 6 件 OK、約 3.3 秒、SKIP 0。直す前の 13 章の文（0.01 %）と同定の文（1e7）で、それぞれ落ちることを確かめた（直す前のノートを `git show main:` で取り出して照合）。
- `sh scripts/marimo_check.sh`（実行した、手元。`mise run marimo:check` と同じ内容）: `marimo check` 62 本、スクリプト実行 62 本、`tests.marimo_strict` 7 件 OK（約 2〜3 分）。
- 実ブラウザ `scripts/marimo_browser_check.py`（実行した、手元。`--skip-label omc`、押さなかった部品は 0）: 直したノート 4 本、部品 14 個、変化を確かめた 14、不具合 0。
- `scripts/validate_all.py`（core）: （実行した、手元。main の 19162c6 を取り込んだ状態）PASS=1144 FAIL=0 SKIP=0（約 610 秒）。新しい試験は含まれる。
- `scripts/validate_repository.py`: 0 validation error(s)。
- `scripts/build_figures.py --check`: （実行した、手元）46 モジュール、491 ファイル、差分 0、誤り 0。
- `.claude/skills/session-docs/check_docs.py`: （実行した、手元）文書 718 件、相対リンク 1846 件中の切れ 0 件。
- yomiyasu のスキル（run、種類 incident、監査報告 1 本。verify も実行しハッシュが合った）: lint の候補 12 件 → 4 件。
- 差分の漏洩検査と manifest の `verify`: 最後のコミットで実施（結果は最終報告に書く）。
- CI: S183 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- L1-12（`book/deep-dive/optimization/l1-12-stop-scale-start.md:86`）の「SciPy など他の道具の許容の挙動は実行していません」は、L3-15 が SciPy の既定の許容で実行しているので誤り。ページは直していない。
- 「最大差」と用語集の「最大誤差」の使い分けは、章のノートで変えていない。
- 数字の試験が守れるのは、ページや CSV の別の場所に同じ数字があるときに通る範囲まで。理由の文は STALE の断片の再発だけ見る。
- `mise install --locked` は `core:bun@latest is not in the lockfile` で失敗したので、`sh scripts/setup.sh` で `.venv` を作った。
