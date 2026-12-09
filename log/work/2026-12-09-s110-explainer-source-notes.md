# S110 `explainer-source-notes`

| | |
| --- | --- |
| 日付 | 2026-12-09 |
| ブランチ | `feature/s110-explainer-source-notes` |
| worktree | `.git-worktree/s110-explainer-source-notes` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S110-explainer-source-notes/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

5・8・33 章の図解に残っていた、出典の読み方を「要約モデル経由」と書いた古い記述を、S106・S109 で取り直した `book/references.md` の区分と `doc/research/sources-book.json` の `read_level` に合わせて直す。3 枚以外にも同じ記述があれば同じ基準で直す。

## 決めたこと

- 参照する出典番号ごとに、一覧の区分をそのまま写す。本文を読んだように書かない（既定）。
- 8 章の「エネルギーの式」は [48] に載っていない（取得の記録に明記）ので、本文が運動方程式から導いたものと書く（既定）。
- 章本文・ノートの「要約モデル経由」29 行は、引く番号の区分が `要旨` のままなので直さない。`references.md` 60 行目の古い 4 通りの言い方は、一覧の 5 区分への案内に直す（既定）。

## やったこと

- `book/figures/explainers/ch05-euler-stability.src.html`・`ch08-spring-heat-balance.src.html`・`ch33-identification.src.html` の各 1 行（「結果の区分」の表）。`mise run explainers:build` で `.html` を作り直した（差が出たのはこの 3 枚だけ）。
- `book/references.md` 60 行目の 1 文。
- `doc/sessions/S110-explainer-source-notes/`、`doc/sessions/README.md`・`doc/plan/rebuild.md` に各 1 行。

## 検証

- `grep -rn "要約モデル" book/ src/marimo/ doc/sessions/README.md`: 36 行 → 29 行（残りは章の `要旨` の項）。章の各行の番号を一覧の区分と突き合わせ、食い違い 0 件。
- `mise run explainers:build`: 36 枚を再生成、差は 3 枚。`mise run explainers:check`: 36 件「no problems」、コミット済み HTML とのバイト照合の差 0 件（終了コード 0）。
- 章本文は変えていないので `inventory.py` の字数は増えない（未実行）。
- `.venv/bin/python scripts/validate_all.py`（core）: PASS=298 FAIL=0 SKIP=0 EXPECTED_FAIL=0。
- `.venv/bin/python scripts/build_slides.py`: 36 章 / 489 枚、`slides/` に差なし。
- `.venv/bin/python scripts/validate_repository.py`・`check_docs.py`: 最後の実行の結果は下の「最終」の行。
- CI: S110 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`・漏洩検査: 親が行う。

最終: `validate_repository.py` 0 errors、`check_docs.py` 切れ 0 件（リンク 1304 件）。`mise run explainers:check` 終了コード 0。

## 残したこと

- 5・8 章の [51]（式と方程式の定義がページに無い）は S109 から引き継ぎで、触っていない（図解は [51] を引いていない）。
- `要旨` のままの出典（12・13・16 章など）の取り直しは所有者の判断。
- 図解の `.excalidraw` と SVG は変えていない。
