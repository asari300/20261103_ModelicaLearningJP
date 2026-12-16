# S126 `browser-entry`

| | |
| --- | --- |
| 日付 | 2026-12-16 |
| ブランチ | `feature/s126-browser-entry` |
| worktree | `.git-worktree/s126-browser-entry` |
| Phase | Web サイト（S120 の続き。S121 の案 b の実装） |
| セッション文書 | `doc/sessions/S126-browser-entry/` |
| セッション記録 | `log/sessions/<日付>-<セッションID>.md`（親が `/finish-session` でコピー） |

## 依頼

所有者の指示（2026-12-16）「最初期の導入ではソフトをインストールするのが大変だろうから、ブラウザ版で試せるような教材にしたい。Astro のアイランドアーキテクチャに埋め込んでもいい」。S121 の推奨（案 b）を実装する。親から S126 としてワーカー（Sonnet）に渡された。マージと push は親。

## 決めたこと

- 入口は章の外 `book/start/browser.md`。島は `<modelica-try-it>`（フレームワーク無し）で、Markdown の `<!-- modelica-try-it: RC -->` をサイトの mdast プラグインが置き換える。詳細は ADR-0009。
- 版は `v1.28.0-dev.beta.1/`（`curl -sI` で 200、Last-Modified 2026-12-04）。S121 の調査どおりで、代わりは要らなかった。
- 01 章は型 C の上限 3500 字を元から超えている（4264）ので導線を足さない。02 章は 3433 → 3482 字（上限 3500）で 1 文だけ足した。
- `allow`（権限ポリシー）は付けない: 親が isolated でないので効かない（iframe の中の `crossOriginIsolated` は false のまま、RC は動いた）。
- 出典は [354]〜[358]（本文 3・一部 2）。

## やったこと

- `book/start/browser.md`、`book/index.md`（1 行）、`book/chapters/02-environment.md`（1 文）、`book/references.md`・`doc/research/sources-book.json`（[354]〜[358]）。
- `site/`: `src/lib/try-it.mjs`、`src/scripts/try-it.js`、`src/components/TryItScript.astro`、`src/pages/start/[id].astro`、`src/plugins/book-links.mjs`（目印の置き換えと `/start/` のリンク）、`src/content.config.ts`、`src/components/EntryPage.astro`、`src/styles/site.css`、`README.md`。
- `tests/test_browser_entry.py`（core。`tests/validation_groups.json` に登録）、`tests/test_site_build.py`（3 件追加）。
- `doc/adr/0009-browser-entry-island.md`、`CLAUDE.md`（2 節の `book/` の行に 1 か所）、`slides/chapters/02-environment.html`（`build_slides.py` の再生成）。

## 検証

- core: `scripts/validate_all.py` で PASS=385 FAIL=0 SKIP=0（手元で実行）。
- site: `mise run site:build` で 81 ページ（75 + 掘り下げ 5 + 入口 1）。`python3 -m unittest tests.test_site_build` 13 件 OK（手元で実行）。
- 実機（手元、固定版 `playwright-core` 1.64.1、Chromium、127.0.0.1 の HTTP サーバ。入力は公開の教材の RC だけ）: (a) 初期状態のリクエスト 1 件（ページ自身）、127.0.0.1 以外 0、iframe 0。(b) Enter で iframe ができ、`title`・`loading=lazy`・`referrerpolicy=no-referrer`・`sandbox="allow-scripts allow-same-origin"` を確認。(c) 外部の Playground が iframe の中で RC を実行（約 12 秒、502 点、t ∈ [0, 5]、build 919 ms + sim 83 ms）、`v(5)` = 0.9932620931645695 V。接続先は `playground.openmodelica.org` と `libraries.openmodelica.org` の 2 つ。外部の実行は 3 回（値の読み出しに 2 回失敗した）。スクリーンショットは作業ツリーの外。
- 環境の癖: このヘッドレス Chromium は `requestAnimationFrame` が止まることがあり、`loading="lazy"` の iframe が読み込まれなかった。`--disable-frame-rate-limit` と、止まったときの起動し直し（最大 15 回）で通した。コードの問題ではない。
- 章の字数（`inventory.py`）: 01 章 4264（変更なし）、02 章 3433 → 3482。スライドは 36 章 489 枚。
- `scripts/validate_repository.py`・`check_docs`・manifest・CI: 下の「締め」に記す。CI: S126 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）。

## 残したこと

- 所有者の判断待ち: 外部サービスの使用、自前ホストと Rumoca の WASM の同梱、定期確認ジョブ、01 章への導線（解説書の「次回」）。
- Safari・Firefox では試していない。RC 以外の model の島、03 章用の演習は作っていない。
