# S042 `book-open-points`

| | |
| --- | --- |
| 日付 | 2026-11-19 |
| ブランチ | `feature/s042-book-open-points` |
| worktree | `.git-worktree/s042-book-open-points` |
| Phase | 保守 |
| セッション文書 | `doc/sessions/S042-book-open-points/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が追加する） |

## 依頼

今朝の推敲（S030・S039）でワーカーが「書き手に確かめたい点」として本文を変えずに残した箇所のうち、リポジトリのコード・データ・過去のセッション文書から事実を確かめられるものだけを直す。確かめられないもの、書き手の意図や好みで決まるものは直さず残す。共有ファイルと検査も受け持ち、1 セッションを通しで締める。main へのマージと push、`log/sessions/` は親。

## 決めたこと

- 直す文ごとに根拠（`path:line` か実行した出力）を解説書の表に書く。見出しの文言は変えない。足すのは述語・主語の最小限。
- 演習 13（問い「二つ」と解答 3 項目）は、章 13 に比較基準を決める記述が無いので、どちらも直さず残した。
- ヒント（候補 8）は、答えの根拠となる節が本文にはっきりある 20・23・24・25 章だけ「〜の節に戻る」にした。21・22 章は定型文が問いに合うので直さず、ほかは内容の追加になるので残した。
- `log/sessions/`・`log/local/`・`.claude/settings.json`・git の設定は触っていない。

## やったこと

- 本文: `book/chapters/` の 12・15・20・21・23・24・25・32・33 章（9 章、各 1 か所）。
- 演習: `book/exercises/24-ssp.md`、`book/exercises/33-validation.md`（章 33 の同じ文も）。
- `README.md` 29 行、`doc/adr/0004-precice-openfoam-esi.md` 18 行。
- `slides/chapters/` は `build_slides.py` が 9 章分を再生成（手では直していない）。
- 本文のコマンド 5 本を実行して数値を照合（解説書の表）。
- セッション文書 `doc/sessions/S042-book-open-points/`、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`README.md` に S042 の行。

## 検証

- 実行した（Python だけで動く合成の例。実 FMU・実 CFD・実機ではない）: `basics.py`（251 行、最大誤差 0.00370976 V、本文 05 章は約 0.00371 V）、`test_controls_extended.py`（5 件 OK、28 章は 5 件）、`modbus_loopback.py`（`loopback FC03 register 0: 21.5 °C`、29 章と同じ）、`tests.test_adapter_acceptance`（3 件 OK、272.15 K の照合）、`parameter_sweep.py`（4 行、3 行 ok、負の抵抗は error、22 章どおり）。食い違い 0 件。
- `build_slides.py`: 36 章 384 枚（枚数は変わらず、差分は 9 章分のみ）。
- `build_catalog.py build`: 実行した（`catalog/` の差分なし）。
- `validate_repository.py`: 0 errors。
- `mise run check`: CORE PASS=113 FAIL=0 SKIP=0 EXPECTED_FAIL=0。`mise run lang:test` は `src/{Julia,Zig,Go,Elixir,Gleam}` を触っていないので回していない。
- `check_docs.py`: 全デッキ OK、文書 176 件・相対リンク 475 件のうち切れ 0 件（デッキ 43 件 OK）。Playwright の `render_slides.py` は回していない（スライドは雛形どおりの構造）。
- ステージした差分の漏洩検査（finish-session の `LEAK`）: 2 回のコミットとも 0 件。セッション記録の `--check` は `log/sessions/` を親が扱うので、この作業では回していない。

## 残したこと

- 演習 13 の問いと解答のずれ、「契約」の語、演習 36 の体言止め、用語集の太字、README 9 行の敬体、07 章 4 行、REQUIREMENTS.md の LICENSE、STATUS の「優先する残作業」（書き手の判断、解説書の「次回」）。
- 21・22 章以外の演習のヒント（内容の追加になる）。
- S041 の CI（S043・S045 で追記。親が確認）: run 44454478529（main 1e4561d）は 11 ジョブ成功、`openfoam` だけ failure（遅い Ubuntu のミラーで取得が 3 回とも時間切れ。S043 が直す）。`precice` は成功した。
- S042 の CI（S044・S045 で追記。親が確認）: run 44457222808（main e89f091、S042・S043）は 2 回の試行とも 11 ジョブ成功、`precice-openfoam` が ESI のスクリプトの取得で HTML を受け取り failure（S044）。S042 の変更を含む run 44458511976（main 222c1d4、S044 のマージ）は 1 回目の試行で 12 ジョブすべて成功。
