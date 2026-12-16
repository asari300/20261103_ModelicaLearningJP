# S159 `solver-deep-dive-missing-b`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s159-solver-deep-dive-missing-b` |
| worktree | `.git-worktree/s159-solver-deep-dive-missing-b` |
| Phase | 教材（ソルバー） |
| セッション文書 | `doc/sessions/S159-solver-deep-dive-missing-b/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

S147 の監査（`doc/audit/2026-12-17-solver-deep-dive.md`）が挙げた「欠けている主題」10 件のうち、S156 が上の 5 件を書いた。残りの 5 件（Radau IIA・Rosenbrock・IMEX、並列・GPU・大規模系、SDE・PDE・DDE、追加のツール、感度・随伴）を、S156 と同じ型・2500〜4000 字・出典つきで書く。出典の番号は [792]〜[819]。

## 決めたこと

- 段と番号: L1-11 ODE の外の方程式（偏微分・確率・遅延）、L2-11 Radau IIA・Rosenbrock・IMEX、L2-12 感度、L3-11 並列・GPU・大規模系、L3-12 追加のツール。L1 は 11、L2 は 12、L3 は 12 ページになり、合計 35。
- 既存の関数・CSV・試験の期待値は変えず、新しいファイルに足した。データは `data/solver-extra-b/` に、図のモジュール `fig_solver_extra_b.py` 1 つで出す。ページの表の行は `--rows` の出力をそのまま貼り、`CLAIMS` で一致を検査する。
- 実験は演算数を数える（L2-5 の流儀）。並列の秒は 1 台・1 回の記録として `parallel_measured.json` に残し、試験は形だけ読む。GPU は実行しない。
- 追加のツールは公式の公開文書だけ。ログインが要る文書は読まない。`jmodelica.org` と `www.simulationx.com` の入口は 403 で、回避せず未取得。Amesim の可変刻みの一覧は「公開の文書では確かめられなかった」と書いた。
- 感度のページは積分器の側だけ。導出と随伴は最適化の L2-3 へリンク。
- 既存ページは、L2-2 と L2-5 の「まだ扱っていません」の行を新ページへのリンクにした（字数は減った）。L2-6・L1-7・L3-5 に該当の行はなかった。L1-8 の「もっと深く」に 1 行。
- 用語: 地の文は「ヤコビアン」、厳密解・参照解との差は「最大誤差」。method of steps は禁止語（ステップ）を避けて「区間ごとの解法」。
- DOI に括弧を含む 4 件（[798]・[803]・[805]・[809]）は、出典の行を読む正規表現が `)` で切れるので、括弧を `%28`・`%29` に符号化した URL にした。

## やったこと

- 新規: `book/deep-dive/solvers/{l1-11-beyond-ode,l2-11-radau-ros-imex,l2-12-sensitivity,l3-11-parallel-gpu,l3-12-more-tools}.md`、`src/Python/solvers/{stiff_rri,beyond_ode,sens_solver,parallel_cost}.py`、`src/Python/figures/fig_solver_extra_b.py`、`src/Modelica/solver-experiments/{StiffExperiments.mo,refresh_solver_extra_b.py}`、`data/solver-extra-b/`（CSV 11（`omc_stiff.csv` を含む）、SVG 3、`parallel_measured.json`、`provenance.json`、README）、`tests/test_solver_extra_b.py`、セッション文書、yomiyasu の記録、この作業記録。
- 変更: `book/deep-dive/solvers/index.md`（問いの表に 5 行、段の一覧に 5 行、件数 30→35、L1 11・L2 12・L3 12）、`l2-2-dormand-prince.md`・`l2-5-implicit-newton.md`・`l1-8-choosing.md`、`book/glossary.md`（9 語）、`book/references.md` と `doc/research/sources-book.json`（[792]〜[819] の 28 件。件数の表: 本文 295→302、一部 22→31、要旨 166→178、合計 489→517。主軸の章の列は 27 のまま。欠番なし）、`tests/test_deep_dive_shape.py`・`test_solver_audit.py`・`test_solver_summary.py`（30→35。`test_solver_audit.py` は公式のホスト 4 つも足した）、`tests/validation_groups.json`（1 行）、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`（各 1 行）。
- 触っていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`book/deep-dive/optimization/`、`src/marimo/`、`site/`、requirements、`mise.toml`、`log/sessions/`。

## 検証

数字で書く。

- ページの字数（`prose_chars`）: L1-11 3080、L2-11 3885、L2-12 3512、L3-11 3187、L3-12 3117。すべて 4000 以下。`check_page` の指摘 0 件。
- 既存ページの字数（前 → 後）: L2-2 3988 → 3977、L2-5 3941 → 3940、L1-8 3860 → 3936（1 行足した）。
- 新しい試験 `tests/test_solver_extra_b.py`: 20 件 OK（手元）。
- 実験の主な数字（手元）: Radau IIA 3 段の傾きは剛くない場合 5.00、剛い場合 2.97。誤差 1e-8 以下で Radau IIA 3 段が最安（ROS2 は 1e-4・1e-6 で最安）。格子を 2 倍にすると陽的 Euler の歩数は約 4 倍。Euler–Maruyama の傾きは強収束 0.49〜0.51、弱収束 1.00。感度を誤差判定に入れると歩数 22→35、感度の最大誤差は 1.79e-5→4.82e-6。パラメータ 10 個で感度つきの演算は 1 回の計算の 2.3 倍。三重対角の鎖が残ると、64 コアの加速は 1.58 倍（限界 1.6）。
- OpenModelica 1.27.2（手元、`refresh_solver_extra_b.py`）: 同じ鎖を gbode の 5 通りと dassl・cvode で実行（7 通り）。歩数は impl_euler 3701、sdirk2 366、radauIIA2 286、esdirk4 64、radauIIA3 74。CI では未実行。並列の実測は 1・2・4 プロセスで 1.331・0.803・0.503 s（1 回の記録。試験で固定しない）。
- `scripts/build_figures.py`: 41 モジュール・401 ファイル。`--check` は差分 0・エラー 0。
- コア（`.venv/bin/python scripts/validate_all.py`）: 856 件、PASS 856・FAIL 0・SKIP 0（S161 を取り込んだ後。取り込む前は 1 件、S156 の L2-10 の「Jacobian」を見る `test_jacobian_is_written_in_katakana_in_prose` が落ちた）
- `check_docs.py`: スライド OK（S159 を含む）、文書 628 件・相対リンク 1647 件・切れ 0 件
- `validate_repository.py`: 0 件のエラー
- `scripts/build_slides.py`: 36 章・489 枚（生成物に差分なし）
- `mise run site:check`（Astro のビルド）: 未実行（CI の `site` ジョブで確かめる）。`site/node_modules` が無く、`site/` は変えていない。
- 実行していないもの: GPU、SimulationX・Amesim・Scilab/Xcos・JModelica、OpenModelica の並列のフラグ（`-jacobianThreads`・`--parmodauto`）、SUNDIALS・CVODES・IDAS、SciPy の `Radau`。商用ツールと GPU の記述はすべて公式の文書の内容。
- CI の結果: S159 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- Amesim の可変刻みの方法の一覧は、公開の文書では確かめられなかった。
- ROS2 の係数の原論文との照合、次数低下の理論は【未確認】。
- 解説書の「次回」に、判断待ちの項目を既定つきで書いた。
