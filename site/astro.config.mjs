// S120: book/ の Markdown（正本）を読んで静的に出す。章の文章は写さない（src/content.config.ts が ../book を直接読む）。
import { defineConfig } from 'astro/config';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { satteri } from '@astrojs/markdown-satteri';
import bookLinks from './src/plugins/book-links.mjs';
import bookAssets from './src/integrations/book-assets.mjs';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
// 公開先は未定（ADR-0008）。サブパスに置くときは SITE_BASE=/名前/ で作り直す。SITE_REPO_URL を渡すと、サイトに無い
// リポジトリのファイル（src/・doc/ など）へのリンクをそこへ向ける。無ければパスの文字だけを出す
const base = process.env.SITE_BASE ?? '/';
const repoUrl = process.env.SITE_REPO_URL ?? '';

export default defineConfig({
  output: 'static',
  base,
  trailingSlash: 'always',
  markdown: { processor: satteri({ mdastPlugins: [bookLinks({ base, repoUrl, repoRoot })] }) },
  integrations: [bookAssets({ base, repoRoot })],
});
