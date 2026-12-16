# S156 `solver-deep-dive-missing-a`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s156-solver-deep-dive-missing-a` |
| worktree | `.git-worktree/s156-solver-deep-dive-missing-a` |
| Phase | 教材（ソルバー） |
| セッション文書 | `doc/sessions/S156-solver-deep-dive-missing-a/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

S147 の監査（`doc/audit/2026-12-17-solver-deep-dive.md`）が挙げた「欠けている主題」10 件を、オーナーがページにすると決めた。優先順の上から 5 件を、`book/deep-dive/solvers/` に、既存と同じ型・2500〜4000 字・出典つきで書く。数値例は標準ライブラリだけの Python。出典の番号は [780]〜[819]。残る 5 件は S159。

## 決めたこと

- 取り上げた 5 件: 初期化（L1-9）、クロック（L1-10）、連続拡張・密出力（L2-9）、疎行列と Krylov 法（L2-10）、実時間・固定刻み（L3-10）。残した 5 件は、Radau IIA・Rosenbrock・IMEX、並列・GPU・大規模系、SDE・PDE の線の方法・遅延微分方程式、追加のツール（SimulationX・Amesim・Scilab/Xcos など）、感度・随伴（CVODES・IDAS）。
- 既存の関数・CSV・試験の期待値は変えず、新しいファイルに足した。データは `data/solver-extra-a/` に、図のモジュール `fig_solver_extra_a.py` 1 つで出す。ページの表の行は、このモジュールの `--rows` の出力をそのまま貼り、`CLAIMS` で一致を検査する。
- 既存ページへの変更は、L1-8 の「もっと深く」に 1 行だけ。L2-2・L2-5・L2-6・L1-7 は、字数が 3965〜3994 で、リンクの 1 行で 4000 字を超えるため触らず、入口の表から行けるようにした。
- 論文・教科書（[786]〜[791]）は Crossref の API で書誌を確かめただけなので `要旨`。公式の文書・ソース（[780]〜[785]）は `curl -sL` で原文を取得して `本文`。
- 実験の結果が期待と違った点は、そのまま書いた（ホモトピーが減衰 Newton より得になる例は作れなかった。omc は素の Newton が失敗する開始値でも初期化できた。Jacobi は対角が一定で前処理にならない）。

## やったこと

- 新規: `book/deep-dive/solvers/{l1-9-initialization,l1-10-clocks,l2-9-dense-output,l2-10-sparse-krylov,l3-10-fixed-realtime}.md`、`src/Python/solvers/{dense_out,init_cons,sparse_krylov,fixed_rt,clocked}.py`、`src/Python/figures/fig_solver_extra_a.py`、`src/Modelica/solver-experiments/{InitExperiments.mo,refresh_solver_extra_a.py}`、`data/solver-extra-a/`（CSV 11、SVG 3、`omc_init.csv`、`provenance.json`、README）、`tests/test_solver_extra_a.py`、セッション文書、yomiyasu の記録、この作業記録。
- 変更: `book/deep-dive/solvers/index.md`（問いの表に 5 行、段の一覧に 5 行、件数 25→30）、`l1-8-choosing.md`（1 行）、`book/glossary.md`（9 語）、`book/references.md` と `doc/research/sources-book.json`（[780]〜[791]。件数の表: 本文 289→295、要旨 160→166、合計 477→489。主軸の章の列は 27 のまま。[792]〜[819] は使わず欠番）、`tests/test_deep_dive_shape.py`・`test_solver_audit.py`・`test_solver_summary.py`（25→30）、`tests/validation_groups.json`（1 行）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`（各 1 行）。
- 触っていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`book/deep-dive/optimization/`、`src/marimo/`、`site/`、requirements、`mise.toml`、`log/sessions/`。

## 検証

数字で書く。

- 新しい試験 `tests/test_solver_extra_a.py`: 18 件 OK（手元）。関連の試験（`test_deep_dive_shape`・`test_solver_audit`・`test_references_status`・`test_solver_sources`・`test_solver_summary`・`test_solver_experiments`・`test_solver_extra_a`）131 件のうち、件数 25 を固定していた 2 件は 30 に直して OK（手元）。
- ページの字数（`prose_chars`）: L1-9 3797、L1-10 3173、L2-9 3499、L2-10 3717、L3-10 3112。すべて 4000 以下。`check_page` の指摘 0 件。
- `scripts/build_figures.py`: 39 モジュール・379 ファイル。`--check` は差分 0・エラー 0。
- `scripts/build_slides.py`: 36 章・489 枚（`.venv`、手元）。
- OpenModelica 1.27.2 での初期化の実行（手元、`refresh_solver_extra_a.py`）: 6 モデル。`Heater` は開始値 3 通り × `-nls` 4 通りの 12 通りがすべて初期化に成功。CI では未実行。
- `mise run site:check`（Astro のビルド）: 未実行。`site/node_modules` が無く、`site/` は変えていない。入口と 5 ページを足したので、CI の `site` ジョブで確かめる。
- 実行していないもの: Dymola・Simulink・MapleSim・KLU・SuperLU・SUNDIALS・Rumoca・FMPy・実時間 OS・実機。実行時間の測定（演算の数だけを数えた）。
- `validate_all.py`（core）: 828 件 PASS、FAIL 0、SKIP 0（手元、268 秒）。新しい試験 18 件を含む
- `check_docs.py`: 文書 615 件 / 相対リンク 1626 件 / 切れ 0 件。S156 のスライドは OK
- `validate_repository.py`: 0 validation error(s)
- 漏洩検査（ログイン名・メール・トークン・`/home/`・ホスト名。`git log main..HEAD --format=%ae` は noreply だけ）: 追跡するファイル 47 件にログイン名・メール・トークン・`/home/` は無し（既存の `asari300/flatworm` の記述 2 行を除く。S002 からのもの）。`git log main..HEAD --format=%ae` は noreply の 1 種類のみ
- CI の結果（run の ID）: S156 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- S159 が残り 5 件を書く。番号は L1-11、L2-11、L3-11 から（既定）。入口の件数（30 ページ）は、S158・S159 の統合のときに合わせる。
- L2-2・L2-5・L2-6・L1-7 の「まだ扱っていません」の行は、新しい 4 ページで扱うようになった。字数の余裕が無いので触っていない。
- 初期化で、omc が素の Newton の失敗する開始値でも解けた理由は調べていない（【未確認】）。
- 新規 5 ページの言い回しの推敲（yomiyasu）は回していない。
