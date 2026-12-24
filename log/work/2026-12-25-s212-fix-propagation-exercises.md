# S212 `fix-propagation-exercises`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s212-fix-propagation-exercises` |
| worktree | `.git-worktree/s212-fix-propagation-exercises` |
| Phase | 保守（演習と本文の整合） |
| セッション文書 | `doc/sessions/S212-fix-propagation-exercises/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

2026-12-23・24 に本文へ入れた直し（章 160 件と、掘り下げ資料の直しの監査で入った約 30 件。`git diff b59bf9b 4497c1d -- book/chapters book/deep-dive`）が、演習（`book/exercises/` の 36 本と `book/deep-dive/{solvers,optimization}/exercises/l1〜l3.md` の 6 本）の問い・ヒント・解答・評価基準に写っているかを監査する。直す前の言い方が残る、問いの前提が本文と食い違う、解答の理由が本文の今の理由と合わない、参照が違う内容を指す、の 4 つを見る。直す前に落ちる試験を作ってから最小の文字の直しだけを行う。すでに直された問いは直さない。

## 決めたこと

- 写し漏れ 13 件だけを直し、再現できなかった 9 件（報告 §4）は直さない。問いや答が条件つきの書き方をしているものは、条件の語を足さない。
- 答に新しい数字は足していない。数字を足すと `tests/test_chapter_exercises_*`・`test_solver_exercises*`・`test_optimization_exercises` の再計算の検査に落ちる。ソルバー L1-9-1 は版の数字（1.28・1.27）を書くと検査に落ちたので「開発版の omc で確認。教材が使う版は未確認」と書いた。検査は弱めていない。
- 26 章は、既存の `tests/test_chapter_bodies_c.py:305` が「累積のずれは 9.7e-6」を要求するので、その文を残して「（相対の最大）」を足した。
- 本文は直していない（本文側が怪しいもの 2 件は報告 §5 に書くだけ）。
- ユーザーと決めたことは無い。すべて既定で進めた。

## やったこと

- 演習 42 ファイルを読み、本文の差（章と掘り下げ資料）と照らした。
- 試験 `tests/test_fix_propagation_exercises.py`（core に登録、SKIP 0）を先に書き、直す前に落ちることを確かめてから、演習を直した。
- 直した演習: `book/exercises/{13-aixlib,25-cosimulation,26-openfoam,28-controls,36-integrated-hvac}.md`、`book/deep-dive/solvers/exercises/{l1,l3}.md`、`book/deep-dive/optimization/exercises/{l1,l2,l3}.md`。
- 報告 `doc/audit/2026-12-25-fix-propagation-exercises.md`、セッション文書、索引の行（`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`）、yomiyasu の記録。データの記録は足していない。

## 検証

- 読んだ演習: 42 ファイル。写し漏れ 13 件、直した 13 件、再現できなかった 9 件、本文側が怪しいもの 2 件。
- 先に落ちる試験: 直す前に `FAILED (failures=33)`（サブテスト 33 行、うち「直す前の言い方がまだある」14 行）。`git show 4497c1d:<path>` に当てると、13 件のすべてで直す前の言い方があり新しい言い方は無い。直した後は OK（2 件、約 0.01 秒）。
- 関連の試験（手元、Python 3.14.7、`cd tests` のうえで `unittest`）: `test_fix_propagation_exercises`・`test_chapter_exercises_a`・`_b`・`_c`・`test_solver_exercises`・`test_solver_exercises_l3`・`test_optimization_exercises`・`test_book_shape`・`test_deep_dive_shape` の 61 件 OK（約 27 秒）。`test_chapter_bodies_c`・`test_chapter_bodies_fix_audit`・`test_deep_dive_bodies_o2`・`_s1`・`test_deep_dive_l1_fix_audit`・`_l2_`・`_l3_`・`test_marimo_prose_numbers` の 134 件は、26 章の文の直しの後に `test_chapter_bodies_c` が 1 件落ち（既存の試験が「累積のずれは 9.7e-6」を要求）、文を直して全件 OK。
- omc・FMU・ライブラリは動かしていない（手元の omc は 1.28.0-dev.beta.2、教材と CI は 1.27.2）。
- yomiyasu（3.4.1）: run `20261224T203359Z-2281eb45`、verify 合致。言い回しは直していない（直した行はすべて条件・理由・版の書き方を写す訂正）。「版」を「バージョン」に替えていない。
- 字数: 章と掘り下げのページは変えていない（演習だけ）。`test_book_shape`・`test_deep_dive_shape` は OK。
- 最終検査（直しのあと、main 4497c1d の上。取り込みの後は下の core 全体）: `check_docs.py`（スライド OK、リンク 文書 842 件・相対リンク 1965 件・切れ 0 件）、`scripts/build_slides.py`（36 章・489 枚、`slides/` の差 0）、`scripts/build_catalog.py build`（`catalog/` の差 0）、`scripts/validate_repository.py` 0 エラー、`scripts/build_figures.py --check` 46 モジュール・491 ファイル・差 0・エラー 0、サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci` と `npm run build`、164 ページ）と `tests/test_site_build.py` 15 件 OK。ノート・図は変えていないので marimo・図の検査は対象外。
- core 全体（`scripts/validate_all.py`）: main の取り込みの後（main 9e9d18f を `git merge main` で取り込んだ b378530 の上）に実行して PASS=1684 FAIL=0 SKIP=0 EXPECTED_FAIL=0、約 17 分（新しい試験 2 件を含む）。取り込みの前にも 1 回（PASS=1667 FAIL=0 SKIP=0、約 21 分）。ほかのワーカーの `validate_all.py` が終わるのを待ってから、idle 40% 以上・available 2000 MB 以上で実行した。取り込みの競合は索引 3 ファイルの末尾の行どうし（どちらも残した）と `handoff/`（main の側を取り、作り直した）。
- CI: S212 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 本文側が怪しいもの 2 件（報告 §5）: 最適化 L2-11 の「この表では測っていません」の指す先、最適化 L1-13 の `d ≈ 2(1 − r1)` と本文の約 0.07 の差。持ち主の判断は解説書の「次回」。
- 再現できなかった 9 件は直していない（問いや答が範囲を限って書いているため）。
