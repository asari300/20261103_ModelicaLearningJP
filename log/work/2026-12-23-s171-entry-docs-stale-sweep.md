# S171 `entry-docs-stale-sweep`

| | |
| --- | --- |
| 日付 | 2026-12-23 |
| ブランチ | `feature/s171-entry-docs-stale-sweep` |
| worktree | `.git-worktree/s171-entry-docs-stale-sweep` |
| Phase | 文書の整合（章の外の入口） |
| セッション文書 | `doc/sessions/S171-entry-docs-stale-sweep/` |
| セッション記録 | 親が `log/sessions/` に置く |

## 依頼

章の外が 2026-12-16〜17 に増えたあと、入口と全体像の文書に残った古い数字・古い言い方・抜けを、実物を数えて直す。学習者の入口（`book/index.md`）に、道筋ごとに章の外へ降りる段を 1 表で示す。入口の数字を実物と突き合わせる試験を 1 本足す。触らないもの: `book/chapters/`、掘り下げ資料・付録の個別ページの本文、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`data/`、`src/` のコード、requirements、`mise.toml`、`log/sessions/`。

## 決めたこと

- 正しい数は自分で数えた（`ls`・`ci.yml` のジョブ名・`<section class="slide"`・`def test_`・`mise run site:build`）。数と方法は解説書の 3 節。
- 当時の記録（日付つきの報告・解説書・作業記録・監査・進捗表の各行・STATUS の表）は変えない。
- 依頼にあった「25 ページ・27 ページ・13 本」は、main の入口の文書には残っていなかった。`grep` に出るのは `log/work/` と `doc/audit/` の当時の記録だけだった。古かったのは CI のジョブ数（12・13）、ブラウザの試験数（7）、章の外の抜け、S050 で止まった「ここまでの作業」など。
- ユーザーと決めたことは無い（既定で進めた）。判断待ち 3 件は解説書の 8 節。

## やったこと

- 直した文書: `README.md`、`HANDOFF.md`、`FILES.md`、`doc/plan/rebuild.md`、`doc/reports/STATUS.md`（追記）、`doc/adr/0008-astro-site.md`（追記）、`src/marimo/README.md`、`book/index.md`（章の外の 4 つ＋道筋の表）、`book/deep-dive/README.md`、`site/README.md`、`site/src/layouts/Base.astro`（ナビ 2 つ）、`scripts/build_slides.py`（スライドの入口に「章の外」）と生成物 `slides/index.html`。前 → 後 → 根拠は解説書の 4 節（37 か所の差分）。
- 新規: `tests/test_entry_docs_counts.py`（`tests/validation_groups.json` の core に登録）、セッション文書、この記録。

## 検証

- 実行した（手元）: `tests/test_entry_docs_counts.py` 3 件 OK。直す前の main の文書に当てると、57 件の照合のうち 41 件が落ちる（数字の違い 3、文の欠け 38）。
- 実行した（手元）: `mise run site:check` 15 件 OK（`158 page(s) built`）。
- core・`check_docs.py`・`validate_repository.py`・`build_figures.py --check`・manifest: 下の「最終の検査」に書く。
- CI: S171 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 最終の検査

main は 9efa129 のまま動かず、取り込む差分は無かった。

- 実行した（手元）: core `validate_all.py` は PASS=1052 FAIL=0 SKIP=0（734 秒。足した試験 3 件を含む）。
- 実行した（手元）: `validate_repository.py` は 0 error。`check_docs.py` は S171 のスライド OK、リンクは文書 670 件・相対リンク 1772 件・切れ 0 件。`build_figures.py --check` は 44 モジュール・471 ファイル・差 0・エラー 0。
- 実行した（手元）: `scripts/build_slides.py`（36 章 489 枚、変わったのは `slides/index.html` だけ）、`mise run site:check`（158 ページ、15 件 OK）。
- 未実行: `marimo:check`・`marimo_browser_check.py`（marimo のノートは変えていない。README の文章だけ）、`lang`・`fmi`・`protocols`・`browser` の任意群（変更が無い）。
- manifest: `scripts/handoff.py build` → `verify` を最後のコミットに対して行った。
- 差分の漏洩検査: ログイン名・メール・`/home/` の検索は 0 件。`git log main..HEAD --format=%ae` は noreply だけ。

## 残したこと

- 判断待ち 3 件（解説書の 8 節）と、`CLAUDE.md` への提案（最終報告）。
- `ompython_example.py` の「omc 未導入のため未実行」（`FILES.md`・`HANDOFF.md`）は手元の omc の有無と食い違う可能性があり、実行して確かめるまで直していない【未確認】。
