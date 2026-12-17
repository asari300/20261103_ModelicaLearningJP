// book/ の Markdown の相対リンクと画像をサイトの URL に直し、mermaid のコードブロックを描画用の <pre> にする（remark）。
// shortcut: 行の中の生の HTML（<a href>）は直さない。book/ の本文には無い（検査が内部リンクの切れを見る）。
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { MARKER, tryItHtml } from '../lib/try-it.mjs';

const escapeHtml = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

// 章・演習・目次などのページ、サイトにコピーする静的ファイル（book/figures と data/）、それ以外のリポジトリのファイルに分ける
export function mapUrl(url, fromDir, { base, repoUrl, repoRoot }) {
  if (!url || /^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith('#') || url.startsWith('//')) return { url };
  const [p, hash = ''] = url.split('#');
  const frag = hash ? `#${hash}` : '';
  const target = path.resolve(fromDir, decodeURIComponent(p));
  const rel = path.relative(repoRoot, target).split(path.sep).join('/');
  let m;
  if ((m = rel.match(/^book\/(chapters|exercises)\/([^/]+)\.md$/))) return { url: `${base}${m[1]}/${m[2]}/${frag}` };
  if ((m = rel.match(/^book\/deep-dive\/(.+)\.md$/)) && !m[1].split('/').some((x) => x.startsWith('_'))) {
    const id = m[1] === 'README' ? '' : m[1].replace(/(^|\/)index$/, '');
    return { url: `${base}deep-dive/${id ? `${id}/` : ''}${frag}` };
  }
  if ((m = rel.match(/^book\/start\/([^/]+)\.md$/))) return { url: `${base}start/${m[1]}/${frag}` };
  if ((m = rel.match(/^book\/appendix\/(.+)\.md$/))) {
    const id = m[1].replace(/(^|\/)index$/, '');
    return { url: `${base}appendix/${id ? `${id}/` : ''}${frag}` };
  }
  if ((m = rel.match(/^book\/(glossary|references)\.md$/))) return { url: `${base}${m[1]}/${frag}` };
  if (rel === 'book/index.md') return { url: `${base}${frag}` };
  if (/^(book\/figures|data)\//.test(rel) && fs.existsSync(target) && fs.statSync(target).isFile()) return { url: `${base}${rel}${frag}` };
  if (!repoUrl) return { repoPath: rel };
  const kind = fs.existsSync(target) && fs.statSync(target).isDirectory() ? 'tree' : 'blob';
  return { url: `${repoUrl}/${kind}/main/${rel}${frag}` };
}

// Sätteri（Astro 7 の既定の Markdown 処理）の mdast プラグイン。ctx.fileURL が今の .md のパス
export default function bookLinks(opts) {
  return ({ fileURL }) => {
    const fromDir = path.dirname(fileURLToPath(fileURL));
    const fix = (node, ctx) => {
      const r = mapUrl(node.url, fromDir, opts);
      if (r.url !== undefined) ctx.setField(node, 'url', r.url);
      else if (node.type === 'link') ctx.replaceNode(node, node.children); // サイトに無いファイルは文字だけにする
      else ctx.setField(node, 'url', '');
    };
    return {
      name: 'book-links',
      link: fix,
      image: fix,
      // <!-- modelica-try-it: RC --> を、ブラウザで動かす島（ビルド時に package.mo から作る。ADR-0009）に置き換える
      html(node) {
        const m = node.value.trim().match(MARKER);
        if (m) return { type: 'html', value: tryItHtml(m[1], opts.repoRoot) };
      },
      code(node) {
        if (node.lang === 'mermaid') return { type: 'html', value: `<pre class="mermaid">${escapeHtml(node.value)}</pre>` };
      },
    };
  };
}
