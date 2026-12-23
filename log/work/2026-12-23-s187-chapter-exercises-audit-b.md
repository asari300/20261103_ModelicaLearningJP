# S187 `chapter-exercises-audit-b`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s187-chapter-exercises-audit-b` |
| worktree | `.git-worktree/s187-chapter-exercises-audit-b` |
| Phase | P2 |
| セッション文書 | `doc/sessions/S187-chapter-exercises-audit-b/` |
| セッション記録 | 親が記入（`log/sessions/`） |

## 依頼

13〜24 章の演習 12 本を、書き手とは別の読み手として解答を見る前に解き直し、章・CSV・コード・XML・仕様と突き合わせる。確認できた誤りを最小限に直し、回帰試験と監査報告を足す。章の本文は直さない。

## 決めたこと

- 数字は S173・S174 の型（`tests/opt_ex_common.py`）で、解答の有効な数字を再計算に当て、逆向きにも見る。ユーザーと決めたことではなく、ブリーフの既定。
- SSP の拒否は、模造 FMU の合成 fixture で再現する。実 FMU の代用にしない。
- 「版」は「バージョン」に替えない（指定）。

## やったこと

- `book/exercises/{15,16,17,18,19,20,21,23,24}-*.md` の 11 か所を直した（`doc/audit/2026-12-23-chapter-exercises-b.md` の 1〜10）。13・14・22 章は誤りなし。
- `tests/test_chapter_exercises_b.py` を足し、`tests/validation_groups.json` の core に登録した。
- 監査報告 `doc/audit/2026-12-23-chapter-exercises-b.md`、yomiyasu の記録 `doc/yomiyasu/2026-12-23-S187-chapter-exercises-audit-b.md`、セッション文書。索引（`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md`）に各 1 行。

## 検証

- `tests/test_chapter_exercises_b.py`: 5 件 OK（0.06 秒）。直す前の演習で 2 件失敗、変異 4 件で失敗。
- `cargo test --manifest-path src/Rust/fmi-feedthrough/Cargo.toml --locked --offline -j 2`: 7 件成功、1 件 ignore（実 FMU）、3.7 秒。
- 照合: 解答の有効な数字 164 個（外に 5 個）、再計算した値 198 個、FACT 21 件、CHECKS 48 問。数字の誤り 0 件。
- 全体の検査（`validate_all.py`・`check_docs.py`・`validate_repository.py`・`build_figures.py --check`・`build_slides.py`・`build_catalog.py build`・site）は、締めの節に結果を記す。
- CI: S187 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 章の本文の指摘 5 件（C1〜C5）は直していない。
- `fig_catalog_matrix.T_RUN`（`src/`）は触っていない。
- 未実行: 実 FMU の Rust 試験、FMPy の実行、preCICE。omc の実行は無い。
