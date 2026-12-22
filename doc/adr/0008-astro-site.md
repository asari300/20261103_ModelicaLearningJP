# ADR-0008 教材の Web サイトは Astro で、現行の Markdown・HTML と並行して作る

- 状態: Accepted（2026-12-16、S120。所有者の判断）

## 背景

教材は Markdown の本文（`book/`）と、そこから作るスライド HTML（`slides/`）で読む。初学者は Modelica を動かすためのソフトの導入でつまずきやすい。所有者は 2026-12-16 に「教材は現行の Markdown、HTML と並行し Astro の Web サイトを追加で並行して作成する」と決めた。のちに、ブラウザで Modelica を試せる導入（Rumoca のブラウザ版、OpenModelica Playground）を、サイトの部品として載せる予定である。S120 はその土台だけを作る。

## 決定

1. **正本は `book/` の Markdown のまま**。`site/` に章の文章を写さない。Astro の content collection の `glob()` ローダーが `../book/chapters`・`../book/exercises`・`../book` の 3 つを直接読む（`site/src/content.config.ts`）。写しを作る方式は採らない（二重管理になり、ずれを検査で追うことになるため）。
2. **現行のスライド・Markdown・図解は変えない**。サイトは追加で、`book/figures/`（図解 HTML・SVG）と `data/` の図、スライドと同じ `mermaid.min.js` を、ビルドの最後に `dist/` へコピーして使う（コピーはコミットしない。図解 HTML は本文・演習へのリンクだけサイトの URL に直す）。`slides/` の章別 HTML はサイトに載せない。
3. **静的出力**（`output: 'static'`）。UI フレームワークは入れない。ブラウザで動く部品（アイランド）は、後のセッションで `site/src/components/` に足す。足すときの方針は `site/README.md` に 1 行で書く。
4. **外部の CDN・フォント・解析タグを読まない**。mermaid は `slides/assets/mermaid.min.js`（スライドと同じ版）をサイトにコピーして読む。ビルド結果の検査（`tests/test_site_build.py`）が、外部の読み込み 0・内部リンク切れ 0・絶対パスなしを見る。
5. **依存は版を固定する**。`site/package.json` に正確な版を書き、`package-lock.json` をコミットし、入れるのは `npm ci --ignore-scripts` だけ。`npx -y` を使わない。Astro の telemetry は `ASTRO_TELEMETRY_DISABLED=1`（mise のタスクと CI の両方）で切る。Node は `mise.toml` の版（24.23.0。Astro 7.5.2 の要求は 22.23.4 以上）。
6. **公開は未定**。GitHub Pages の設定・`pages` の権限・deploy の step・`gh-pages` ブランチ・ビルド結果の artifact は作らない。公開先と URL の形は所有者の判断を待つ（`SITE_BASE` でサブパスにも作り直せる）。
7. CI に `site` ジョブを足す（ジョブは 14 から 15）。手元の対応は `mise run site:check`。検査は Node が要るので core に入れず、`tests/validation_groups.json` の群 `site`（`validate_all.py --site`）にした。

## 結果

- `mise run site:build` で `site/dist` に 75 ページ（36 章・36 演習・目次・用語集・参考文献）ができる。章の中の他章・演習・図解・`data/` の図へのリンクは、サイトの URL に直る。サイトに無いファイル（`src/`・`doc/`・`catalog/` など）へのリンクは、`SITE_REPO_URL` を渡さなければ文字だけになる。
- 2026-12-23 時点の追記（S171）: 上の 75 ページは S120 の時点の数で、その後に章の外のページが加わった。`mise run site:build` の出力は 158 ページ（75 に、掘り下げ資料 78 = README 1・入口 2・ソルバー 35・最適化 40、付録 4、入口 `/start/browser/` 1 を足した数）。決定は変えていない。
- Astro 7 の Markdown の既定は Sätteri（Rust 製）で、`remarkPlugins` は動かない。リンクの書き換えと mermaid の変換は、Sätteri の mdast プラグインで書いた（`@astrojs/markdown-satteri` を直接の依存にした）。remark に戻すなら `@astrojs/markdown-remark` を足す。
- 残ること: ブラウザで Modelica を試す部品、公開先、デザイン、検索・多言語は未着手。
