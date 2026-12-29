"""Modelica 言語と道具の掘り下げ資料 L3-4「Documentation 注釈」（S273）の試験。標準ライブラリだけ、通信しない、omc を呼ばない。

- .mo に書いた Documentation の文字列（info・revisions）を、Python が .mo から読み直して、書いた形（`\\"` を戻した文字列、タグの数）と比べる。式は AnnotPlain と同じ
- 記録（data/language-annot/doc*.csv・json、手元の omc 1.28.0-dev.beta.2）が、.mo に書いた文字列と合うこと。API の戻り値・列・診断の文面は版で変わるので、記録とページが同じであることだけを見る
- ノートの STRICT の照合（_dd_language.doc_live_*）を、omc なしで（代役の結果で）動かす。必須は、式と変数の数、状態 T の厳密解との差、構文の誤りが結果を出さないことだけ。
  API の戻り値は、S281 から必須（手元の 1.28.0-dev と CI の 1.27.2 で同じだった info・revisions・クラスのコメント・名前の一覧・list の DocumentationClass）。S273 の「どう返っても落ちない」を、run 52521479302 を読んだ根拠で締めた
- ページの数字・主張・出典の番号。ページの文字数
omc を動かすのは src/Modelica/language-experiments/annot/refresh_language_annot_doc.py と、ノート src/marimo/dd_language_units.py だけ。
"""
import csv
import io
import json
import re
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import annot as A  # noqa: E402
import omc_run as O  # noqa: E402
import _dd_language as dd  # noqa: E402
import test_deep_dive_shape as S  # noqa: E402
import test_language_annot as TA  # noqa: E402  fake_factory（run_language_model の代役）を借りる

DATA = ROOT / 'data/language-annot'
MO = ROOT / 'src/Modelica/language-experiments/annot'
PAGE = ROOT / 'book/deep-dive/language/l3-4-documentation.md'
EXERCISES = ROOT / 'book/deep-dive/language/exercises/annot.md'
NOTEBOOK = ROOT / 'src/marimo/dd_language_units.py'
NEW = ['BrokenDoc', 'DocPkg', 'DocRoom']


def rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def mo(name):
    return (MO / f'{name}.mo').read_text(encoding='utf-8')


def sources():
    return {**A.documentation_sources('DocRoom'), **A.documentation_sources('DocPkg')}


RUNS = {r['model']: r for r in rows('doc_runs.csv')}
DOC = {r['class']: r for r in rows('doc.csv')}
API = json.loads((DATA / 'doc_api.json').read_text(encoding='utf-8'))
DIAG = json.loads((DATA / 'doc_diag.json').read_text(encoding='utf-8'))['BrokenDoc']


def equations(text):
    """equation 節から annotation( の手前まで、空白をそろえた文字列。"""
    m = re.search(r'^\s*equation\n(.*?)^\s*annotation\(', text, re.S | re.M)
    return re.sub(r'\s+', ' ', m.group(1)).strip()


class Models(unittest.TestCase):
    def test_the_three_files_exist_and_name_no_msl_class(self):
        for name in NEW:
            text = mo(name)
            self.assertIn('uses(Modelica(version = "4.1.0"))', text, name)
            self.assertNotIn('Modelica.', text.replace('uses(Modelica(', ''), name)       # 07 章の見張り: 自分の .mo に MSL のクラス名を書かない
            self.assertNotIn('Modelica.Units', text, name)

    def test_the_rooms_have_the_equations_of_annotplain(self):
        base = equations(mo('AnnotPlain'))
        self.assertIn('C * der(T) = Q - Qloss;', base)
        for name in ('DocRoom', 'DocPkg', 'BrokenDoc'):
            self.assertEqual(equations(mo(name)), base, name)
        for p in ('C = 2e5', 'G = 50', 'Tout = 0', 'Q = 500'):
            for name in ('DocRoom', 'DocPkg', 'BrokenDoc'):
                self.assertRegex(mo(name), rf'parameter Real {p}\b', (name, p))

    def test_the_broken_one_differs_from_a_good_one_by_the_unescaped_quotation_mark_only(self):
        text = mo('BrokenDoc')
        self.assertRegex(text, r'<a href="modelica://')            # 閉じていない文字列: 1 つ目の " で info の文字列が終わる
        self.assertNotIn('\\"', text)
        self.assertEqual(text.count('Documentation('), 1)

    def test_the_package_has_a_users_guide_with_the_documentation_class_annotation(self):
        text = mo('DocPkg')
        self.assertEqual(text.count('DocumentationClass = true'), 3)       # UsersGuide・Overview・ReleaseNotes
        self.assertEqual(sorted(A.documentation_sources('DocPkg')), ['DocPkg', 'DocPkg.Room', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes'])
        self.assertNotIn('DocPkg.UsersGuide', A.documentation_sources('DocPkg').keys() - {'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes'})     # UsersGuide 自身に Documentation の文字列は無い

    def test_the_experiment_is_that_of_annotplain(self):
        for name in ('DocRoom', 'DocPkg', 'BrokenDoc'):
            self.assertIn('experiment(StartTime = 0, StopTime = 20000, Tolerance = 1e-10, Interval = 200)', mo(name), name)


class WrittenStrings(unittest.TestCase):
    def test_escaped_quotation_marks_are_restored(self):
        src = sources()
        self.assertIn('<a href="modelica://DocPkg.UsersGuide.Overview">overview</a>', src['DocRoom']['info'])
        self.assertNotIn('\\', src['DocRoom']['info'])
        self.assertEqual(src['DocRoom']['info'].count('"'), 2)
        self.assertEqual(src['DocPkg.Room']['info'].count('"'), 4)

    def test_the_tags_of_the_room_info_are_counted_from_the_source(self):
        c = A.html_counts(sources()['DocRoom']['info'])
        self.assertEqual((c['h4'], c['p'], c['ul'], c['li'], c['a'], c['code']), (1, 2, 1, 3, 1, 5))
        self.assertTrue(sources()['DocRoom']['info'].startswith('<html>') and sources()['DocRoom']['info'].endswith('</html>'))

    def test_revisions_are_a_second_html_string(self):
        for key, v in sources().items():
            if v['revisions']:
                self.assertTrue(v['revisions'].startswith('<html>'), key)
        self.assertEqual(sources()['DocPkg.UsersGuide.Overview']['revisions'], '')

    def test_a_class_without_documentation_has_no_entry(self):
        self.assertEqual(A.documentation_sources('AnnotPlain'), {})
        self.assertEqual(A.documentation_sources('AnnotRich')['AnnotRich']['info'][:6], '<html>')


class Record(unittest.TestCase):
    def test_the_good_rooms_are_the_same_run_as_annotplain(self):
        for m in ('DocRoom', 'DocPkg.Room'):
            r = RUNS[m]
            self.assertEqual((r['equations'], r['variables'], r['ok'], r['has_result']), ('2', '2', 'True', 'True'), m)
            self.assertLess(float(r['max_T_error_all_rows']), dd.tolerance_of('annot', 'AnnotPlain'), m)
            self.assertEqual(float(r['max_T_difference_vs_AnnotPlain']), 0.0, m)
            self.assertEqual(float(r['max_Qloss_difference_vs_AnnotPlain']), 0.0, m)
            self.assertEqual(r['columns'], RUNS['AnnotPlain']['columns'], m)

    def test_the_broken_one_gives_no_result_and_the_syntax_error_is_at_the_quotation_mark(self):
        self.assertEqual((RUNS['BrokenDoc']['ok'], RUNS['BrokenDoc']['has_result']), ('False', 'False'))
        self.assertFalse(DIAG['produced_result'])
        self.assertIn('BrokenDoc.mo:14:54-14:54', DIAG['diag'])
        self.assertIn("Missing token: ')'", DIAG['diag'])
        self.assertEqual(mo('BrokenDoc').splitlines()[13].index('"modelica://') + 2, 54)         # 14 行 54 列は、2 つ目の " の次の文字

    def test_the_strings_omc_returned_are_the_strings_written(self):
        src = sources()
        for cls, r in DOC.items():
            want = src.get(cls, {'info': '', 'revisions': ''})
            self.assertEqual(r['info_equal'], 'True', cls)
            self.assertEqual(r['revisions_equal'], 'True', cls)
            self.assertEqual((int(r['source_info_chars']), int(r['api_info_chars'])), (len(want['info']),) * 2, cls)
            self.assertEqual((int(r['source_revisions_chars']), int(r['api_revisions_chars'])), (len(want['revisions']),) * 2, cls)
            c = A.html_counts(want['info'])
            self.assertEqual([int(r[k]) for k in ('h4', 'p', 'ul', 'li', 'a')], [c[k] for k in ('h4', 'p', 'ul', 'li', 'a')], cls)
            self.assertEqual(int(r['quotes_in_info']), want['info'].count('"'), cls)

    def test_the_header_string_is_always_empty_and_a_missing_class_returns_empty_strings(self):
        self.assertTrue(all(r['header_chars'] == '0' for r in DOC.values()))
        self.assertEqual(API['DocPkg.Nope']['printed_documentation'], '{"", "", ""}')
        self.assertEqual(API['AnnotPlain']['printed_documentation'], '{"", "", ""}')
        self.assertEqual(DOC['DocPkg.Nope']['class_comment'], '')

    def test_the_modifier_names_are_what_was_written(self):
        self.assertEqual(DOC['DocRoom']['modifier_names'], 'info revisions')
        self.assertEqual(DOC['DocPkg']['modifier_names'], 'info')
        self.assertEqual(DOC['DocPkg.UsersGuide']['modifier_names'], '')
        self.assertEqual(DOC['DocPkg.UsersGuide.ReleaseNotes']['modifier_names'], 'info revisions')

    def test_the_flat_model_has_no_documentation_and_list_has_it(self):
        for cls in ('DocPkg.Room', 'AnnotPlain'):
            self.assertIs(API[cls]['flat_has_documentation'], False, cls)
        self.assertIs(API['DocRoom']['flat_has_documentation'], False)
        for cls in ('DocRoom', 'DocPkg', 'DocPkg.UsersGuide', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes', 'DocPkg.Room'):
            self.assertIs(API[cls]['list_has_documentation'], True, cls)
        self.assertIs(API['AnnotPlain']['list_has_documentation'], False)
        self.assertEqual([c for c in API if isinstance(API[c], dict) and API[c].get('list_has_documentation_class')],
                         ['DocPkg', 'DocPkg.UsersGuide', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes'])

    def test_the_msl_users_guide_is_only_read(self):
        m = API['MSL UsersGuide']
        self.assertEqual(m['class_names'], '{Overview, Connectors, Conventions, ReleaseNotes, Contact}')
        self.assertTrue(m['info_has_html_tag'])
        self.assertGreater(m['info_chars'], 1000)
        self.assertGreater(m['counts']['a'], 0)

    def test_no_absolute_paths_in_the_record(self):
        text = ' '.join((DATA / n).read_text(encoding='utf-8') for n in ('doc_runs.csv', 'doc.csv', 'doc_api.json', 'doc_diag.json', 'doc_provenance.json'))
        self.assertNotIn('/home/', text)
        self.assertNotIn('/tmp/', text)

    def test_the_record_says_it_was_not_run_with_1272(self):
        p = json.loads((DATA / 'doc_provenance.json').read_text(encoding='utf-8'))
        self.assertIn('1.27.2', p['not_run_with'])
        self.assertTrue(p['omc'].startswith('v1.28'))


class RecordChecksOfTheNotebook(unittest.TestCase):
    def test_the_record_agrees_with_what_is_determined(self):
        checks = dd.doc_record_checks()
        self.assertEqual(dd.failures(checks), [])
        self.assertGreaterEqual(len(checks), 30)


def fake_query_factory(**kw):
    """query_language_model の代役。.mo に書いた文字列をそのまま返す（kw: info_prefix は info の頭に足す、quiet は何も返さない）。"""
    src = sources()

    def fake(share, model, statements, files=(), omc=None, timeout=300):
        cls = re.search(r'getDocumentationAnnotation\((\S+?)\)', statements[0]).group(1)
        want = src.get(cls, {'info': '', 'revisions': ''})
        if kw.get('quiet'):
            return {'omc': 'vFake', 'outputs': [''] * len(statements), 'files': {n: None for n in files}, 'load_error': '', 'returncode': 1}
        info = kw.get('info_prefix', '') + want['info']
        names = ', '.join(f'"{n}"' for n in DOC[cls]['modifier_names'].split())          # S281: the notebook now compares the comment and the names with the record
        listing = 'DocumentationClass = true' if cls in dd.DOC_CLASS_SHOWN and not kw.get('no_doc_class') else 'model'
        return {'omc': 'vFake', 'outputs': ['{}', 'true', 'true', 'true', f'"{kw.get("comment", DOC[cls]["class_comment"])}"', '{' + names + '}', listing], 'files': {'info.html': info, 'rev.html': want['revisions'], 'hdr.html': ''},
                'load_error': '', 'returncode': 0}
    return fake


def fake_run(**kw):
    """run_language_model の代役。Doc* の部屋は AnnotPlain と同じ結果、BrokenDoc は結果なし。"""
    base = TA.fake_factory(**{k: v for k, v in kw.items() if k in ('perturb', 'broken_result')})

    def fake(share, model, **a):
        if model == 'BrokenDoc':
            return {**base(share, 'BrokenAnnot', **a), 'model': model}
        r = base(share, 'AnnotPlain', **a)
        if kw.get('wrong_count') and model == 'DocRoom':
            r = {**r, 'check': TA.check_dict(3, 3)}
        if kw.get('shift') and model == 'DocPkg.Room':
            r = {**r, 'result': {**r['result'], 'T': [v + kw['shift'] for v in r['result']['T']]}}
        if kw.get('broken_result') and model == 'BrokenDoc':
            r = {**r, 'result': r['result'], 'ok': True}
        return {**r, 'model': model}
    return fake


class StrictChecksWithoutOmc(unittest.TestCase):
    def run_all(self, **kw):
        with mock.patch.object(dd.O, 'run_language_model', fake_run(**kw)):
            return dd.doc_live_all()

    def test_exact_results_pass_every_check(self):
        checks = self.run_all()
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(dd.require(checks, strict=True), (len(checks), 0))
        names = ' '.join(c.name for c in checks)
        for key in ('DocRoom の式の数', 'DocPkg.Room の変数の数', 'DocRoom の T の厳密解との最大誤差', 'DocRoom と DocPkg.Room の T の最大差', 'BrokenDoc は結果を出さない'):
            self.assertIn(key, names)

    def test_the_api_is_not_required(self):
        names = ' '.join(c.name for c in self.run_all())
        for key in ('getDocumentationAnnotation', 'info', 'タグ', 'list'):
            self.assertNotIn(key, names)

    def test_a_wrong_equation_count_fails(self):
        bad = dd.failures(self.run_all(wrong_count=True))
        self.assertEqual(len(bad), 2)
        self.assertIn('DocRoom の式の数', bad[0].name)

    def test_a_shifted_state_fails(self):
        bad = dd.failures(self.run_all(shift=1.0))
        self.assertTrue(any('DocPkg.Room の T の厳密解' in c.name for c in bad))
        self.assertTrue(any('DocRoom と DocPkg.Room の T の最大差' in c.name for c in bad))

    def test_a_broken_documentation_that_produces_a_result_fails(self):
        bad = dd.failures(self.run_all(broken_result=True))
        self.assertEqual([c.name for c in bad], ['BrokenDoc は結果を出さない'])

    def test_the_explicit_runs_pass_the_annotation_values_and_the_method(self):
        seen = []

        def fake(share, model, **a):
            seen.append((model, a.get('stop_time'), a.get('tolerance'), a.get('intervals'), a.get('method')))
            return fake_run()(share, model, **a)
        with mock.patch.object(dd.O, 'run_language_model', fake):
            dd.doc_live_all()
        self.assertEqual(sorted(seen), sorted([('DocRoom', 20000.0, 1e-10, 100, 'dassl'), ('DocPkg.Room', 20000.0, 1e-10, 100, 'dassl'), ('BrokenDoc', 20000.0, 1e-10, 100, 'dassl')]))

    def test_an_unexpected_exception_becomes_one_failing_check(self):
        def fake(share, model, **a):
            if model == 'DocRoom':
                raise RuntimeError('boom')
            return fake_run()(share, model, **a)
        with mock.patch.object(dd.O, 'run_language_model', fake):
            bad = dd.failures(dd.doc_live_all())
        self.assertEqual(len(bad), 1)
        self.assertIn('RuntimeError', bad[0].name)


class ApiIsRequiredSinceS281(unittest.TestCase):
    def live(self, **kw):
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch.object(dd.O, 'query_language_model', fake_query_factory(**kw)):
            return dd.doc_live_api(), buf.getvalue()

    def test_what_happened_is_printed_to_the_log(self):
        checks, out = self.live()
        self.assertEqual(dd.failures(checks), [])
        for key in ('LANG-DIAG|DocRoom|Documentation: info equal True (511 of 511 chars)', 'LANG-DIAG|DocPkg.UsersGuide.ReleaseNotes|Documentation: info equal True (53 of 53 chars)',
                    'LANG-DIAG|DocPkg.Nope|Documentation: info equal True (0 of 0 chars)', 'LANG-DIAG|DocRoom|tags: {', 'LANG-DIAG|DocPkg.Room|class comment: "The room of AnnotPlain, documented in the way of a library"'):
            self.assertIn(key, out, key)
        self.assertEqual(len(checks), 5 * len(A.DOC_CLASSES))        # info, revisions, DocumentationClass, comment, names for each of the 8 classes

    def test_a_different_string_or_nothing_at_all_fails_since_s281(self):
        # S273 asserted "never fails" because 1.27.2 had not run the API.  Run 52521479302 showed the same strings, comments, names and DocumentationClass lines as the local omc, so the notebook requires them
        # (a wrong string, a missing answer, a wrong comment, a missing DocumentationClass line each fail; the third string `infoHeader` is still not looked at)
        for kw in ({'info_prefix': 'X'}, {'quiet': True}, {'comment': 'other'}, {'no_doc_class': True}):
            checks, out = self.live(**kw)
            self.assertTrue(dd.failures(checks), kw)
        self.assertIn('info equal False', self.live(info_prefix='X')[1])
        bad = dd.failures(self.live(info_prefix='X')[0])
        self.assertEqual(len(bad), len(A.DOC_CLASSES))        # the prefix is put on the info of every class, also on the empty ones: one failing check each

    def test_an_exception_of_the_query_is_one_failing_check_in_the_guard(self):
        def boom(*a, **k):
            raise RuntimeError('no omc')
        with mock.patch.object(dd.O, 'query_language_model', boom):
            bad = dd.failures(dd.guarded('doc の API', dd.doc_live_api))
        self.assertEqual(len(bad), 1)

    def test_the_statements_asked_for_are_the_ones_of_the_helper(self):
        seen = []

        def fake(share, model, statements, **k):
            seen.append((model, statements))
            return fake_query_factory()(share, model, statements, **k)
        with redirect_stdout(io.StringIO()), mock.patch.object(dd.O, 'query_language_model', fake):
            dd.doc_live_api()
        self.assertEqual(seen[0], ('DocRoom', A.doc_statements('DocRoom', ['list(DocRoom)'])))
        self.assertEqual(seen[-1], ('DocPkg', A.doc_statements('DocPkg.Nope', ['list(DocPkg.Nope)'])))
        self.assertEqual(A.doc_statements('X')[:2], ['doc := getDocumentationAnnotation(X)', 'writeFile("info.html", doc[1])'])


class QueryHelper(unittest.TestCase):
    def test_a_missing_omc_is_refused_and_the_old_function_is_untouched(self):
        with mock.patch.object(O, 'omc_path', return_value=None):
            with self.assertRaises(FileNotFoundError):
                O.query_language_model('annot', 'DocRoom', ['1'])
        import inspect
        sig = inspect.signature(O.run_language_model)
        self.assertEqual(list(sig.parameters)[:2], ['share', 'model'])
        self.assertIn('defaults', sig.parameters)

    def test_the_helper_uses_the_work_folder_and_scrubs_it(self):
        text = (ROOT / 'src/Python/language/omc_run.py').read_text(encoding='utf-8')
        body = text[text.index('def query_language_model'):]
        self.assertIn('scrub(', body)
        self.assertIn('shutil.rmtree', body)
        self.assertIn('mkdtemp', body)


def page():
    return PAGE.read_text(encoding='utf-8')


def body():
    return page().split('\n## 出典')[0]


class PageAndClaims(unittest.TestCase):
    def test_the_page_follows_the_form_and_its_length_is_in_range(self):
        self.assertEqual(S.check_page(PAGE, S.reference_urls()), [])
        n = S.prose_chars(page())
        self.assertGreaterEqual(n, 2500)
        self.assertLessEqual(n, 4000)          # S281: 3800 から、repo の上限 4000 へ

    def test_the_version_is_stated_and_no_run_number_is_in_the_body(self):
        self.assertIn('omc 1.27.2 でも、CI の run でこのページのモデルが動きました', body())          # S281: run 52521479302 で動いた
        self.assertIn('必須の照合に上げました', body())
        self.assertNotRegex(body(), r'\d{9,}')
        sources = page().split('\n## 出典\n')[1]
        self.assertIn('CI の run 52521479302（main 7fc973f）', sources)
        self.assertIn('【未確認】omc 1.27.2 での `infoHeader`', sources)

    def test_the_table_of_the_page_is_the_record(self):
        rows_ = re.findall(r'^\| `([\w.]+)` \| (\d+) \| (\d+) \| 同じ \| (\d+) \| (\d+) \|$', body(), re.M)
        self.assertEqual([r[0] for r in rows_], ['DocRoom', 'DocPkg', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes', 'DocPkg.Room'])
        for cls, src, api, li, a in rows_:
            r = DOC[cls]
            self.assertEqual((src, api, li, a), (r['source_info_chars'], r['api_info_chars'], r['li'], r['a']), cls)
            self.assertEqual(r['info_equal'], 'True', cls)

    def test_the_numbers_of_the_text_are_the_record(self):
        text = body()
        self.assertIn(f"`info` を {DOC['DocRoom']['api_info_chars']} 文字、`revisions` を {DOC['DocRoom']['api_revisions_chars']} 文字", text)
        self.assertIn(f"{API['MSL UsersGuide']['info_chars']} 文字で、`<a>` が {API['MSL UsersGuide']['counts']['a']} あります", text)
        self.assertIn(f"`infoHeader` は {len(DOC)} クラスとも空", text)
        self.assertIn('T の最大誤差は 4.8e-9', text)
        self.assertEqual(f"{float(RUNS['DocRoom']['max_T_error_all_rows']):.1e}".replace('e-09', 'e-9'), '4.8e-9')
        self.assertEqual(float(RUNS['DocRoom']['max_T_difference_vs_AnnotPlain']), 0.0)
        self.assertIn('`BrokenDoc.mo:14:54-14:54` で `Missing token: \')\'`', text)
        self.assertIn('BrokenDoc.mo:14:54-14:54', DIAG['diag'])

    def test_the_package_claims_are_the_record(self):
        text = body()
        self.assertIn('`Overview`・`Connectors`・`Conventions`・`ReleaseNotes`・`Contact` の 5 つ', text)
        self.assertEqual(API['MSL UsersGuide']['class_names'], '{Overview, Connectors, Conventions, ReleaseNotes, Contact}')
        self.assertIn('`UsersGuide` とその中の 2 つのクラスに `DocumentationClass = true` を表示し、`Room` には出しませんでした', text)
        for cls in ('DocPkg.UsersGuide', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes'):
            self.assertTrue(API[cls]['list_has_documentation_class'], cls)
        self.assertFalse(API['DocPkg.Room']['list_has_documentation_class'])

    def test_the_claims_about_the_convention_are_in_the_source_text(self):
        text = body()
        for key in ('`<h4>` から使います', '`<h1>`〜`<h3>` は自動生成の文書が使うので書きません', '段落の外に置き', '`alt`', '`modelica://`', '`revisions` に書き'):
            self.assertIn(key, text, key)
        mine = sources()['DocRoom']
        self.assertIn('<h4>', mine['info'])                                  # 約束どおりに使った、と書いた所
        self.assertIn('<code>', mine['info'])
        self.assertEqual(re.findall(r'>([^<]+)</a>', mine['info']), ['overview'])        # リンクの文字は overview だけ、と書いた所
        self.assertNotIn('<img', mine['info'])                                # 図は置いていない
        self.assertIn('`revisions` は日付と 1 行だけ', text)
        self.assertEqual(len(re.findall(r'<li>', mine['revisions'])), 1)

    def test_what_the_api_returns_is_what_the_page_says(self):
        text = body()
        for key in ('空の 3 つ組', '`getClassComment`', '`getAnnotationNamedModifiers(クラス, "Documentation")`', '`instantiateModel` の平らなモデルには `Documentation` がありません', '`writeFile`'):
            self.assertIn(key, text, key)
        self.assertEqual(API['AnnotPlain']['printed_documentation'], '{"", "", ""}')
        self.assertEqual(API['DocPkg.Nope']['printed_documentation'], '{"", "", ""}')
        self.assertIs(API['DocRoom']['flat_has_documentation'], False)
        self.assertEqual(DOC['DocRoom']['modifier_names'], 'info revisions')

    def test_the_mistakes_of_the_page_are_the_record(self):
        text = body()
        self.assertIn('式 2・変数 2 のまま', text)
        self.assertEqual({(RUNS[m]['equations'], RUNS[m]['variables']) for m in ('DocRoom', 'DocPkg.Room')}, {('2', '2')})
        self.assertIn('`\\"` と書きます', text)
        self.assertIn('仕様は扱いを決めません [1212]', text)

    def test_the_page_names_the_prerequisites_that_exist(self):
        head = '\n'.join(page().splitlines()[:8])
        self.assertIn('l1-4-annotations.md', head)
        self.assertTrue((ROOT / 'book/chapters/03-language.md').read_text(encoding='utf-8').splitlines()[52].count('annotation') >= 1)       # 03-language.md:53
        for link in re.findall(r'\]\(([^)#\s]+)\)', page()):
            if not link.startswith('http'):
                self.assertTrue((PAGE.parent / link).resolve().exists(), link)

    def test_the_commands_of_the_page_exist(self):
        self.assertTrue((MO / 'refresh_language_annot_doc.py').is_file())
        self.assertIn('python3 src/Modelica/language-experiments/annot/refresh_language_annot_doc.py', page())
        self.assertIn('.venv/bin/python -m unittest tests.test_language_documentation', page())


class Notebook(unittest.TestCase):
    def test_the_notebook_has_the_section_and_the_strict_checks_once(self):
        text = NOTEBOOK.read_text(encoding='utf-8')
        self.assertEqual(text.count('dd.doc_live_all()'), 1)
        self.assertEqual(text.count('dd.annot_live_all()'), 1)
        self.assertIn('dd.doc_live_api', text)
        self.assertIn('dd.guarded', text)
        self.assertIn('book/deep-dive/language/l3-4-documentation.md', text)
        self.assertNotIn('L3-4（準備中）', text)


if __name__ == '__main__':
    unittest.main()
