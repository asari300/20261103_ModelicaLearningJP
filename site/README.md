# site/（Astro の静的サイト、S120）

`../book/` の Markdown（正本）を、Astro の content collection（`src/content.config.ts`）が直接読んで表示する。章の文章はここに写さない。`dist/` は生成物で、コミットしない。経緯と決定は [ADR-0008](../doc/adr/0008-astro-site.md)。

```sh
mise run site:build    # npm ci（版は package-lock.json）→ astro build → site/dist
mise run site:check    # 上に加えて、36 章・掘り下げ資料のページ・入口のページ（押すまで外部へ接続しない・固定の版・設定が `.mo` と一致）・H1・内部リンク・外部の読み込み 0・絶対パスなしを検査
```

- 掘り下げ資料（`../book/deep-dive/`、章の外の参考書。S123）は `deepdive` のコレクションが読み、`/deep-dive/`（README）、`/deep-dive/solvers/`（入口）、`/deep-dive/solvers/<ページ>/` に出す。最適化の資料（S127）も同じで、`/deep-dive/optimization/`（入口）と `/deep-dive/optimization/<ページ>/` に出す（ソルバー 35 ページ、最適化 40 ページ）。3 つ目の熱流体・設備の物理の資料（S215）も同じで、`/deep-dive/hvac/`（入口）と `/deep-dive/hvac/<ページ>/` に出す（39 ページと演習 16 本。コードは変えず、collection の glob が読む。S246 の時点で `dist` は全体 220 ページで、うち `/deep-dive/hvac/` が 56 ページ）。`_` で始まるファイル（雛形）は出さない。
- 付録（`../book/appendix/`、Notebook で学ぶ。S162）は `appendix` のコレクションが読み、`/appendix/notebooks/`（入口）と `/appendix/notebooks/<ページ>/` に出す。
- 公開しない。`SITE_BASE`（サブパス）と `SITE_REPO_URL`（サイトに無いファイルへのリンク先）は、公開先が決まってから渡す。
- 外部の CDN・フォント・解析タグを読まない。依存は `package.json` の正確な版と `package-lock.json` で固定し、`npm ci` で入れる。
- アイランド（ブラウザで動く部品）は `src/components/` と `src/scripts/` に足す。UI フレームワークは入れない（所有者の判断待ち）。必要になったページにだけ読み込む。
- 「インストール無しで動かす」入口（`../book/start/browser.md`、S126、[ADR-0009](../doc/adr/0009-browser-entry-island.md)）は `/start/browser/`。Markdown の `<!-- modelica-try-it: RC -->`（GitHub では見えない）を、`src/plugins/book-links.mjs` が島 `<modelica-try-it>` に置き換える。島の HTML と OpenModelica Playground の設定は、ビルド時に `src/lib/try-it.mjs` が `src/Modelica/ModelicaLearningJP/package.mo` の model から作る（手で複製しない）。初期の HTML に iframe も外部の読み込みも無く、ボタン（`src/scripts/try-it.js`、島のあるページにだけ載る）を押したときだけ、版を固定した Playground（`v1.28.0-dev.beta.1/`）を iframe で開く。JavaScript が無効でも外部リンクと手順が読める。版を替えるときは `src/lib/try-it.mjs` と `book/start/browser.md` の両方。
