# S106 `source-status`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s106-source-status` |
| worktree | `.git-worktree/s106-source-status` |
| Phase | 本編 第 4 波（所有者の判断の反映） |
| セッション文書 | `doc/sessions/S106-source-status/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の判断（2026-12-03）「一次情報の水準は取得状態を併記」を、`book/references.md` の全項に区分と確認日を付けて反映する。章の本文・演習・図解・notebook・「制約と出典」には触れない。

## 決めたこと

- 区分は `本文`・`一部`・`要旨`・`未取得`・`不明` の 5 つ。案の `記録` は該当 0 件なので置かない。
- 複数の記録が食い違う項はいちばん浅い区分にし、深く読んだ章を注に書く。記録が無い 4 件は `不明`。
- [30]〜[32] は台帳が「本文」でも、読んだのが目次・書誌と要旨なので `要旨`。[64]〜[66] は図表を見ていないので `一部`。
- 取得は 6 URL（食い違いを決める 5 + `不明` の 1）。[51] は取得しても `要旨`。

## やったこと

- `book/references.md`: 頭に取得状態の節（凡例・件数の表・読者への注意）、全項に〔区分、確認日〕。[85]・[86] の「URL の本文は未取得」を S106 の取得に合わせて直した。旧い番号の冒頭の「各出典本文または提供 API を取得した」を、アクセスの記録がある、に直した。
- `doc/research/sources-book.json`: 各項に `read_level`・`checked_on`（必要なら `read_level_detail`・`read_level_note`・`s106_fetch`）、凡例 `read_level_legend`、台帳に項が無かった [11]〜[13] の `existing_numbers_unrecorded`。既存の欄の値は変えていない（元の台帳と突き合わせて 0 件）。
- `tests/test_references_status.py`（7 件）と `tests/validation_groups.json` の core に 1 行。
- `doc/research/source-status-2026-12-03.md`（全項の表と食い違いの一覧）、`doc/sessions/S106-source-status/`、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/plan/book-handoff/open-points-index.md` に各 1 行。

## 検証

- 区分の件数: 本文 77・一部 6・要旨 102・未取得 4・不明 4、合計 193（番号 191 + 番号なし 2）。主軸の章が引く 23 件は 本文 2・要旨 17・未取得 4。
- `tests.test_references_status`: 7 件 OK。
- 試験の効き: [38] の区分を消す・件数の表を 1 ずらす・[38] を本文に・[53] を本文に、の 4 通りで、既存の検査（`validate_repository.py`・`test_repository_validation`・`test_book_shape`）は通り、新しい試験は落ちた。
- 外部への取得: 6 件（curl、各 1 回、間に 3 秒）。リポジトリや個人の情報は送っていない。
- CI の結果: run 46975095778（main aeda7a2、S103 まで）は 13 ジョブすべて成功（2026-12-03、親が `gh run view` で、run とジョブごとの状態の両方を確認）
- `validate_repository.py`: 0 errors。`check_docs.py`: 切れ 0 件（文書 445 件、相対リンク 1243 件）。`build_figures.py --check`: 差 0・エラー 0。`build_slides.py`: `references.md` はスライドに入らないので回していない。
- `scripts/validate_all.py`: `CORE: PASS=260 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0。
- 回していない: `mise run check` の全体、FMI・SSP・protocols・lang・browser の任意群（未実行）。
- セッション記録の `--check`・漏洩検査: 親が行う。

## 残したこと

- 章の「制約と出典」14 項を区分にそろえる（次の統合）。判断待ちは `doc/sessions/S106-source-status/解説書.md` の「次回」。
