# S131 `solver-deep-dive-l3-om-fmu`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s131-solver-deep-dive-l3-om-fmu` |
| worktree | `.git-worktree/s131-solver-deep-dive-l3-om-fmu` |
| Phase | ソルバーの教材（S128 の続き） |
| セッション文書 | `doc/sessions/S131-solver-deep-dive-l3-om-fmu/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が `/finish-session` でコピー） |

## 依頼

親から S131 としてワーカー（Sonnet）に渡された。`book/deep-dive/solvers/` に L3-1「OpenModelica のソルバー」と L3-5「FMU Co-Simulation に同梱するソルバー」を足す。手元の omc 1.27.2・MSL 4.1.0 を実行してよい（2026-12-09 の判断）。X06（`-s` を替える）・X07（許容誤差を振る）・X13（FMU を Euler と CVODE で書き出し FMPy で通信刻みを振る）を実行する。出典は [368]〜[379]。`.github/`・章・`site/`・`catalog/` は触らない。マージと push は親。

## 決めたこと

- omc を呼ぶのは `src/Modelica/solver-experiments/refresh_solver_om.py` の 1 本だけ。結果は `data/solver-om/` の CSV と `provenance.json`（omc・MSL・FMPy の版、日付、実行のコマンド）。core の試験は CSV の形と前提だけを見る。SKIP は作らない。
- モデルは 3 つ（RC、Stiff2、RoomControl）。Stiff2 は固有値 -1 と -1000 で厳密解がある。実行時間は回ごとに変わるので CSV に置かず、桁だけをページに書いた。
- FMU はコミットしない。書き出しも実行も一時フォルダ。FMPy は `requirements-fmi.txt` の 0.3.26 を、リポジトリの外の venv に入れた（新しい依存は足していない）。
- `-cvodeLinearMultistepMethod` で指定と逆の方法が選ばれた件は、「1.27.2 の実行と v1.27.2 のソースの該当行（`cvode_solver.c` 363・367 行）で確かめた」事実だけをページに書く（不具合とは断定しない）。報告は利用者の判断（既定は報告しない）。
- 21 章の【未確認】（CVODE の許容誤差）は L3-5 で解いた。21 章の本文は持ち分の外なので触らない。
- FMI 2.0.5 の公式 HTML は 404 だったので、2.0.5 の節番号は adoc の見出しの並びから数えた。ページと出典の【未確認】に書いた。

## やったこと

- ページ 2: `book/deep-dive/solvers/l3-1-openmodelica-solvers.md`（地の文 3960 字。最初は 4184 字で、親の指示で 4000 字以下に詰めた）、`l3-5-fmu-embedded-solvers.md`（3920 字。最初は 4178 字）。表の行は `fig_solver_om.py` が生成した行をそのまま貼り、`CLAIMS` で照合。
- コード: `src/Modelica/solver-experiments/{SolverExperiments.mo,ThermalPlantTight.mo,refresh_solver_om.py}`、`src/Python/figures/fig_solver_om.py`（別ファイル。`fig_solvers.py` は触っていない）。`data/solver-om/` に CSV 8、`comparison.csv`、`provenance.json`、`README.md`、SVG 2。既存の CSV・SVG は不変。
- 試験: `tests/test_solver_om_results.py`（8 件、`tests/validation_groups.json` の core に登録）。
- 入口: `book/deep-dive/solvers/index.md` の 4 行をリンクと「あり」に。既存 5 ページ（l1-1、l1-2、l1-6、l2-4、l2-5）は「もっと深く」の箇条書きだけにリンクを足した（本文は不変）。
- 出典: `book/references.md` と `doc/research/sources-book.json` に [368]〜[377]（10 件、すべて本文）。件数の表（main の b79d783 を取り込んだ後に数え直した）: 本文 143 → 153、合計 273 → 283、番号のある出典 271 → 281。欠番の行は [327]・[329]・[343]〜[349]・[378]・[379]・[396]〜[399]・[408] 以降。
- セッション文書: `slides.html`、`解説書.md`、この記録、`doc/sessions/README.md` と `doc/plan/rebuild.md` に 1 行ずつ。

## 検証

数字で書く（手元で実行。2026-12-16、omc 1.27.2・MSL 4.1.0・FMPy 0.3.26）。

- 実行した（手元）: `refresh_solver_om.py` を 2 回（2 回目が最終）。omc でのビルドは 4 通り（既定、`--symSolver=impEuler`、`--symSolver=expEuler`、`--generateDynamicJacobian=symbolic`）。`methods.csv` 11 方法 × 3 モデル（と symSolver 系の追加ビルド）、`tolerance.csv`（3 モデル × 4 ソルバー × 8 許容誤差）、`intervals.csv`（50・500・5000 区間）、`flags.csv`、FMU は 4 つ（Euler、CVODE、許容誤差 1e-10 の CVODE、C 製）を 6 通りの通信刻みで実行。
- 再現: S112 の RoomControl の 4 点（0.02466・0.0122・0.0007213・5.205e-06）、ida 0.01219、cvode 0.04011、CI の RC 2.7e-6、Euler FMU 0.96・0.0924、CVODE FMU 5.79e-4 が、すべて有効数字の全部で一致（`comparison.csv` の全行 agree）。
- 実行していない: `-ls`・`-nls`・`--tearingMethod`（手引きの列挙だけ）、Windows・macOS の FMU、入力の微分を渡した FMU の実行、CI（未実行。push 後に親が確かめる）。
- `build_figures.py --check`: 27 modules, 229 files, 0 differences, 0 errors（main 取り込み後。足す前は 26 modules）。
- `tests/test_solver_om_results.py` 8 件、`test_deep_dive_shape.py`・`test_references_status.py`・`test_solver_experiments.py` を含む 93 件 OK（main 取り込み後）。
- `scripts/validate_all.py`（core）: PASS=495 FAIL=0 SKIP=0（main の b79d783 を取り込んだ後。取り込む前は 463）。`--site`: 14 件 PASS。`mise run site:check`: 14 件 OK、103 ページ。
- `check_docs.py`: 切れ 0 件（543 文書、相対リンク 1450 件）。
- `scripts/validate_repository.py`: 0 validation errors（この記録を足した後）。
- `scripts/build_slides.py`: 36 章 489 スライド、追跡ファイルの差分なし。`scripts/build_catalog.py build`: 追跡ファイルの差分なし。
- ステージした差分の漏洩検査（`/home/`・ログイン名・メール・トークン・ホスト名）: 該当 0 件（試験の `assertNotIn` の 2 行を除く）。
- CI の結果: S131 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## main の取り込み（b79d783）

- 衝突: `l1-2`・`l2-4`・`l2-5` の「もっと深く」（main の L2-6・L2-7 のリンクと、L3-1 のリンクを両方残した）、`book/references.md`・`doc/research/sources-book.json`（main を土台に [368]〜[377] を id で足した）、`doc/plan/rebuild.md`・`doc/sessions/README.md`（S 番号の順に S130・S131・S132）、`handoff/manifest.json`（main 側を採り、最後に作り直し）。
- `l2-7-not-recommended.md` の「もっと深く」に L3-1 へのリンクを足した（本文の表の「L3-1（準備中）」は S132 の本文なので触っていない。次回の直し）。

## 残したこと

- 【未確認】: FMI 2.0.5 の節番号（HTML で確認できなかった）、`-cvode*` の挙動が最新版で同じか、RoomControl の `euler` の歩数が出力区間より多い理由、`cvode` の歩数が出力点で決まる理由、T の `nominal`、OpenModelica の FMU の再配布へのライセンス。
- 書いていない: 他のツールと商用ツール（L3-2）、Windows・macOS の FMU。
- 次の順の提案と判断待ち、CI への追加の候補は解説書の「次回」。
