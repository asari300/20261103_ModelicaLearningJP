# S169 `core-timeout-headroom`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s169-core-timeout-headroom` |
| worktree | `.git-worktree/s169-core-timeout-headroom` |
| Phase | 運用（CI） |
| セッション文書 | `doc/sessions/S169-core-timeout-headroom/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

`core` ジョブが今日 1 日で伸び、`timeout-minutes: 10` の余裕が S148 の基準（2 倍）を切った。直近の成功 run を読み取りだけで表にし、制限時間を最大の約 3 倍に上げ、固定している所を直し、core の時間の内訳を手元で 1 回測る。試験は削らない・軽くしない・統合しない（所有者の判断）。

## 決めたこと

- `core` の `timeout-minutes` を 10 から 30 にした。最大 9.3 分（run 49998035921）の約 3 倍。ほかのジョブは 5 倍以上で変えない。
- 変えたのは `.github/workflows/ci.yml` の数字 1 つ。試験・CLAUDE.md・02 章・図解・演習・marimo は core の値を持たないので触っていない。
- ユーザーと決めたことは無い（依頼のとおり既定で進めた）。

## やったこと

- 変更: `.github/workflows/ci.yml`（`core` の 1 行）、`doc/sessions/README.md`・`doc/plan/rebuild.md`（各 1 行）。
- 新規: `doc/sessions/S169-core-timeout-headroom/{slides.html,解説書.md}`、この作業記録。

## 検証

- 実行した（GitHub Actions の記録の読み取り）: main の成功 run 13 本（49909928017〜50002566403）の各ジョブの所要時間と、core の件数 810 → 1039。`core` の最大 9.3 分・余裕 1.1 倍、ほかは 5 倍以上。
- 実行した（手元）: core 1039 件の試験ごとの時間（PASS 1039 FAIL 0 SKIP 0、805.6 秒）。図のモジュール 44 個の 1 回分の組み立て（257.2 秒）。
- 最終の `scripts/validate_all.py`（core、main を取り込んだ後）: 【結果欄】
- `check_docs.py`: 【結果欄】
- `scripts/validate_repository.py`: 【結果欄】
- `scripts/build_slides.py`・manifest の `verify`: 【結果欄】
- CI（push 後）: 【親が記入】
- セッション記録の `--check`: 親が行う。
- ステージした差分の漏洩検査・作者メール（noreply）: 【結果欄】

## 残したこと

- 約 1300 件（見積もり）で core がまた 2 倍を切る。手当ての選択は解説書の「次回」（判断待ち 1 件、既定は制限時間の引き上げ）。
