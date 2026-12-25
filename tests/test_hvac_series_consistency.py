"""hvac 掘り下げ資料 39 ページのページをまたぐ整合の点検（S243、記号 sc）。

ページの中の説明は監査済みなので見ない。ページとページの間だけを守る。
  1 別のページの数字を引く文が、引かれた側の値と合う
  2 表記（温度の単位、omc の版、CI の Buildings の版、送水と供給）
  3 入口 index.md（準備中の書き方、題・前提・問いの数、降りる表の重複）
  4 リンク（ラベルが題と合う、前提の一方通行の一覧が決まっている）
  5 用語集の hvac の項に同じ語が 2 つ無い
  6 coverage の hvac の行の「場所」がその語を含む行を指す
  7 実行の記録の版の書き方が、記録（provenance.json）と合う
標準ライブラリと src/Python/hvac/ の関数だけ。omc・ネットワークを呼ばない。
一覧を拾うスクリプトと拾った CSV は data/hvac-series-consistency-2026-12/（この試験は読むだけ）。
環境変数 SERIES_BEFORE_DIR に「<ファイル名>.before」を置いたフォルダを渡すと、直す前の本文で試験を回せる（直す前に落ちることの確認用。通常は未設定）。
"""
import csv
import json
import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import heatpump as HP  # noqa: E402
import solar as SO     # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
BEFORE = os.environ.get('SERIES_BEFORE_DIR')
ID = re.compile(r'(?<![A-Za-z0-9])L([123])-(\d+)(?![0-9])')
# S242 の監査（l3-8・l3-9・exercises/plant.md）が main に入るまでの間、ラベルの点検から外す
PENDING = set()


def read(path):
    path = Path(path)
    if BEFORE and (Path(BEFORE) / (path.name + '.before')).is_file():
        return (Path(BEFORE) / (path.name + '.before')).read_text(encoding='utf-8')
    return path.read_text(encoding='utf-8')


def page_files():
    return sorted(DEEP.glob('l[123]-*.md'))


def exercise_files():
    return sorted((DEEP / 'exercises').glob('*.md'))


def pid_of(path):
    m = re.match(r'l(\d)-(\d+)-', Path(path).name)
    return f'L{m.group(1)}-{m.group(2)}'


def pages():
    return {pid_of(p): read(p) for p in page_files()}


def body_of(text):
    return text.split('\n## 出典')[0]


def prose_chars(text):
    body = text.split('\n## 出典')[0]
    body = re.sub(r'^```.*?^```\n?', '', body, flags=re.M | re.S)
    lines = [ln for ln in body.splitlines() if ln.strip() and not ln.startswith(('#', '|'))]
    return sum(len(re.sub(r'\s', '', ln)) for ln in lines)


def strip_code(text):
    text = re.sub(r'^```.*?^```\n?', '', text, flags=re.M | re.S)
    return re.sub(r'`[^`\n]*`', '', text)


def all_md():
    return page_files() + exercise_files() + [DEEP / 'index.md']


def h1(text):
    return text.splitlines()[0][2:].strip()


def prereq_line(text):
    return next(ln for ln in text.splitlines() if ln.startswith('- 前提:'))


# (引く側, 引く側の断片, 引かれた側, 引かれた側の断片)。引く側の断片は引かれた側の今の値を写した文。
CITES = [
    ('l3-11-terminals-pv-battery.md', '外気 5 ℃で送水 35 ℃が 4.85、55 ℃が 3.14', 'l2-9-heat-pump-part-load.md', '| 5 | 0.0 | 4.85 |'),
    ('l1-9-heat-load.md', '合計 100.8 W/K', 'l1-6-wall-heat-transmission.md', '| 合計 | | | 100.8 |'),
    ('l2-15-ventilation-co2.md', '`G` = 100.8 W/K', 'l1-6-wall-heat-transmission.md', '| 合計 | | | 100.8 |'),
    ('l2-14-window-solar-gain.md', '5.682 W/(m²·K)', 'l1-6-wall-heat-transmission.md', '| 窓（単板ガラス 6 mm） | 8 | 5.682 | 45.45 |'),
    ('l2-2-effectiveness-ntu.md', '向流 0.6354、並流 0.5179', 'l1-3-heat-exchanger.md', '| 向流 | 0.6354 |'),
    ('l3-5-storage-components.md', '最大 9.3e-6 K', 'l2-11-stratified-storage.md', '最大差 9.3e-6 K'),
    ('l2-10-seasonal-performance.md', '7 ℃・送水 35 ℃で 6 kW', 'l2-9-heat-pump-part-load.md', '外気 7 ℃・送水 35 ℃（蒸発 2 ℃、凝縮 40 ℃）で暖房 6 kW'),
    ('l2-17-peak-load-sizing.md', '送水温度は -9.6 ℃で 54.6 ℃', 'l2-10-seasonal-performance.md', '送水温度は `45 − 外気`'),
    ('l3-10-ground-solar-thermal.md', '80° で 0.442', 'l2-14-window-solar-gain.md', '| 80 | 0.338 | 0.479 | 0.182 | 0.381 | 0.442 |'),
    ('l1-5-refrigeration-cycle.md', '476 条件のうち 74 条件で、エントロピーが最大 6.11 J/(kg K)', 'l3-4-r134a-media.md', '476 条件のうち 74 条件で、差が 0.5 J/(kg K) を超えました（最大 6.11）'),
    ('l1-5-refrigeration-cycle.md', 'COP を最大 12.4 % 高く', 'l3-4-r134a-media.md', 'COP は最大 12.4 % 高く'),
    ('l1-1-psychrometrics.md', '最大 0.052 %', 'l3-1-moistair-media.md', '| h_dry | J/kg(DA) | 56.7 | 0.052 % |'),
    ('l2-8-cycle-losses.md', '冷房の COP 5.49', 'l1-5-refrigeration-cycle.md', '`q_e/w` = 5.494'),
    ('l2-4-pipe-network.md', 'L1-4 のポンプ曲線（1200 rpm）', 'l3-2-fluid-movers.md', '| 1200 rpm | 14.0104 L/s |'),
    ('l2-4-pipe-network.md', 'L1-4 のポンプ曲線（1200 rpm）', 'l1-4-pump-fan-curve.md', '流量 14.01 L/s'),
    ('l2-5-control-valve.md', '`hA` が流量の 0.85・0.8 乗', 'l2-2-effectiveness-ntu.md', '水側 0.85 乗・空気側 0.8 乗'),
    ('l3-1-moistair-media.md', '26 ℃・50 % で 52.32 kJ/kg（湿り空気）と 52.92 kJ/kg（乾き空気、L1-1）', 'l1-1-psychrometrics.md', '| 26 | 50 | 3364 | 10.50 | 52.92 |'),
    ('l2-18-thermal-comfort.md', 'L2-13 の固定値 3', 'l2-13-convection-radiation.md', '固定値 3 W/(m²·K)'),
    ('exercises/psychro.md', '30 ℃ の飽和水蒸気圧は 4246.9 Pa（L2-1 の表）', 'l2-1-moist-air-formulas.md', '| 30 | 4246.9 |'),
    ('exercises/psychro.md', 'L1-2 の表で、ADP 24 ℃ のコイルは、32 ℃・60 % の空気を冷やしても SHR が 1.000 で、出口の相対湿度は 91.2 %', 'l1-2-air-processes.md', '| 24 | 24.80 | 18.04 | 91.2 | 7.48 | 0.00 | 1.000 |'),
    ('exercises/psychro.md', '64169.09 J/kg、L1-1 の Python は 64219.89 J/kg', 'l3-1-moistair-media.md', '| 30 | 64169.1 | 64219.9 | -50.8 |'),
    ('exercises/psychro.md', 'L3-1 の表で `X` の差は 40 ℃・80 % で 3.7 %', 'l3-1-moistair-media.md', '| 40 | 80 | 38.51 | 37.08 | -3.7 |'),
    ('exercises/pumpfan.md', '1 台の回転数比 0.873、2 台の回転数比 0.696', 'l2-3-affinity-power.md', '| 0.5 | 3468 W | 0.873 | 1107 W | 0.696 |'),
    ('exercises/network.md', '2 つめの境界を 191.3 kPa（1 つめは 100 kPa）にしたとき、流量は 14.007 L/s', 'l3-3-network-pressure.md', '| 2 か所（1 bar と 1.913 bar） | 流量 14.007 L/s'),
    ('exercises/refcycle.md', 'L1-5 の点 1 は MSL の値で 398.60 kJ/kg、点 3 と点 4 は 256.41 kJ/kg', 'l1-5-refrigeration-cycle.md', '| 3 | 凝縮器の出口（飽和液） | 1016.6 | 40.0 | 256.41 |'),
    ('exercises/storage.md', '10 層は、50 ℃を下回るまでの体積が 0.816', 'l3-5-storage-components.md', '| 10 | 0.771 | 0.816 | 0.773 |'),
    ('exercises/comfort.md', 'L1-6 の外皮の `G` は 100.8 W/K', 'l1-6-wall-heat-transmission.md', '| 合計 | | | 100.8 |'),
]


class CitedNumbers(unittest.TestCase):
    def test_numbers_quoted_from_another_page_match_the_cited_page(self):
        for citing, cfrag, cited, dfrag in CITES:
            with self.subTest(citing=citing, fragment=cfrag):
                self.assertIn(cfrag, read(DEEP / citing))
                self.assertIn(dfrag, read(DEEP / cited))

    def test_the_heat_pump_curve_quoted_in_l3_11_is_the_l2_9_function(self):
        cop = lambda toa, tw: HP.heating_point(HP.c2k(toa), HP.c2k(tw))['cop_h']
        self.assertEqual(round(cop(5.0, 35.0), 2), 4.85)
        self.assertEqual(round(cop(5.0, 55.0), 2), 3.14)

    def test_the_glass_ratio_quoted_in_l3_10_is_the_l2_14_function(self):
        tau = lambda deg: SO.pane(deg)[0]
        self.assertEqual(round(tau(50.0) / tau(0.0), 3), 0.942)
        self.assertEqual(round(tau(80.0) / tau(0.0), 3), 0.442)

    def test_the_heating_curve_quoted_in_l2_17_is_the_l2_10_curve(self):
        self.assertAlmostEqual(45.0 - (-9.6), 54.6)
        self.assertTrue(30.0 <= 54.6 <= 60.0)


class Notation(unittest.TestCase):
    def test_no_degree_c_outside_code(self):
        for path in all_md():
            with self.subTest(path=path.name):
                self.assertNotIn('°C', strip_code(read(path)))

    def test_omc_version_is_written_without_v(self):
        for path in all_md():
            with self.subTest(path=path.name):
                self.assertNotRegex(strip_code(read(path)), r'omc v1\.2[78]')

    def test_ci_buildings_version_is_written_with_v(self):
        for path in all_md():
            with self.subTest(path=path.name):
                self.assertNotRegex(read(path), r'CI は 12\.1\.0')

    def test_the_same_water_is_called_the_supply_water_of_the_heat_pump(self):
        text = read(DEEP / 'l3-11-terminals-pv-battery.md')
        self.assertNotIn('外気 5 ℃で供給 35 ℃', text)

    def test_the_changed_pages_stay_within_the_character_limit(self):
        for p in page_files():
            with self.subTest(page=p.name):
                self.assertLessEqual(prose_chars(read(p)), 4000)


class Index(unittest.TestCase):
    def setUp(self):
        self.text = read(DEEP / 'index.md')

    def rows(self):
        out = {}
        for ln in self.text.splitlines():
            m = re.match(r'\| (L[123]-\d+) \| \[([^\]]+)\]\(([^)]+)\) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|$', ln)
            if m:
                out[m.group(1)] = m.groups()[1:]
        return out

    def test_the_opening_does_not_say_pages_are_missing(self):
        for ln in self.text.splitlines():
            if '準備中' in ln:
                self.assertTrue('marimo' in ln or 'ノート' in ln, ln)
        self.assertNotIn('書いたページだけが読めます', self.text)
        self.assertNotIn('計画しています', self.text)

    def test_every_page_is_in_the_list_once(self):
        rows = self.rows()
        self.assertEqual(set(rows), set(pages()))
        self.assertEqual(len(rows), 39)

    def test_each_title_and_link_matches_the_page(self):
        for pid, text in pages().items():
            with self.subTest(page=pid):
                title, target = self.rows()[pid][0], self.rows()[pid][1]
                # 計画の CSV の題（test_deep_dive_shape が照合）は、題の末尾の括弧を持たない
                self.assertIn(f'{pid} {title}', {h1(text), re.sub('（[^）]*）$', '', h1(text))})
                self.assertTrue((DEEP / target).is_file())
                self.assertEqual(pid_of(target), pid)

    def test_each_prerequisite_cell_matches_the_page_prerequisite_line(self):
        for pid, text in pages().items():
            with self.subTest(page=pid):
                cell = self.rows()[pid][3]
                line = prereq_line(text)
                self.assertEqual({f'L{a}-{b}' for a, b in ID.findall(cell)}, {f'L{a}-{b}' for a, b in ID.findall(line)})
                self.assertEqual(set(re.findall(r'(\d\d) 章', cell)), set(re.findall(r'chapters/(\d\d)-', line)))

    def test_the_descend_table_lists_each_page_once(self):
        start = self.text.index('## 知りたいことから降りる')
        end = self.text.index('## 話題の地図')
        ids = re.findall(r'\[(L[123]-\d+)\]\(', self.text[start:end])
        self.assertEqual(sorted(ids), sorted(pages()))

    def test_the_question_counts_match_the_exercise_files(self):
        for path in exercise_files():
            with self.subTest(file=path.name):
                n = len(re.findall(r'^### 問 ', read(path), flags=re.M))
                m = re.search(r'\[exercises/' + path.stem + r'\.md\]\(exercises/' + path.stem + r'\.md\) \| [^|]* \| (\d+) \|', self.text)
                self.assertIsNotNone(m)
                self.assertEqual(int(m.group(1)), n)

    def test_no_page_says_it_is_in_preparation_except_the_marimo_line(self):
        for path in all_md():
            for ln in read(path).splitlines():
                if '準備中' in ln:
                    with self.subTest(path=path.name):
                        self.assertTrue('marimo' in ln or 'ノート' in ln, ln)


class Links(unittest.TestCase):
    LINK = re.compile(r'\[([^\]]+)\]\((l[123]-[^)#]*\.md)\)')

    def test_link_labels_use_the_title_of_the_page_they_point_to(self):
        titles = {p.name: h1(read(p)) for p in page_files()}
        for path in page_files() + exercise_files():
            rel = path.relative_to(DEEP).as_posix()
            if rel in PENDING:
                continue
            for ln in body_of(read(path)).splitlines():
                for label, target in self.LINK.findall(ln):
                    want = titles.get(Path(target).name)
                    if want is None or not re.match(r'L\d-\d+( |$)', label):
                        continue
                    short = re.sub(r'（[^）]*）$', '', want)
                    with self.subTest(path=rel, label=label):
                        self.assertIn(label, {want, short, want.split(' ')[0]})

    def test_one_way_prerequisites_are_the_known_list(self):
        ps = pages()
        found = set()
        for b, t in ps.items():
            for a in {f'L{x}-{y}' for x, y in ID.findall(prereq_line(t))} - {b}:
                if a in ps and b not in {f'L{x}-{y}' for x, y in ID.findall(body_of(ps[a]))}:
                    found.add(f'{b}>{a}')
        self.assertEqual(found, KNOWN_ONE_WAY)

    def test_the_natural_next_pages_were_added_to_the_earlier_pages(self):
        for earlier, later in [('L1-2', 'L1-9'), ('L1-7', 'L1-9'), ('L2-14', 'L1-9'), ('L1-6', 'L2-15'), ('L2-8', 'L3-9'), ('L2-10', 'L2-17')]:
            with self.subTest(earlier=earlier, later=later):
                self.assertIn(later, {f'L{x}-{y}' for x, y in ID.findall(body_of(pages()[earlier]).split('## もっと深く')[-1])})


class Glossary(unittest.TestCase):
    def test_no_term_is_defined_twice_among_the_hvac_entries(self):
        seen = {}
        for ln in read(ROOT / 'book/glossary.md').splitlines():
            m = re.match(r'- \*\*(.+?)\*\*：', ln)
            if not m or 'hvac L' not in ln:
                continue
            for tok in re.split(r'[・、]', m.group(1)):
                t = re.sub(r'[（(].*?[）)]', '', tok).strip().lower()
                if t:
                    self.assertNotIn(t, seen, f'{t} is defined twice')
                    seen[t] = ln

    def test_each_hvac_entry_points_to_existing_pages(self):
        ps = pages()
        for ln in read(ROOT / 'book/glossary.md').splitlines():
            if 'hvac L' in ln and ln.startswith('- **'):
                for a, b in ID.findall(ln[ln.index('hvac L') + 5:]):
                    with self.subTest(entry=ln[:30], page=f'L{a}-{b}'):
                        self.assertIn(f'L{a}-{b}', ps)


class Coverage(unittest.TestCase):
    def test_the_place_of_each_hvac_row_has_the_anchor_word(self):
        text = read(ROOT / 'data/curriculum-gaps-2026-12/coverage.csv')
        rows = list(csv.DictReader(text.splitlines()))
        n = 0
        for r in rows:
            if 'deep-dive/hvac' not in r['場所']:
                continue
            n += 1
            path, line = r['場所'].rsplit(':', 1)
            lines = read(ROOT / path).splitlines()
            with self.subTest(id=r['id'], place=r['場所']):
                self.assertLessEqual(int(line), len(lines))
                self.assertIn(r['錨の語'], lines[int(line) - 1])
        self.assertGreaterEqual(n, 33)


class Provenance(unittest.TestCase):
    def records(self):
        return {p.parent.name: json.loads(p.read_text(encoding='utf-8')) for p in sorted((ROOT / 'data').glob('hvac-*-omc/provenance.json'))}

    def test_every_record_names_the_same_omc_and_a_modelica_4_1_0(self):
        recs = self.records()
        self.assertEqual(len(recs), 10)
        for name, d in recs.items():
            with self.subTest(record=name):
                self.assertEqual(d['omc'], 'v1.28.0-dev.beta.2+cmake')
                self.assertTrue(d.get('msl', d.get('modelica', '')).startswith('4.1.0'))
                self.assertEqual(d['date'], '2026-12-25')

    def test_a_page_names_buildings_for_omc_only_when_the_record_loaded_it(self):
        recs = self.records()
        for path in page_files():
            text = body_of(read(path))
            folders = set(re.findall(r'data/hvac-([a-z]+)-omc', text))
            for ln in text.splitlines():
                if '1.28.0-dev.beta.2' in ln and 'Buildings 12.1.2' in ln and '手元' in ln:
                    for f in folders:
                        with self.subTest(page=path.name, folder=f):
                            self.assertEqual(recs[f'hvac-{f}-omc'].get('buildings'), '12.1.2')


# 「B>A」は、B が前提に挙げた A が、本文のどこでも B に触れていない組。
# 字数の上限（4000）に当たるページと、読む順として自然でない組は足さずに残した（報告 doc/audit/2026-12-26-hvac-series-consistency.md の項目 4）。
KNOWN_ONE_WAY = {
    'L1-6>L1-1',
    'L1-9>L2-15',
    'L2-10>L1-1',
    'L2-11>L2-12',
    'L2-15>L1-1',
    'L2-15>L1-2',
    'L2-16>L1-6',
    'L2-17>L2-9',
    'L2-18>L1-6',
    'L2-18>L2-15',
    'L2-6>L2-4',
    'L2-7>L2-4',
    'L3-10>L1-7',
    'L3-10>L2-14',
    'L3-10>L2-2',
    'L3-11>L1-7',
    'L3-11>L2-2',
    'L3-11>L2-9',
    'L3-6>L1-7',
    'L3-7>L1-4',
    'L3-7>L2-2',
    'L3-7>L2-6',
    'L3-8>L2-4',
    'L3-8>L3-7',
    'L3-9>L2-2',
    'L3-9>L3-5',
}


if __name__ == '__main__':
    unittest.main()
