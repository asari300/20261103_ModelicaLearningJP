# S101 `marimo-render-check`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s101-marimo-render-check` |
| worktree | `.git-worktree/s101-marimo-render-check` |
| Phase | 本編 第 4 波の後（S053 の判断待ちの実地確認） |
| セッション文書 | `doc/sessions/S101-marimo-render-check/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

36 本の marimo の notebook を、実際に描画して目で見る。書き出して全体を撮る、`marimo run` で `.mo` を実行する 4 本（05・08・09・10 章）と `# no-mo:` の 6 本を操作して撮る、omc が開いただけで動かないことの確認、README の開き方の確認、書き出した HTML の外部要求の記録。明らかな不具合だけを `src/marimo/`（ch02 以外）で最小に直す。本文・演習・図解・ch02 は直さない。S100（図解の目視）・S102（02 章）が別の worktree で動いている。

## 決めたこと

- 撮影は幅 1280 の Chromium（Playwright 1.64.1）で、`#App` を 1700 px ずつ送って撮った。2 枚を横に並べた画像で開いて見た。
- omc の呼び出しは、PATH の先頭に「呼び出しを記録して本物を呼ぶ」代役のスクリプトを置いて数えた（`MODELICALEARNING_STRICT_OMC` なし）。対照に STRICT で 05 章を書き出すと呼び出しが 1 回記録される。
- DOM の自動検査（生の `**`・`` ` ``・`###`・`{...}`、壊れた画像、iframe の中身）は、コードのエディタ部分を除いて行った。
- 不具合の直しは、字下げに頼らない書き方（`"\n".join`）に統一する最小の形にした。試験は `tests/marimo_strict.py` に足した（ゆるめていない・skip なし）。
- 表の行の字下げ（ch16・17・22・25・26・30・31 など）は描画に影響しないので直さなかった。
- ユーザーの判断が要る事項は質問せず、解説書の「次回」に 1 件 1 行で貯めた。

## やったこと

- 書き出し 36 本（`marimo export html`、スクラッチの `s101/`）、撮影、DOM の検査、`marimo run` の操作 10 本、`marimo edit` 1 本、リンクの 404 の確認 1 本（05 章）。
- 直したもの: `src/marimo/ch03_declaration_equation_count.py`、`ch04_connection_equations.py`、`ch20_fmu_anatomy.py`、`tests/marimo_strict.py`（`MarkdownIndentTest`）、`.gitignore`（`__marimo__/`）、`src/marimo/README.md`（開き方と確かめたこと）。
- 文書: `doc/sessions/S101-marimo-render-check/`、索引・計画の 1 行ずつ、この作業記録。
- 書き出した HTML とスクリーンショットはコミットしていない。

## 検証

- 書き出し: 36 本、終了コード 0（1 本 1.7〜4.2 秒）。例外・トレースバック・壊れた画像 0。
- 画像を開いて見た: 32 枚（24 本は 1 枚以上）。開いていない 12 本は 07・11・13・15・18・23・24・28・32・33・34・35 章（DOM の検査だけ）。
- 描画の DOM の検査: 直した後の 36 本で、生の `**`・`` ` ``・`###`・`{...}`・壊れた画像・エラーの要素はいずれも 0 件。直す前の画像で ch03・ch04 の不具合を目視で確認（`before` 画像）。
- omc の呼び出し: 36 本の書き出しで 2 回（02・19 章の `omc --version`）。STRICT の対照で 05 章を書き出すと 1 回。`marimo run` で開いただけの 05・08・09・10 章は 0 回。
- 対話（`marimo run`、127.0.0.1、起動した PID だけを止めた）: 05・08・09・10 章のボタンで 1・2・1・1 回 omc が動き、表示は CI の記録と一致（05: 2.72e-06 V、08: 1.19e-05 m・0.000358 K、09: 14.6235 kg/s、10: 127 回）。12・16・21・25・29・35 章は表示が変わった。止め忘れたプロセスは 0（`ps` で確認）。
- 書き出した HTML の外部要求: 1 ファイル 252 件のうち 251 件が `cdn.jsdelivr.net`、他のホスト 0。
- `marimo run` の相対リンク: 05 章で 7 本とも 404。
- `python3 -m unittest tests.test_marimo_notebooks`（`.venv`、core）: 14 件 OK。
- `sh scripts/marimo_check.sh`: `marimo check` 36 本、各 notebook の実行 36 本が `ran`、`tests.marimo_strict` 3 件 OK（`MarkdownIndentTest` を足して 2 → 3）、終了コード 0。直す前の 3 本で `MarkdownIndentTest` は落ちる（`ch03_declaration_equation_count.py: ### SpringMass`）ことを確認。
- STRICT（手元の omc 1.27.2、実行した）: 05・08・09・10 章の `python src/marimo/chNN_*.py` が終了コード 0。
- 以下の最終の検査は締めの節に数字を書く。
- 実行していない: `mise run check` の全体、`lang:test`、cargo、実 FMU、omc が無い機械の「未実行」の描画、`marimo edit` のスライドのレイアウト。

## 検査の結果（締め）

- `validate_repository.py`: 0 errors。
- `check_docs.py`: 文書 435 件・相対リンク 1223 件・切れ 0 件。
- `validate_all.py`（core）: `PASS=252 FAIL=0 SKIP=0`、終了コード 0（締めの直前の実行）。
- `build_figures.py --check`: 差分 0。
- manifest: `chore: regenerate transfer manifest (S101)` で作り直し、`verify` を通した。
- CI の結果: run 46969711690（main e584a1b、S100 まで）は 13 ジョブすべて成功（2026-12-03、親が `gh run view` で、run とジョブごとの状態の両方を確認）

## 残したこと

- 判断待ち（解説書の「次回」と同じ。1 件 1 行）: `marimo run` の相対リンクの 404、書き出した HTML のコミット・オフライン化、目視していない 12 本、02・03・04・06・07 章で図が 2 回出る、omc が無い機械の「未実行」の描画。
- 12 章のノートの丸め前の差 0.073 は、本文・演習の 0.072 と食い違うまま（S099 の「残したこと」と同じ。今回の描画でも 0.073 が見えた）。直していない。
- ch02 で見つけた不具合は無い。
