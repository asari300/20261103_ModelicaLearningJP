# 共通UI 最終担当検証（対象時点）

日時: 2026-11-05 22:53–22:59 UTC。worktree: `/opt/data/monorepo/Chaos/ModelicaLearningJP/.git-worktree/rebuild-terra`。Playwright 1.56.0 / Chromium 141.0.7390.37 / Python 3.12。対象はこの時点の生成済み36章HTMLであり、本文更新・スライド再生成後は再実行が必要。

## 23:00以降の再検証（現行結果）

- 親の全再実行では6件中5件合格、`test_four_mermaid_types_navigate_and_print` が `width=0, height=0, viewWidth=450, viewHeight=219, labels=0` で失敗。前回の単発合格だけでは安定性を確認できていなかった。
- 修正前の単独再実行でも同じ寸法失敗を再現（`width=0, height=0, viewWidth=180.640625, viewHeight=58.1875, labels=0`）。画面のnextはhashを変更し、別タスクの `hashchange` で旧スライドを隠す。実ブラウザでクリック直後は `hash=#slide-2` でも `slide-1` が可視、イベント後に `slide-2` が可視になることを確認。旧テストの `.slide:visible` は遷移先の完了を待たず旧スライドを選び得て、測定時にはそのスライドが非表示になり得る。非ゼロviewBoxとゼロ画面寸法はこの競合と整合する。少なくともこの再現については描画サイズ不足を示す証拠ではない。
- `tests/browser_ui.py` の4種テストで、描画完了待ちを維持し、next/previous/hashの各操作後に**期待するIDのスライドが可視になるまで待ち**、そのスライドのSVGとラベルを測定するよう変更。固定sleepの延長や寸法条件の緩和はしていない。UI本体は変更なし。
- `PLAYWRIGHT_BROWSERS_PATH=$PWD/data/cache/playwright .venv-browser/bin/python tests/browser_ui.py -v` を連続3回実行し、各回 **6/6合格**（14.191秒、13.834秒、14.522秒）。各回36章36図について画面とprintメディアでSVGの実寸、viewBox、非空ラベル矩形を検証。別fixtureのflowchart / sequence / state / classでnext・previous・hash・printとPDF生成を実行。PDFの外部ツールによるページ数検査は `pdfinfo` 未導入のため未実施。

## Mermaidと画面（前回記録）

- 原因: Mermaidが `display:none` のスライドを計測し、SVG viewBoxが16×16となる。既存の途中修正は描画中に非表示スライドを画面外のレイアウト可能な状態にして描画後に戻す。印刷時は全図が描画済みになる。
- RED: 作業中ファイルは保全し、別の一時コピーに `git show HEAD:slides/assets/slides.js` とCSSを配置。`test_next_diagram_has_real_dimensions` は `view=16, width=16, height=16` で期待どおり失敗。現行UIではGREEN。
- モバイル幅では図が全幅に縮小され文字高8.42pxだったため、回帰テストでREDを確認。40rem以上の図を横スクロールし、案内を表示。図にフォーカスして左右矢印でもスクロールでき、章移動に誤解釈しない。画面幅390pxの第1章図でラベル高さ14px以上、スクロール及び矢印キーを実測してGREEN。横長図は一度に全体が見えない。
- `PLAYWRIGHT_BROWSERS_PATH=$PWD/data/cache/playwright .venv-browser/bin/python tests/browser_ui.py -v`: **6件合格**。36章36図の全てを章ごとに可視化し、SVGの画面実寸・viewBox・文字矩形を確認。印刷メディアでも全図を計測。flowchart / sequence / state / classの4種は別の実レンダリングfixtureでnext、previous、hash、印刷メディアとPDF出力を確認。第1章でhashなし開始→待機→next、ブラウザback/forward、hash、一覧、コピー成功スタブ・失敗フォールバックを確認。
- `reports/ui-evidence/diagram-desktop.png`, `diagram-mobile.png`, `diagram-mobile-right.png`: 実Chromium画面。画像解析でdesktop図全体およびmobile図の左右と案内を確認。mobileは左右に分けて読む。`four-diagrams-print.pdf` は4種fixtureのChromium PDF。これらはignore対象外で保存。`reports/browser-artifacts/` にも自動生成物があるがこちらはgitignore対象。画像解析は人間の目視や実機検証とは区別する。

## リンク検証

- `tests/test_repository_validation.py` にディレクトリ（末尾スラッシュあり・なし）、存在しないリンク、indexがあるディレクトリへの正しい/壊れたfragmentを追加。修正前は既存directoryをmissingと報告してRED。`scripts/validate_repository.py` はディレクトリが存在すればindex不要、indexがある場合は従来どおりfragmentを検査する。
- `python3 -m unittest discover -s tests -p test_repository_validation.py -v`: **2件合格**。`python3 scripts/validate_repository.py`: **0 errors**（修正前は正当なディレクトリリンク8件をmissingと誤検出）。`git diff --check` 対象5ファイル合格。ディレクトリへのリンクの存在確認は、HTTPサーバがディレクトリ一覧を提供する保証ではない。

## 全体テストと残課題

- `python3 -m unittest discover -s tests -v`: **45件、4 errors、2 skipped**。4 errorsは新規 `tests/test_adapter_acceptance.py` が未存在の `examples/controls/adapters.py` と `examples/openfoam/file_adapter.py` を参照。UI外・他担当範囲で未修正。2 skipは `REFERENCE_FMU` 未指定。並行作業中のスナップショットであり、統合時に再実行すること。
- 実プリンタ、実モバイル端末、スクリーンリーダー、全ブラウザ、実OSクリップボード書込みは未検証。全章の図の視認性は寸法と少なくとも1文字矩形の機械的確認であり、全図の人間による意味・可読性確認ではない。印刷全図はブラウザのprintメディア実測、PDF生成は4種fixtureのみ。
- 第1回バージョン確認は `PLAYWRIGHT_BROWSERS_PATH` を省いたためChromium未発見で失敗。指定して再実行し上記バージョンを確認。
