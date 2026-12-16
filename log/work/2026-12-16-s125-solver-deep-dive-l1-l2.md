# S125 `solver-deep-dive-l1-l2`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s125-solver-deep-dive-l1-l2` |
| worktree | `.git-worktree/s125-solver-deep-dive-l1-l2` |
| Phase | ソルバーの教材（S123 の続き） |
| セッション文書 | `doc/sessions/S125-solver-deep-dive-l1-l2/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が `/finish-session` でコピー） |

## 依頼

親から S125 としてワーカー（Sonnet）に渡された。`book/deep-dive/solvers/` に L1-1・L1-2・L2-1・L2-2・L2-3 の 5 ページを足す。実験は標準ライブラリだけ。出典は [315]〜[329] の範囲。マージと push は親。

## 決めたこと

- Dormand–Prince の係数は「Wikipedia の表を S119 が SciPy と照合。原論文とは未照合」と書く。教科書（Butcher、Pantelides、Hairer ほか）は書誌だけで内容を断定しない。
- 定理（Dahlquist の壁、BDF）は Wikipedia 経由の二次情報と明記し、この教材の実験で確かめたことと分ける。
- [328] は [312] と同じ URL。S125 で本文を取得し直したが、S123 の台帳と L1-4 を壊さないよう別番号にした。[327]・[329] は使っていない。
- `rk.TABLES` は変えず、陰的な表は別の組（`IMPLICIT`）にした。S123 の CSV は不変。

## やったこと

- ページ 5: `l1-1-glossary-map.md`、`l1-2-model-to-solver.md`、`l2-1-runge-kutta-butcher.md`、`l2-2-dormand-prince.md`、`l2-3-stability-regions.md`。`index.md` の行を「あり」に、S123 の 3 ページの「もっと深く」にリンク（本文は不変）。
- コード: `src/Python/solvers/stability.py`（新）、`adaptive.py`（新）、`rk.py`（2 次の族、陰的な表）、`src/Python/figures/fig_solvers.py`（CHAPTERS 3 つ、CLAIMS）。`data/solvers/` に CSV 8・SVG 3 を追加。
- 試験: `tests/test_solver_experiments.py` に 4 クラス（2 次の族と陰的な表、安定関数、可変刻み、L2 のページ）を足し、`tests/test_deep_dive_shape.py` のページの存在の試験を 8 ページに。新しい試験ファイルは無い（登録済み）。
- 出典: `book/references.md` と `doc/research/sources-book.json` に [315]〜[326]・[328]（本文 10・要旨 3）。件数の表: 本文 106 → 116、要旨 88 → 91、合計 209 → 222（表の「うち主軸の章」は不変）。main（S127 の [330]〜[342]）の取り込み後の最終値は 本文 122・一部 12・要旨 96・未取得 1・不明 4・合計 235（番号のある 233 件）、欠番の行は [327]・[329]・[343]〜[349]・[354] 以降。用語集 6 項。
- 文書: 解説書・スライド、`doc/sessions/README.md` に 1 行、`doc/plan/rebuild.md` に 1 行。

## 検証

実行した（手元、Python 3.14.7）。OpenModelica・SciPy の実行、CI は未実行。

- 実験の数字: 実軸の限界 Euler 2.0000・Heun 2.0000・RK4 2.7853・Dormand–Prince 3.3066、虚軸 0・0・2.8284・0.9972。可変刻み（5 s、初期刻み 0.5）は 1e-3/1e-6 で採用 18・棄却 2・評価 121・最大誤差 5.19e-4、1e-6/1e-9 で 62・4・397・2.96e-7、1e-9/1e-12 で 240・6・1477・2.47e-10。評価回数は `1 + 6*(採用+棄却)`。
- `.venv/bin/python scripts/validate_all.py`（core）: PASS=402 FAIL=0 SKIP=0 EXPECTED_FAIL=0。main（S127）を取り込んだ後は PASS=431 FAIL=0 SKIP=0。
- `mise run site:check` 後の `validate_all.py --site`: SITE PASS=10 FAIL=0 SKIP=0（取り込み後は PASS=11、solvers 9・optimization 5 ページ）。`site/dist/deep-dive/solvers/` に 8 ページ（`site/` は変えていない）。
- `build_figures.py --check`: 25 モジュール、157 ファイル、差 0、誤り 0（取り込み後は 26 モジュール、174 ファイル、差 0）。CLAIMS の改ざんで失敗することも確かめた。
- `validate_repository.py`: 0 件。`build_slides.py`: 36 章・489 枚（`slides/` は変化なし）。
- ページの字数（prose）: L1-1 2628、L1-2 4191、L2-1 3984、L2-2 4182、L2-3 4204。S123 の 3 ページと章は変えていない。
- `check_docs.py`、`handoff.py`、漏洩検査: 下の表。
- CI の結果: S125 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

| 検査 | 件数 |
| --- | --- |
| `check_docs.py`（デッキ・リンク） | 文書 524 件・相対リンク 1411 件中の切れ 0 件（取り込み後） |
| `handoff.py build` → `verify` | 最後のコミットで作り直した（取り込み後の件数は下の文） |
| ステージした差分の漏洩検査（`/home/`・ログイン名・メール・トークン） | 0 件。`git log main..HEAD --format=%ae` は noreply のみ |

## 残したこと

- 残り 17 ページ。順番の提案と判断待ち 5 件は解説書の「次回」。
- 推敲（yomiyasu）はかけていない。原論文との係数の照合、教科書の本文の確認は【未確認】のまま。

## main の取り込み（親の依頼）

`git merge main`（74baaec、S127）。衝突は 用語集・参考文献・出典台帳・セッション索引・計画・manifest。両方の追加を残し（索引と計画は S125 → S127 の順）、参考文献の件数と欠番の行を数え直し、台帳は id で統合して注記に S127 の [330]〜[342] を足した。manifest は取り込み後に作り直した。`tests/test_deep_dive_shape.py` は main の構造（話題と件数の引数つき）のまま自動で入り、8 ページの存在の検査も生きている。
