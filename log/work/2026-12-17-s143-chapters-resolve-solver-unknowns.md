# S143 `chapters-resolve-solver-unknowns`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s143-chapters-resolve-solver-unknowns` |
| worktree | `.git-worktree/s143-chapters-resolve-solver-unknowns` |
| Phase | 本編の掘り下げ資料（ソルバー）の結果を章へ戻す |
| セッション文書 | `doc/sessions/S143-chapters-resolve-solver-unknowns/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

ソルバーの掘り下げ資料（S131・S135・S141）で解けた、21・27・32 章の【未確認】3 件を本文に反映する。このセッションに限り、3 章の指定の箇所だけを変えてよい。字数の規則が最優先。

## 決めたこと

- 21 章: 許容誤差は書き出し時の 1e-6、`relative_tolerance` で変わらなかった。T の `nominal` は【未確認】のまま。
- 27 章: CI の Decay は BDF と推定。CI の実行の方法の表示は見ていないことを書いた。
- 32 章: 1.27.2 の CS の FMU は入力の変化で CVODE を初期化し直さない。書き換えの実験で 0.01272 K → 0.0005831 K。不具合とは断定せず、最新版は【未確認】。
- リンクは 27 章だけ（約 50 字かかるため。21 章は上限まで 2 字、32 章は上限超過）。`site/src/plugins/book-links.mjs` は `book/deep-dive/*.md` へのリンクを `deep-dive/...` に書き換えるので、27 章のリンクはサイトで切れない。
- 新しい文のぶんは、同じ章の言い回しの短縮で相殺した（`doc/yomiyasu/2026-12-17-S143-chapters-unknowns.md`）。

## やったこと

- 章: `book/chapters/21-fmu-export.md`、`27-rumoca.md`、`32-integration.md`。字数（`inventory.py`）は 21 章 3998 → 3998（上限 4000）、27 章 3244 → 3424（上限 3500）、32 章 5652 → 5652（上限 5000 は超過済みで、増やさず）。
- 波及: `book/exercises/21-fmu-export.md`・`27-rumoca.md` の解答、`book/figures/explainers/ch27-rumoca-decay.src.html` と再生成した `.html`、`src/marimo/ch21_fmu_export_solver.py`・`ch27_rumoca_decay.py`、`slides/chapters/21・27・32`（`build_slides.py`、489 枚のまま）、掘り下げ `l3-4-rumoca-solvers.md`・`l3-9-borrowing-solvers.md` の「章は直していない」。
- 文書: セッション文書、yomiyasu の記録と索引、セッション索引、計画。
- 変えていない: 上の 3 章以外の `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`site/`、`data/`、`mise.toml`、`book/references.md`・出典台帳（新しい出典なし）。

## 検証

実行した（手元、CPU idle 90% 以上、RAM available 4.4 GB 以上）:

- core `validate_all.py`: PASS=632 FAIL=0 SKIP=0
- `check_docs.py`: スライド全件 OK、リンク 文書 571 件 / 相対リンク 1506 件 / 切れ 0 件
- `validate_repository.py`: 0 件の誤り
- `build_figures.py --check`: 34 モジュール 320 ファイル、差 0・誤り 0
- `build_slides.py`: 36 章 489 スライド（章 21・27・32 の 3 枚だけ変化）
- `build_catalog.py build`: `catalog/` に差なし
- `mise run site:check`: 14 件 OK。27 章のリンクは `/deep-dive/solvers/l3-4-rumoca-solvers/` に書き換わり、リンク切れ 0
- `mise run marimo:check`: 3 件 OK（ch21・ch27 のノートを含む）
- `inventory.py`: 21 章 3998、27 章 3424、32 章 5652
- yomiyasu_lint: 新しい文で候補 1 件（warn）。直した

未実行: `explainers:check`（Chromium が要る。`explainers:build` に相当する `render.mjs` の再生成は実行）、`validate_all.py` の任意群、GitHub Actions。

## 残したこと

- 解説書の「次回」に判断待ち 3 件（既定つき）。
- CI: S143 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
