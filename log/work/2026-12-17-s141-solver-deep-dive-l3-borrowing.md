# S141 `solver-deep-dive-l3-borrowing`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s141-solver-deep-dive-l3-borrowing` |
| worktree | `.git-worktree/s141-solver-deep-dive-l3-borrowing` |
| Phase | 本編の掘り下げ資料（ソルバー） |
| セッション文書 | `doc/sessions/S141-solver-deep-dive-l3-borrowing/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

ソルバーの掘り下げ資料に L3-9「外部のソルバーを借りる」を足し、宿題 2 件（S135: RoomControl の ME の FMU を FMPy の CVode で解くと切替が 68 / 127、S131: 32 章の CVODE 版 0.0127 K の原因）を切り分ける。字数 2500〜4000、出典は [600]〜[624]。

## 決めたこと

- 実験は ME の FMU（ThermalPlant）の `getDerivatives` を右辺にして、`src/Python/solvers/` の既存の関数（`rk.integrate`・`adaptive.integrate`・`implicit` の差分ヤコビアンと LU）に渡す。式から書いた右辺と FMPy の Euler・CVode（L3-6）と照合する。
- FMPy は書き換えない。CVode の再初期化は、実行中に `fmpy.sundials.CVodeSolver` を包んで足す。0.3.32 は別の venv（リポジトリの外）で実行し、行を足した。
- OpenModelica の CS の FMU は、同梱ソースの 1 行を書き換えて cmake で再ビルドし、元の FMU と比べた。コミットしたのはスクリプトと CSV だけ。
- preCICE は文書だけ。ソルバーを貸すものではないと整理した。MpCCI など他の連成ソフトは【未確認】のまま。
- 宿題は両方とも原因が分かった（同じ型: 右辺が不連続に変わるのに、積分器の履歴を捨てない）。32 章の本文は変えない。

## やったこと

- ページ: `book/deep-dive/solvers/l3-9-borrowing-solvers.md`（本文 3935 字）。`index.md` の L3-9 を「あり」にし、「知りたいこと」の表に 1 行足した。
- 実験: `src/Modelica/solver-experiments/refresh_solver_borrow.py`（omc 1.27.2、FMPy 0.3.26・0.3.32、cmake）、結果は `data/solver-borrow/`（CSV 4 と provenance.json、`fig_solver_borrow.py` が作る comparison.csv・README・SVG）。
- コード・試験: `src/Python/figures/fig_solver_borrow.py`、`tests/test_solver_borrow_results.py` 11 件（core に登録。omc・FMPy を呼ばない。約 0.1 秒）。
- 既存ページ: L3-6（【未確認】を原因の記述に。3985 → 3984 字）、L3-7（未確認 2 件をリンクに。3990 → 3982 字）、L3-8（「準備中」をリンクに。2724 → 2753 字）、L3-5（もっと深く。4000 → 3994 字、出典の【未確認】から 0.0127 K を外した）。
- 文書: `book/references.md`・`doc/research/sources-book.json`（[600]〜[605] の 6 件、すべて本文。件数の表は 本文 198・一部 19・要旨 144・未取得 1・不明 4・合計 366 から 本文 204・合計 372、番号のある出典 364 → 370）、欠番の行を `[585]〜[599]・[606] 以降` に、`book/glossary.md`（2 項）、セッション文書、索引、計画。
- 変えていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`mise.toml`、requirements、`book/deep-dive/optimization/`、既存の `data/`、`src/Python/solvers/`。

## 検証

実行した（手元、CPU idle 90% 以上、RAM available 4.5 GB）:

- core `validate_all.py`: PASS=632 FAIL=0 SKIP=0（約 4 分）
- 新しい試験 `test_solver_borrow_results`: 11 件 OK。`test_deep_dive_shape`・`test_references_status` と合わせて 29 件 OK
- `check_docs`: スライド全件 OK、リンクは作業記録を作る前に切れ 1 件（この記録へのリンク）。作成後に 0 件
- `validate_repository.py`: 0 件の誤り
- `build_figures.py --check`: 34 モジュール 320 ファイル、差 0・誤り 0
- `build_slides.py`: 36 章 489 スライド（生成物に差なし）
- `mise run site:check`: 14 件 OK（12 秒、ビルドの確認のみ）
- 実験（手元）: `refresh_solver_borrow.py` を FMPy 0.3.26 で全部（約 50 秒）、0.3.32 で `--parts cvode`。結果の再実行で CSV に差なし
- FMPy の版の調べ: 0.3.27〜0.3.31 の `simulation.py` を取得し、`reset_solver` の有無を数えた（0.3.29 まで 4 か所、0.3.30 から 0）。実行は 0.3.26 と 0.3.32 だけ

未実行: SciPy・SUNDIALS を直接呼ぶ実行、preCICE・MpCCI の実行、`external "C"` から外部の積分器を呼ぶ実行、FMPy 0.3.27〜0.3.29 の実行、`validate_all.py` の任意群、GitHub Actions。

## 残したこと

- 所有者の判断待ちは `doc/sessions/S141-solver-deep-dive-l3-borrowing/解説書.md` の「次回」に 1 件 1 行。
- CI: S141 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
