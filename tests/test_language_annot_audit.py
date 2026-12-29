"""S281: 独立の監査の試験。Modelica 言語と道具の掘り下げ資料の `annot` の 3 ページ（L1-4・L2-5・L3-4）。標準ライブラリだけ、通信しない、omc を呼ばない。

書き手の試験（test_language_annot.py・test_language_documentation.py）は、記録と本文を、書き手の src/Python/language/annot.py が計算した値と突き合わせていた。ここは別の道:
- 数字は data/language-annot-audit-2026-12/indep_numbers.py（expm1 の閉じた形・Runge-Kutta・Euler の写像の閉じた形・.mo の文字列の自前の走査）で計算し直し、
  手元の omc の記録（omc_probes.json。最後の時刻の行が 2 回あるので、全部の行で測る）と比べる
- 本文の主張は、手元の omc の実験の記録（単位の形・検査の段・uses の順・旗・Documentation の API・保存）と、CI の 1.27.2 の写し（run 52521479302）と、仕様・手引き・MSL の引用の対応表（spec_checks.csv）に合うこと
- ノートの STRICT の照合が API の戻り値を必須にしたこと（S281）

omc を動かすのは data/language-annot-audit-2026-12/omc_probes.py だけ（手元で 1 回）。
"""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / 'data/language-annot-audit-2026-12'
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'tests'))
import importlib.util  # noqa: E402

# 別の監査にも indep_numbers.py があるので、名前でなくパスで読む（core の群は 1 つのプロセスで全部の試験を回す）
_spec = importlib.util.spec_from_file_location('annot_audit_indep_numbers', AUDIT / 'indep_numbers.py')
IN = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(IN)

DEEP = ROOT / 'book/deep-dive/language'
P = json.loads((AUDIT / 'omc_probes.json').read_text(encoding='utf-8'))
L14 = (DEEP / 'l1-4-annotations.md').read_text(encoding='utf-8')
L25 = (DEEP / 'l2-5-units-displayunit.md').read_text(encoding='utf-8')
L34 = (DEEP / 'l3-4-documentation.md').read_text(encoding='utf-8')
CI = ROOT / 'data/language-ci-1272'


def csv_rows(path):
    with Path(path).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def ci_lines(run):
    out = {}
    for r in csv_rows(CI / f'diag_run{run}.csv'):
        out.setdefault(r['model'], []).append(r['text'])
    return out


def prose(text):
    """本文（出典の節の前）。"""
    return text.split('\n## 出典')[0]


class IndependentNumbers(unittest.TestCase):
    def test_the_closed_form_and_the_integration_of_the_room_agree(self):
        for t in (5000.0, 20000.0):
            self.assertAlmostEqual(IN.room(t), IN.room_rk4(t), delta=1e-9)
        self.assertAlmostEqual(IN.room(5000.0), 7.134952, places=6)
        self.assertAlmostEqual(IN.G * IN.room(5000.0), 356.7476, places=3)
        self.assertAlmostEqual(IN.room(20000.0, 1000.0), 19.865241, places=6)

    def test_the_euler_error_of_the_flag_room_is_the_page_number_over_all_rows(self):
        errs = IN.euler_errors()
        self.assertEqual(len(errs), 101)
        self.assertAlmostEqual(max(errs), 0.0939352, places=7)
        self.assertEqual(errs.index(max(errs)) * IN.H, 4000.0)
        self.assertAlmostEqual(IN.euler_closed(100), IN.euler_iterated(100), places=12)
        flags = P['numbers']['flags_euler']
        self.assertAlmostEqual(flags['max_T_error_all_rows'], max(errs), delta=1e-9)
        self.assertAlmostEqual(flags['max_Qloss_error_all_rows'], IN.G * max(errs), delta=1e-6)
        self.assertIn('0.094', prose(L14))
        self.assertIn('STATISTICS', flags['messages'])

    def test_the_result_has_the_last_time_twice_so_it_is_not_a_uniform_grid(self):
        plain = P['numbers']['plain']
        self.assertEqual((plain['rows'], plain['distinct_times'], plain['last_time_twice']), (102, 101, True))
        # the maximum over all rows is the maximum over the 101 grid points (the repeated row repeats a value)
        self.assertEqual(plain['max_T_error_all_rows'], plain['max_T_error_at_multiples_of_200'])
        self.assertLess(plain['max_T_error_all_rows'], 5e-9)
        self.assertAlmostEqual(plain['max_T_error_all_rows'], 4.77e-9, delta=1e-10)
        self.assertAlmostEqual(plain['max_Qloss_error_all_rows'], 2.387e-7, delta=1e-9)
        self.assertIn('4.8e-9', prose(L14))

    def test_override_runs_follow_q1000_for_the_plain_room_and_stay_at_q500_for_evaluate(self):
        n = P['numbers']
        self.assertAlmostEqual(n['plain_override_q1000']['T_last'], IN.room(20000.0, 1000.0), delta=1e-7)
        self.assertLess(n['plain_override_q1000']['max_T_error_all_rows'], 1e-8)
        ev = n['eval_override_q1000']
        self.assertAlmostEqual(ev['T_last'], IN.room(20000.0, 500.0), delta=1e-7)
        self.assertLess(ev['max_error_vs_q500'], 1e-8)
        self.assertGreater(ev['max_error_vs_q1000'], 9.9)
        self.assertIn('It is not possible to override the following quantity: Q', ev['sim_text'])
        for s in ('19.865', '9.933'):
            self.assertIn(s, prose(L14))

    def test_the_annotations_that_do_not_touch_an_equation_give_the_same_result_to_the_last_bit(self):
        self.assertEqual(P['numbers']['differences_vs_plain'], {'AnnotRich': 0.0, 'AnnotEval': 0.0, 'AnnotVendor': 0.0, 'AnnotNoExp': 0.0})
        self.assertEqual(P['numbers']['hide']['columns_default'], ['time', 'T', 'der(T)'])
        self.assertEqual(P['numbers']['hide']['columns_ignoreHideResult'], ['time', 'T', 'der(T)', 'Qloss'])

    def test_the_unit_room_numbers(self):
        for tset in (295.15, 22.0):
            self.assertAlmostEqual(IN.unit_closed(IN.USTOP, tset), IN.unit_rk4(IN.USTOP, tset), delta=1e-8)
        right, wrong = IN.unit_closed(IN.USTOP, 295.15), IN.unit_closed(IN.USTOP, 22.0)
        self.assertAlmostEqual(right, 294.101804, places=5)
        self.assertAlmostEqual(wrong, 33.966110, places=5)
        self.assertAlmostEqual(right - wrong, 260.135694, places=5)
        self.assertAlmostEqual(IN.unit_q(IN.USTOP, 22.0), -11966.11, places=1)
        self.assertAlmostEqual(IN.unit_closed(IN.USTOP, 295.15, extra=295.15), 294.382891, places=5)
        self.assertAlmostEqual((IN.KP * 295.15 + IN.UG * IN.UTOUT) / (IN.KP + IN.UG), 294.1024, places=4)
        self.assertAlmostEqual(IN.UC / (IN.KP + IN.UG), 190.476, places=3)
        for key, tset in (('unit_plain', 295.15), ('unit_wrong', 22.0)):
            r = P['numbers'][key]
            self.assertEqual(r['rows'], 102)
            self.assertLess(r['max_T_error_all_rows'], 2e-7)
            self.assertAlmostEqual(r['T_last'], IN.unit_closed(IN.USTOP, tset), delta=1e-6)
            self.assertLess(r['max_Q_error_all_rows'], 2e-4)
        for key in ('unit_UnitRoomDegC', 'unit_UnitRoomDegF'):
            self.assertEqual(P['numbers'][key]['max_T_difference_vs_plain'], 0.0)
        for s in ('294.1018', '33.966', '260', '294.10'):
            self.assertIn(s, prose(L25))

    def test_the_heater_power_of_the_trap_is_written_with_the_rounded_temperature_that_gives_it(self):
        # `Kp (22 - 33.97)` is -11970, not -11966: the temperature in the page must be the one that gives the power it prints
        for m in re.finditer(r'Kp \(22 - ([\d.]+)\) = (-?\d+) W', prose(L25)):
            self.assertAlmostEqual(1000 * (22 - float(m.group(1))), float(m.group(2)), delta=1.0, msg=m.group(0))
        self.assertIn('-11966 W', prose(L25))

    def test_the_documents_are_counted_by_an_own_scanner(self):
        info, rev = IN.doc_strings('DocRoom')
        self.assertEqual((len(info), len(rev)), (511, 83))
        self.assertEqual({t: IN.count_tag(info, t) for t in ('h4', 'p', 'ul', 'li', 'a', 'code', 'b')}, {'h4': 1, 'p': 2, 'ul': 1, 'li': 3, 'a': 1, 'code': 5, 'b': 0})
        self.assertIn('511', prose(L34))
        self.assertIn('83', prose(L34))

    def test_the_syntax_error_of_the_broken_document_is_at_the_character_after_the_string_that_ends_early(self):
        line, col, ch = IN.broken_doc_position()
        self.assertEqual((line, col, ch), (14, 54, 'm'))
        diag = json.loads((ROOT / 'data/language-annot/doc_diag.json').read_text(encoding='utf-8'))['BrokenDoc']['diag']
        self.assertIn(f'BrokenDoc.mo:{line}:{col}-{line}:{col}', diag)
        self.assertIn('14:54', prose(L34))


class UnitForms(unittest.TestCase):
    """手元の 1.28.0-dev で、書き手が動かしていない単位の形を足して検査した（data/language-annot-audit-2026-12/omc_probes.json の units）。"""
    U = P['units']
    FOUND = ('UFunBad', 'UDerBad', 'UDerCap', 'UConstK', 'UOneBad')
    MISSED = ('UConstLit', 'UConstNoUnit', 'UExpK', 'UDegC')
    CONTROLS = ('UFunGood', 'UDerGood', 'UOneGood', 'UOneExp')

    def test_the_forms_with_a_mismatch_of_units_are_found_by_the_check_with_and_without_the_flag(self):
        for name in self.FOUND:
            self.assertTrue(self.U[name]['off']['warns_in_check'], name)
            self.assertTrue(self.U[name]['on']['warns_in_check'], name)
            self.assertIn('INCONSISTENT', self.U[name]['off']['err_check'])

    def test_with_the_flag_the_run_warns_too_and_the_result_is_still_made(self):
        for name in self.FOUND:
            self.assertTrue(self.U[name]['on']['warns_in_sim'], name)
            self.assertTrue(self.U[name]['on']['has_result'], name)

    def test_a_number_without_a_unit_a_builtin_argument_and_kelvin_for_degc_are_not_found(self):
        for name in self.MISSED + self.CONTROLS:
            self.assertFalse(self.U[name]['off']['warns_in_check'], name)
            self.assertFalse(self.U[name]['on']['warns_in_check'], name)
            self.assertFalse(self.U[name]['on']['warns_in_sim'], name)

    def test_the_messages_name_the_two_units_that_do_not_agree(self):
        self.assertIn('has unit "W"', self.U['UFunBad']['on']['err_check'])
        self.assertIn('has unit "K"', self.U['UFunBad']['on']['err_check'])
        self.assertIn('Tdot', self.U['UDerBad']['on']['err_check'])
        self.assertIn('C*der(T)', self.U['UDerCap']['on']['err_check'])

    def test_the_page_has_the_table_of_these_forms_and_says_the_version(self):
        for key in ('関数の引数', '`der(T)`', '単位の無いパラメータ', '`unit = "1"`', '`exp`', 'degC'):
            self.assertIn(key, L25, key)
        self.assertIn('1.27.2 は未実行', prose(L25) + L25)


class WhyTheCheckWarnsWithoutTheFlag(unittest.TestCase):
    C = P['checkcause']

    def test_check_model_warns_and_instantiate_model_does_not(self):
        self.assertTrue(self.C['checkModel']['unit_warning']['e'])
        self.assertFalse(self.C['instantiateModel']['unit_warning']['e'])

    def test_the_internal_flag_check_model_alone_switches_the_unit_check_on(self):
        self.assertTrue(self.C['instantiateModel_after_checkModel_flag']['unit_warning']['e'])
        self.assertTrue(self.C['instantiateModel_unitChecking']['unit_warning']['e'])
        self.assertTrue(self.C['instantiateModel_frontEndUnitCheck']['unit_warning']['e'])

    def test_unit_checking_false_does_not_stop_check_model(self):
        self.assertTrue(self.C['checkModel_unitChecking_false_set']['unit_warning']['e'])

    def test_the_error_string_is_empty_after_one_read_and_a_second_check_model_warns_again(self):
        t = self.C['checkModel_twice_read_twice']['unit_warning']
        self.assertEqual((t['e1'], t['e2'], t['e3']), (True, False, True))

    def test_the_help_texts(self):
        h = self.C['help']
        self.assertIn('Set when checkModel is used to turn on specific features for checking.', h['checkModel'])
        self.assertIn('Enable unit checking.', h['unitChecking'])

    def test_the_page_says_what_was_measured_and_what_is_not_known(self):
        p = prose(L25)
        for key in ('`--checkModel`', '`--unitChecking=false`', '`--ignoreCommandLineOptionsAnnotation`'):
            self.assertIn(key, p, key)
        self.assertNotIn('原因は確かめていません', L25)
        self.assertIn('【未確認】', L25)
        # the cause in 1.27.2 is not known: the 1.27 guide does not list the flag
        self.assertIn('1.27 の手引き', L25)

    def test_the_two_ignore_flags_do_what_the_guide_says(self):
        f = P['ignoreflags']
        self.assertAlmostEqual(f['simflags_default']['max_T_error_all_rows'], 0.0939352, places=6)
        self.assertTrue(f['simflags_default']['statistics_in_messages'])
        self.assertLess(f['simflags_ignoreSimulationFlagsAnnotation']['max_T_error_all_rows'], 5e-9)
        self.assertFalse(f['simflags_ignoreSimulationFlagsAnnotation']['statistics_in_messages'])
        self.assertEqual((f['cmdline_default']['warns_in_check'], f['cmdline_default']['warns_in_sim']), (True, True))
        self.assertEqual((f['cmdline_ignoreCommandLineOptionsAnnotation']['warns_in_check'], f['cmdline_ignoreCommandLineOptionsAnnotation']['warns_in_sim']), (True, False))
        self.assertIn('`ignoreSimulationFlagsAnnotation`', prose(L14))
        self.assertIn('4.8e-9 に戻り', prose(L14))


class UsesAndVendor(unittest.TestCase):
    U = P['uses']

    def test_the_order_of_loading_changes_the_messages(self):
        pre = self.U['msl410_loaded_first_then_uses_323']
        self.assertIn('Modelica 4.1.0 is used instead which states that it is only compatible with a conversion script', pre['err_load'])
        self.assertEqual(pre['version_of_Modelica'], '"4.1.0"')
        auto = self.U['nothing_loaded_uses_323']
        self.assertIn('Automatically loaded package Modelica 3.2.3', auto['err_load'])
        self.assertNotIn('Warning', auto['err_load'])
        self.assertEqual(auto['version_of_Modelica'], '"3.2.3"')
        skip = self.U['nothing_loaded_uses_999']
        self.assertIn('Skipped loading package Modelica (9.9.9)', skip['err_load'])
        self.assertNotIn('Warning', skip['err_load'])
        newer = self.U['msl323_loaded_first_then_uses_410']
        self.assertIn('but this package was already loaded with version 3.2.3', newer['err_load'])
        self.assertIn('4.1.0 is newer than 3.2.3', newer['err_load'])

    def test_all_of_them_still_pass_the_check(self):
        for k, v in self.U.items():
            self.assertIn('completed successfully', v['check'], k)

    def test_the_page_names_each_order(self):
        p = prose(L14)
        for key in ('自動で読み込みました', '読み込みを飛ばした', '4.1.0 のほうが新しい'):
            self.assertIn(key, p, key)

    def test_the_vendor_annotations_survive_a_save(self):
        v = P['vendor']
        self.assertEqual((v['save_returned'], v['saved_has_tool_annotation'], v['saved_has_plot_annotation'], v['errors']), ('true', True, True, ''))
        self.assertIn('`saveModel`', prose(L14))
        self.assertIn('元の形のまま残りました', prose(L14))


class DocumentationApi(unittest.TestCase):
    D = P['doc']

    def test_the_value_has_three_strings_and_a_missing_class_gives_three_empty_ones_without_an_error(self):
        self.assertEqual(self.D['size_of_the_returned_array'], '{3}')
        for k in ('missing_nested_class_raw', 'missing_top_class_raw'):
            self.assertEqual(self.D[k], '{"", "", ""}')
        self.assertEqual((self.D['missing_nested_class_errors'], self.D['missing_top_class_errors']), ('', ''))
        self.assertIn('`{"", "", ""}`', prose(L34))

    def test_the_third_string_is_the_vendor_annotation_infoheader(self):
        x = self.D['infoHeader_annotation']
        self.assertEqual(x['infoHeader'], '<style>p {color: red}</style>')
        self.assertEqual(x['info'], '<html><p>hello</p></html>')
        self.assertIn('__OpenModelica_infoHeader', x['modifier_names'])
        self.assertIn('`__OpenModelica_infoHeader =', prose(L34))
        self.assertIn('`{info,revision,infoHeader}`', prose(L34))

    def test_a_string_without_html_is_returned_as_written_and_figures_are_accepted_but_not_returned(self):
        self.assertEqual(self.D['plain_text'], {'info': 'just text, no html', 'revisions': ''})
        f = self.D['figures']
        self.assertEqual((f['info'], f['errors']), ('<html><p>f</p></html>', ''))
        self.assertIn('completed successfully', f['check'])
        self.assertIn('"figures"', f['modifier_names'])
        for key in ('`figures`', '`<html>` で始まらない'):
            self.assertIn(key, prose(L34), key)

    def test_the_msl_users_guide_numbers_and_order(self):
        self.assertEqual((self.D['msl_users_guide_info_chars'], self.D['msl_users_guide_info_a_tags']), (4193, 21))
        want = ['Overview', 'Connectors', 'Conventions', 'ReleaseNotes', 'Contact']
        self.assertEqual(self.D['msl_package_order'], want)
        self.assertEqual(self.D['msl_users_guide_classes'], '{' + ', '.join(want) + '}')
        self.assertEqual(self.D['docpkg_users_guide_classes'], '{Overview, ReleaseNotes}')
        self.assertIn('4193', prose(L34))

    def test_the_lines_of_the_msl_convention_that_the_page_cites_are_where_the_file_has_them(self):
        lines = P['msl_lines']
        cites = {'headings_h4_not_h1_h3': 554, 'h4_starts': 557, 'code_tag': 103, 'blockquote_pre': 106, 'figures_outside_paragraph': 232, 'figures_src_alt': 233,
                 'link_text_full_package': 300, 'link_scheme': 302, 'revisions_annotation': 579, 'revision_version_date_author': 1416}
        for k, n in cites.items():
            self.assertEqual(lines[k], [n], k)
            self.assertRegex(L34, rf'Conventions\.mo:(?:[\d・:]*\b{n}\b)', k)
        self.assertEqual(lines['package_mo_documentationclass'], [5])
        self.assertIn('UsersGuide/package.mo:5', L34)


class Ci1272Documentation(unittest.TestCase):
    RUN = 52521479302

    def test_the_run_is_in_the_ledger_with_fifteen_successful_jobs(self):
        runs = {r['run']: r for r in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_runs.csv')}
        r = runs[str(self.RUN)]
        self.assertEqual((r['branch'], r['sha'], r['conclusion'], r['jobs'], r['jobs_not_success']), ('main', '7fc973f', 'success', '15', ''))
        jobs = [j for j in csv_rows(ROOT / 'data/ci-run-numbers-2026-12/ci_jobs.csv') if j['run'] == str(self.RUN)]
        self.assertEqual(len(jobs), 15)
        self.assertTrue(all(j['conclusion'] == 'success' for j in jobs))
        self.assertIn('openmodelica', [j['job'] for j in jobs])

    def test_the_rooms_and_the_api_are_what_the_local_record_says(self):
        c = ci_lines(self.RUN)
        for room in ('DocRoom', 'DocPkg.Room'):
            self.assertIn(f'Class {room} has 2 equation(s) and 2 variable(s).', c[room])
            self.assertIn('columns: time, T, der(T), Qloss', c[room])
        self.assertIn('Documentation: info equal True (511 of 511 chars); revisions equal True (83 of 83 chars)', c['DocRoom'])
        self.assertIn('Documentation: info equal True (169 of 169 chars); revisions equal True (36 of 36 chars)', c['DocPkg.Room'])
        local = {r['class']: r for r in csv_rows(ROOT / 'data/language-annot/doc.csv')}
        for cls, lines in c.items():
            if cls == 'BrokenDoc':
                continue
            r = local['AnnotPlain' if cls == 'AnnotPlain(doc)' else cls]
            self.assertIn(f'Documentation: info equal True ({r["api_info_chars"]} of {r["source_info_chars"]} chars); revisions equal True ({r["api_revisions_chars"]} of {r["source_revisions_chars"]} chars)', lines, cls)
            self.assertIn(f'class comment: "{r["class_comment"]}"', lines, cls)
            names = ', '.join(f'"{n}"' for n in r['modifier_names'].split())
            prefix = 'Documentation modifier names: ' + (f'{{{names}}}' if names else '') + '; list shows'
            self.assertTrue(any(x.startswith(prefix) for x in lines), (cls, prefix))
        shown = {cls for cls, lines in c.items() if any('DocumentationClass: True' in x for x in lines)}
        self.assertEqual(shown, {'DocPkg', 'DocPkg.UsersGuide', 'DocPkg.UsersGuide.Overview', 'DocPkg.UsersGuide.ReleaseNotes'})

    def test_the_broken_document_stops_at_the_same_place_with_one_more_line_and_the_diagnosis_repeated(self):
        b = ci_lines(self.RUN)['BrokenDoc']
        self.assertEqual(b[1], "[<REPO>/src/Modelica/language-experiments/annot/BrokenDoc.mo:14:54-14:54:writable] Error: Missing token: ')'")
        self.assertIn('Error: Class BrokenDoc not found in scope <TOP>.', b)                 # 1.28.0-dev says only <top>
        local = json.loads((ROOT / 'data/language-annot/doc_diag.json').read_text(encoding='utf-8'))['BrokenDoc']
        self.assertNotIn('<TOP>', local['diag'])
        # the stdout of the harness: Error lines read after the first checkModel (3), after the second (6) and after simulate (2)
        for label, n in (('check1', 3), ('check', 6), ('sim', 2)):
            i = b.index(f'"@@LANGERR:{label}@@"') + 1
            j = b.index('"@@LANGEND@@"', i)
            self.assertEqual(len([x for x in b[i:j] if x.lstrip('"').startswith('Error')]), n, label)
        self.assertIn('1 回目', prose(L34))
        self.assertIn('scope <TOP>', prose(L34))

    def test_no_private_text_and_no_runner_path_in_the_copy(self):
        text = (CI / f'diag_run{self.RUN}.csv').read_text(encoding='utf-8')
        for bad in ('/home/', '/runner', 'runner@', 'noreply', '\\Users'):
            self.assertNotIn(bad, text)
        self.assertEqual(list(csv_rows(CI / f'diag_run{self.RUN}.csv')[0]), ['model', 'line', 'text'])

    def test_the_copy_is_listed_in_the_provenance_notes(self):
        self.assertIn(f'diag_run{self.RUN}.csv', (CI / 'provenance.md').read_text(encoding='utf-8'))


class NotebookRequiresTheApiNow(unittest.TestCase):
    """S273 は API の戻り値を「どう返っても落ちない」にしていた。S281 は、1.27.2 と手元で同じだった量だけを必須にした。"""

    def test_the_required_checks_are_five_per_class_and_a_correct_answer_passes_them_all(self):
        import test_language_documentation as TD
        import _dd_language as dd
        import io
        from contextlib import redirect_stdout
        from unittest import mock
        buf = io.StringIO()
        with redirect_stdout(buf), mock.patch.object(dd.O, 'query_language_model', TD.fake_query_factory()):
            checks = dd.doc_live_api()
        self.assertEqual(len(checks), 40)
        self.assertEqual(dd.failures(checks), [])
        self.assertEqual(dd.require(checks, strict=True), (40, 0))

    def test_each_kind_of_wrong_answer_fails_exactly_where_it_should(self):
        import test_language_documentation as TD
        import _dd_language as dd
        import io
        from contextlib import redirect_stdout
        from unittest import mock

        def run(**kw):
            with redirect_stdout(io.StringIO()), mock.patch.object(dd.O, 'query_language_model', TD.fake_query_factory(**kw)):
                return dd.failures(dd.doc_live_api())
        self.assertEqual(len(run(info_prefix='X')), 8)
        self.assertEqual(len(run(no_doc_class=True)), 4)
        self.assertEqual(len(run(comment='x')), 8)
        self.assertTrue(all('クラスのコメント' in c.name for c in run(comment='x')))

    def test_the_notebook_text_and_the_pages_no_longer_say_the_api_is_not_run(self):
        nb = (ROOT / 'src/marimo/dd_language_units.py').read_text(encoding='utf-8')
        self.assertNotIn('1.27.2 では未実行なので、起きたことを `LANG-DIAG` の行に出し、落とさない', nb)
        self.assertIn('必須', nb)
        self.assertNotIn('1.27.2 ではこの L3-4 のモデルは未実行', L34)
        self.assertNotIn('未実行です', L34)


class PagesAfterTheAudit(unittest.TestCase):
    def test_the_stale_words_are_gone(self):
        self.assertNotIn('準備中', L14)
        self.assertIn('](l3-4-documentation.md)', L14)
        for page in (L14, L25):
            self.assertNotIn('これから動きます', page)

    def test_the_lengths_are_within_the_limit_of_4000(self):
        import test_deep_dive_shape as S
        for name, text in (('l1-4', L14), ('l2-5', L25), ('l3-4', L34)):
            n = S.prose_chars(text)
            self.assertGreaterEqual(n, 2500, name)
            self.assertLessEqual(n, 4000, name)

    def test_the_run_that_ran_the_pages_is_named_only_in_the_sources(self):
        for name, text in (('l1-4', L14), ('l2-5', L25), ('l3-4', L34)):
            self.assertNotRegex(prose(text), r'run\s*\d{6,}', name)
            self.assertIn('run 52521479302', text.split('\n## 出典')[1], name)


class SpecChecksTable(unittest.TestCase):
    ROWS = csv_rows(AUDIT / 'spec_checks.csv')

    def test_the_table_has_the_columns_and_every_source_the_audit_read(self):
        self.assertEqual(list(self.ROWS[0]), ['source', 'section', 'quoted words', 'supports', 'verdict'])
        self.assertGreaterEqual(len(self.ROWS), 40)
        sources = {r['source'] for r in self.ROWS}
        for s in ('Modelica 3.6 18', 'Modelica 3.6 19', 'Modelica 3.6 4', 'OpenModelica 1.27 Compiler Flags', 'OpenModelica 1.27 Simulation Flags', 'OpenModelica 1.27 Scripting API', 'MSL 4.1.0+maint.om UsersGuide/Conventions.mo'):
            self.assertIn(s, sources)
        for r in self.ROWS:
            self.assertTrue(r['quoted words'] and r['verdict'], r)

    def test_the_findings_are_in_the_table(self):
        text = '\n'.join(r['verdict'] for r in self.ROWS)
        for key in ('revision（単数）', '4 章の例', '1.27 の手引きの一覧に --checkModel は無い'):
            self.assertIn(key, text)


if __name__ == '__main__':
    unittest.main()
