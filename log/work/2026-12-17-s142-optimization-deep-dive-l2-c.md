# S142 `optimization-deep-dive-l2-c`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s142-optimization-deep-dive-l2-c` |
| worktree | `.git-worktree/s142-optimization-deep-dive-l2-c` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S142-optimization-deep-dive-l2-c/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料の L2 の残り、L2-5（ベイズ推定と事後分布）・L2-6（ベイズ最適化とガウス過程）・L2-8（多目的最適化、NSGA-II）の 3 ページを足す。標準ライブラリだけの Python、字数 2500〜4000、出典は [625]〜[654]。main は 523322a から。並行して別のワーカー 2 体がソルバーのページを書く（出典 [460]〜[499]・[600]〜[624]）。push とマージはしない。

## 決めたこと

- 結果は `data/optimization-l2c/`（TOPIC `optimization-l2c`）。既存の `data/` は変えない。
- L2-5 は雑音が一様（±0.2 K）のデータに、同じ標準偏差のガウス尤度を仮定する。事前分布は真値から外れた中心（`G` で 60）。食い違いと、事後平均が中央値で最尤より悪いことをそのまま載せた。
- L2-6 の候補集合は固定（部屋は 20×20 の格子、Rastrigin は 900 個の乱数）。候補の最良（下限）を表に書いた。差分進化は個体 9、予算 36。
- L2-8 は 3 方法とも 1200 評価で、「提示」と「全評価」の面積を分けた。NSGA-II の定数は pymoo 0.6.1.3 の既定と同じ。
- 出典は [625]〜[643] の 19 件（本文 3、要旨 16）。[644]〜[654] は使わなかった。[336]・[421] は既存の番号を引いた。
- 指示から外れた点: `tests/test_deep_dive_shape.py` のページ一覧、`book/deep-dive/README.md` の検査の表、`book/glossary.md`、`doc/research/sources-book.json` に足した（指示の「触らないもの」の外ではないが、並行のワーカーと重なりうる）。図の構築は約 22 秒（目標 25 秒以内。負荷で 21〜27 秒に揺れた）。

## やったこと

- コード: `src/Python/optimization/{bayes,gpbo,nsga2,mpcday}.py`、`src/Python/figures/fig_optimization_l2c.py`、`data/optimization-l2c/`（CSV・SVG・`claims.json`・README の 24 ファイル）。既存の関数は変えていない。
- 試験: `tests/test_optimization_experiments_l2c.py` 31 件（core に登録。約 1 秒）。
- ページ: L2-5（3946 字）、L2-6（3949 字）、L2-8（3724 字）、入口 `index.md`（L2 を「全部あり」、T06・T10 にリンク）。「準備中」をリンクに直したのは L1-3・L1-6・L1-7・L1-8・L1-10・L2-1・L2-2・L2-4・L2-7。字数は L1-3 3922→3979、L2-1 3994→3999（親の指摘で、リンクの行を前の行に統合して 4000 以下に戻した）、L2-2 3992→3988。いずれも上限 4500 字の内で、L1-4 は触っていない。
- 文書: `book/glossary.md`（7 項）、`book/references.md`・`doc/research/sources-book.json`（[625]〜[643] の 19 件。件数の表は main（8a6ea12）を取り込んだあとの 本文 223・一部 21・要旨 160・未取得 2・不明 4・合計 410・番号のある出典 408。欠番の行は `[585]〜[599]・[606]〜[624]・[644] 以降` とした）。
- 変えていない: `book/chapters/`、`site/`、`.github/`、`.claude/`、`catalog/`、`CLAUDE.md`、`mise.toml`、`book/deep-dive/solvers/`、既存の `data/` のファイル。

## 検証

実行した（手元、Python 3.14.7、CPU idle 85% 以上）:

- 新しい試験 `test_optimization_experiments_l2c.py` 31 件 OK（約 1 秒）。`test_deep_dive_shape`・`test_references_status` OK。
- main（8a6ea12）取り込み後の再検査:
  - core `validate_all.py`: PASS=671 FAIL=0 SKIP=0
  - `test_optimization_experiments_l2c`・`test_deep_dive_shape`・`test_references_status`: 49 件 OK
  - `check_docs`: 文書 577 件・相対リンク 1518 件・切れ 0 件
  - `validate_repository.py`: 0 件の誤り
  - `build_figures.py --check`: 35 モジュール 344 ファイル、差 0・誤り 0（147 秒）
  - `build_slides.py`: 36 章 489 スライド（生成物に差なし）
  - `mise run site:check`: 14 件 OK。site/dist は HTML 160 ページ（最適化は 23 ページ）
- 取り込み前（52 件の変更をコミットした時点）: core PASS=652 FAIL=0 SKIP=0、`build_figures.py --check` 34 モジュール 336 ファイル（81 秒）。
- 図の構築: `fig_optimization_l2c.py` 22.6 秒（負荷の大きい回で 27.1 秒。内訳は事後分布約 5 秒、ガウス過程約 10 秒、NSGA-II 約 8 秒）
- 漏洩検査: ステージした差分で、ホームのパス・ログイン名・メール・秘密情報の一致 0 件、`git log main..HEAD` の作者メールは noreply のみ

未実行: omc の実行、Stan・PyMC・Optuna・scikit-optimize・pymoo の実行（名前だけ）、GitHub Actions。

CI の結果: S142 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 所有者の判断待ちは `doc/sessions/S142-optimization-deep-dive-l2-c/解説書.md` の「次回」に 1 件 1 行。
- main（8a6ea12。S136・S141・S143）を取り込んだ。衝突は `references.md`（main を土台に [625]〜[643] の節と件数・範囲・欠番の行を戻して数え直し）、`sources-book.json`（main を土台に 19 件を足す）、用語集（main の項のあとに S142 の節）、`doc/sessions/README.md`・`doc/plan/rebuild.md`（S141・S142・S143 の順）、`handoff/manifest.json`（main を採って作り直し）。
- 【未確認】: [625]〜[643] のうち書誌・要旨だけを見た 16 件の本文。ベイズ最適化が高価な評価で優位に立つかは、評価が軽い問題だけで測った。
