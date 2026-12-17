# S157 `optimization-deep-dive-missing-a`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s157-optimization-deep-dive-missing-a` |
| worktree | `.git-worktree/s157-optimization-deep-dive-missing-a` |
| Phase | 最適化の教材（掘り下げ） |
| セッション文書 | `doc/sessions/S157-optimization-deep-dive-missing-a/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

S149 の監査（`doc/audit/2026-12-17-optimization-deep-dive.md`）が挙げた欠けている主題 12 件のうち、優先度の高い 6 件（制約の実務、停止基準・スケーリング・初期値、同定の妥当性確認、並列評価、最適実験計画・励起、ロバスト最適化・確率的最適化）を、既存ページと同じ形のページにする。各ページに標準ライブラリだけの小さな数値実験を付ける。残りの 6 件は S160。

## 決めたこと

- ページの段と番号は L2-9（制約の実務）、L1-12（停止基準・単位・初期値）、L1-13（同定の妥当性確認）、L3-9（並列評価）、L2-10（最適実験計画）、L2-11（不確かさのもとの最適化）。S160 は L1-14・L2-12・L3-10 から続ける。
- 並列は `multiprocessing`（再現用は 2 プロセス、時間の実測は 4 プロセスまで）。時間は機械に依存するので CSV に入れず、試験にも入れない。試験は結果が逐次と一致すること、評価の回数、待つ回数だけを見る。
- 出典は [820]〜[831] の 12 件。SciPy のソース 1 件は `本文`、論文・教科書 11 件は書誌（Crossref と doi.org のハンドル API で確認）のみで `要旨`。[341]・[394]・[531]・[711]・[713] は既存の番号を再び引いた。
- 既存ページへの 1 行の追加は L1-5・L1-8・L1-11 だけ（main の取り込み後。L1-5 は 3999 字）。L1-3（4007 字になる）・L2-2（3995）・L2-5（3989）は足すと 4000 字を超えるので足さない。自分の L3-9・L2-10 から、ソルバーの L3-11・L2-12 へ 1 行ずつつないだ。
- コミット末尾の Co-Authored-By は、システムの指示（Claude Sonnet 5.5）に従った（依頼文は Claude Fable 5.2）。

## やったこと

- 新規: `book/deep-dive/optimization/{l2-9-constraints,l1-12-stop-scale-start,l1-13-validate-fit,l3-9-parallel,l2-10-experiment-design,l2-11-uncertain-opt}.md`、`src/Python/optimization/{constraints,startstop,validate,parallel,oed,robust}.py`、`src/Python/figures/fig_optimization_extra_a.py`、`data/optimization-extra-a/`（CSV 24 本、`claims.json`、`README.md`）、`tests/test_optimization_extra_a.py`、`doc/sessions/S157-optimization-deep-dive-missing-a/`、`doc/yomiyasu/2026-12-17-S157-optimization-extra-a.md`、この作業記録。
- 変更: `book/deep-dive/optimization/index.md`（問いの表・動詞の地図・網羅の表・L1/L2/L3 の表）、`l1-8-monte-carlo.md`・`l1-11-cost-reproducibility.md`（「もっと深く」に 1 行）、`book/references.md`・`doc/research/sources-book.json`（[820]〜[831]、件数の表）、`book/glossary.md`（10 語）、`tests/test_deep_dive_shape.py`・`tests/test_optimization_audit.py`（33 ページ）、`tests/validation_groups.json`（core に 1 本）、`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`。
- 触っていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`book/deep-dive/solvers/`、`src/marimo/`、`site/`、requirements、`mise.toml`、`log/sessions/`、`l2-5-bayes.md`。

## 主な数字（実行した、標準ライブラリの Python）

| ページ | 数字 |
| --- | --- |
| L2-9 | 部屋の有効集合は 12 回・192 個の境界のうち 32 が有効で `J` = 14.3191（L2-2・L3-4 と一致）。実行不能のとき罰則法の μ・違反は 4 → 41259 と増え、実行可能なら 1.453 に収まる。昼の 21 °C を守る最小の上限は 6.05 kW |
| L1-12 | 停止基準を 1e-6 にして、勾配 103 反復・誤差 1.6e-9、刻み 67・2.8e-6、目的関数の変化 49・9.2e-5。単位 1e4 で絶対許容は 1000 反復の上限に達する。49 通りの初期値で素のガウス・ニュートン法は 32 成功・17 失敗、半減つきは 49、BFGS は 46、Nelder–Mead 法は 49 |
| L1-13 | 300 種の乱数。遅れ 0 / 300 / 600 s で `r1` の警告 4 / 54 / 100 %、DW の警告 3 / 85 / 100 %、`G` の区間の被覆 94 / 8 / 0 %。ブロック交差検証の 6 次多項式 3.372 K に対し、交互は 0.130 K。1R1C は 0.116 / 0.120 K |
| L3-9 | 池の結果は `map` と一致（60 評価、最良の上限 5.09 kW、費用 1922.2）。評価の長さと並列の倍率は手元で 3 回測り、0.3 ms で 0.4〜0.5 倍、1.9 ms で 1.5〜1.7 倍、19 ms で 2.5〜2.7 倍（4 プロセス、論理 16 コア。CSV・試験には入れない）。バッチのベイズ最適化は待つ回数が 32 → 9 |
| L2-10 | 暖房 1500 W 一定の `G`・`C` の標準偏差 0.66・0.79 %、同じ熱量で最初の 3 時間だけ 3000 W にすると 0.25・0.31 %。予測と乱数 200 回の当てはめは 1 割以内で一致 |
| L2-11 | 暖房の上限を公称 `R = 3` だけで決めると 5 kW で、基準を守る率 57 %。標本平均は 6 kW・79 %、最悪の場合は 7.25 kW・98 %、確率制約（90 %）は 6.75 kW・91 % |

## 検証

実行した（手元）と未実行を分ける。

- 新しい試験 `tests/test_optimization_extra_a.py`: 34 件 OK（約 2.3 秒）。`test_deep_dive_shape`・`test_optimization_audit`・`test_references_status` と合わせて 80 件 OK。
- `scripts/validate_all.py`（core、実行した）: main（f7a662b）を取り込んだ後の全件で PASS=902 FAIL=0 SKIP=0（約 390 秒）。取り込む前の自分の枝は PASS=844 FAIL=0 SKIP=0。
- `scripts/build_figures.py --check`: 42 モジュール、427 ファイル、差分 0、誤り 0（取り込み後。`fig_optimization_extra_a` の CLAIMS 137 件が 6 ページに入っている）。
- ページの字数（`prose_chars`）: L2-9 3130、L1-12 3298、L1-13 3026、L3-9 3252、L2-10 3034、L2-11 2963。既存の L1-8 は 3371、L1-11 は 3840。すべて 4000 以下。
- `check_docs.py`: 文書 637 件、相対リンク 1667 件、切れ 0 件。スライドのデッキはすべて OK（取り込み後）。
- `scripts/validate_repository.py`: 0 件。`scripts/build_slides.py`: 36 章 489 枚（`slides/` の差分なし）。
- `mise run site:check`: 15 件 OK。`scripts/validate_all.py --site --no-core`: SITE PASS=15 FAIL=0 SKIP=0。
- ステージした差分（56 ファイル）の漏洩検査: `/home/`・ログイン名・メール・トークンの該当 0 件。作者のメールは noreply だけ。
- 1 回目に見えた `test_book_commands` の 2 件の失敗は、自分の試験の失敗ではなかった。核にした記録ファイル（共有のスクラッチの `core.log`）に、別セッション（S162 の worktree、868 件）の同名の記録が追記されていて、その失敗を読み違えた。自分の実行は 844 件 PASS=844 で、取り込み後の `test_book_commands` も OK。試験が worktree の外を読んでいる事実はない（`ROOT` は `__file__` から決まる）。
- manifest: 最後のコミットで `scripts/handoff.py build --base "$(git rev-parse HEAD)"` → `verify`。
- 未実行: FMU・OpenModelica を複数のプロセスで並列に動かす実験（L3-9 に「未実行」と書いた）、SciPy・Ipopt の実行、GPU。
- CI（GitHub Actions）の結果: S157 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 残りの 6 主題（混合整数、状態推定、多忠実度・強化学習との関係、事象・不連続の数値雑音と階層感度、商用の追加、自動微分・FMI 3.0 随伴微分）は S160。出典の番号は [832]〜[859] が残っている。
- main（f7a662b）を feature に取り込んだ（`git merge main`）。衝突は references.md・glossary.md・sources-book.json・rebuild.md・sessions/README.md・yomiyasu/README.md・validation_groups.json・handoff/manifest.json。references.md と sources-book.json は main の版を取って自分の [820]〜[831] を足し、件数の表は main の 315/32/178/2/4（合計 531）に 本文 +1・要旨 +11 を足して 316/32/189/2/4（合計 543、番号つき 541）にした。
- 所有者の判断を待つ事項は解説書の「次回」に 1 件 1 行で書いた。
