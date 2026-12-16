# S139 `solver-deep-dive-l3-master-cae`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s139-solver-deep-dive-l3-master-cae` |
| worktree | `.git-worktree/s139-solver-deep-dive-l3-master-cae` |
| Phase | 本編の掘り下げ資料（ソルバー） |
| セッション文書 | `doc/sessions/S139-solver-deep-dive-l3-master-cae/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

ソルバーの掘り下げ資料に L3-7（連成のマスターアルゴリズム）と L3-8（他の CAE でのソルバーの役割）を足し、前のページに残る古い「準備中」をリンクに直す。標準ライブラリだけの Python、字数 2500〜4000、出典は [540]〜[569]。

## 決めたこと

- 実験は 25 章の 2 質点の熱の系を 2 部品に分けた自作のコード（`src/Python/solvers/cosim.py`）。実 FMU・preCICE・FMPy は動かしていない。結果は `data/solver-cosim/`（既存の `data/` は変えない）。
- L3-8 の数字は既存の OpenFOAM の記録（run 42460522590）の引用。新しい CFD の実行はしていない。
- 32 章の「CVODE 版 0.0127 K」と S135 の RoomControl の ME の不一致は切り分けず【未確認】のまま（FMPy が手元の環境に無い）。
- 可変の通信刻みは優位が出なかった（同じ評価回数の固定刻みのほうが誤差が小さい）。そのまま書いた。
- 「準備中」の直しは、上限を超えているページ（l1-2・l2-1・l2-2・l2-3・l3-1・l3-5）で字数を増やさないよう、前後の言い回しを短くして揃えた。

## やったこと

- コード: `src/Python/solvers/cosim.py`、`src/Python/figures/fig_solver_cosim.py`、`data/solver-cosim/`（CSV 6・SVG 1・README）。
- 試験: `tests/test_solver_cosim.py` 14 件（core に登録。約 2 秒）。
- ページ: L3-7（本文 3990 字）、L3-8（本文 2724 字）、`index.md` の 2 行を「あり」にし、「知りたいこと」の表に 2 行足した。
- 古い「準備中」: l1-1・l1-2・l1-3・l1-4・l1-5・l1-7・l2-1・l2-2・l2-3・l3-1・l3-5・l3-6 の 12 ページ（20 か所ほど）をリンクに直した。
- 文書: `book/references.md`・`doc/research/sources-book.json`（[540]〜[559] の 20 件。本文 15、一部 2、要旨 3。件数の表は 本文 180・一部 16・要旨 130・合計 331 から 195・18・133・351、番号のある出典 329 → 349）、`book/glossary.md`（4 項）、セッション文書、索引、計画。
- 変えていない: `book/chapters/`、`catalog/`（生成し直しても差なし）、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`mise.toml`、`book/deep-dive/optimization/`、既存の `data/`。

## 検証

実行した（手元、CPU idle 89〜99%、RAM 余裕あり）:

- core `validate_all.py`: PASS=603 FAIL=0 SKIP=0（173 秒）
- 新しい試験 `test_solver_cosim`: 14 件 OK（1.8 秒）。`test_deep_dive_shape`・`test_references_status`・`test_solver_experiments` と合わせて 85 件 OK
- `check_docs`: スライド全件 OK、文書 561 件・相対リンク 1487 件（切れ 0 件）
- `validate_repository.py`: 0 件の誤り
- `build_figures.py --check`: 32 モジュール 299 ファイル、差 0・誤り 0
- `build_slides.py`: 36 章 489 スライド（生成物に差なし）
- `mise run site:check`: 14 件 OK（15.8 秒、ビルドの確認のみ）

未実行: 実 FMU・FMPy・preCICE・OMSimulator・OpenFOAM の実行、`validate_all.py` の任意群（`--fmi`・`--ssp`・`--protocols`・`--lang`）、GitHub Actions。

## 残したこと

- 所有者の判断待ちは `doc/sessions/S139-solver-deep-dive-l3-master-cae/解説書.md` の「次回」に 1 件 1 行。
- CI: S139 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
