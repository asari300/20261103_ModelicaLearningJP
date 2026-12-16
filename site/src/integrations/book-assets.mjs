// ビルドの最後に、章が相対リンクで指す静的ファイルをサイトへ置く（コピーはコミットしない。dist/ は .gitignore）。
//   book/figures（図解 HTML と SVG）、data/（章の図の SVG・CSV）、スライドと同じ mermaid.min.js（外部 CDN を読まない）
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export default function bookAssets({ base, repoRoot }) {
  return {
    name: 'book-assets',
    hooks: {
      'astro:build:done': ({ dir }) => {
        const out = fileURLToPath(dir);
        const copy = (from, to, filter) => fs.cpSync(path.join(repoRoot, from), path.join(out, to), { recursive: true, filter });
        copy('book/figures', 'book/figures', (s) => !/\.(excalidraw|src\.html)$/.test(s));
        copy('data', 'data', (s) => path.relative(path.join(repoRoot, 'data'), s).split(path.sep)[0] !== 'cache');
        copy('slides/assets/mermaid.min.js', 'assets/mermaid.min.js');
        copy('slides/assets/MERMAID-LICENSE.txt', 'assets/MERMAID-LICENSE.txt');
        // 図解 HTML の本文・演習へのリンク（../../chapters/NN.md）をサイトの URL にする
        const explainers = path.join(out, 'book/figures/explainers');
        for (const f of fs.readdirSync(explainers).filter((n) => n.endsWith('.html'))) {
          const file = path.join(explainers, f);
          const html = fs.readFileSync(file, 'utf8').replace(/href="\.\.\/\.\.\/(chapters|exercises)\/([^"/]+)\.md"/g, `href="${base}$1/$2/"`);
          fs.writeFileSync(file, html);
        }
      },
    },
  };
}
