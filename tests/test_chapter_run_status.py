"""章の本文が書く実行の区分（「未実行」「実行した」「CI で実行」）を、CI のログの写し・ci.yml・試験のソースに当てる（S190）。

標準ライブラリだけ、通信しない、omc・cargo を呼ばない。記録は data/chapter-run-status-2026-12/（手で写した行と、手元の実行の結果）。

- 1: 章が「CI で実行」と書く試験は、ci.yml の決まったジョブの step から実際に呼ばれる。件数は写したログの行、試験のソースの件数と合う（data/.../ci_claims.csv）
- 2: 章が「CI は未実行」と書くもの（XSD つきの SSP の検査、ClaRa、Rumoca v0.11、OMPython、VCLib）は、ci.yml のどのジョブにも無い
- 3: 02 章は、15 ジョブ全部の成功を run 51244138043 で確かめたと書く（S120 の作業記録には 15 ジョブの結果が無い）
- 4: 03・04・06 章の説明用スニペットは、手元の omc 1.27.2 で動かした（章の code block と snippets.mo が一致する）
- 5: 29 章の「Rust 自体は手元で未実行」は、手元の cargo 1.99.1 で 7 件成功（S008 の記録と同じ）
- 6: 22 章の「FMPy を手元の環境に入れていない」は 21 章の手元の書き出し・照合と食い違う。32 章の「omc は手元で動かしていない」は 21 章・手元の書き出しと食い違う。23 章の図解の見出しは S189 の後も古い
- 字数: 7 章の字（doc/sessions/S047-book-plan/inventory.py と同じ数え方）は、型の上限か、上限を超えている章は直す前の値を超えない
"""
import csv
import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CH = ROOT / 'book/chapters'
DATA = ROOT / 'data/chapter-run-status-2026-12'
CI = ROOT / '.github/workflows/ci.yml'
RUN = '51244138043'


def text(path):
    return Path(path).read_text(encoding='utf-8')


def chapter(n):
    return text(next(CH.glob(f'{n:02d}-*.md')))


def rows(name):
    return list(csv.DictReader(text(DATA / name).splitlines()))


def executable_lines(t):
    return [l for l in t.splitlines() if not l.lstrip().startswith('#')]


def ci_jobs():
    """ジョブ名 -> コメント行を除いた本文。"""
    t = text(CI).split('\njobs:\n', 1)[1]
    parts = re.split(r'^  ([a-z][a-z-]*):\n', t, flags=re.M)[1:]
    return {n: '\n'.join(executable_lines(b)) for n, b in zip(parts[::2], parts[1::2])}


class T(unittest.TestCase):
    def assertIn(self, a, b, msg=None):
        self.assertTrue(a in b, msg or f'無い: {a[:80]}')

    def assertNotIn(self, a, b, msg=None):
        self.assertTrue(a not in b, msg or f'残っている: {a[:80]}')


class CiClaims(T):
    """1・2: 章が CI について書くことを、ci.yml・試験のソース・写したログと突き合わせる。"""

    @classmethod
    def setUpClass(cls):
        cls.claims = rows('ci_claims.csv')
        cls.results = {r['key']: r['value'] for r in rows('ci_results.csv')}
        cls.jobs = ci_jobs()
        import json
        cls.groups = json.loads(text(ROOT / 'tests/validation_groups.json'))

    def test_every_quote_is_in_its_chapter(self):
        for c in self.claims:
            ch = chapter(int(c['chapter']))
            self.assertIn(c['quote'], ch, f"{c['id']}（{c['chapter']} 章）: {c['quote'][:50]}")
            if c['chapter_number']:
                self.assertIn(c['chapter_number'], ch, f"{c['id']}: {c['chapter_number']}")

    def test_the_job_runs_what_the_chapter_says_it_runs(self):
        for c in (c for c in self.claims if c['kind'] == 'ci'):
            self.assertIn(c['job'], self.jobs, c['id'])
            for p in c['ci_yml_patterns'].split(';'):
                self.assertIn(p, self.jobs[c['job']], f"{c['id']}: ci.yml の {c['job']} ジョブに無い: {p}")

    def test_the_copied_log_value_is_the_number_in_the_chapter(self):
        for c in (c for c in self.claims if c['kind'] == 'ci' and c['chapter_number']):
            logged = float(self.results[c['result_key']])
            shown = float(c['chapter_number'])
            self.assertTrue(abs(logged - shown) <= 5e-3 * abs(logged), f"{c['id']}: ログ {logged}、章 {shown}")
        for c in (c for c in self.claims if c['kind'] == 'ci'):
            self.assertIn(c['result_key'], self.results, c['id'])

    def test_a_test_group_the_chapter_cites_is_run_by_the_job_and_its_count_is_the_logged_count(self):
        for c in (c for c in self.claims if c['test_group']):
            files = self.groups[c['test_group']]
            flag = f"--{c['test_group']}"
            self.assertTrue(any(flag in l for l in self.jobs[c['job']].splitlines() if 'validate_all.py' in l), f"{c['id']}: {flag}")
            n = sum(len(re.findall(r'^\s+def test_', text(ROOT / 'tests' / f), re.M)) for f in files)
            self.assertEqual(n, int(self.results[c['result_key']]), f"{c['id']}: 群 {c['test_group']} の試験の数とログの PASS")

    def test_cargo_test_of_the_modbus_crate_is_in_the_rust_job_and_the_sources_hold_the_logged_count(self):
        c = next(c for c in self.claims if c['id'] == 'c41')
        self.assertIn(c['ci_yml_patterns'], self.jobs['rust'])
        n = len(re.findall(r'#\[test\]', text(ROOT / 'src/Rust/esp32-modbus/src/lib.rs')))
        self.assertEqual(n, int(self.results['rust.esp32.passed']))

    def test_what_the_chapters_call_not_run_in_ci_is_in_no_job(self):
        for c in (c for c in self.claims if c['kind'] == 'not_in_ci'):
            words = c['ci_yml_patterns'].lower()
            if c['job']:   # 特定のジョブに無いこと（XSD は --xsd が fmi ジョブに無く、ログも「XSD not checked」）
                self.assertNotIn(words, self.jobs[c['job']].lower(), c['id'])
                self.assertEqual(self.results[c['result_key']], 'XSD not checked')
            else:
                every = '\n'.join(executable_lines(text(CI))).lower()
                self.assertNotIn(words, every, f"{c['id']}: ci.yml の step に {words} がある")
        for rel in ('requirements-fmi.txt', 'requirements-marimo.txt', 'requirements-browser.txt', 'scripts/requirements-slides.txt',
                    'src/Python/controls/requirements-protocols.txt', 'src/Python/precice/requirements.txt'):
            self.assertNotIn('ompython', text(ROOT / rel).lower(), rel)


class LatestRun(T):
    """3: 15 ジョブ全部の成功を run 51244138043 で確かめた。"""

    def test_the_fifteen_jobs_of_ci_yml_all_succeeded_in_the_run_the_chapter_cites(self):
        listed = rows('ci_jobs.csv')
        self.assertEqual(sorted(r['job'] for r in listed), sorted(ci_jobs()))
        self.assertEqual({(r['run'], r['conclusion']) for r in listed}, {(RUN, 'success')})
        self.assertEqual(len(listed), 15)

    def test_chapter_2_cites_it_and_no_longer_points_at_a_work_log_that_has_no_such_result(self):
        ch = chapter(2)
        self.assertIn(f'15 ジョブ全部の成功は run {RUN}', ch)
        self.assertNotIn('15 ジョブの結果は S120 の作業記録に書く', ch)
        s120 = text(next((ROOT / 'log/work').glob('*-s120-*.md')))
        self.assertNotIn('15 ジョブ', s120.split('CI の結果')[1])   # 作業記録は「親が確かめる」とだけ書き、結果は無い


class OmcSnippets(T):
    """4: 説明用のスニペットは手元の omc 1.27.2 で動かした。章の code block は snippets.mo と同じ。"""

    @classmethod
    def setUpClass(cls):
        cls.snip = text(DATA / 'snippets.mo')
        cls.r = {r['id']: r['result'] for r in rows('omc_snippets.csv')}

    def blocks(self, n):
        return re.findall(r'```modelica\n(.*?)```', chapter(n), re.S)

    def test_the_recorded_results(self):
        self.assertEqual(self.r['twice_value'], '6.0')
        self.assertIn('21 equation(s) and 21 variable(s)', self.r['no_ground_check'])
        self.assertIn('Failed to build model', self.r['no_ground_simulate'])
        self.assertIn('200.0', self.r['variant_power'])
        self.assertIn('100.0', self.r['consumer_power'])

    def test_the_code_blocks_of_the_chapters_are_what_was_run(self):
        for n, first in ((3, 'function twice'), (6, 'partial model Source')):
            bl = [b for b in self.blocks(n) if b.startswith(first)]
            self.assertEqual(len(bl), 1, n)
            self.assertIn(bl[0].strip(), self.snip, f'{n} 章の code block が snippets.mo に無い')

    def test_chapter_3_says_twice_was_run(self):
        ch = chapter(3)
        self.assertNotIn('`twice`（未実行）', ch)
        self.assertNotIn('このスニペットは実行していません', ch)
        self.assertIn('`twice(3.0)` は 6.0', ch)
        self.assertIn('説明用で、`package.mo` に無く、手元の omc で実行しました', ch)

    def test_chapter_4_says_what_the_three_pin_and_the_no_ground_models_gave(self):
        ch = chapter(4)
        self.assertNotIn('説明用で未実行', ch)
        self.assertNotIn('| 本文と演習の説明用 | 未実行 |', ch)
        row = next(l for l in ch.splitlines() if l.startswith('| 3 端子の式、基準電位の無い model'))
        for s in ('omc 1.27.2', '2026-12-23', '21 と 21', 'simulate は失敗'):
            self.assertIn(s, row)
        self.assertIn('21 変数と 21 本で合うが simulate は失敗', ch)

    def test_chapter_6_says_the_snippets_were_run_and_what_they_gave(self):
        ch = chapter(6)
        self.assertNotIn('動くか不明', ch)
        self.assertNotIn('次は説明用で、実行していません', ch)
        row = next(l for l in ch.splitlines() if l.startswith('| `Source`・`Consumer` のスニペット'))
        for s in ('`Variant` は 200 W', '手元で実行', 'omc 1.27.2'):
            self.assertIn(s, row)
        self.assertNotIn('の意図です', ch)

    def test_no_copy_keeps_the_old_row(self):
        for rel, old in (('book/figures/explainers/ch03-declaration-equation-count.src.html', 'twice、Tank、Bad'),
                         ('book/figures/explainers/ch03-declaration-equation-count.html', 'twice、Tank、Bad'),
                         ('book/figures/explainers/ch04-connection-equations.src.html', '未実行（説明用）'),
                         ('book/figures/explainers/ch04-connection-equations.html', '未実行（説明用）'),
                         ('src/marimo/ch06_package_design.py', 'のスニペットは未実行')):
            self.assertNotIn(old, text(ROOT / rel), rel)


class CargoRanHere(T):
    """5: 29 章の「Rust 自体は手元で未実行」。手元の cargo は 2026-12-23 に 7 件成功した（cargo はここでは呼ばない）。"""

    def test_the_record_and_the_sources(self):
        r = rows('local_cargo.csv')[0]
        self.assertEqual((r['crate'], r['cargo'], r['passed'], r['failed'], r['date']), ('esp32-modbus', '1.99.1', '7', '0', '2026-12-23'))
        self.assertEqual(len(re.findall(r'#\[test\]', text(ROOT / 'src/Rust/esp32-modbus/src/lib.rs'))), 7)

    def test_the_chapter_says_the_rust_tests_ran_here(self):
        ch = chapter(29)
        self.assertNotIn('Rust 自体は手元で未実行', ch)
        self.assertNotIn('Rust は手元で未実行', ch)
        row = next(l for l in ch.splitlines() if l.startswith('| RTU の枠と CRC'))
        for s in ('Rust 自体は手元で 7 件成功', 'cargo 1.99.1', '2026-12-23', 'run 44459563568', 'S008 の 7 件'):
            self.assertIn(s, row)
        self.assertIn('Rust は手元で 7 件成功', ch.split('- 確認日')[1])


class OtherChaptersAgree(T):
    """6: 21 章は手元で omc の書き出しと FMPy の照合をした（S074）。22・32 章と図解がそれと食い違わない。"""

    def test_the_local_export_is_recorded(self):
        self.assertIn('ThermalPlant.fmu built', {r['id']: r['result'] for r in rows('omc_snippets.csv')}['thermal_plant_export'])

    def test_chapter_22_says_what_this_chapter_did_not_run(self):
        ch = chapter(22)
        self.assertNotIn('FMPy を手元の環境に入れていない', ch)
        self.assertIn('- FMU の実行は CI の記録で、この章では手元で動かしていない。', ch)
        row = next(l for l in ch.splitlines() if l.startswith('| この章の手元での FMU の実行'))
        self.assertIn('21 章', row)
        self.assertNotIn('FMPy を手元の環境に入れていない', text(ROOT / 'book/exercises/22-python-fmu.md'))

    def test_chapter_32_says_omc_wrote_the_fmu_here(self):
        ch = chapter(32)
        self.assertNotIn('omc export.mos`）で、手元で動かしていない', ch)
        self.assertIn('omc export.mos`）で、手元でも書き出せた。', ch)

    def test_the_explainers_headings_do_not_say_that_nothing_ran_here(self):
        for rel in ('ch22-fmu-call-flow', 'ch23-rust-ownership-order'):
            for ext in ('.src.html', '.html'):
                t = text(ROOT / 'book/figures/explainers' / (rel + ext))
                self.assertNotIn('、手元では動かしていない', t, rel + ext)
        self.assertIn('Rust の実 FMU の試験は CI の記録、手元ではモック試験だけ', text(ROOT / 'book/figures/explainers/ch23-rust-ownership-order.src.html'))


class CharacterCeiling(T):
    """字数: 上限の内側の章は型の上限（B 4000・C 3500）を超えず、上限を超えている章（29 は B で 5460、32 は A で 5652）は直す前の値を超えない。"""

    CEILING = {2: 3500, 3: 4000, 4: 4000, 6: 3500, 22: 4000, 29: 5460, 32: 5652}

    def test_no_chapter_grows(self):
        spec = importlib.util.spec_from_file_location('inventory', ROOT / 'doc/sessions/S047-book-plan/inventory.py')
        inv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(inv)
        now = {r['n']: r['字'] for r in inv.inventory()}
        grown = {n: (b, now[n]) for n, b in self.CEILING.items() if now[n] > b}
        self.assertEqual(grown, {})


class StatedCounts(T):
    """28・33 章が「手元で実行」と書く試験の件数は、試験のソースの件数と合う（2026-12-23 に手元で 5 件・2 件 OK を確かめた）。"""

    def test_counts(self):
        for n, f, k in ((28, 'test_controls_extended.py', 5), (33, 'test_controls_learning.py', 2)):
            self.assertEqual(len(re.findall(r'^\s+def test_', text(ROOT / 'tests' / f), re.M)), k)
            self.assertIn(f'{k} 件が通る（手元で実行）', chapter(n))


if __name__ == '__main__':
    unittest.main()
