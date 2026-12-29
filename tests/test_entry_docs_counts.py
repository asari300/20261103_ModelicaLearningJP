"""入口・全体像の文書に書いた数字を、実物から数えて照合する（S171。hvac の 39 ページ・演習・監査は S246）。

章の外が 2 日で増えたとき（掘り下げ資料 25→35・27→40 ページ、ノート 36→62 本（S241 で 69 本、S244 で 75 本）、CI 13→15 ジョブ）、各セッションは自分の持ち分だけを直し、
README・FILES・HANDOFF・計画の数字が古いまま残った。この試験は、文書の文に書いた数字を、ファイルを数えた値と突き合わせる。
日付つきの記録（当時の数字）は対象にしない。数字を含む文を言い換えたら、ここの正規表現も直す（見つからなければ落ちる）。
外部のツール・ネットワークは使わない。
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def count(pattern):
    return len(list(ROOT.glob(pattern)))


def actual():
    jobs = re.findall(r'^  ([a-z][a-z0-9-]*):\n', read('.github/workflows/ci.yml').split('\njobs:\n', 1)[1], re.M)
    dd_sol, dd_opt, dd_hvac, dd_lang = count('src/marimo/dd_solver_*.py'), count('src/marimo/dd_optimization_*.py'), count('src/marimo/dd_hvac_*.py'), count('src/marimo/dd_language_*.py')
    sol, opt = 'book/deep-dive/solvers', 'book/deep-dive/optimization'
    plan = [l.split(',')[0] for l in read('doc/plan/hvac-deep-dive.csv').splitlines()[1:] if l]    # 熱流体・設備の物理の資料の計画（S215）。書いたページの数ではなく、計画の行数
    hvac = 'book/deep-dive/hvac'
    lang_plan = [l.split(',')[0] for l in read('doc/plan/language-deep-dive.csv').splitlines()[1:] if l]    # Modelica 言語と道具の資料の計画（S248）。計画の行数
    # 書き手と別のワーカーによる監査の報告（S219〜S242）。S243 の整合の点検（`*-series-consistency.md`）は監査の報告ではない
    audits = sorted(ROOT.glob('doc/audit/*-hvac-*-pages.md'))
    findings = 0
    for a in audits:
        sec = re.search(r'^## 確認済みの指摘\n(.*?)(?=^## )', a.read_text(encoding='utf-8'), re.M | re.S)
        findings += len(re.findall(r'^\| \d+ \|', sec.group(1), re.M)) if sec else 0
    slides = sum(len(re.findall(r'<section class="slide"', p.read_text(encoding='utf-8'))) for p in (ROOT / 'slides/chapters').glob('*.html'))
    return {
        'jobs': len(jobs), 'slides': slides,
        'sol': count(f'{sol}/l[123]-*.md'), 'opt': count(f'{opt}/l[123]-*.md'), 'appx': count('book/appendix/notebooks/*.md'),
        'sol1': count(f'{sol}/l1-*.md'), 'sol2': count(f'{sol}/l2-*.md'), 'sol3': count(f'{sol}/l3-*.md'),
        'opt1': count(f'{opt}/l1-*.md'), 'opt2': count(f'{opt}/l2-*.md'), 'opt3': count(f'{opt}/l3-*.md'),
        'ch_nb': count('src/marimo/ch[0-9][0-9]_*.py'), 'dd': dd_sol + dd_opt + dd_hvac + dd_lang, 'dd_sol': dd_sol, 'dd_opt': dd_opt, 'dd_hvac': dd_hvac, 'dd_lang': dd_lang,
        'nb': count('src/marimo/ch[0-9][0-9]_*.py') + dd_sol + dd_opt + dd_hvac + dd_lang, 'helpers': count('src/marimo/_*.py'),
        'chapters': count('book/chapters/*.md'),
        'hvac_plan': len(plan), 'hvac1': sum(x.startswith('L1-') for x in plan), 'hvac2': sum(x.startswith('L2-') for x in plan), 'hvac3': sum(x.startswith('L3-') for x in plan),
        'hvac': count(f'{hvac}/l[123]-*.md'), 'hvac_exfiles': count(f'{hvac}/exercises/*.md'),
        'hvac_q': sum(len(re.findall(r'^### 問 ', p.read_text(encoding='utf-8'), re.M)) for p in (ROOT / hvac / 'exercises').glob('*.md')),
        'hvac_audits': len(audits), 'hvac_findings': findings,
        # 掘り下げ資料の数は、計画の全ページを書き終えた系列（3 つ）と、書いている途中の系列（S248 の language/。入口の一覧に「準備中」の行がある）を分けて数える（S249 で、書いたページが 1 以上でも「途中」に数えるよう直した）
        'dd_sets': sum(1 for d in ROOT.glob('book/deep-dive/*/index.md') if list(d.parent.glob('l[123]-*.md')) and '| 準備中 |' not in d.read_text(encoding='utf-8')),
        'dd_planned': sum(1 for d in ROOT.glob('book/deep-dive/*/index.md') if '| 準備中 |' in d.read_text(encoding='utf-8')),
        'lang_plan': len(lang_plan), 'lang1': sum(x.startswith('L1-') for x in lang_plan), 'lang2': sum(x.startswith('L2-') for x in lang_plan), 'lang3': sum(x.startswith('L3-') for x in lang_plan),
        'lang': count('book/deep-dive/language/l[123]-*.md'),
        'ipynb': count('src/Jupyter/*.ipynb'), 'onb': count('src/OMNotebook/*.onb'),
        'browser_tests': len(re.findall(r'^    def test_', read('tests/browser_ui.py'), re.M)),
    }


# (ファイル, 正規表現, 数字の順に対応する実物の名前)。正規表現の group は数字だけ。見つからなければ落ちる。
CHECKS = [
    ('README.md', r'GitHub Actions \((\d+) jobs\)', ['jobs']),
    ('README.md', r'\((\d+) pages on ODE/DAE solvers, (\d+) on optimization', ['sol', 'opt']),
    ('README.md', r'(\d+) generated HTML slides', ['slides']),
    ('README.md', r'(\d+) marimo notebooks', ['nb']),
    ('README.md', r'章別HTML（(\d+)枚）', ['slides']),
    ('README.md', r'36章(\d+)枚。slides/chapters/', ['slides']),
    ('README.md', r'(\d+)ジョブ（S053 で', ['jobs']),
    ('README.md', r'solvers/index\.md\)（(\d+)ページ）・', ['sol']),
    ('README.md', r'optimization/index\.md\)（(\d+)ページ）・', ['opt']),
    ('README.md', r'appendix/notebooks/index\.md\)（(\d+)ページ）', ['appx']),
    ('README.md', r'(\d+) ページと (\d+) ページ、型は', ['sol', 'opt']),
    ('README.md', r'marimo、(\d+) ページ、S162', ['appx']),
    ('README.md', r'`\.ipynb` (\d+) 本', ['ipynb']),
    ('README.md', r'`\.onb` (\d+) 本', ['onb']),
    ('README.md', r'章のノート (\d+) 本と掘り下げ資料のノート (\d+) 本、合わせて (\d+) 本', ['ch_nb', 'dd', 'nb']),
    ('README.md', r'章のノート (\d+) 本と掘り下げ資料のノート (\d+) 本（合わせて (\d+) 本）', ['ch_nb', 'dd', 'nb']),
    ('README.md', r'Playwright、(\d+)件。`tests/browser_ui\.py`', ['browser_tests']),
    ('HANDOFF.md', r'ci\.yml\)、(\d+)ジョブ', ['jobs']),
    ('HANDOFF.md', r'36章、(\d+)枚HTML', ['slides']),
    ('HANDOFF.md', r'ソルバー(\d+)ページ、最適化(\d+)ページ', ['sol', 'opt']),
    ('HANDOFF.md', r'book/appendix/notebooks/` (\d+)ページ', ['appx']),
    ('HANDOFF.md', r'marimo のノート(\d+)本', ['nb']),
    ('FILES.md', r'GitHub Actions の(\d+)ジョブ', ['jobs']),
    ('FILES.md', r'solvers/index\.md\)（(\d+)ページ）と.*?optimization/index\.md\)（(\d+)ページ）', ['sol', 'opt']),
    ('FILES.md', r'marimo、(\d+)ページ、ADR-0010', ['appx']),
    ('FILES.md', r'章ごとのノート(\d+)本と掘り下げ資料のノート(\d+)本（合わせて(\d+)本）', ['ch_nb', 'dd', 'nb']),
    ('doc/reports/STATUS.md', r'GitHub Actions の(\d+)ジョブ', ['jobs']),
    ('doc/reports/STATUS.md', r'章 (\d+)（スライド (\d+) 枚）', ['chapters', 'slides']),
    ('doc/reports/STATUS.md', r'ソルバーの掘り下げ資料 (\d+) ページ・最適化の掘り下げ資料 (\d+) ページ・付録 A (\d+) ページ', ['sol', 'opt', 'appx']),
    ('doc/reports/STATUS.md', r'marimo のノート (\d+) 本（章 (\d+)・掘り下げ (\d+)）', ['nb', 'ch_nb', 'dd']),
    ('doc/reports/STATUS.md', r'、CI (\d+) ジョブ', ['jobs']),
    ('doc/plan/rebuild.md', r'GitHub Actions の (\d+) ジョブ（2026-12-23 時点', ['jobs']),
    ('doc/plan/rebuild.md', r'solvers/`、(\d+) ページ）', ['sol']),
    ('doc/plan/rebuild.md', r'optimization/`、(\d+) ページ）', ['opt']),
    ('doc/plan/rebuild.md', r'appendix/notebooks/`、(\d+) ページ、ADR-0010', ['appx']),
    ('doc/plan/rebuild.md', r'marimo のノートは章 (\d+) 本と掘り下げ資料 (\d+) 本の (\d+) 本', ['ch_nb', 'dd', 'nb']),
    ('doc/plan/rebuild.md', r'今のスライドは 36 章 (\d+) 枚', ['slides']),
    ('src/marimo/README.md', r'ノートブックは (\d+) 本ある', ['nb']),
    ('src/marimo/README.md', r'章のノート (\d+) 本（`chNN', ['ch_nb']),
    ('src/marimo/README.md', r'ソルバー (\d+) 本の `dd_solver_\*\.py`、最適化 (\d+) 本', ['dd_sol', 'dd_opt']),
    ('src/marimo/README.md', r'空調・熱 (\d+) 本の `dd_hvac_\*\.py`', ['dd_hvac']),
    ('src/marimo/README.md', r'言語と道具 (\d+) 本の `dd_language_\*\.py`', ['dd_lang']),
    ('src/marimo/README.md', r'`_` で始まる (\d+) 本', ['helpers']),
    ('src/marimo/README.md', r'既定は `dd_\*\.py` の (\d+) 本', ['dd']),
    ('src/marimo/README.md', r'`src/marimo/ch\*\.py --skip-label omc`（(\d+) 本', ['ch_nb']),
    ('book/index.md', r'solvers/index\.md\)（(\d+) ページ', ['sol']),
    ('book/index.md', r'optimization/index\.md\)（(\d+) ページ', ['opt']),
    ('book/index.md', r'appendix/notebooks/index\.md\)（(\d+) ページ', ['appx']),
    ('book/index.md', r'章ごとのノート (\d+) 本', ['ch_nb']),
    ('book/index.md', r'掘り下げ資料のノートは (\d+) 本', ['dd']),
    ('site/README.md', r'ソルバー (\d+) ページ、最適化 (\d+) ページ', ['sol', 'opt']),
    ('README.md', r'hvac/index\.md\)（(\d+) ページ。', ['hvac']),
    ('site/README.md', r'`/deep-dive/hvac/<ページ>/` に出す（(\d+) ページと演習 (\d+) 本', ['hvac', 'hvac_exfiles']),
    ('book/index.md', r'hvac/index\.md\)（(\d+) ページ。', ['hvac']),
    ('book/deep-dive/README.md', r'(\d+) ページを計画し、すべて書きました', ['hvac_plan']),
    ('book/deep-dive/README.md', r'ページ数はソルバー (\d+)、最適化 (\d+)、熱流体・設備の物理 (\d+) です', ['sol', 'opt', 'hvac']),
    ('book/deep-dive/README.md', r'掘り下げ資料は (\d+) つあり', ['dd_sets']),
    ('README.md', r'掘り下げ資料は全部で (\d+) つ', ['dd_sets']),
    ('README.md', r'language/index\.md\)（計画 (\d+) ページ、書いたページ (\d+)。L1 (\d+)・L2 (\d+)・L3 (\d+)', ['lang_plan', 'lang', 'lang1', 'lang2', 'lang3']),
    ('book/index.md', r'language/index\.md\)（計画 (\d+) ページ、書いたページ (\d+)。', ['lang_plan', 'lang']),
    ('HANDOFF.md', r'の計画(\d+)ページ、書いたページ(\d+)。S248の骨格', ['lang_plan', 'lang']),
    ('FILES.md', r'language/index\.md\)（計画(\d+)ページ、書いたページ(\d+)）', ['lang_plan', 'lang']),
    ('book/deep-dive/README.md', r'(\d+) ページを計画し、書いたページは (\d+) です', ['lang_plan', 'lang']),
    ('doc/adr/0013-language-deep-dive-series.md', r'ページの計画は (\d+) ページ\*\*（L1 (\d+)・L2 (\d+)・L3 (\d+)）', ['lang_plan', 'lang1', 'lang2', 'lang3']),
    ('book/deep-dive/language/index.md', r'全部で (\d+) ページを計画', ['lang_plan']),
    ('book/deep-dive/language/index.md', r'### L1 [^（\n]*（(\d+) ページ', ['lang1']),
    ('book/deep-dive/language/index.md', r'### L2 [^（\n]*（(\d+) ページ', ['lang2']),
    ('book/deep-dive/language/index.md', r'### L3 [^（\n]*（(\d+) ページ', ['lang3']),
    ('README.md', r'(three|four) deep-dive reference sets \(35 pages on ODE/DAE solvers, 40 on optimization, sweeps and identification, (\d+) on the physics', ['dd_sets', 'hvac']),
    ('README.md', r'確かめる問い (\d+) 本（(\d+) 問）。監査は (\d+) 回で確認済みの指摘 (\d+) 件', ['hvac_exfiles', 'hvac_q', 'hvac_audits', 'hvac_findings']),
    ('HANDOFF.md', r'掘り下げ資料(\d+)つ（ソルバー(\d+)ページ、最適化(\d+)ページ、熱流体・設備の物理(\d+)ページ', ['dd_sets', 'sol', 'opt', 'hvac']),
    ('HANDOFF.md', r'熱流体・設備の物理の演習(\d+)本（(\d+)問）、監査(\d+)回（確認済みの指摘(\d+)件）', ['hvac_exfiles', 'hvac_q', 'hvac_audits', 'hvac_findings']),
    ('FILES.md', r'hvac/index\.md\)（(\d+)ページ。', ['hvac']),
    ('FILES.md', r'掘り下げ資料(\d+)つ', ['dd_sets']),
    ('doc/reports/STATUS.md', r'熱流体・設備の物理の掘り下げ資料 (\d+) ページ（演習 (\d+) 本・(\d+) 問、監査 (\d+) 回・確認済みの指摘 (\d+) 件', ['hvac', 'hvac_exfiles', 'hvac_q', 'hvac_audits', 'hvac_findings']),
    ('doc/plan/rebuild.md', r'hvac/`、(\d+) ページ）', ['hvac']),
    ('doc/plan/book.md', r'hvac/`（(\d+) ページ）', ['hvac']),
    ('doc/adr/0011-hvac-deep-dive-series.md', r'(\d+) ページがそろい、(\d+) 回の監査', ['hvac', 'hvac_audits']),
    ('book/deep-dive/hvac/index.md', r'全部で (\d+) ページを計画', ['hvac_plan']),
    ('book/deep-dive/hvac/index.md', r'### L1 [^（\n]*（(\d+) ページ', ['hvac1']),
    ('book/deep-dive/hvac/index.md', r'### L2 [^（\n]*（(\d+) ページ', ['hvac2']),
    ('book/deep-dive/hvac/index.md', r'### L3 [^（\n]*（(\d+) ページ', ['hvac3']),
    ('book/deep-dive/solvers/index.md', r'(\d+) ページがそろっています', ['sol']),
    ('book/deep-dive/solvers/index.md', r'### L1 [^（\n]*（(\d+) ページ', ['sol1']),
    ('book/deep-dive/solvers/index.md', r'### L2 [^（\n]*（(\d+) ページ', ['sol2']),
    ('book/deep-dive/solvers/index.md', r'### L3 [^（\n]*（(\d+) ページ', ['sol3']),
    ('book/deep-dive/optimization/index.md', r'### L1 [^（\n]*（(\d+) ページ', ['opt1']),
    ('book/deep-dive/optimization/index.md', r'### L2 [^（\n]*（(\d+) ページ', ['opt2']),
    ('book/deep-dive/optimization/index.md', r'### L3 [^（\n]*（(\d+) ページ', ['opt3']),
]


def problems(rel, text, pattern, names, real):
    found = re.findall(pattern, text, re.M | re.S)
    if not found:
        return [f'{rel}: 数字の文が見つからない: {pattern}']
    out = []
    for hit in found:
        hit = (hit,) if isinstance(hit, str) else hit
        for number, name in zip(hit, names):
            number = {'three': 3, 'four': 4}.get(number, number)
            if int(number) != real[name]:
                out.append(f'{rel}: {name} は文書に {number}、実物は {real[name]}（{pattern}）')
    return out


class EntryDocsCountsTest(unittest.TestCase):
    def test_numbers_in_entry_docs_match_what_is_counted(self):
        real = actual()
        bad = []
        for rel, pattern, names in CHECKS:
            bad += problems(rel, read(rel), pattern, names, real)
        self.assertEqual(bad, [], '\n' + '\n'.join(bad))

    def test_counted_values_are_what_the_docs_were_written_for(self):
        # 数え方そのものの壊れ（glob の取りこぼしで 0 になる）で、文書との照合が通ってしまうのを防ぐ。下限だけ
        real = actual()
        for name, floor in (('jobs', 15), ('slides', 489), ('sol', 35), ('opt', 40), ('appx', 4), ('ch_nb', 36), ('dd', 33), ('chapters', 36), ('browser_tests', 8)):
            self.assertGreaterEqual(real[name], floor, name)
        self.assertEqual(real['nb'], real['ch_nb'] + real['dd'])
        self.assertEqual(real['sol'], real['sol1'] + real['sol2'] + real['sol3'])
        self.assertEqual(real['opt'], real['opt1'] + real['opt2'] + real['opt3'])
        self.assertEqual(real['hvac_plan'], real['hvac1'] + real['hvac2'] + real['hvac3'])
        self.assertGreaterEqual(real['hvac_plan'], 39)
        # 計画の行数と書いたページの数が同じ（39 ページすべて書いた）。掘り下げ資料は 4 つ（language/ が 28 ページすべて書き終えて加わった、S291）。演習は 16 本・117 問、監査は 9 回
        self.assertEqual(real['hvac'], real['hvac_plan'])
        self.assertEqual((real['dd_sets'], real['hvac_exfiles'], real['hvac_audits']), (4, 16, 9))
        self.assertGreaterEqual(real['hvac_q'], 117)
        self.assertGreaterEqual(real['hvac_findings'], 191)
        # 4 つ目の系列 language/（S248 の骨格、S249 から書き始め、S291 で 28 ページすべてを書いた）は、準備中のページが 0 になったので掘り下げ資料の数（4 つ）に入る。途中の系列は 0
        self.assertEqual(real['dd_planned'], 0)
        self.assertEqual(real['lang_plan'], real['lang1'] + real['lang2'] + real['lang3'])
        self.assertEqual((real['lang_plan'], real['lang1'], real['lang2'], real['lang3']), (28, 7, 13, 8))
        self.assertEqual(real['lang'], real['lang_plan'])

    def test_the_check_fails_on_the_stale_numbers_it_was_written_for(self):
        real = {'jobs': 15, 'sol': 35, 'opt': 40, 'nb': 62}
        stale = 'Checks run in GitHub Actions (13 jobs). ( 25 pages on ODE/DAE solvers, 27 on optimization'
        self.assertEqual(len(problems('x.md', stale, r'GitHub Actions \((\d+) jobs\)', ['jobs'], real)), 1)
        self.assertEqual(len(problems('x.md', stale, r'\( ?(\d+) pages on ODE/DAE solvers, (\d+) on optimization', ['sol', 'opt'], real)), 2)
        self.assertEqual(len(problems('x.md', 'no number sentence here', r'(\d+) marimo notebooks', ['nb'], real)), 1)
        self.assertEqual(problems('x.md', 'Checks run in GitHub Actions (15 jobs).', r'GitHub Actions \((\d+) jobs\)', ['jobs'], real), [])


if __name__ == '__main__':
    unittest.main()
