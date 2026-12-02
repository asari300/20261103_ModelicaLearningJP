# S053 `marimo-skeleton`

| | |
| --- | --- |
| 日付 | 2026-12-02 |
| ブランチ | `feature/s053-marimo-skeleton` |
| worktree | `.git-worktree/s053-marimo-skeleton` |
| Phase | 本編の道具 |
| セッション文書 | `doc/sessions/S053-marimo-skeleton/` |
| セッション記録 | 親が `log/sessions/` に写す（ワーカーは触らない） |

## 依頼

- 親からの依頼（ユーザーの指示 2026-12-02）: 小さな章ごとに、スライド・解説・`.mo` の実行スクリプトをまとめた marimo の `.py` を `src/marimo/` に置く。骨格を決め、09 章・10 章で 2 本を作る。解説図は図解スキルを活用。試験は可能な限り GitHub Actions。
- 厳守: ローカル実行は CPU 使用率 60% 以下のときだけ（`top -bn1 | sed -n 3p`、idle 40% 未満なら 60 秒待つ、最大 15 回）。ユーザーの判断が要る事項は貯める。

## 決めたこと

- ノートブックは `src/marimo/chNN_<slug>.py`、共有部品は `_common.py` 1 つ（定数の差し替え、一時フォルダでの再計算、omc の実行）。
- スライドは 1 セル 1 枚。marimo の Slides レイアウトの JSON は書式が文書に無いので手書きしない。
- omc は `mo.ui.run_button` を押したときだけ。CI の `openmodelica` ジョブは環境変数 `MODELICALEARNING_STRICT_OMC=1` で、ボタンなしに同じセルを動かし、値が合わなければ例外にする。
- 依存は `requirements-marimo.txt`（== 固定、推移的依存 23 本つき）、別の `.venv-marimo`。`marimo check` はディレクトリではなく `ch*.py` を渡す（`_common.py` で落ちるため）。
- 図解 HTML は手で書いた（Node のレンダラは使わない）。新しい数値は作っていない。

## やったこと

- 新規: `src/marimo/{_common.py,ch09_pipe_flow.py,ch10_room_control.py,README.md}`、`book/figures/explainers/{ch09-pipe-flow,ch10-room-control}.html`、`requirements-marimo.txt`、`scripts/marimo_check.sh`、`tests/test_marimo_notebooks.py`、セッション文書、この記録。
- 変更: `.github/workflows/ci.yml`（`marimo` ジョブ、`openmodelica` の最後に 1 step）、`mise.toml`（`marimo:check`）、`tests/validation_groups.json`、`THIRD_PARTY_NOTICES.md`、`scripts/validate_repository.py`（`.venv-marimo` を除外）、CLAUDE.md・README.md・`doc/plan/rebuild.md` のジョブ数 12→13、`doc/plan/book.md`・`book-chapter-template.md`・`book-handoff/_TEMPLATE.md`、09・10 章の演習の節に 1 行、`slides/chapters/09・10`（再生成）。

## 検証

数字で書く。区分: 実行した（手元）／CI で実行／記録済みの値を表示／未実行。

- marimo: 0.26.0（PyPI の JSON で確認、確認日 2026-12-02）。Python 3.12.14 の `.venv-marimo`（uv で作成）。
- 実行した（手元）`marimo check src/marimo/ch*.py`: 終了コード 0。ディレクトリを渡すと `_common.py` で終了コード 1。
- 実行した（手元）2 本をスクリプトとして各 1 回（omc を動かさない）: 2 本とも終了コード 0、各約 2.4 秒。例外を出すセルがあればスクリプトが例外で終わることは、わざと落とした 1 セルで確認した。
- 実行した（手元の omc 1.27.2）`MODELICALEARNING_STRICT_OMC=1` で 2 本を各 1 回: 09 章 FluidCircuit 14.6235 kg/s（Python 14.6223 との差 0.008%、基準 0.1%）、10 章 RoomControl 切替 127 回（Python も 127 回）、10000 s 以降 292.650〜293.650 K。教材の数値の根拠にはしない。
- 実行した（手元）`python -m unittest tests.test_marimo_notebooks tests.test_ci_workflow tests.test_book_shape tests.test_book_commands tests.test_book_figures`: 51 件合格。うち新しい試験 11 件。
- `build_slides.py`: 36 章 / 389 枚（09・10 章の HTML だけが変わる）。`build_catalog.py build`: 変更なし。`validate_repository.py`: 0 errors。`check_docs.py`: 切れ 0（文書 237 件・相対リンク 630 件）。`scripts/marimo_check.sh` も手元で 1 回通した（2 本とも終了コード 0）。
- 図解 HTML 2 枚: 埋め込み SVG 各 3 枚が XML として整っていること、`check_docs.py` の外部 URL 検査が通ることを確認。ブラウザでの見え方は未確認（手元でブラウザを動かしていない）。
- 未実行（CPU）: `mise run check` の全体、`browser:test`、`marimo export html`。CI の `marimo` ジョブと `openmodelica` の追加 step は未実行（マージ後に親が確認）。
- S052 の CI: run 46841525415（main 2bb2f40）、結果は12 ジョブすべて成功（2026-12-02、親が `gh run view` で確認）。

## 残したこと

- 判断待ち 6 件は解説書の「次回」。
- 次の章（P3 以降）は、型をなぞってノートブックと図解を足さないと `test_marimo_notebooks.py` が落ちる。
- README の「384 枚」と `build_slides.py` の 389 枚の食い違いは触っていない。
