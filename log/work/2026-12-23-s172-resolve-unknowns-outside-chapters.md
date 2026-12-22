# S172 `resolve-unknowns-outside-chapters`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s172-resolve-unknowns-outside-chapters` |
| worktree | `.git-worktree/s172-resolve-unknowns-outside-chapters` |
| Phase | P6 |
| セッション文書 | `doc/sessions/S172-resolve-unknowns-outside-chapters/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

章の外（`book/deep-dive/solvers/` 35 ページ、`book/deep-dive/optimization/` 40 ページ、`book/appendix/notebooks/` 4 ページ、`book/start/browser.md`）に残る【未確認】・未取得・「確かめていません」などの文を、S143 と同じ方法（手元の実行を根拠にしてよい）で台帳にし、(a) 再計算、(b) omc 1.27.2 の実行、(c) 一次資料の取得で解消する。解消できないものは理由と、何があれば解消するかを書く。

## 決めたこと

- 台帳は文を単位にした（180 文）。種類は (a)(b)(c)(d)(u)。(d) と (u) の理由は語句による一次分類で、個々の文の事情までは見ていない。
- 本文の字数は 4000 字以下のまま（13 ページ）。詳細は `## 出典` に移した。
- 出典は [920]〜[931] のうち 9 件（[920]・[921]・[924]〜[927]・[929]〜[931]）。すべて本文を取得。
- 既存の試験 4 つの期待を、変えた事実に合わせて直した（出典の番号の範囲、README と latest の URL、OMNotebook の経路の文、字数のそろえ）。
- ユーザーと決めたことは無い（既定で進めた。判断待ちは解説書の「次回」）。

## やったこと

- 新規: `src/Modelica/unknowns-2026-12/refresh_unknowns_2026_12.py`（omc の実験 5 つ）、`src/Python/optimization/unknowns_opt.py`、`src/Python/solvers/unknowns_solvers.py`、`src/Python/figures/fig_unknowns_2026_12.py`、`data/unknowns-2026-12/`（CSV 8、SVG 1、provenance、README）、`tests/test_unknowns_2026_12.py`、`doc/audit/2026-12-23-s172-unknowns-ledger.md`、`doc/yomiyasu/2026-12-23-S172-*.md`、`doc/sessions/S172-*/`、この記録。
- 変更したページ: 掘り下げ 13 ページ（L1-8・L2-2・L2-7・L3-15・L3-3 感度・L3-4 最適化、L2-8・L2-11・L3-1・L3-3 ライブラリ・L3-4 Rumoca・L3-5・L3-7）、付録 A の OMNotebook、`book/start/browser.md`。
- 共有ファイル: `book/references.md`（節 1 つ、9 件）、`doc/research/sources-book.json`（9 件）、`doc/reports/2026-12-17-upstream-candidates.md`（候補 8）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`（各 1 行）。

## 検証

- 実行した（手元の再計算）: 差分進化 1000 試行×2 変種×3 予算、ラテン超方格 500 回×3 サイズ、ROS2 の検算（係数の差 1.1e-16 以内、1 歩の差 2.1e-16 以内、次数 1.835→1.949、R(-1e6) = 8.28e-7）。
- 実行した（手元、omc 1.27.2、MSL 4.1.0）: gbode 12 本（9 受理、3 拒否）、Ipopt の `bound_relax_factor` 3 ケース、optimizerNP 1・3 × 3 サイズ × 2 問題、SUNDIALS ライブラリの一覧、nominal の印字。
- 実行した（ソースの読み・GET だけ）: OpenModelica v1.27.2 のソース 6 件、SciPy・OrdinaryDiffEq・Rumoca のソース、Playground の README と latest の Simulator。
- 未実行: GUI の OMNotebook、ブラウザ版 Rumoca、FMU の実行（FMPy 無し）、SciPy・Julia・Rumoca の実行体、有償の文献・商用ツールの文書。
- 台帳: 180 文。(a) 4・(b) 5・(c) 14 を解消（一部を含む、計 23）、(d) 103、(u) 54。
- 新しい試験 `tests/test_unknowns_2026_12.py`: 15 件、約 4 秒。core に登録。
- `scripts/validate_all.py`（main ceada0e を取り込んだ後）: CORE PASS=1073 FAIL=0 SKIP=0（exit 0）。`test_solver_exercises`・`test_entry_docs_counts`・`test_unknowns_2026_12` を含む。1 回目（3c1761d の状態）は 1064 件通過・3 件失敗で、期待のずれを直して再確認した
- `build_figures.py --check`: 45 モジュール、482 ファイル、差分 0、エラー 0
- `check_docs.py`: リンク 1777 件中の切れ 0 件
- `scripts/validate_repository.py`: 0 validation error(s)
- 未実行: `build_slides.py`（章は変えていない）、`mise run site:check`（`site/` とページ数は変えていない）
- CI（push 後）: S172 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- S173 の問い（`solvers/exercises/l1.md`・`l2.md`）と、文を変えたページの食い違い: grep で 0 件（問いは直していない）
- セッション記録の `--check`: 親が行う。
- 差分の漏洩検査（`/home/`・ログイン名・メール・トークン）: 0 件（`/home/`・ログイン名・メール・トークンの grep。残った 2 件は未記入の欄の文字と既存の正規表現）。`git log main..HEAD --format=%ae` は noreply のみ

## 残したこと

- (d) 103 文と (u) 54 文は台帳に理由つき。判断待ちは解説書の「次回」（4 件）。
- l3-4 の「np=3 が連続の値に近い」は、区間を 4 倍にしたときの収束の向きによる判断で、連続の真の値は解析で求めていない。
- 差分進化の 200 評価での SciPy との差（約 2 標準誤差）の原因は残った。shgo の失敗の原因には SciPy の実行が要る。
