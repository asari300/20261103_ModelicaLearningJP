# S138 `optimization-deep-dive-l2-a`

| | |
| --- | --- |
| 日付 | 2026-12-17（着手は 2026-12-16） |
| ブランチ | `feature/s138-optimization-deep-dive-l2-a` |
| worktree | `.git-worktree/s138-optimization-deep-dive-l2-a` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S138-optimization-deep-dive-l2-a/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

最適化の掘り下げ資料で、(A) L1-1 と L1-2 の誤りを直す、(B) L2-1（最小二乗の QR・特異値分解）と L2-2（KKT・SQP・内点法）を足す。標準ライブラリだけの Python、字数 2500〜4000、出典は [520]〜[539]。途中で利用上限で止まり、2026-12-17 に再開した。

## 決めたこと

- 結果は `data/optimization-l2/`（指示は `data/optimization/`）。`build_figures.py --check` が、モジュールの `data/<TOPIC>/` の余分なファイルを古いとみなすため、別の TOPIC `optimization-l2` にした。
- A1 の原因は、手引きと v1.27.2 のソースの説明文が「併用できない」と書く一方、実行体の読み込み（v1.27.2 と v1.22.0 のソース、`curl` で確認）は両方を受け付けること。読み違いでも版の差でもない。本文は「併用でき、ファイルが勝つ」とし、頼らないよう添えた。
- A2: 「very short preliminary」は 1.27 では Optimica の節の注記。旧 [331]・[332] は archive 済み（最後の push 2019-06-17）なので L1-2・L1-4・L1-5・L1-9 は [500]・[501] に差し替え、references.md の旧い行に注を付けた。
- ランク落ちの正規方程式と QR の生の値は、丸めで決まるので CSV に入れない。
- 範囲外の小さな変更: L1-3・L1-5・L1-7・L1-9・L1-10・L3-4 の「もっと深く」の行、L1-5・L1-9 の [332] → [501]。

## やったこと

- コード: `src/Python/optimization/lsq.py`・`kkt.py`、`src/Python/figures/fig_optimization_l2.py`（約 7 秒）、`data/optimization-l2/`（CSV 12・SVG 3・README）。
- 試験: `tests/test_optimization_experiments_l2.py` 23 件（core に登録）、`tests/test_deep_dive_shape.py` のページ一覧。
- ページ: L2-1（3989 字）、L2-2（3985 字）、入口 `index.md`。訂正した L1-1 3917（上限 3919）・L1-2 3962（上限 3966）・L1-4 4142（上限 4144）。
- 文書: `book/glossary.md`（5 項）、`book/references.md`・`doc/research/sources-book.json`（[520]〜[533] の 14 件。本文 2、要旨 12。件数の表は main の 本文 178・要旨 118・合計 317 から 180・130・331、番号のある出典 315 → 329）、セッション文書、索引、計画。[534]〜[539] は使わず、欠番の行は [506]〜[519]・[534] 以降とした。
- 変えていない: `book/chapters/`、`site/`、`.github/`、`catalog/`、`CLAUDE.md`、`mise.toml`、`book/deep-dive/solvers/`、既存の `data/` のファイル。

## 検証

実行した（手元）: 新しい試験 23 件 OK（12.4 秒）、`test_references_status` 7 件 OK、`test_deep_dive_shape` 11 件 OK。締めの検査（main b906bdb を取り込んだ後、CPU idle 99%）:

- core `validate_all.py`: PASS=589 FAIL=0 SKIP=0
- `check_docs`: スライド全件 OK、文書 558 件・相対リンク 1481 件・切れ 0 件
- `validate_repository.py`: 0 件の誤り
- `build_figures.py --check`: 31 モジュール 291 ファイル、差 0・誤り 0
- `build_slides.py`: 36 章 489 スライド（生成物に差なし）
- `mise run site:check`: 14 件 OK（12.0 秒、ビルドの確認のみ）
- 漏洩検査: ステージした差分で `/home/`・ログイン名・メール・トークンの一致 0 件。`git log main..HEAD` の作者メールは noreply のみ

未実行: `bound_relax_factor` を切った omc の実行、Ipopt 12 回と自作 69 回の差の切り分け、次数 10 以上、GitHub Actions。

## 残したこと

- 所有者の判断待ちは `doc/sessions/S138-optimization-deep-dive-l2-a/解説書.md` の「次回」に 1 件 1 行。
- CI: S138 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
