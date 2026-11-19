# S030 `yomiyasu-book`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s030-yomiyasu-book` |
| worktree | `.git-worktree/s030-yomiyasu-book` |
| Phase | 運用（教材本文の文章） |
| セッション文書 | `doc/sessions/S030-yomiyasu-book/` |
| セッション記録 | （親が `log/sessions/` にコミットする） |

## 依頼

ユーザーの 2026-11-19 の指示: 作業はサブエージェント Sonnet / high で並列に進める、yomiyasu で日本語をリファクタリングする、ponytail-audit で監査する、サブエージェントは 8 体まで許可する。2026-11-08 夜の「yomiyasu の推敲はしない」「並行作業は発生させない」は、この指示で覆った。S030 は推敲を担当する（監査は S031）。

## 決めたこと

- 7 人のワーカー（A〜G、Sonnet / high）を、重ならない持ち分で並列に走らせた。統合役が全差分を読み、戻した直しは 0 件。
- 推敲は必要最小限。迷う箇所は直さず、書き手への確認（12 点）として解説書の「次回」に残した。
- 事実の直し（推敲ではない）は実物で確かめて最小限で直した。確かめられなかったものは無い。
- コードブロックの前後の空行は、`build_slides.py` の出力が同一であることを確かめてから採用した。
- CLAUDE.md の 6 節を並列可に、2 節の表に `doc/yomiyasu/` の行を足した。「全体監査は Opus / medium」の行は変えない。

## やったこと

- 推敲: `book/chapters` 14 章、`book/exercises` 9 演習、README.md、HANDOFF.md、`book/index.md`。記録は `doc/yomiyasu/2026-11-19-S030-{A..G}.md`（7 本）と `doc/yomiyasu/README.md`。
- 事実の直し: README.md（「推敲は行わない」、「S012 は作業中」、見出しの範囲、2026-11-19 の行）、`book/chapters/08-basic-models.md`（30 行目）、`book/chapters/34-ip-cases.md`（演習の文）。
- 空行: `book/chapters` のコードブロック（mermaid を含む）の前後。
- 運用: CLAUDE.md、`doc/plan/rebuild.md`（0 節、S029 を完了に、S030 の行）、`doc/sessions/README.md`（S027〜S029 を完了に、S030 の行）。
- 生成: `slides/`（推敲した 14 章の HTML）。
- 新規: セッション文書、この記録。

## 検証

数字で書く。

- `mise run check`: core PASS=90 FAIL=0 SKIP=0（FMI・SSP・protocols・lang・browser は任意群で今回は走らせていない。教材本文とドキュメントだけを変えた）。伏せ字のフックの試験と `validate_repository.py` も通った。
- `validate_repository.py`: 0 validation error(s)。
- `build_slides.py`: 36 章 384 枚。空行を足す前後で `slides/` の差分 0（`diff -r` で同一）。推敲の差分だけが `slides/chapters/` に反映された（14 章 + 08・34 章）。
- `build_catalog.py build`: 差分なし。
- `check_docs.py`: デッキ 31 件 OK / 相対リンク 365 件中の切れ 0 件（文書 137 件）。
- 推敲の件数: 章 14 ファイル（各 1〜2 行）、演習 9 ファイル（15・20〜25 が各 1 行、34 が 2 行、36 が 6 行）、README 2 行・HANDOFF 2 行・`book/index.md` 3 行。統合役が戻した直し 0 件。
- 事実の直しの根拠: `.github/workflows/ci.yml` の `openmodelica` ジョブ（S012）、`doc/plan/rebuild.md` の S012 の行（run 42459071712）、`book/exercises/34-ip-cases.md` の 3 行目。
- 通っていない・未確認: `render_slides.py`（Playwright）は走らせていない（`doc/sessions/S030-yomiyasu-book/slides.html` は S029 までと同じ部品だけを使う）。書き手に確かめたい点 12 件は未解決のまま解説書に残した。
- セッション記録の `--check`: 親が `log/sessions/` にコピーするときに行う。
- ステージした差分の漏洩検査（ログイン名・メール・トークン・`/home/`）: 推敲のコミットも含めて 0 件。
- CI（親、2026-11-19）: run 44449999172（main 2826227、S030）は 10 ジョブ成功、`openfoam` と `precice` がインストールの step で 17〜18 分止まり、親が取り消した（結論 cancelled。この版の ci.yml には timeout が無かった）。run 44451724135（main ca46385、S031〜S037）は 11 ジョブ成功（`openfoam`・`precice-openfoam`・`openmodelica`・`buildings` を含む）、`precice` だけが「libprecice 3.4.1 を入れる」の `apt-get install`（依存約 120 個の取得。Ubuntu のミラーからの取得が途中で止まった）で `timeout-minutes: 10` に達して cancelled、全体の結論は cancelled。同じ deb を入れる `precice-openfoam` は 77 秒で通った（詳しくは `log/review/2026-11-19-s040-review.md`）。

## 残したこと

- 書き手に確かめたい点 12 件（解説書の「次回」の表）。
- マージ後の CI の run ID は上に書いた（S030 は 44449999172、S031〜S037 は 44451724135。全ジョブ成功の run はまだ無い）。
- S031（監査）は別ブランチ。
