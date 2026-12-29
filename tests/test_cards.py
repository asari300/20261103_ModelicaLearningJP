"""章ごとの復習カード（cards/<章>.yaml）と根拠（cards/evidence/<章>.json）の試験（S268）。標準ライブラリだけ、通信しない。

カードは今の章から照合して持つ。章が直ると、根拠の見出しや原文の抜き書きが合わなくなって落ちるので、カードの見直しに気づける。
YAML の読み手は core の環境に無いので、固定の書式だけを読む小さい読み手を `parse_cards` に書いた。想定外の行は失敗にする（ほかの項目は足せない）。

見るもの:
- 書式（chapter・cards、穴埋め Z と 4 択 S、ID は MO<章 2 桁>-<Z か S>-<3 桁>）、ID の一意と章番号の一致
- 章のファイル（book/chapters/<章>.md）が在る。cards と evidence が章ごとに 1 対 1
- 全カードに根拠が 1 対 1 で在る（余りも不足も落ちる）
- 根拠の見出しが今の章に在り、quotes（15 字以上、1〜3 個）がその見出しの節の中に完全一致で在る
- カードの数値（穴埋めの答え・4 択の正解）が quotes か節に在る
- 正解の位置が 1〜4 に散っている
- 外部 URL・メールアドレス・絶対パスが無い

読み手と検査器の正しさは、壊した入力が落ちる小さい試験（`CheckerTest`）で示す。空の cards/ では通らない（章 22・カード下限を要求）。
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARDS = ROOT / 'cards'
EVIDENCE = CARDS / 'evidence'
CHAPTERS = ROOT / 'book' / 'chapters'

EXPECTED_CHAPTERS = 22      # 対象の章の数（S268）
MIN_CARDS = 100             # 捨てて減っても、これを下回ったら落とす（空・ほぼ空の cards/ を通さない）
MIN_QUOTE_LEN = 15
ID_RE = re.compile(r'^MO(\d\d)-([ZS])-(\d{3})$')
CHAPTER_RE = re.compile(r'^(\d\d)-[a-z0-9]+(?:-[a-z0-9]+)*$')
STR_RE = r'"((?:[^"\\]|\\.)*)"'
BLANK_RE = re.compile(r'\[\[(.*?)\]\]')
NUM_RE = re.compile(r'\d+(?:\.\d+)?')
FENCE_RE = re.compile(r'^\s*(```|~~~)')
HEADING_RE = re.compile(r'^(#{1,6})\s+(.+?)\s*$')
FORBIDDEN = [
    ('外部 URL', re.compile(r'(?:https?|ftp)://|\bwww\.', re.I)),
    ('メールアドレス', re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')),
    ('絶対パス', re.compile(r'(?<![\w./~-])/(?:home|Users|tmp|mnt|root|var|etc|usr|opt)/|\b[A-Za-z]:\\')),
]


def jstr(token, where, problems):
    """"..." の 1 語を文字列にする。YAML の二重引用符のうち、JSON と同じ書き方（\\" \\\\ \\n \\uXXXX）だけを許す。"""
    try:
        return json.loads(token)
    except ValueError:
        problems.append(f'{where}: 文字列を読めない: {token[:40]}')
        return None


def parse_cards(text, label='cards'):
    """固定の書式を読む。(chapter, cards, problems) を返す。cards は dict の並び。想定外の行は problems に入れる。"""
    problems = []
    chapter = None
    cards = []
    cur = None
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    state = 'top'       # top → cards → card（キーの並びは cur['_stage'] で管理）
    for n, line in enumerate(lines, 1):
        where = f'{label}:{n}'
        m = None
        if n == 1:
            m = re.fullmatch(r'chapter: (\S+)', line)
            if not m:
                problems.append(f'{where}: 1 行目は `chapter: <章>`')
                return chapter, cards, problems
            chapter = m.group(1)
            continue
        if n == 2:
            if line != 'cards:':
                problems.append(f'{where}: 2 行目は `cards:`')
                return chapter, cards, problems
            state = 'cards'
            continue
        m = re.fullmatch(r'  - id: (\S+)', line)
        if m:
            cur = {'id': m.group(1), 'line': n, 'stage': 'id'}
            cards.append(cur)
            continue
        if cur is None:
            problems.append(f'{where}: 想定外の行: {line[:40]}')
            continue
        stage = cur['stage']
        m = re.fullmatch(r'    (text|question|note|explanation): ' + STR_RE, line)
        if m:
            key = m.group(1)
            ok = {
                'text': stage == 'id',
                'question': stage == 'id',
                'note': stage == 'text',
                'explanation': stage == 'answer',
            }[key]
            if not ok:
                problems.append(f'{where}: `{key}` の位置が違う（直前: {stage}）')
                continue
            val = jstr('"' + m.group(2) + '"', where, problems)
            cur[key] = val
            cur['stage'] = {'text': 'text', 'question': 'question', 'note': 'note', 'explanation': 'explanation'}[key]
            continue
        if line == '    choices:':
            if stage != 'question':
                problems.append(f'{where}: `choices` の位置が違う（直前: {stage}）')
                continue
            cur['choices'] = []
            cur['stage'] = 'choices'
            continue
        m = re.fullmatch(r'      - ' + STR_RE, line)
        if m:
            if stage != 'choices':
                problems.append(f'{where}: 選択肢の行の位置が違う（直前: {stage}）')
                continue
            cur['choices'].append(jstr('"' + m.group(1) + '"', where, problems))
            continue
        m = re.fullmatch(r'    answer: (\d+)', line)
        if m:
            if stage != 'choices':
                problems.append(f'{where}: `answer` の位置が違う（直前: {stage}）')
                continue
            cur['answer'] = int(m.group(1))
            cur['stage'] = 'answer'
            continue
        problems.append(f'{where}: 想定外の行: {line[:40]}')
    return chapter, cards, problems


def card_problems(card, label):
    """1 枚の中身（形）を見る。"""
    out = []
    cid = card['id']
    m = ID_RE.match(cid)
    if not m:
        out.append(f'{label}: ID の形が違う: {cid}')
        return out
    kind = m.group(2)
    where = f'{label} {cid}'
    if kind == 'Z':
        if 'text' not in card:
            out.append(f'{where}: Z のカードに text が無い')
            return out
        if 'question' in card or 'choices' in card or 'answer' in card or 'explanation' in card:
            out.append(f'{where}: Z のカードに 4 択の項目がある')
        blanks = BLANK_RE.findall(card['text'] or '')
        if not 1 <= len(blanks) <= 3:
            out.append(f'{where}: 穴は 1〜3 か所（今 {len(blanks)}）')
        for b in blanks:
            if not b.strip() or any(not v.strip() for v in b.split('|')):
                out.append(f'{where}: 空の答え・別表記がある: [[{b}]]')
        if '[[' in BLANK_RE.sub('', card['text'] or '') or ']]' in BLANK_RE.sub('', card['text'] or ''):
            out.append(f'{where}: 穴の記号が対になっていない')
        if 'note' in card and not (card['note'] or '').strip():
            out.append(f'{where}: note が空')
    else:
        for k in ('question', 'choices', 'answer', 'explanation'):
            if k not in card:
                out.append(f'{where}: S のカードに {k} が無い')
        if 'text' in card or 'note' in card:
            out.append(f'{where}: S のカードに穴埋めの項目がある')
        if 'question' in card and card['question'] is not None:
            if card['question'].count('[[]]') != 1 or len(BLANK_RE.findall(card['question'])) != 1:
                out.append(f'{where}: question は空の `[[]]` をちょうど 1 つ')
        ch = card.get('choices')
        if ch is not None:
            if len(ch) != 4:
                out.append(f'{where}: 選択肢は 4 個（今 {len(ch)}）')
            if any(not (c or '').strip() for c in ch):
                out.append(f'{where}: 空の選択肢がある')
            if len(set(ch)) != len(ch):
                out.append(f'{where}: 同じ選択肢がある')
        a = card.get('answer')
        if a is not None and not 1 <= a <= 4:
            out.append(f'{where}: answer は 1〜4（今 {a}）')
        if 'explanation' in card and not (card['explanation'] or '').strip():
            out.append(f'{where}: explanation が空')
    return out


def card_numeric_answers(card):
    """数値を含む答えの一覧。各要素は表記の候補（穴埋めは `[[答え|別表記]]` の各表記、4 択は正解の選択肢 1 つ）。先頭の表記に数字が無い答えは対象にしない。"""
    groups = []
    if 'text' in card and card['text'] is not None:
        groups = [b.split('|') for b in BLANK_RE.findall(card['text'])]
    elif card.get('choices') and isinstance(card.get('answer'), int) and 1 <= card['answer'] <= len(card['choices']):
        groups = [[card['choices'][card['answer'] - 1] or '']]
    return [g for g in groups if NUM_RE.search(g[0])]


def card_blank_answers(card):
    """穴埋めの各穴の表記の候補（`[[答え|別表記]]` の各表記）。4 択は対象にしない。"""
    if 'text' in card and card['text'] is not None:
        return [[v.strip() for v in b.split('|')] for b in BLANK_RE.findall(card['text'])]
    return []


def answer_found(variants, hay):
    """候補のどれか 1 つが成り立てばよい（`2乗|二乗` のように、章が別表記で書く場合がある）。
    数字を含む表記は、その数値が全部 hay に在ること。数字の無い表記は、その文字列が hay に在ること。"""
    for v in variants:
        nums = NUM_RE.findall(v)
        if nums:
            if all(has_number(n, hay) for n in nums):
                return True
        elif v.strip() and v in hay:
            return True
    return False


def has_number(num, hay):
    return re.search(r'(?<![\d.])' + re.escape(num) + r'(?!\d|\.\d)', hay) is not None


def split_sections(md):
    """見出しの文字 → その節の行（下位の見出しを含む。同じ以上の階層の見出しまで）の一覧。コードブロックの中の # は見出しにしない。"""
    lines = md.split('\n')
    heads = []      # (行, 階層, 文字)
    fence = False
    for i, line in enumerate(lines):
        if FENCE_RE.match(line):
            fence = not fence
            continue
        if fence:
            continue
        m = HEADING_RE.match(line)
        if m:
            heads.append((i, len(m.group(1)), m.group(2)))
    sections = {}
    for k, (i, lv, title) in enumerate(heads):
        if lv == 1:     # 章題は、章の全体になって節の絞りにならないので、根拠の見出しにしない
            continue
        end = len(lines)
        for j, lv2, _ in heads[k + 1:]:
            if lv2 <= lv:
                end = j
                break
        sections.setdefault(title, []).append(lines[i + 1:end])
    return sections


def title_headings(md):
    """章題（# の 1 階層目の見出し）の文字。"""
    out, fence = [], False
    for line in md.split('\n'):
        if FENCE_RE.match(line):
            fence = not fence
        elif not fence:
            m = HEADING_RE.match(line)
            if m and len(m.group(1)) == 1:
                out.append(m.group(2))
    return out


def evidence_problems(cards, evidence, md, label):
    """cards（読んだ結果）と evidence（JSON の辞書）、章の本文 md を突き合わせる。"""
    out = []
    ids = [c['id'] for c in cards]
    for cid in ids:
        if cid not in evidence:
            out.append(f'{label}: {cid} の根拠が無い')
    for cid in evidence:
        if cid not in ids:
            out.append(f'{label}: 根拠 {cid} に対応するカードが無い')
    sections = split_sections(md)
    titles = title_headings(md)
    by_id = {c['id']: c for c in cards}
    for cid, ev in evidence.items():
        where = f'{label} {cid}'
        if not isinstance(ev, dict) or set(ev) != {'heading', 'quotes'}:
            out.append(f'{where}: 根拠は heading と quotes だけの辞書')
            continue
        heading, quotes = ev['heading'], ev['quotes']
        if not isinstance(heading, str) or not isinstance(quotes, list) or not all(isinstance(q, str) for q in quotes):
            out.append(f'{where}: heading は文字列、quotes は文字列の配列')
            continue
        if not 1 <= len(quotes) <= 3:
            out.append(f'{where}: quotes は 1〜3 個（今 {len(quotes)}）')
        secs = sections.get(heading)
        if not secs and heading in titles:
            out.append(f'{where}: 見出しに章題は使えない（節の見出しにする）: {heading}')
            continue
        if not secs:
            out.append(f'{where}: 見出しが今の章に無い: {heading}')
            continue
        for q in quotes:
            if len(q) < MIN_QUOTE_LEN:
                out.append(f'{where}: 抜き書きが {MIN_QUOTE_LEN} 字未満: {q}')
            if '\n' in q:
                out.append(f'{where}: 抜き書きが複数行にまたがる')
                continue
            if not any(q in line for sec in secs for line in sec):
                out.append(f'{where}: 抜き書きが見出し「{heading}」の節に無い: {q[:30]}')
        card = by_id.get(cid)
        if card is None:
            continue
        hay_quotes = '\n'.join(quotes)
        for variants in card_blank_answers(card):
            if not any(v and v in hay_quotes for v in variants):
                out.append(f'{where}: 穴の答え {"|".join(variants)} が抜き書きに逐語で無い')
        for variants in card_numeric_answers(card):
            if not answer_found(variants, hay_quotes):
                out.append(f'{where}: 答えの数値 {variants[0]} が抜き書きに無い')
    return out


def forbidden_problems(text, label):
    out = []
    for name, rx in FORBIDDEN:
        for m in rx.finditer(text):
            out.append(f'{label}: {name}がある: {m.group(0)}')
    return out


def check_chapter(name, cards_text, evidence_text, md):
    """1 章ぶんの検査（問題の一覧を返す）。"""
    out = []
    chapter, cards, problems = parse_cards(cards_text, f'cards/{name}.yaml')
    out += problems
    if problems and not cards:
        return out
    if chapter != name:
        out.append(f'cards/{name}.yaml: chapter が {chapter}（ファイル名と違う）')
    if not CHAPTER_RE.match(chapter or ''):
        out.append(f'cards/{name}.yaml: chapter の形が違う: {chapter}')
    num = (chapter or '')[:2]
    seen = set()
    for c in cards:
        out += card_problems(c, f'cards/{name}.yaml:{c["line"]}')
        m = ID_RE.match(c['id'])
        if m and m.group(1) != num:
            out.append(f'cards/{name}.yaml:{c["line"]}: {c["id"]} の章番号が {num} と違う')
        if c['id'] in seen:
            out.append(f'cards/{name}.yaml:{c["line"]}: ID が重なる: {c["id"]}')
        seen.add(c['id'])
    if not cards:
        out.append(f'cards/{name}.yaml: カードが 0 枚')
    try:
        evidence = json.loads(evidence_text)
    except ValueError as e:
        return out + [f'cards/evidence/{name}.json: JSON を読めない: {e}']
    if not isinstance(evidence, dict):
        return out + [f'cards/evidence/{name}.json: 最上位は辞書']
    out += evidence_problems(cards, evidence, md, f'cards/evidence/{name}.json')
    out += forbidden_problems(cards_text, f'cards/{name}.yaml')
    out += forbidden_problems(evidence_text, f'cards/evidence/{name}.json')
    return out


def answer_positions(card_lists):
    """全カードの 4 択の正解の位置（1〜4）の数。"""
    pos = {1: 0, 2: 0, 3: 0, 4: 0}
    for cards in card_lists:
        for c in cards:
            if isinstance(c.get('answer'), int) and c['answer'] in pos:
                pos[c['answer']] += 1
    return pos


def position_problems(pos, per_chapter):
    out = []
    total = sum(pos.values())
    if total:
        for k, v in pos.items():
            if v / total < 0.15 or v / total > 0.40:
                out.append(f'正解の位置 {k} が {v}/{total}（{v / total:.0%}）。15〜40 % に散らす')
    for name, answers in per_chapter.items():
        if len(answers) >= 4 and len(set(answers)) < 2:
            out.append(f'{name}: 4 択 {len(answers)} 枚の正解が全部 {answers[0]}')
    return out


# ---- 実データ ----

def load_all():
    """cards/*.yaml を全部読む。{章: (cards_text, evidence_text or None)}。"""
    data = {}
    for p in sorted(CARDS.glob('*.yaml')):
        ev = EVIDENCE / f'{p.stem}.json'
        data[p.stem] = (p.read_text(encoding='utf-8'), ev.read_text(encoding='utf-8') if ev.exists() else None)
    return data


class RealCardsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_all()
        cls.parsed = {}
        for name, (ct, _) in cls.data.items():
            cls.parsed[name] = parse_cards(ct, f'cards/{name}.yaml')

    def test_not_empty(self):
        """空の cards/ で素通りしない。"""
        self.assertEqual(len(self.data), EXPECTED_CHAPTERS, f'cards/*.yaml は {EXPECTED_CHAPTERS} 章')
        total = sum(len(p[1]) for p in self.parsed.values())
        self.assertGreaterEqual(total, MIN_CARDS)

    def test_chapter_files_and_evidence_pairs(self):
        problems = []
        for name, (_, ev) in self.data.items():
            if not (CHAPTERS / f'{name}.md').exists():
                problems.append(f'book/chapters/{name}.md が無い')
            if ev is None:
                problems.append(f'cards/evidence/{name}.json が無い')
        orphans = [p.name for p in EVIDENCE.glob('*') if p.suffix != '.json' or p.stem not in self.data] if EVIDENCE.exists() else []
        problems += [f'cards/evidence/{o} に対応する cards/*.yaml が無い' for o in orphans]
        self.assertEqual(problems, [])

    def test_each_chapter(self):
        problems = []
        for name, (ct, ev) in self.data.items():
            md_path = CHAPTERS / f'{name}.md'
            if ev is None or not md_path.exists():
                continue
            problems += check_chapter(name, ct, ev, md_path.read_text(encoding='utf-8'))
        self.assertEqual(problems, [], '\n' + '\n'.join(problems[:40]))

    def test_ids_unique_across_files(self):
        seen = {}
        dup = []
        for name, (_, cards, _) in self.parsed.items():
            for c in cards:
                if c['id'] in seen:
                    dup.append(f'{c["id"]}: {seen[c["id"]]} と {name}')
                seen[c['id']] = name
        self.assertEqual(dup, [])

    def test_answer_positions_spread(self):
        lists = [p[1] for p in self.parsed.values()]
        per_chapter = {n: [c['answer'] for c in p[1] if isinstance(c.get('answer'), int)] for n, p in self.parsed.items()}
        pos = answer_positions(lists)
        self.assertGreater(sum(pos.values()), 0, '4 択が 0 枚')
        self.assertEqual(position_problems(pos, per_chapter), [])


# ---- 検査器そのものの試験（壊した入力が落ちる） ----

GOOD_MD = """# 99 見本

## 原理

FMU は ZIP で、`modelDescription.xml` を置く。通信刻みは 0.5 秒にするのが基本である。

```
## 原理の中のコード
```

### 細かい話

Co-Simulation では FMU が自分のソルバを持つ。

## 次の節

ここに別の話がある。
"""

GOOD_CARDS = '''chapter: 99-sample
cards:
  - id: MO99-Z-001
    text: "FMU は 1 つの [[ZIP]] で、`modelDescription.xml` を置く。"
  - id: MO99-Z-002
    text: "通信刻みは [[0.5|0.5 秒]] 秒にする。"
    note: "例の値。"
  - id: MO99-S-001
    question: "Co-Simulation では、ソルバを持つのは[[]]。"
    choices:
      - "使う側"
      - "FMU"
      - "どちらでもない"
      - "両方"
    answer: 2
    explanation: "FMU が自分のソルバを持つ。"
'''

GOOD_EV = {
    'MO99-Z-001': {'heading': '原理', 'quotes': ['FMU は ZIP で、`modelDescription.xml` を置く']},
    'MO99-Z-002': {'heading': '原理', 'quotes': ['通信刻みは 0.5 秒にするのが基本']},
    'MO99-S-001': {'heading': '細かい話', 'quotes': ['Co-Simulation では FMU が自分のソルバを持つ']},
}


def run_good(cards=GOOD_CARDS, ev=None, md=GOOD_MD):
    ev = GOOD_EV if ev is None else ev
    return check_chapter('99-sample', cards, json.dumps(ev, ensure_ascii=False), md)


class CheckerTest(unittest.TestCase):
    def assertFails(self, problems, word):
        self.assertTrue(any(word in p for p in problems), f'{word!r} が問題に出ない: {problems}')

    def test_good_sample_passes(self):
        self.assertEqual(run_good(), [])

    def test_reader_rejects_unknown_line(self):
        self.assertFails(run_good(cards=GOOD_CARDS.replace('    note:', '    tag:')), '想定外の行')

    def test_reader_rejects_misplaced_key(self):
        self.assertFails(run_good(cards=GOOD_CARDS.replace('    explanation:', '    note:')), '位置が違う')

    def test_quote_not_in_section(self):
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-S-001']['heading'] = '次の節'
        self.assertFails(run_good(ev=ev), '節に無い')

    def test_quote_in_subsection_counts_for_parent(self):
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-S-001']['heading'] = '原理'
        self.assertEqual(run_good(ev=ev), [])

    def test_heading_missing_and_code_heading(self):
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-Z-001']['heading'] = '原理の中のコード'
        self.assertFails(run_good(ev=ev), '見出しが今の章に無い')

    def test_short_quote(self):
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-Z-001']['quotes'] = ['FMU は ZIP']
        self.assertFails(run_good(ev=ev), '15 字未満')

    def test_number_alternative_notation(self):
        cards = GOOD_CARDS.replace('[[0.5|0.5 秒]]', '[[0.7|五分の三]]')
        self.assertFails(run_good(cards=cards), '数値 0.7')
        md = GOOD_MD.replace('### 細かい話', '五分の三は別の話であり、通信刻みとは関係がない。\n\n### 細かい話')
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-Z-002']['quotes'] = ['五分の三は別の話であり、通信刻みとは関係がない。']
        self.assertEqual(run_good(cards=cards, md=md, ev=ev), [])

    def test_blank_answer_must_be_verbatim_in_quotes(self):
        # 答えの ZIP が quotes に無い（節には在る）と落ちる。別表記のどれかが在れば通る
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-Z-001']['quotes'] = ['FMU は ZIP で、`modelDescription.xml` を置く']
        self.assertEqual(run_good(ev=ev), [])
        cards = GOOD_CARDS.replace('[[ZIP]]', '[[圧縮ファイル]]')
        self.assertFails(run_good(cards=cards), '逐語で無い')
        self.assertEqual(run_good(cards=GOOD_CARDS.replace('[[ZIP]]', '[[圧縮ファイル|ZIP]]')), [])

    def test_number_must_be_in_quotes_not_section(self):
        # 4 択の正解の数値が節には在るが、quotes には無い
        cards = GOOD_CARDS.replace('"FMU"', '"0.5 秒の FMU"')
        self.assertFails(run_good(cards=cards), '抜き書きに無い')
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-S-001'] = {'heading': '原理', 'quotes': ['Co-Simulation では FMU が自分のソルバを持つ', '通信刻みは 0.5 秒にするのが基本である。']}
        self.assertEqual(run_good(cards=cards, ev=ev), [])

    def test_chapter_title_is_not_a_heading(self):
        ev = json.loads(json.dumps(GOOD_EV))
        ev['MO99-Z-001']['heading'] = '99 見本'
        self.assertFails(run_good(ev=ev), '章題')

    def test_number_missing(self):
        cards = GOOD_CARDS.replace('[[0.5|0.5 秒]]', '[[0.7]]')
        self.assertFails(run_good(cards=cards), '数値 0.7')

    def test_missing_and_extra_evidence(self):
        ev = json.loads(json.dumps(GOOD_EV))
        del ev['MO99-Z-002']
        ev['MO99-Z-009'] = ev['MO99-Z-001']
        p = run_good(ev=ev)
        self.assertFails(p, '根拠が無い')
        self.assertFails(p, '対応するカードが無い')

    def test_duplicate_id_and_wrong_chapter_number(self):
        self.assertFails(run_good(cards=GOOD_CARDS.replace('MO99-Z-002', 'MO99-Z-001')), 'ID が重なる')
        self.assertFails(run_good(cards=GOOD_CARDS.replace('MO99-Z-002', 'MO98-Z-002')), '章番号')

    def test_answer_and_choices_shape(self):
        self.assertFails(run_good(cards=GOOD_CARDS.replace('answer: 2', 'answer: 5')), 'answer は 1〜4')
        self.assertFails(run_good(cards=GOOD_CARDS.replace('      - "両方"\n', '')), '選択肢は 4 個')
        self.assertFails(run_good(cards=GOOD_CARDS.replace('[[]]', '[[答え]]')), 'question')

    def test_forbidden_strings(self):
        self.assertFails(run_good(cards=GOOD_CARDS.replace('例の値。', 'https://example.com を見る。')), '外部 URL')
        self.assertFails(run_good(cards=GOOD_CARDS.replace('例の値。', 'a@b.example に聞く。')), 'メールアドレス')
        self.assertFails(run_good(cards=GOOD_CARDS.replace('例の値。', '/' + 'home' + '/x/y に置く。')), '絶対パス')

    def test_position_spread(self):
        self.assertFails(position_problems({1: 10, 2: 0, 3: 0, 4: 0}, {}), '位置')
        self.assertFails(position_problems({1: 5, 2: 5, 3: 5, 4: 5}, {'x': [1, 1, 1, 1]}), '全部')
        self.assertEqual(position_problems({1: 5, 2: 5, 3: 5, 4: 5}, {'x': [1, 2, 3, 4]}), [])


if __name__ == '__main__':
    unittest.main()
