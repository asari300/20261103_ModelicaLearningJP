# S140 `optimization-deep-dive-l2-b`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s140-optimization-deep-dive-l2-b` |
| worktree | `.git-worktree/s140-optimization-deep-dive-l2-b` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S140-optimization-deep-dive-l2-b/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料の L2 に、L2-3（前進感度と随伴法）・L2-4（Sobol 指数の分散分解）・L2-7（単一射撃・多重射撃・直接選点法）の 3 ページを足す。標準ライブラリだけの Python、字数 2500〜4000、出典は [570]〜[599]。main は fe980e5 から。並行して別のワーカー 2 体がソルバーのページを書く（出典 [460]〜[499]・[540]〜[569]）。push とマージはしない。

## 決めたこと

- 結果は `data/optimization-l2b/`（TOPIC `optimization-l2b`）。既存の `data/` は変えない。
- ページのファイル名は `l2-3-adjoint.md`・`l2-4-sobol.md`・`l2-7-shooting.md`。既存ページに足すリンクの URL が字数に数えられ、L2-1（3994 字）などが 4000 字を超えないようにするため。
- L2-3 のモデルを通す回数は、実装の中で数える（`f`・前進の積・逆向きの積を各 1 回）。実時間は測らない。連続の随伴は、同じ陽的 Euler で随伴方程式を解き、各区間の左端で勾配を評価する形に決めた。
- L2-4 は `random.Random(種).random()` だけを使う。部屋は N = 1024（7168 回）で 1 回と、N = 256（1792 回）× 10 種の標準偏差。構築を 20 秒以内に収めるための標本数。
- L2-7 は有効集合を L2-2 の CSV から借り、等式つき 2 次計画にして、KKT を 1 回解く。疎行列の消去法（Markowitz 風）を自作し、乗加算の回数を数えた。
- 丸めで決まる値（1e-16 の差、条件数 1e12 超）は、CSV と表に境界か桁で書いた。
- 指示から外れた点: 参照の作りで、ページのファイル名を指示の呼び名ではなく短い名前にした（上）。`tests/test_deep_dive_shape.py` のページ一覧、`book/deep-dive/README.md` の検査の表に 1 行ずつ足した（指示の「触らないもの」の外）。

## やったこと

- コード: `src/Python/optimization/{adjoint,sobol,shooting}.py`、`src/Python/figures/fig_optimization_l2b.py`（約 10 秒）、`data/optimization-l2b/`（CSV 8・SVG 3・README）。既存の関数は変えていない。
- 試験: `tests/test_optimization_experiments_l2b.py` 18 件（core に登録。約 10 秒）。
- ページ: L2-3（3650 字）、L2-4（3710 字）、L2-7（3465 字）、入口 `index.md`。「もっと深く」に 1 行（L1-5・L1-8・L1-9・L2-2・L3-3・L3-4）、準備中をリンクに直した（L1-2 は本文の 1 か所も。L2-1）。触った既存ページは 3994 字以下で、L1-4（4142 字、上限超過済み）は触っていない。
- 文書: `book/glossary.md`（4 項）、`book/references.md`・`doc/research/sources-book.json`（[570]〜[584] の 15 件。本文 3、一部 1、要旨 11。件数の表は 本文 180・一部 16・要旨 130・合計 331・番号のある出典 329 から 183・17・141・346・344）、欠番の行は `[534]〜[569]・[585] 以降` とした。並行のワーカーの出典が入った後に、親が数え直す。
- 変えていない: `book/chapters/`、`site/`、`.github/`、`.claude/`、`catalog/`、`CLAUDE.md`、`mise.toml`、`book/deep-dive/solvers/`、既存の `data/` のファイル。

## 検証

実行した（手元、Python 3.14.7、CPU idle 90% 以上）:

- 新しい試験 `test_optimization_experiments_l2b.py` 18 件 OK（約 10 秒）。`test_deep_dive_shape` 11 件・`test_references_status` 7 件 OK。
- core `validate_all.py`: PASS=607 FAIL=0 SKIP=0（3 分 31 秒）
- `check_docs`: スライド全件 OK、文書 561 件・相対リンク 1487 件・切れ 0 件
- `validate_repository.py`: 0 件の誤り
- `build_figures.py --check`: 32 モジュール 304 ファイル、差 0・誤り 0（49 秒）
- `build_slides.py`: 36 章 489 スライド（生成物に差なし）
- `mise run site:check`: 14 件 OK（12.5 秒、ビルドの確認のみ）
- 漏洩検査: 下のコミット前に、ステージした差分で、ホームのパス・ログイン名・メール・秘密情報の一致 0 件、`git log main..HEAD` の作者メールは noreply のみ（コミット後に確認）
- 図の構築: `fig_optimization_l2b.py` 約 9.6 秒（Ishigami 約 1 秒、部屋の Sobol 約 5 秒、射撃約 2 秒）

未実行: omc の再実行（指示のとおり、L3-3・L3-4 の CSV を読んだだけ）、GitHub Actions。

CI の結果: S140 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 所有者の判断待ちは `doc/sessions/S140-optimization-deep-dive-l2-b/解説書.md` の「次回」に 1 件 1 行。
- 並行のワーカーの出典との統合（`references.md` の件数の表・欠番の行、用語集の並び）は親が行う。
