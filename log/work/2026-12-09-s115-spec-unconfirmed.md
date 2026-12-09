# S115 `spec-unconfirmed`

| | |
| --- | --- |
| 日付 | 2026-12-09 |
| ブランチ | `feature/s115-spec-unconfirmed` |
| worktree | `.git-worktree/s115-spec-unconfirmed` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S115-spec-unconfirmed/` |
| セッション記録 | 親が `log/sessions/` に入れる |

## 依頼

S113 が取得した Modelica 言語仕様 3.6 の 8 章（[181]）などの本文で、02〜07 章と演習に残る【未確認】のうち、仕様の本文に答えがあるものを解く。確定していたのは 03 章の `fixed` の既定（8.6）。

## 決めたこと

- 解くのは仕様の本文に答えがあるものだけ。ツール・CI の記録・環境の事情は触らず一覧にする。
- 字数の上限は変えない。置き換えは同じ長さ以下にし、章には番号と一言だけ置く。
- 新しい出典は [307]（Annotations）と [308]（Scoping, Name Lookup, and Flattening）。既存の番号は振り直さない。
- 判断は「次回」に貯めた（3 件）。

## やったこと

- 03 章: `fixed` の既定（8.6、[181]）と注釈（18.4・18.8、[307]）の【未確認】を事実に直した。
- 06 章: `inner`・`outer`（5.4、[308]）の【未確認】の行を規則の 1 行に置き換えた。
- `book/figures/explainers/ch06-package-design.src.html`（「結果の区分」の表の【未確認】の行）と `.html`（`explainers:build`）、`book/glossary.md` の `fixed` の項を同じ結論にそろえた。
- `book/references.md`・`doc/research/sources-book.json`: [307]・[308] を追加、[181] に再読の記録、件数の表（本文 97 → 99、合計 197 → 199）。
- `doc/research/claim-verification-2026-12-09.md` に 6 節を追記（解いたものと解かなかったものの一覧）。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md` の 1 行。

## 検証

- 取得: 4 ページ（equations・annotations・scoping-name-lookup-and-flattening・class-predefined-types-and-declarations。`curl`）。すべて 200。
- 字数（`inventory.py`、前 → 後）: 03 章 3999 → 3998（上限 4000）、06 章 3498 → 3495（上限 3500）。04 章 3998 のまま。【未確認】の数は 03 章 3 → 0、06 章 1 → 0。
- `tests.test_references_status`・`tests.test_book_shape` 16 件 OK。
- `build_slides.py`: 36 章、489 枚。`validate_all.py`（core）PASS=321 FAIL=0 SKIP=0。`validate_repository.py` 0 件。`check_docs.py` 文書 482 件・相対リンク 1324 件・切れ 0 件、スライド OK。
- 実行しなかったもの: `explainers:check`（npm ci と Chromium が要る。`build` は実行し、06 章の `.html` の差分は表の 2 行だけ）、`lang:test`・`fmi:test`・`mise run check` の全体、`mise install --locked`（lock の都合で失敗。`mise run setup` は成功）。
- 外部への取得に利用者の名前・メール・プロジェクト名を含めていない。
- CI の run: s115 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
