"""Modelica 言語と道具の掘り下げ資料 tools（L3-5 ライブラリの規約、L3-7 OMEdit の使い方、S282）の試験。標準ライブラリだけ、通信しない。

読むだけのページなので、omc も OMEdit も MSL も読まない（CI に MSL の写しは無い）。
- 記録（data/language-tools/）の中の関係。MSL を数えた値は記録から読み、ページの数字と照合する
- この教材のライブラリの表（own_library.csv）を、ファイルから計算し直した値と照合する。別の数え方でも確かめる
- msl_lines.csv の行番号と、ページが引く path:line。リポジトリの中のファイルの行は、実際に読む
- 変換の規則の書き換え（apply_rule）、package.order の判定、名前の判定
- ページの主張を 1 つずつ。L3-7 に「GUI は確かめていない」と版の明記があること。画像を足していないこと
- 演習の解答の数字の再計算
"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'tests'))
import tools as T  # noqa: E402
import test_deep_dive_shape as S  # noqa: E402

DATA = ROOT / 'data/language-tools'
PAGES = ROOT / 'book/deep-dive/language'
P5 = PAGES / 'l3-5-library-conventions.md'
P7 = PAGES / 'l3-7-omedit.md'
EXERCISES = PAGES / 'exercises/tools.md'
PKG = ROOT / 'src/Modelica/ModelicaLearningJP'


def text(p):
    return p.read_text(encoding='utf-8')


def plain(s):
    return s.replace('`', '')


MSL = {r['key']: int(r['value']) for r in T.read_rows('msl_counts.csv')}
CONV = {r['key']: int(r['value']) for r in T.read_rows('conversion.csv')}
OME = {r['key']: int(r['value']) for r in T.read_rows('omedit_counts.csv')}
ANCHOR = {r['key']: (r['file'], int(r['line']), r['text']) for r in T.read_rows('msl_lines.csv')}
OWN = {r['id']: r for r in T.read_rows('own_library.csv')}
PAGE5, PAGE7, EX = text(P5), text(P7), text(EXERCISES)


def table_rows(page):
    return [[c.strip() for c in l.strip().strip('|').split(' | ')] for l in page.splitlines() if l.startswith('| ') and not l.startswith('| ---')]


class Records(unittest.TestCase):
    def test_the_standard_library_counts_are_consistent(self):
        self.assertEqual(MSL['order_files'], MSL['package_mo_dirs'])
        self.assertEqual(MSL['order_dirs_equal'], 1)
        self.assertEqual(MSL['order_lists_all_children'], MSL['order_files'])
        self.assertEqual(MSL['guide_first'], MSL['guide_lists'])
        self.assertLessEqual(MSL['function_lower'], MSL['function_files'])
        self.assertLessEqual(MSL['other_upper'], MSL['other_files'])
        self.assertEqual(MSL['other_files'] - MSL['other_upper'], MSL['other_lower_type'])      # 小文字始まりの function 以外は、type だけ
        self.assertLessEqual(MSL['function_files'] + MSL['other_files'], MSL['mo_files'])
        self.assertEqual(CONV['calls_total'], sum(CONV[k] for k in ('convertClass', 'convertElement', 'convertModifiers', 'convertMessage')))
        self.assertEqual((CONV['none_from_versions'], CONV['from_versions']), (1, 7))

    def test_every_anchor_is_a_distinct_line_with_text_and_the_records_are_well_formed(self):
        self.assertEqual(len(ANCHOR), len(T.ANCHORS))
        for key, (rel, line, expect) in ANCHOR.items():
            self.assertGreater(line, 0, key)
            self.assertTrue(expect, key)
        self.assertEqual({(r['file'], r['line']) for r in T.read_rows('msl_lines.csv')}.__len__(), len(ANCHOR))      # 同じ行を 2 度引かない
        for name in ('msl_counts.csv', 'conversion.csv', 'omedit_counts.csv'):
            rows = T.read_rows(name)
            self.assertEqual(len({r['key'] for r in rows}), len(rows), name)

    def test_the_own_library_table_is_what_the_files_say(self):
        self.assertEqual([tuple(r.values()) for r in T.read_rows('own_library.csv')], T.own_rows())

    def test_the_own_library_counts_again_a_second_way(self):
        pkg, plant = text(PKG / 'package.mo'), text(ROOT / 'src/Modelica/ThermalPlant/ThermalPlant.mo')
        order = text(PKG / 'package.order').split()
        models = re.findall(r'^  model (\w+)', pkg, re.M)
        self.assertEqual((len(models), len(order), order == models), (8, 8, True))
        self.assertEqual(len(re.findall(r'^\s*parameter ', pkg + plant, re.M)), 17)
        self.assertEqual(len(re.findall(r'^\s*parameter [^;]*=[^;]*;', pkg + plant, re.M)), 17)      # 17 個すべてが宣言式を持つ
        self.assertEqual((pkg.count('connect('), pkg.count('Placement'), pkg.count('Line(')), (12, 0, 0))
        self.assertEqual(len(re.findall(r'^  end \w+;\n\n', pkg, re.M)), 6)          # 継ぎ目 7 個のうち、空行があるのは 6 個
        self.assertIn('parameter Real V(unit="V")', pkg)
        self.assertNotRegex(re.sub(r'uses\(Modelica\(version="4.1.0"\)\)', '', pkg + plant), r'\bversion\b')
        self.assertIn('"initial temperature', plant)
        statuses = [r['status'] for r in OWN.values()]
        self.assertEqual((statuses.count('守る'), statuses.count('守らない'), statuses.count('該当せず'), len(statuses)), (5, 7, 2, 14))

    def test_a_mutated_table_would_not_match(self):
        rows = [list(r) for r in T.own_rows()]
        rows[0][3] = '守らない'
        self.assertNotEqual([tuple(r) for r in rows], T.own_rows())

    def test_the_repository_lines_the_pages_cite_exist(self):
        for page in (PAGE5, PAGE7):
            for name, line in re.findall(r'`?(\d\d-[a-z0-9-]+\.md):(\d+)`?', page):
                self.assertLessEqual(int(line), len(text(ROOT / 'book/chapters' / name).splitlines()), name)
        self.assertTrue(text(ROOT / 'book/chapters/06-design.md').splitlines()[10].startswith('## 原理: 部品に分ける単位とパッケージの構成'))
        self.assertTrue(text(ROOT / 'book/chapters/07-msl.md').splitlines()[83].startswith('## 数値例 2: 要求した版と、読み込まれた版'))
        self.assertTrue(text(ROOT / 'book/chapters/02-environment.md').splitlines()[101].startswith('OpenModelica は公式の手順で入れます'))
        self.assertIn('IDE の OMEdit は [19](19-ide-history.md) に任せます', text(ROOT / 'book/chapters/02-environment.md').splitlines()[101])      # 02 章の OMEdit は 1 文だけ
        pkg = text(PKG / 'package.mo').splitlines()
        self.assertEqual([l.strip().startswith('connect(') for l in pkg[69:73]], [True] * 4)      # package.mo:70〜73（RCComponents）
        self.assertIn('RCComponents', pkg[63])


class Pages(unittest.TestCase):
    def test_shape_and_length(self):
        refs = S.reference_urls()
        for p in (P5, P7):
            self.assertEqual(S.check_page(p, refs), [], p.name)
        self.assertLessEqual(S.prose_chars(PAGE5), 3950)
        self.assertGreaterEqual(S.prose_chars(PAGE7), 2500)
        self.assertLessEqual(S.prose_chars(PAGE7), 3900)

    def test_l35_numbers_come_from_the_records(self):
        body = PAGE5
        for k in ('order_files', 'package_mo_dirs', 'guide_first', 'function_files', 'function_lower', 'other_files', 'other_upper', 'mo_files'):
            if k != 'mo_files':
                self.assertIn(str(MSL[k]), body, k)
        self.assertIn(f"関数 {MSL['function_files']} 個のうち {MSL['function_lower']} 個", body)
        self.assertIn(f"{MSL['other_files']} 個のうち {MSL['other_upper']} 個", body)
        self.assertIn(f"例外は関数 {MSL['function_files'] - MSL['function_lower']} 個と `type` {MSL['other_lower_type']} 個", body)
        self.assertIn(f"`package.order` は {MSL['order_files']} 個で、`package.mo` を持つ {MSL['package_mo_dirs']} 個のフォルダと過不足なく対応し、{MSL['order_lists_all_children']} 個すべてが子を全部載せます", body)
        self.assertIn(f"`UsersGuide` を載せる {MSL['guide_lists']} 個は、{MSL['guide_first']} 個とも先頭が `UsersGuide`", body)
        for k in ('Interfaces', 'Utilities', 'Examples', 'UsersGuide', 'Components', 'Sensors', 'Sources', 'Icons', 'BaseClasses', 'Types'):
            self.assertIn(f"`{k}` {MSL['dir_' + k]}", body, k)
        self.assertIn(f"変換スクリプトは {CONV['script_lines']} 行で、行頭の呼び出しは `convertClass` {CONV['convertClass']}・`convertElement` {CONV['convertElement']}・`convertModifiers` {CONV['convertModifiers']}・`convertMessage` {CONV['convertMessage']}、計 {CONV['calls_total']}", body)
        self.assertIn(f"{CONV['from_versions']} つの版を挙げる", body)
        self.assertIn(f"| 変換スクリプトの行数と、行頭の呼び出し | {CONV['script_lines']}・{CONV['calls_total']}（173・101・29・21） |", body)

    def test_the_own_library_table_on_the_page_is_the_record(self):
        rows = [r for r in table_rows(PAGE5) if len(r) == 3 and r[2] in ('守る', '守らない', '該当せず')]
        self.assertEqual(len(rows), len(OWN))
        for page_row, rec in zip(rows, OWN.values()):
            self.assertEqual(plain(page_row[1]), plain(rec['ours']), rec['id'])
            self.assertEqual(page_row[2], rec['status'], rec['id'])
            self.assertEqual(plain(page_row[0]).split('（')[0], plain(rec['convention']).split('（')[0], rec['id'])
        self.assertIn('表の 14 行） | 5・7・2 |', PAGE5)

    def test_cited_lines_are_the_recorded_lines(self):
        by_file = {}
        for rel, line, _ in ANCHOR.values():
            by_file.setdefault(rel.split('/')[-1], set()).add(line)
        cited = set(int(n) for n in re.findall(r'`:(\d+)`', PAGE5)) | set(int(n) for n in re.findall(r'(?:Conventions|ReleaseNotes|Connectors)\.mo:(\d+)', PAGE5))
        self.assertTrue(cited)
        for n in cited:
            self.assertTrue(any(n in lines for lines in by_file.values()), n)
        for n in (273, 56, 1950, 344):
            self.assertIn(n, by_file['ConvertModelica_from_3.2.3_to_4.0.0.mos'])
            self.assertIn(f'{n} 行' if n != 273 else f'mos:{n}', PAGE5)
        self.assertEqual(sorted(l for l in by_file['ConvertModelica_from_3.2.3_to_4.0.0.mos'] if 263 <= l <= 265), [263, 265])
        self.assertIn('263〜265 行', PAGE5)
        self.assertEqual(sorted(by_file['package.mo']), [7, 8, 11, 12, 13, 14])
        for n in (884, 885, 887, 893, 898, 899, 746, 833, 843, 1144):
            self.assertIn(n, by_file['Conventions.mo'])
        self.assertEqual({'package.mo': ('version="4.1.0"', 'versionDate="2025-05-23"', 'noneFromVersion="4.0.0"')}['package.mo'], tuple(ANCHOR[k][2] for k in ('msl_version', 'msl_version_date', 'msl_none_from')))
        self.assertIn('`version="4.1.0"`・`versionDate="2025-05-23"`（7〜8 行）', PAGE5)

    def test_l35_claims(self):
        # 仕様の言い方を、言い切りすぎない（読んだ範囲の文だけ）
        self.assertIn('MODELICAPATH', PAGE5)
        self.assertIn('順は道具しだいで、警告が出てよい', PAGE5)
        self.assertIn('仕様は無いことを誤りとしません', PAGE5)
        self.assertIn('変換は何でも直す', PAGE5)
        self.assertIn('これは読みで、MSL の定義ではありません', PAGE5)
        self.assertIn('コネクタの変更を別の枠で書いた文は見つけていません【未確認】', PAGE5)
        self.assertIn('なぜ 0.7 なのかは読んだ範囲に無く【未確認】', PAGE5)
        self.assertIn('結果は変わりえて', PAGE5)
        self.assertIn('非互換のおそれがある変更が 18 件', PAGE5)
        self.assertIn('直していません', PAGE5)
        self.assertEqual(T.ANCHORS[[a[0] for a in T.ANCHORS].index('notes_410_changes')][3], '18 potentially non-backwards-compatible')
        self.assertNotIn('![', PAGE5)

    def test_l37_says_it_did_not_run_the_gui_and_names_the_version(self):
        head = PAGE7.split('## 画面の作り')[0]
        self.assertIn('動かしていません', head)
        self.assertIn('v1.27.2', head)
        self.assertIn('1.28.0-dev.beta.2', head)
        self.assertIn('【未確認】', head)
        self.assertIn('画面の写しは作らず、手引きの図は写さず、リンクだけにします', head)
        sources = PAGE7.split('## 出典')[1]
        self.assertIn('OMEdit の画面をこの教材は動かしていません', head)
        self.assertIn('OMEdit・omc は動かしていない', sources)
        self.assertIn('画面は動かしていないので、手引きの記述が実際の画面と合うかも未確認', sources)
        self.assertIn('/1.27/omedit.html', sources)

    def test_l37_numbers_and_claims_come_from_the_record(self):
        self.assertIn(f"| ドッキングできるブラウザ・perspective | {OME['browsers']}・{OME['perspectives']} |", PAGE7)
        self.assertIn(f"| メニューの節・Simulation メニューの項目 | {OME['menus']}・{OME['simulation_menu_items']} |", PAGE7)
        self.assertIn(f"| Messages Browser の誤りの種類 | {OME['message_kinds']} |", PAGE7)
        self.assertIn(f"| Options の節 | {OME['options_sections']} |", PAGE7)
        self.assertIn(f"{OME['browsers']} つのブラウザ", PAGE7)
        self.assertIn(f"{OME['perspectives']} つの perspective", PAGE7)
        self.assertIn(f"| 作図の種類（Time Plot・Plot Parametric・Array Plot・Array Parametric Plot・Diagram Window） | {OME['plot_sections']} |", PAGE7)
        self.assertIn(f"誤りの種類は {OME['message_kinds']} つ", PAGE7)
        self.assertEqual(OME['simulation_phases'], 3)
        self.assertIn('3 つの層', PAGE7)
        self.assertIn('3 段', PAGE7)
        # 「章に出てこない」は、取得した本文を数えた記録（0 回）が根拠
        self.assertEqual((OME['guide_Placement'], OME['guide_HideResult'], OME['guide_connect_call'], OME['guide_preferredView']), (0, 0, 0, 1))
        self.assertIn('`HideResult` は章に出てこない【未確認】', PAGE7)
        self.assertIn('手引きは書き込みを述べない【未確認】', PAGE7)
        self.assertIn('この章に、部品のパラメータを入れる手順は無い', PAGE7)
        self.assertIn('`connect` を 12 個手で書き', PAGE7)

    def test_l37_table_row_for_every_step_the_page_promises(self):
        steps = [r[0] for r in table_rows(PAGE7) if len(r) == 4]
        self.assertEqual(steps[1:], ['クラスを作る', 'ファイルを開く', '部品を置く', 'つなぐ', 'パラメータを入れる', '検査する', '実行する', '結果を作図する', 'ライブラリを読む'])

    def test_no_image_is_added(self):
        for p in (P5, P7, EXERCISES):
            body = text(p)
            self.assertNotIn('![', body, p.name)
            self.assertNotRegex(body, r'<img\b', p.name)
        self.assertEqual([p.name for p in DATA.iterdir() if p.suffix.lower() in ('.png', '.svg', '.jpg', '.jpeg', '.gif', '.bmp', '.webp')], [])


class Functions(unittest.TestCase):
    def test_order_verdict(self):
        classes = text(PKG / 'package.order').split()
        self.assertEqual(T.order_verdict(classes, classes), '同じ順（定まる）')
        self.assertEqual(T.order_verdict(classes[::-1], classes), '集合は同じで順序が違う（定まるが、package.mo の相対順と違う）')
        self.assertEqual(T.order_verdict(classes[1:], classes), '載せ方が合わない（順序は道具ごと。警告が出てよい）')
        self.assertEqual(T.order_verdict(classes + ['X'], classes), '載せ方が合わない（順序は道具ごと。警告が出てよい）')

    def test_apply_rule_follows_the_spec_examples(self):
        self.assertEqual(T.apply_rule('convertClass', 'Modelica.SIunits.Length l;', 'Modelica.SIunits', 'Modelica.Units.SI'), 'Modelica.Units.SI.Length l;')
        self.assertEqual(T.apply_rule('convertClass', 'Modelica.Blocks.Sources.ClockX c;', 'Modelica.Blocks.Sources.Clock', 'N'), 'Modelica.Blocks.Sources.ClockX c;')      # 別の名前の頭だけ一致しても替えない
        self.assertEqual(T.apply_rule('convertElement', 'My.World world(mue=2);', 'My.World', 'mue', 'mu'), 'My.World world(mu=2);')
        self.assertEqual(T.apply_rule('convertElement', 'My.World world(mue=2, g=1);', 'My.World', 'g', 'gg'), 'My.World world(mue=2, gg=1);')
        self.assertEqual(T.apply_rule('convertModifiers', 'P.IsolatedPipe pipe1;', 'P.IsolatedPipe', 'useHeatPort=false'), 'P.IsolatedPipe pipe1(useHeatPort=false);')
        self.assertEqual(T.apply_rule('convertModifiers', 'P.IsolatedPipe pipe1(d=1);', 'P.IsolatedPipe', 'useHeatPort=false'), 'P.IsolatedPipe pipe1(d=1, useHeatPort=false);')
        self.assertEqual(T.apply_rule('convertModifiers', 'P.IsolatedPipe pipe1(useHeatPort=true);', 'P.IsolatedPipe', 'useHeatPort=false'), 'P.IsolatedPipe pipe1(useHeatPort=true);')      # 書いてある値が優先
        with self.assertRaises(ValueError):
            T.apply_rule('convertMessage', 'x', 'a')

    def test_name_verdict(self):
        self.assertEqual(T.name_verdict('クラス', 'Room')[0], True)
        self.assertEqual(T.name_verdict('クラス', 'room')[0], False)
        self.assertEqual(T.name_verdict('関数', 'calcHeat')[0], True)
        self.assertEqual(T.name_verdict('関数', 'CalcHeat')[0], False)
        self.assertEqual(T.name_verdict('コンポーネント・変数', 'T')[0], True)
        self.assertEqual(T.name_verdict('コンポーネント・変数', 'TOut')[0], False)
        self.assertEqual(T.name_verdict('コンポーネント・変数', 'heatPort_a')[0], True)
        self.assertEqual(T.name_verdict('constant', 'SteadyState')[0], True)
        self.assertEqual(T.name_verdict('constant', 'steady')[0], False)


class Exercises(unittest.TestCase):
    def test_three_each_and_the_numbers_are_recomputed(self):
        self.assertEqual(len(re.findall(r'^### 問 L3-[57]-\d', EX, re.M)), 6)
        self.assertEqual(len(re.findall(r'^### 答 L3-[57]-\d', EX, re.M)), 6)
        total = sum(CONV[k] for k in ('convertClass', 'convertElement', 'convertModifiers', 'convertMessage'))
        self.assertEqual(total, 324)
        self.assertIn(f"{CONV['convertClass']} + {CONV['convertElement']} + {CONV['convertModifiers']} + {CONV['convertMessage']} = {total}", EX)
        self.assertIn(f"{CONV['convertClass']} / {total} = {CONV['convertClass'] / total:.3f}", EX)
        self.assertIn(f"{CONV['convertMessage']} / {total} = {CONV['convertMessage'] / total:.3f}", EX)
        self.assertIn('6.5%', EX)
        classes = text(PKG / 'package.order').split()
        self.assertIn(T.order_verdict(classes, classes), EX)
        self.assertIn(T.order_verdict(classes[::-1], classes), EX)
        self.assertIn(T.order_verdict(classes[1:], classes), EX)
        self.assertIn('「守る」は 5 行、「守らない」は 7 行', EX)
        self.assertIn('`connect` は 12 個、`Placement` は 0 個、`Line` は 0 個', EX)
        self.assertIn('0 / 2', EX)
        self.assertIn('7 個の継ぎ目のうち 6 個', EX)
        self.assertEqual(OWN['blank_lines']['ours'], '7 個の継ぎ目のうち 6 個')
        self.assertEqual(OWN['version']['ours'], '0 / 2 個のトップクラスが持つ')
        self.assertEqual((OME['perspectives'], OME['browsers'], OME['simulation_phases']), (4, 4, 3))
        self.assertIn('perspective は 4、ブラウザは 4', EX)
        self.assertIn('Plotting', EX)
        self.assertIn('Debugging', EX)
        self.assertIn('再コンパイルが要る、と書く。やり直す段の数は手引きに無い【未確認】', EX)

    def test_the_function_calls_in_the_exercises_exist(self):
        for name in re.findall(r'tools\.([a-z_]+)\(', EX):
            self.assertTrue(hasattr(T, name), name)
        self.assertEqual(len(T.read_rows('omedit_counts.csv')), 12)


if __name__ == '__main__':
    unittest.main()
