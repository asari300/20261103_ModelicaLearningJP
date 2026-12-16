# S135 `solver-deep-dive-l3-rumoca-fmu-types`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s135-solver-deep-dive-l3-rumoca-fmu-types` |
| worktree | `.git-worktree/s135-solver-deep-dive-l3-rumoca-fmu-types` |
| Phase | ソルバーの教材（S131 の続き） |
| セッション文書 | `doc/sessions/S135-solver-deep-dive-l3-rumoca-fmu-types/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が `/finish-session` でコピー） |

## 依頼

親から S135 としてワーカー（Sonnet）に渡された。`book/deep-dive/solvers/` に L3-4「Rumoca のソルバー」（v0.10.4 固定、v0.11.x は別の節に取得状態を併記）と L3-6「他の FMU 形式とソルバー」（ME は取り込み側が積分、FMI 3.0 の CS の追加、SE、FMPy の ME の CVode と Euler を手元で実行）を足す。出典は [440]〜[459]。手元の omc・Rumoca の実行は許可済み（2026-12-09 と 12-03 の判断）。マージと push は親。

## 決めたこと

- Rumoca の実行体は、GlobeMode の隣のデータにあった v0.10.4 のものを SHA-256（`1b99d867…`）で CI のピンと照合して使った。新しく入れていない。版を上げない。
- Rumoca を呼ぶのは `src/Modelica/solver-experiments/refresh_solver_rumoca.py` の 1 本、ME は `refresh_solver_fmu_types.py` の 1 本。結果は `data/solver-rumoca/`・`data/solver-fmu-types/` の CSV と `provenance.json`。core の試験は CSV の形と前提だけ（`tests/test_solver_rumoca_fmu_types_results.py`、SKIP なし）。
- FMPy 0.3.26 は、リポジトリの外の venv に `requirements-fmi.txt` の版で入れた（新しい依存は足していない）。
- FMI 3.0 の FMU は omc 1.27.2 が書き出せない（「Unknown FMU version 3.0」）ので未実行と書く。
- RoomControl の ME で切替の数が合わなかった（CVode 68 / 127）。原因は切り分けず、「この実行で」と【未確認】で書く。不具合とは断定しない。きれいな例として Ball の ME を実行した。
- `l2-7-not-recommended.md` の表の「L3-1（準備中）」をリンクに直した（表の中。地の文の字数は不変）。`l1-1` の地の文の同じ記述は触っていない。

## やったこと

- ページ 2: `l3-4-rumoca-solvers.md`（地の文 3958 字）、`l3-6-other-fmu-types.md`（3957 字）。表の行は `fig_solver_rumoca.py`・`fig_solver_fmu_types.py` の行をそのまま貼り、`CLAIMS` で照合。
- コード: `src/Modelica/solver-experiments/{RumocaExperiments.mo,refresh_solver_rumoca.py,refresh_solver_fmu_types.py}`、`src/Python/figures/{fig_solver_rumoca.py,fig_solver_fmu_types.py}`（既存の `fig_solvers.py`・`fig_solver_om.py` は不変）。`data/solver-rumoca/`（CSV 7、`comparison.csv`、`provenance.json`、README、SVG 1）、`data/solver-fmu-types/`（CSV 5、`comparison.csv`、`provenance.json`、README、SVG 1）。
- 試験: `tests/test_solver_rumoca_fmu_types_results.py`（16 件、core に登録）。
- 入口・既存ページ: `index.md` の 2 行を「あり」に（18 ページが「あり」）、task 表に 2 行。`l1-7`・`l2-5`・`l3-1`・`l3-5` の「もっと深く」に 1 行ずつ。用語集に 2 項。
- 出典: `book/references.md` と `doc/research/sources-book.json` に [440]〜[459]（20 件。本文 19、一部 1 件（[447]、GitHub の API の応答だけ））。件数の表: 本文 153 → 172、一部 15 → 16、合計 283 → 303、番号のある出典 281 → 301。範囲の行に [440]〜[459]、欠番の行を [408]〜[439]・[460] 以降に（他のセッションが使う番号は、マージ時に直す）。
- セッション文書: `slides.html`、`解説書.md`、この記録、`doc/sessions/README.md` と `doc/plan/rebuild.md` に 1 行ずつ。

## 検証

数字で書く（手元で実行。2026-12-16、Rumoca v0.10.4・omc 1.27.2・FMPy 0.3.26）。

- 実行した（手元）: `refresh_solver_rumoca.py` を 4 回（最終が 4 回目。4 モデル × 4 方法の `runs.csv` 16 行、許容誤差 40 行、`--dt` 24 行、イベント 6 行、Van der Pol 4 行、DAE 9 行、旗 8 行）。`refresh_solver_fmu_types.py` を 3 回（最終が 3 回目。`me_error.csv` 22 行、`me_events.csv` 11 行、FMU は ThermalPlant・RoomControl・Ball の ME と ThermalPlant の me_cs）。
- 再現: CI の Decay の最大差 1.94e-7（run 42466555449）が、手元の auto・bdf の 1.94e-07 と一致（`comparison.csv` agree）。ME の Euler の 6 点が、S131 の CS の Euler と全桁で一致（`comparison.csv` の 6 行がすべて agree）。
- 実行していない: v0.11.x の実行体、FMI 3.0 の FMU（omc が書き出せない）、SE の FMU、Windows・macOS、CI（未実行。push 後に親が確かめる）。
- 手引きの警告のうち、手元で起きなかったもの: 切替が密な系での implicit の停止（サーモスタット 87 回）、直交座標の振り子の拒否（index 3）。
- `build_figures.py --check`: 29 modules, 249 files, 0 differences, 0 errors。
- `tests/test_solver_rumoca_fmu_types_results.py` 16 件、`test_deep_dive_shape.py`・`test_references_status.py` を含む 34 件 OK。
- `scripts/validate_all.py`（core）: PASS=519 FAIL=0 SKIP=0（main の e509200 の枝。試験 16 件を足した後、2 回実行）。`--site`: 14 件 PASS。`mise run site:check`: 14 件 OK、105 ページ。
- `check_docs.py`: 文書 549 件、相対リンク 1462 件、切れ 0 件（この記録を足した後）。
- `scripts/validate_repository.py`: 0 validation errors（この記録を足した後）。
- `scripts/build_slides.py`: 36 章 489 スライド、追跡ファイルの差分なし。`scripts/build_catalog.py build`: 追跡ファイルの差分なし。
- CI の結果: S135 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## main の取り込み（0b151f1）

- 衝突: `book/glossary.md`（main の節の後に、S135 の節を足した）、`book/references.md`・`doc/research/sources-book.json`（main を土台に、[440]〜[459] の節と 20 件を id で足した。件数の表は 本文 159 → 178、一部 15 → 16、要旨 118、未取得 1、不明 4、合計 297 → 317、番号のある出典 295 → 315。欠番の行は [408]〜[419]・[428]〜[439]・[460]〜[499]・[506] 以降）、`doc/plan/rebuild.md`・`doc/sessions/README.md`（S133・S134・S135・S137 の順）、`handoff/manifest.json`（main 側を採り、最後に作り直し）。
- `l1-1-glossary-map.md` の「準備中」を、できたページ（L3-1、L2-4、L2-5、L1-7、L2-6）へのリンクに直した（L3-7 は未着手のまま）。地の文は 2715 → 2742 字。
- 検証（取り込み後）: `validate_all.py` core PASS=566 FAIL=0 SKIP=0。`mise run site:check`: 14 件 OK、111 ページ。`build_figures.py --check`: 30 modules、275 files、0 differences、0 errors。`test_references_status.py`・`test_deep_dive_shape.py`・自分の試験 34 件 OK。`validate_repository.py`: 0 errors。`check_docs.py`: 文書 555 件、相対リンク 1475 件、切れ 0 件。`build_slides.py`・`build_catalog.py build`: 差分なし。
- GlobeMode の実行体: 読んで複製しただけ。GlobeMode 側の `git status --porcelain` は `.agents/` と `skills-lock.json`（2026-11-08 の作成で、今回の変更ではない）の 2 件。コミットしたファイルに GlobeMode・`/home/`・scratchpad のパスは無い（grep 済み）。

## 残したこと

- 【未確認】: v0.11.x の実行結果、`--dt` が rk-like の刻みにどう効くか、Stiff2 の velimplicit で `--dt` 0.001 だけ大きくなる原因、RoomControl の ME の切替の数が合わない原因、FMI 3.0 の ME のスキーマ（404）、FMI 3.0・SE の FMU の実行。
- 書いていない: 他のツールと商用ツール（L3-2）、L3-3、L3-7〜L3-9。
- `l1-1-glossary-map.md` の地の文に「L3-1（準備中）」が残る（S131 で L3-1 は書かれた）。地の文なので触っていない。
- 次の順の提案と判断待ちは解説書の「次回」。
