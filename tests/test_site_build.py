"""site/（Astro）のビルド結果の検査（S120）。`mise run site:check`（ビルドしてから）か `validate_all.py --site` で動かす。

Node が要るので core には入れず、群 `site` に置く。site/dist が無ければ SKIP でなく失敗にする（先に `mise run site:build`）。
標準ライブラリだけ。検査:
- 36 章・全演習・目次・用語集・参考文献のページがあり、章と演習の H1 が book/ の Markdown と一致する。
- 掘り下げ資料（book/deep-dive/、S123）のページ: README、話題の入口、各ページが出ていて、H1 が Markdown と一致し、入口の一覧が実在のページへだけ張る。目次から入口へ行ける（05 章は字数の上限のため変えていない）。
- 付録（book/appendix/、S162）: 入口と 3 ページが出ていて、H1 が Markdown と一致し、入口が 3 ページへ張り、目次から入口へ行ける。
- 内部リンクと画像（href・src・#アンカー）が切れていない。サイトに置いたもの（book/figures と data/ の図）も含めて見る。
- 外部の読み込み（script・link・img・iframe などの src・href、CSS の @import・url()）が 0。外部へのリンク（<a href>）は読み込みでないので数えない。
- 絶対パス（/home/ など）がビルド結果に入っていない。
- ブラウザで動かす入口（book/start/、S126）: ページがあり、初期の HTML に iframe も外部の読み込みも無く（押すまで接続しない）、外部へのリンクは版を固定した URL で、リンクの中の設定が package.mo の model と一致する。
- mermaid のコードブロックが <pre class="mermaid"> になり、mermaid.min.js はサイトの中のものを読む。
shortcut: HTML は html.parser で読むだけ（ブラウザで描画しない）。mermaid の描画の成否は見ない（slides/ の browser 試験と同じ mermaid.min.js）。
"""
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / 'site/dist'
BASE = os.environ.get('SITE_BASE', '/')
TEXT_SUFFIXES = {'.html', '.css', '.js', '.svg', '.csv', '.json', '.txt', '.xml', '.mjs'}
LOAD_ATTRS = {('script', 'src'), ('link', 'href'), ('img', 'src'), ('iframe', 'src'), ('source', 'src'), ('video', 'src'), ('audio', 'src'), ('embed', 'src'), ('object', 'data')}
PINNED = 'https://playground.openmodelica.org/v1.28.0-dev.beta.1/'   # site/src/lib/try-it.mjs と book/start/browser.md の固定と同じ
EXTERNAL = re.compile(r'^(?:[a-z][a-z0-9+.-]*:|//)', re.I)


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.refs, self.ids, self.h1, self._in_h1 = [], set(), '', False
        self.mermaid = 0
        self.tags = Counter()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags[tag] += 1
        if 'id' in a:
            self.ids.add(a['id'])
        if tag == 'a' and 'name' in a:
            self.ids.add(a['name'])
        if tag == 'h1' and not self.h1:
            self._in_h1 = True
        if tag == 'pre' and 'mermaid' in (a.get('class') or '').split():
            self.mermaid += 1
        for k, v in a.items():
            if k in ('href', 'src', 'data') and v is not None:
                self.refs.append((tag, k, v))

    def handle_endtag(self, tag):
        if tag == 'h1':
            self._in_h1 = False

    def handle_data(self, data):
        if self._in_h1:
            self.h1 += data


def read_pages(dist):
    return {p: Page(p.read_text(encoding='utf-8')) for p in sorted(dist.rglob('*.html'))}


def target_file(dist, page, href):
    """href を dist の中のファイルに解く。サイトの外（base の外）は None、無ければ (None, 理由)。"""
    url = '/' + (page.parent.relative_to(dist).as_posix() + '/' if page.parent != dist else '')
    parts = urlsplit(urljoin(url, href))
    path = unquote(parts.path)
    if not path.startswith(BASE):
        return None, 'base の外'
    rel = path[len(BASE):]
    f = dist / (rel + 'index.html' if rel.endswith('/') or rel == '' else rel)
    return (f if f.is_file() else None), unquote(parts.fragment)


def link_problems(dist, pages):
    out = []
    for page, p in pages.items():
        name = page.relative_to(dist).as_posix()
        for tag, attr, value in p.refs:
            if tag == 'link' and value.startswith('data:'):
                continue
            if value.startswith('data:') or value.startswith('mailto:'):
                continue
            if EXTERNAL.match(value):
                if (tag, attr) in LOAD_ATTRS:
                    out.append(f'{name}: 外部の読み込み <{tag} {attr}={value[:60]}>')
                continue
            if value.startswith('#') or value == '':
                frag = unquote(value[1:])
                if frag and frag not in p.ids:
                    out.append(f'{name}: ページ内のアンカー #{frag} が無い')
                continue
            f, frag = target_file(dist, page, value)
            if f is None:
                out.append(f'{name}: リンク切れ {value}')
            elif frag and f.suffix == '.html' and frag not in pages[f].ids:
                out.append(f'{name}: アンカー切れ {value}')
    return out


def external_style_problems(dist):
    out = []
    pat = re.compile(r'@import\s+(?:url\()?\s*[\'"]?(?:https?:)?//|url\(\s*[\'"]?(?:https?:)?//', re.I)
    for f in dist.rglob('*'):
        if f.suffix in ('.css', '.html', '.svg') and f.is_file():
            text = f.read_text(encoding='utf-8')
            if f.suffix == '.html':
                text = ''.join(re.findall(r'<style[^>]*>(.*?)</style>', text, re.S))
            out += [f'{f.relative_to(dist)}: 外部の CSS 読み込み {m.group(0)}' for m in pat.finditer(text)]
    return out


def path_problems(dist):
    out = []
    for f in dist.rglob('*'):
        if f.is_file() and f.suffix in TEXT_SUFFIXES:
            text = f.read_text(encoding='utf-8', errors='replace')
            for needle in ('/home/', '/Users/', 'C:\\Users'):
                if needle in text:
                    out.append(f'{f.relative_to(dist)}: 絶対パス {needle}')
    return out


def plain(text):
    """Markdown の H1 と HTML の H1 を比べるための正規化（装飾の記号を除き、空白を詰める）。"""
    return re.sub(r'\s+', '', html.unescape(re.sub(r'[`*]', '', text)))


def md_h1(path):
    return re.search(r'(?m)^# (.+)$', path.read_text(encoding='utf-8')).group(1)


def model_text(name):
    """package.mo の `  model NAME` から `  end NAME;` まで、字下げ 2 を外した文（site/src/lib/try-it.mjs の extractModel と独立に書いた）。"""
    text = (ROOT / 'src/Modelica/ModelicaLearningJP/package.mo').read_text(encoding='utf-8')
    block = re.search(rf'(?ms)^  model {name}\b.*?^  end {name};$', text).group(0)
    return re.sub(r'(?m)^  ', '', block) + '\n'


def all_problems(dist):
    pages = read_pages(dist)
    return link_problems(dist, pages) + external_style_problems(dist) + path_problems(dist)


class BuiltSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (DIST / 'index.html').is_file():
            raise AssertionError('site/dist が無い。先に mise run site:build（npm ci と astro build）')
        cls.pages = read_pages(DIST)

    def page(self, rel):
        return self.pages[DIST / rel]

    def test_thirty_six_chapters_with_the_same_h1_as_the_markdown(self):
        chapters = sorted((ROOT / 'book/chapters').glob('*.md'))
        self.assertEqual(len(chapters), 36)
        for md in chapters:
            p = self.page(f'chapters/{md.stem}/index.html')
            self.assertEqual(plain(p.h1), plain(md_h1(md)), md.name)
        self.assertEqual(len(list((DIST / 'chapters').glob('*/index.html'))), 36)

    def test_every_exercise_front_page_and_the_toc(self):
        for md in sorted((ROOT / 'book/exercises').glob('*.md')):
            self.assertEqual(plain(self.page(f'exercises/{md.stem}/index.html').h1), plain(md_h1(md)), md.name)
        for name in ('glossary', 'references'):
            self.assertEqual(plain(self.page(f'{name}/index.html').h1), plain(md_h1(ROOT / f'book/{name}.md')))
        hrefs = {v for _, _, v in self.page('index.html').refs}
        for md in (ROOT / 'book/chapters').glob('*.md'):
            self.assertIn(f'{BASE}chapters/{md.stem}/', hrefs, f'目次に {md.name} へのリンクが無い')
        for md in (ROOT / 'book/exercises').glob('*.md'):
            self.assertIn(f'{BASE}exercises/{md.stem}/', hrefs, f'目次に演習 {md.stem} へのリンクが無い')

    def test_deep_dive_pages_are_built_and_linked_from_chapter_five_and_the_toc(self):
        deep = ROOT / 'book/deep-dive'
        self.assertEqual(plain(self.page('deep-dive/index.html').h1), plain(md_h1(deep / 'README.md')))
        self.assertEqual(plain(self.page('deep-dive/solvers/index.html').h1), plain(md_h1(deep / 'solvers/index.md')))
        found = sorted(p for p in (deep / 'solvers').glob('l[123]-*.md'))
        self.assertGreaterEqual(len(found), 3)
        for md in found:
            self.assertEqual(plain(self.page(f'deep-dive/solvers/{md.stem}/index.html').h1), plain(md_h1(md)), md.name)
        built = sorted(p.relative_to(DIST).as_posix() for p in (DIST / 'deep-dive').rglob('index.html'))
        solvers_built = [b for b in built if '/optimization/' not in b and '/hvac/' not in b and '/language/' not in b]      # 最適化・熱流体・言語の系列（S127・S215・S248）は別に数える
        exercises = sorted((deep / 'solvers/exercises').glob('*.md'))         # 確かめる問い（S173）。入口の「確かめる問い」の表から行く
        self.assertEqual(len(solvers_built), 2 + len(found) + len(exercises), built)          # README、入口、各ページ、確かめる問い。雛形（_TEMPLATE.md）は出さない
        index_hrefs = {v for _, _, v in self.page('deep-dive/solvers/index.html').refs}
        for md in found:
            self.assertIn(f'{BASE}deep-dive/solvers/{md.stem}/', index_hrefs, f'入口に {md.name} へのリンクが無い')
        self.assertEqual(len([h for h in index_hrefs if h.startswith(f'{BASE}deep-dive/solvers/l')]), len(found), '入口が書いていないページへ張っている')
        for md in exercises:
            self.assertIn(f'{BASE}deep-dive/solvers/exercises/{md.stem}/', index_hrefs, f'入口に確かめる問い {md.name} へのリンクが無い')
            self.assertEqual(plain(self.page(f'deep-dive/solvers/exercises/{md.stem}/index.html').h1), plain(md_h1(md)), md.name)
        self.assertIn(f'{BASE}deep-dive/solvers/', {v for _, _, v in self.page('index.html').refs}, '目次から入口へ行けない')
        self.assertTrue((DIST / 'data/solvers/order_slopes.svg').is_file())
        # 出典のリンクと図は、章と同じ書き換えで効く（画像はサイトのパス、src/ は文字だけ）
        page = self.page('deep-dive/solvers/l1-4-order-accuracy/index.html')
        self.assertIn(f'{BASE}data/solvers/order_slopes.svg', {v for _, _, v in page.refs})

    def test_optimization_deep_dive_entry_is_built_and_lists_only_existing_pages(self):
        deep = ROOT / 'book/deep-dive/optimization'
        self.assertEqual(plain(self.page('deep-dive/optimization/index.html').h1), plain(md_h1(deep / 'index.md')))
        found = sorted(deep.glob('l[123]-*.md'))
        self.assertGreaterEqual(len(found), 4)
        hrefs = {v for _, _, v in self.page('deep-dive/optimization/index.html').refs}
        for md in found:
            self.assertIn(f'{BASE}deep-dive/optimization/{md.stem}/', hrefs, f'入口に {md.name} へのリンクが無い')
            self.assertTrue((DIST / f'deep-dive/optimization/{md.stem}/index.html').is_file(), md.name)
        for md in sorted((deep / 'exercises').glob('l[123].md')):             # 確かめる問い（S174、L3 は S180）。入口の「確かめる問い」の表から行く
            self.assertIn(f'{BASE}deep-dive/optimization/exercises/{md.stem}/', hrefs, f'入口に確かめる問い {md.name} へのリンクが無い')
            self.assertEqual(plain(self.page(f'deep-dive/optimization/exercises/{md.stem}/index.html').h1), plain(md_h1(md)), md.name)
        self.assertEqual(len(list((deep / 'exercises').glob('*.md'))), 3, '確かめる問いは L1・L2・L3 の 3 枚')
        self.assertIn(f'{BASE}deep-dive/optimization/', {v for _, _, v in self.page('index.html').refs}, '目次から最適化の入口へ行けない')

    def test_hvac_deep_dive_entry_is_built_and_lists_only_existing_pages(self):
        # 第 3 の系列（S215）。書いたページが 0 のうちは、入口と一覧だけ。ページが増えても同じ形で通る
        deep = ROOT / 'book/deep-dive/hvac'
        self.assertEqual(plain(self.page('deep-dive/hvac/index.html').h1), plain(md_h1(deep / 'index.md')))
        found = sorted(deep.glob('l[123]-*.md'))
        hrefs = {v for _, _, v in self.page('deep-dive/hvac/index.html').refs}
        for md in found:
            self.assertIn(f'{BASE}deep-dive/hvac/{md.stem}/', hrefs, f'入口に {md.name} へのリンクが無い')
            self.assertEqual(plain(self.page(f'deep-dive/hvac/{md.stem}/index.html').h1), plain(md_h1(md)), md.name)
        self.assertEqual(len([h for h in hrefs if h.startswith(f'{BASE}deep-dive/hvac/l')]), len(found), '入口が書いていないページへ張っている')
        exercises = list((deep / 'exercises').glob('*.md'))
        self.assertEqual(len(list((DIST / 'deep-dive/hvac').rglob('index.html'))), 1 + len(found) + len(exercises))
        self.assertIn(f'{BASE}deep-dive/hvac/', {v for _, _, v in self.page('index.html').refs}, '目次から熱流体・設備の入口へ行けない')
        self.assertIn(f'{BASE}deep-dive/hvac/', {v for _, _, v in self.page('deep-dive/index.html').refs}, '掘り下げの README から入口へ行けない')

    def test_language_deep_dive_entry_is_built_and_lists_only_existing_pages(self):
        # 第 4 の系列（S248、Modelica 言語と道具）。書いたページが 0 のうちは、入口と一覧だけ。ページが増えても同じ形で通る
        deep = ROOT / 'book/deep-dive/language'
        self.assertEqual(plain(self.page('deep-dive/language/index.html').h1), plain(md_h1(deep / 'index.md')))
        found = sorted(deep.glob('l[123]-*.md'))
        hrefs = {v for _, _, v in self.page('deep-dive/language/index.html').refs}
        for md in found:
            self.assertIn(f'{BASE}deep-dive/language/{md.stem}/', hrefs, f'入口に {md.name} へのリンクが無い')
            self.assertEqual(plain(self.page(f'deep-dive/language/{md.stem}/index.html').h1), plain(md_h1(md)), md.name)
        self.assertEqual(len([h for h in hrefs if h.startswith(f'{BASE}deep-dive/language/l')]), len(found), '入口が書いていないページへ張っている')
        exercises = list((deep / 'exercises').glob('*.md'))
        self.assertEqual(len(list((DIST / 'deep-dive/language').rglob('index.html'))), 1 + len(found) + len(exercises))
        self.assertIn(f'{BASE}deep-dive/language/', {v for _, _, v in self.page('index.html').refs}, '目次から Modelica 言語と道具の入口へ行けない')
        self.assertIn(f'{BASE}deep-dive/language/', {v for _, _, v in self.page('deep-dive/index.html').refs}, '掘り下げの README から入口へ行けない')
        for series in ('solvers', 'optimization'):
            self.assertIn(f'{BASE}deep-dive/language/', {v for _, _, v in self.page(f'deep-dive/{series}/index.html').refs}, f'{series} の入口から言語の入口へ行けない')
            self.assertIn(f'{BASE}deep-dive/hvac/', {v for _, _, v in self.page(f'deep-dive/{series}/index.html').refs}, f'{series} の入口から hvac の入口へ行けない')

    def test_hvac_deep_dive_all_39_pages_and_16_exercises_are_built_with_tables_figures_and_code(self):
        # S246。計画の 39 ページがすべて書かれたので、数を決め打ちで守る（ページの追加・削除は入口と一緒に直す）。
        # 表・図（img）・コードブロックの数は、Markdown と HTML で同じ（数式は本文の中のコードで、数式の組版は使わない）。
        # 図の src が dist の中に実在することは、test_no_broken_internal_links_... の img の検査が見る
        deep = ROOT / 'book/deep-dive/hvac'
        found = sorted(deep.glob('l[123]-*.md'))
        self.assertEqual(len(found), 39)
        self.assertEqual(len(list((deep / 'exercises').glob('*.md'))), 16)
        self.assertEqual(len(list((DIST / 'deep-dive/hvac').rglob('index.html'))), 1 + 39 + 16)
        for stem in ('l1-1-psychrometrics', 'l2-7-flow-regularization', 'l3-9-chiller-cooling-tower'):
            md = (deep / f'{stem}.md').read_text(encoding='utf-8')
            tags = self.page(f'deep-dive/hvac/{stem}/index.html').tags
            self.assertEqual(tags['table'], len(re.findall(r'(?m)^\| ?-{3,}', md)), f'{stem}: 表の数')
            self.assertEqual(tags['img'], len(re.findall(r'!\[[^\]]*\]\([^)]+\)', md)), f'{stem}: 図の数')
            self.assertEqual(tags['pre'], len(re.findall(r'(?m)^```', md)) // 2, f'{stem}: コードブロックの数')
            self.assertGreaterEqual(tags['img'], 1, stem)

    def test_notebook_appendix_is_built_from_markdown_and_linked_from_the_toc(self):
        appx = ROOT / 'book/appendix/notebooks'
        names = sorted(p.stem for p in appx.glob('*.md'))
        self.assertEqual(names, ['index', 'jupyter', 'marimo', 'omnotebook'])
        for stem in names:
            page = self.page('appendix/notebooks/index.html' if stem == 'index' else f'appendix/notebooks/{stem}/index.html')
            self.assertEqual(plain(page.h1), plain(md_h1(appx / f'{stem}.md')), stem)
        hrefs = {v for _, _, v in self.page('appendix/notebooks/index.html').refs}
        for stem in names[1:]:
            self.assertIn(f'{BASE}appendix/notebooks/{stem}/', hrefs, f'入口に {stem} へのリンクが無い')
        self.assertIn(f'{BASE}appendix/notebooks/', {v for _, _, v in self.page('index.html').refs}, '目次から付録の入口へ行けない')
        self.assertEqual(len(list((DIST / 'appendix').rglob('index.html'))), 4)

    def test_no_broken_internal_links_no_external_loads_no_absolute_paths(self):
        self.assertEqual(all_problems(DIST), [])

    def test_figures_and_data_are_on_the_site_and_the_explainer_links_are_rewritten(self):
        self.assertTrue((DIST / 'book/figures/explainers/ch02-environment-split.html').is_file())
        self.assertTrue((DIST / 'data/basics/basics.svg').is_file())
        self.assertFalse(list((DIST / 'book/figures').rglob('*.src.html')))
        self.assertNotRegex((DIST / 'book/figures/explainers/ch02-environment-split.html').read_text(encoding='utf-8'), r'href="\.\./\.\./(?:chapters|exercises)/[^"]*\.md"')

    def test_browser_entry_connects_to_nothing_until_clicked_and_links_the_pinned_version(self):
        md = ROOT / 'book/start/browser.md'
        p = self.page('start/browser/index.html')
        self.assertEqual(plain(p.h1), plain(md_h1(md)))
        self.assertEqual(p.tags['modelica-try-it'], 1)
        self.assertEqual(p.tags['iframe'], 0, '押す前に iframe がある')
        self.assertEqual([x for x in link_problems(DIST, {DIST / 'start/browser/index.html': p}) if '外部の読み込み' in x], [])
        self.assertIn(f'{BASE}start/browser/', {v for _, _, v in self.page('index.html').refs}, '目次から入口へ行けない')
        # 外部の URL は、スクリプトにも書かない（iframe の src は、ページの中のリンクから取る）
        for f in (DIST / '_astro').glob('*.js') if (DIST / '_astro').is_dir() else []:
            self.assertNotIn('https://', f.read_text(encoding='utf-8'), f.name)
        hosts = [v for t, k, v in p.refs if t == 'a' and 'openmodelica.org' in v]
        self.assertGreaterEqual(len(hosts), 3)
        for v in hosts:
            if 'playground.openmodelica.org' in v and v != 'https://playground.openmodelica.org/':   # ルートは版の一覧（出典 [354]）
                self.assertTrue(v.startswith(PINNED), f'版が固定されていない: {v[:80]}')
        opens = [v for t, k, v in p.refs if t == 'a' and v.startswith(PINNED + 'simulator/index.html?config=')]
        self.assertEqual(len(opens), 1)
        config = json.loads(unquote(parse_qs(urlsplit(opens[0]).query)['config'][0].split(',', 1)[1]))
        self.assertEqual(config['defaultExample'], parse_qs(urlsplit(opens[0]).query)['id'][0])
        ex = {e['id']: e for e in config['examples']}[config['defaultExample']]
        self.assertEqual(set(ex), {'id', 'label', 'source'})
        self.assertEqual(ex['source'], model_text('RC'))

    def test_the_config_generator_reads_package_mo(self):
        script = ("import { extractModel, buildConfig, simulatorUrl } from './site/src/lib/try-it.mjs';"
                  "import fs from 'node:fs';"
                  "const s = fs.readFileSync('src/Modelica/ModelicaLearningJP/package.mo', 'utf8');"
                  "console.log(JSON.stringify({ rc: extractModel(s, 'RC'), rcc: extractModel(s, 'RCComponents'), url: simulatorUrl(buildConfig('RC', extractModel(s, 'RC'))) }));")
        got = json.loads(subprocess.run(['node', '--input-type=module', '-e', script], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got['rc'], model_text('RC'))
        self.assertEqual(got['rcc'], model_text('RCComponents'))
        self.assertNotEqual(got['rc'], got['rcc'])               # RC が RCComponents に前方一致しない
        self.assertIn(got['url'], (DIST / 'start/browser/index.html').read_text(encoding='utf-8').replace('&amp;', '&'))

    def test_mermaid_blocks_become_pre_and_use_the_local_script(self):
        for md in sorted((ROOT / 'book/chapters').glob('*.md')):
            n = len(re.findall(r'(?m)^```mermaid$', md.read_text(encoding='utf-8')))
            p = self.page(f'chapters/{md.stem}/index.html')
            self.assertEqual(p.mermaid, n, md.name)
            self.assertEqual(sum(1 for t, a, v in p.refs if t == 'script' and v.endswith('assets/mermaid.min.js')), 1 if n else 0, md.name)
        self.assertTrue((DIST / 'assets/mermaid.min.js').is_file())


class Detection(unittest.TestCase):
    """検査そのものが、壊れたサイトを落とすことの確認（合成した dist で）。"""

    def make(self, files):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        for name, text in files.items():
            (tmp / name).parent.mkdir(parents=True, exist_ok=True)
            (tmp / name).write_text(text, encoding='utf-8')
        return tmp

    def test_clean_site_has_no_problems(self):
        d = self.make({'index.html': '<h1 id="top">a</h1><a href="/b/#x">b</a><a href="https://e.example/">e</a><img src="/img.svg">',
                       'b/index.html': '<h2 id="x">x</h2><a href="../">back</a>', 'img.svg': '<svg/>'})
        self.assertEqual(all_problems(d), [])

    def test_broken_link_anchor_and_image_are_found(self):
        d = self.make({'index.html': '<a href="/nope/">n</a><a href="/b/#zz">z</a><img src="/missing.svg"><a href="#none">s</a>', 'b/index.html': '<h2 id="x">x</h2>'})
        self.assertEqual(len(all_problems(d)), 4)

    def test_external_loads_are_found_but_external_links_are_not(self):
        d = self.make({'index.html': '<link rel="stylesheet" href="https://f.example/a.css"><script src="//c.example/x.js"></script>'
                                     '<link rel="icon" href="data:image/svg+xml,x"><a href="https://ok.example/">ok</a>', 'x.css': '@import url("https://f.example/a.css");'})
        self.assertEqual(len(all_problems(d)), 3)

    def test_an_iframe_before_the_click_is_found_but_the_link_to_the_pinned_site_is_not(self):
        d = self.make({'index.html': '<a href="https://playground.openmodelica.org/v1.28.0-dev.beta.1/">p</a>'})
        self.assertEqual(all_problems(d), [])
        d = self.make({'index.html': '<iframe src="https://playground.openmodelica.org/v1.28.0-dev.beta.1/"></iframe>'})
        self.assertEqual(len(all_problems(d)), 1)

    def test_absolute_paths_are_found(self):
        d = self.make({'index.html': '<p>/home/someone/x</p>', 'a.svg': '<text>C:\\Users\\x</text>'})
        self.assertEqual(len(all_problems(d)), 2)


if __name__ == '__main__':
    unittest.main()
