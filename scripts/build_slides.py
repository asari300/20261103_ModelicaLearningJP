#!/usr/bin/env python3
"""Build one navigable HTML deck per Markdown chapter."""
import argparse
import html
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]


def slug(text):
    """Heading -> URL fragment; scripts/validate_repository.py imports this so the two cannot drift."""
    return re.sub(r'[^\w\- ]', '', text.strip().lower()).replace(' ', '-')


def build(source, output):
    source, output = source.resolve(), output.resolve()
    files = sorted(source.glob('*.md'))
    if not files:
        raise ValueError(f'no chapters in {source}')
    (output / 'chapters').mkdir(parents=True, exist_ok=True)
    md = MarkdownIt('commonmark', {'html': False}).enable('table')
    chapters = []
    for path in files:
        text = path.read_text(encoding='utf-8')
        title = next((line[2:].strip() for line in text.splitlines() if line.startswith('# ')), path.stem)
        parts = re.split(r'^##\s+(.+?)\s*$', text, flags=re.M)
        preamble = re.sub(r'^#\s+.*$', '', parts[0], count=1, flags=re.M).strip()
        sections = list(zip(parts[1::2], parts[2::2]))
        if preamble:
            sections.insert(0, ('はじめに', preamble))
        chapters.append((path, title, sections or [('本文', '')]))
    section_hashes = {}
    for chapter_path, _, sections in chapters:
        counts = {}
        mapping = {}
        for number, (name, _) in enumerate(sections, 1):
            key = slug(name)
            count = counts.get(key, 0)
            counts[key] = count + 1
            mapping[key + (f'-{count}' if count else '')] = f'slide-{number}'
        section_hashes[chapter_path.resolve()] = mapping
    all_links = ''.join(f'<li><a href="{html.escape(p.stem)}.html">{html.escape(t)}</a></li>' for p,t,_ in chapters)
    index_links = ''.join(f'<li><a href="chapters/{html.escape(p.stem)}.html">{html.escape(t)}</a></li>' for p,t,_ in chapters)
    # 章の外の資料はスライドを持たない。入口の Markdown だけへ案内する（S171）
    outside_links = ''.join(f'<li><a href="../book/{href}">{label}</a></li>' for href, label in (
        ('index.md', '学習目次（道筋ごとに、どこで章の外へ降りるか）'), ('deep-dive/solvers/index.md', 'ソルバーの掘り下げ資料'),
        ('deep-dive/optimization/index.md', '最適化・スイープ・同定の掘り下げ資料'), ('deep-dive/hvac/index.md', '熱流体・設備の物理の掘り下げ資料'), ('deep-dive/language/index.md', 'Modelica 言語と道具の掘り下げ資料'), ('start/browser.md', 'インストール無しで最初のモデルを動かす'),
        ('appendix/notebooks/index.md', '付録 A Notebook で学ぶ')))
    (output / 'index.html').write_text(f'<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Modelica 学習</title><link rel="stylesheet" href="assets/slides.css"><main><h1>Modelica 学習</h1><ol>{index_links}</ol><h2>章の外（Markdown）</h2><ul>{outside_links}</ul></main></html>', encoding='utf-8')
    for index, (path, title, sections) in enumerate(chapters):
        links = ''.join(f'<li><a href="#slide-{i}">{html.escape(name)}</a></li>' for i,(name,_) in enumerate(sections, 1))
        rendered = []
        for number, (name, body) in enumerate(sections, 1):
            tokens = md.parse(body)
            for token in tokens:
                if token.type != 'inline' or not token.children:
                    continue
                for child in token.children:
                    if child.type in ('link_open', 'image'):
                        attr = 'href' if child.type == 'link_open' else 'src'
                        href = child.attrGet(attr)
                        if href and not urlsplit(href).scheme and not href.startswith(('#', '/')):
                            parts = urlsplit(href)
                            target = (path.parent / parts.path).resolve()
                            fragment = parts.fragment
                            if target in section_hashes and (not fragment or fragment in section_hashes[target]):
                                suffix = '#' + section_hashes[target][fragment] if fragment else ''
                                new = target.stem + '.html' + suffix
                            else:
                                suffix = '#' + fragment if fragment else ''
                                new = os.path.relpath(target, output / 'chapters') + suffix
                            child.attrSet(attr, new)
            content = md.renderer.render(tokens, md.options, {})
            rendered.append(f'<section class="slide" id="slide-{number}" aria-label="{html.escape(name)}"><h2>{html.escape(name)}</h2>{content}</section>')
        prev = f'<a href="{chapters[index-1][0].stem}.html">前の章</a>' if index else ''
        nxt = f'<a href="{chapters[index+1][0].stem}.html">次の章</a>' if index+1 < len(chapters) else ''
        doc = f'''<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><link rel="stylesheet" href="../assets/slides.css"><script defer src="../assets/mermaid.min.js"></script><script defer src="../assets/slides.js"></script></head><body><header><a href="../index.html">全章トップ</a><strong>{html.escape(title)}</strong><span id="position" aria-live="polite"></span><button id="toc-button" aria-expanded="false" aria-controls="toc">一覧</button></header><aside id="toc" hidden><h2>章内</h2><ol>{links}</ol><h2>全章</h2><ol>{all_links}</ol></aside><main>{''.join(rendered)}</main><nav aria-label="スライド操作"><button id="previous">前へ</button><button id="next">次へ</button>{prev} {nxt}</nav><div id="notice" role="status" aria-live="polite"></div></body></html>'''
        (output / 'chapters' / (path.stem + '.html')).write_text(doc, encoding='utf-8')
    # Drop decks whose chapter was deleted or renamed (the generator owns slides/chapters).
    keep = {path.stem + '.html' for path, _, _ in chapters}
    for stale in (output / 'chapters').glob('*.html'):
        if stale.name not in keep:
            stale.unlink()
    print(f'built {len(chapters)} chapters / {sum(len(c[2]) for c in chapters)} slides')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=ROOT / 'book/chapters')
    parser.add_argument('--output', type=Path, default=ROOT / 'slides')
    args = parser.parse_args()
    build(args.source, args.output)
