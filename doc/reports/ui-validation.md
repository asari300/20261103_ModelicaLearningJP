# UI・リポジトリ検証記録

実行日時: 2026-11-05 10:30 UTC。Python 3.12.3、markdown-it-py 3.0.0、Playwright 1.56.0、headless Chromium 141.0.7390.37。実行場所はこの worktree のルート。

## 実行・合格

- `python3 scripts/build_slides.py`: 36 章、363 スライド生成。並行する章編集の完了後には再生成が必要。
- `PLAYWRIGHT_BROWSERS_PATH=$PWD/data/cache/playwright .venv-browser/bin/python tests/browser_ui.py -v`: 4 テスト合格。file://、390×844 と 1280×800。モバイル一覧の再クリック、ページ・章の aria-current、Escape、フォーカス復帰、hash・戻る/進む・矢印、印刷時の全ページと本文 16 CSS px 以上を自動確認。36 HTML の Mermaid SVG 生成、flowchart/sequence/state/class の構文解析を確認。コピー成功は Clipboard API のスタブ、不可時は API を除去した代替選択を検証したもので、OS クリップボードへの実書込ではない。
- `python3 scripts/validate_repository.py`: 0 errors。Markdown/HTML の相対参照・ローカル fragment・スクリプト/画像等、章数・スライド枚数、catalog キーを検査。外部 URL はアクセスしない。外部サイトの保存資料 `reports/research-evidence`、キャッシュ、仮想環境等は対象外。
- `python3 -m unittest discover -s tests -v`: 24 tests、合格（1 skipped: `REFERENCE_FMU` 未設定）。SSP XSD は別途未確認。
- `reports/browser-artifacts/desktop.png`, `mobile-toc.png` を自動保存。

## 実行して失敗した回帰確認

修正前: モバイル一覧で aside が一覧ボタンのポインターを遮断し 2 秒 timeout、現在ページの `aria-current` は 0。修正前のリンク選択後フォーカス検査も失敗。修正後の上記自動試験は合格。

## 未確認・残作業

- スクリーンショットの人間による目視、実端末、スクリーンリーダー、色コントラスト比測定、実プリンタ出力は未確認。四種 Mermaid は構文解析のみで、全種の視覚的な品質は未確認。
- 本文リンクの存在と fragment は静的に検査したが、全リンクのブラウザ遷移は未検証。Clipboard 成功を本物の OS クリップボードで検証していない。
- `scripts/setup.sh`、`scripts/handoff.py` と manifest/patch の再現検証は未実装。Git 操作禁止のため base diff の実行確認は行っていない。
- README 等の統合文書は担当外であり存在・内容の完成を主張しない。各編集者の作業後に再生成と再検証が必要。
