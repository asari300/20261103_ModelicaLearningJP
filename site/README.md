# site/（Astro の静的サイト、S120）

`../book/` の Markdown（正本）を、Astro の content collection（`src/content.config.ts`）が直接読んで表示する。章の文章はここに写さない。`dist/` は生成物で、コミットしない。経緯と決定は [ADR-0008](../doc/adr/0008-astro-site.md)。

```sh
mise run site:build    # npm ci（版は package-lock.json）→ astro build → site/dist
mise run site:check    # 上に加えて、36 章・掘り下げ資料のページ・H1・内部リンク・外部の読み込み 0・絶対パスなしを検査
```

- 掘り下げ資料（`../book/deep-dive/`、章の外の参考書。S123）は `deepdive` のコレクションが読み、`/deep-dive/`（README）、`/deep-dive/solvers/`（入口）、`/deep-dive/solvers/<ページ>/` に出す。`_` で始まるファイル（雛形）は出さない。
- 公開しない。`SITE_BASE`（サブパス）と `SITE_REPO_URL`（サイトに無いファイルへのリンク先）は、公開先が決まってから渡す。
- 外部の CDN・フォント・解析タグを読まない。依存は `package.json` の正確な版と `package-lock.json` で固定し、`npm ci` で入れる。
- アイランド（ブラウザで動く部品）は `src/components/` に足す。足すときは、必要になった章のページにだけ読み込み、UI フレームワークは所有者の判断を待つ。
