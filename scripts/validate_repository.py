#!/usr/bin/env python3
"""Report structural and local-reference errors without changing the repository."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from markdown_it import MarkdownIt

from build_slides import slug  # one heading-to-fragment rule for generator and checker

KEYS = set('id name category implementation_language purpose official_url repository_url documentation_url license version_checked checked_at maintenance_status msl_version supported_tools dependencies fmi_support_evidence strengths limitations first_example sources verification_status'.split())
SKIP = {'.git', '.git-worktree', '.venv', '.venv-browser', '.venv-marimo', '__pycache__', 'cache', 'node_modules', 'dist', '.explainers-out', 'target', 'handoff', 'research-evidence'}

class HTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids, self.slides = [], set(), 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            self.ids.add(attrs['id'])
        if tag == 'a' and attrs.get('name'):
            self.ids.add(attrs['name'])
        if tag == 'section' and 'slide' in attrs.get('class', '').split():
            self.slides += 1
        for attr in ('href', 'src'):
            if attrs.get(attr):
                self.links.append(attrs[attr])


def parse_file(path):
    text = path.read_text(encoding='utf-8')
    parser = HTML()
    if path.suffix.lower() in ('.html', '.htm'):
        parser.feed(text)
        return parser
    md = MarkdownIt('commonmark', {'html': True}).enable('table')
    tokens = md.parse(text)
    counts = {}
    for i, token in enumerate(tokens):
        if token.type == 'heading_open':
            key = slug(tokens[i + 1].content)
            count = counts.get(key, 0)
            counts[key] = count + 1
            parser.ids.add(key + (f'-{count}' if count else ''))
        if token.type in ('html_block', 'html_inline'):
            parser.feed(token.content)
        for child in token.children or []:
            if child.type in ('link_open', 'image'):
                value = child.attrGet('href' if child.type == 'link_open' else 'src')
                if value:
                    parser.links.append(value)
            if child.type == 'html_inline':
                parser.feed(child.content)
    return parser


def validate(root):
    errors = []
    files = [p for p in root.rglob('*') if p.is_file() and p.suffix.lower() in ('.md', '.html', '.htm') and not SKIP.intersection(p.relative_to(root).parts) and not any(x.startswith('.venv') for x in p.relative_to(root).parts)
             and p.relative_to(root).parts[:2] not in (('log', 'sessions'), ('log', 'local'))
             and p.relative_to(root).as_posix() != '.claude/skills/frontend-slides/SKILL.md']  # 会話の写しとローカル記録（中のパスは当時の文脈のもの）と、入れなかったファイルへの元の参照が残る取り込み（S052）は、リンクとして検査しない
    parsed = {p: parse_file(p) for p in files}
    chapters = list((root / 'book/chapters').glob('[0-9][0-9]-*.md'))
    decks = list((root / 'slides/chapters').glob('[0-9][0-9]-*.html'))
    if len(chapters) < 36 or len(decks) < 36:
        errors.append(f'36 chapters required: markdown={len(chapters)}, html={len(decks)}')
    for stem in sorted({p.stem for p in chapters} ^ {p.stem for p in decks}):
        errors.append(f'chapter and deck do not match: {stem} exists only as ' + ('markdown' if stem in {p.stem for p in chapters} else 'html'))
    for path in decks:
        if parsed[path].slides < 8:
            errors.append(f'{path.relative_to(root)}: fewer than 8 slides ({parsed[path].slides})')
    for path, data in parsed.items():
        for ref in data.links:
            url = urlsplit(ref)
            if url.scheme or url.netloc or ref.startswith('//'):
                continue
            target = (root / unquote(url.path).lstrip('/') if url.path.startswith('/') else path.parent / unquote(url.path)).resolve() if url.path else path
            if target.is_dir() and (target / 'index.html').is_file():
                target = target / 'index.html'
            if not target.exists():
                errors.append(f'{path.relative_to(root)}: missing {ref}')
            elif url.fragment and target in parsed and unquote(url.fragment) not in parsed[target].ids:
                errors.append(f'{path.relative_to(root)}: missing fragment {ref}')
    sessions = root / 'doc/sessions'
    if sessions.is_dir():
        index_path = sessions / 'README.md'
        index_text = index_path.read_text(encoding='utf-8') if index_path.is_file() else ''
        listed = set(re.findall(r'^\|\s*(S[0-9]{3})\s*\|', index_text, re.M))
        for directory in sorted(p for p in sessions.glob('S[0-9][0-9][0-9]-*') if p.is_dir()):
            for name in ('slides.html', '解説書.md'):
                if not (directory / name).is_file():
                    errors.append(f'{directory.relative_to(root)}: missing {name}')
            if directory.name[:4] not in listed:
                errors.append(f'{directory.relative_to(root)}: no row in doc/sessions/README.md')
    catalog = root / 'catalog/libraries.json'
    try:
        entries = json.loads(catalog.read_text(encoding='utf-8'))
        if not isinstance(entries, list):
            raise ValueError('expected array')
        for i, entry in enumerate(entries):
            if not isinstance(entry, dict):
                errors.append(f'catalog entry {i}: expected object')
                continue
            missing = sorted(KEYS - entry.keys())
            if missing:
                errors.append(f'catalog entry {i}: missing keys {", ".join(missing)}')
    except (OSError, ValueError) as exc:
        errors.append(f'catalog: {exc}')
    return errors

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    errors = validate(args.root.resolve())
    for error in errors:
        print(error)
    print(f'{len(errors)} validation error(s)')
    raise SystemExit(bool(errors))
