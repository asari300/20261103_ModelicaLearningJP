#!/usr/bin/env python3
"""S281 audit (L1-4, L2-5, L3-4): runs of the annot models and of variants of them with the local omc (1.28.0-dev), own mos files (omc_run.py is read, not changed).

Usage (repository root, TMPDIR inside the worktree, CPU idle, no other omc): .venv/bin/python data/language-annot-audit-2026-12/omc_probes.py <work folder inside the worktree>
Writes omc_probes.json.  Groups:
  numbers   the room, the flag room (Euler), the -override runs, the unit rooms: measured over ALL rows against indep_numbers.py (the last time is in the csv twice)
  hide      HideResult and -ignoreHideResult: which columns the csv has
  vendor    saveModel of a model with vendor annotations: are they kept intact
  units     forms the writer did not run: a function argument, der, a literal and a unitless parameter added to a W, unit = "1", degC; each with and without --unitChecking
  checkcause  which switch makes checkModel warn without --unitChecking (--checkModel, --unitChecking, instantiateModel), and getErrorString read twice
  uses      uses(Modelica(version = ...)) with MSL loaded before, after, not at all
  doc       getDocumentationAnnotation: the raw value, a missing class, infoHeader, a string without <html>, figures, the MSL UsersGuide, the order of the classes
  msl       the lines of the MSL file Conventions.mo (read only) that the page cites
"""
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(HERE))
import indep_numbers as IN  # noqa: E402
import omc_run as O  # noqa: E402

MO = ROOT / 'src/Modelica/language-experiments/annot'
OUT = HERE / 'omc_probes.json'
MSL_DIR = Path.home() / '.openmodelica/libraries/Modelica 4.1.0+maint.om'


def clean(s, tmp):
    return O.scrub(s.replace(str(tmp), '<TMP>')).strip()


def omc(tmp, mos_lines, name='p'):
    p = Path(tmp) / f'{name}.mos'
    p.write_text('\n'.join(mos_lines) + '\n', encoding='utf-8')
    done = subprocess.run(['omc', p.name], cwd=tmp, capture_output=True, text=True, timeout=900)
    return done


def marked(stdout):
    """{label: printed text} for the statements printed between "@@label@@" and "@@END@@"."""
    out = {}
    for m in re.finditer(r'^"@@(\w+)@@"\n(.*?)^"@@END@@"$', stdout, re.S | re.M):
        out[m.group(1)] = m.group(2).strip()
    return out


def stage(label, stmt):
    return f'"@@{label}@@"; {stmt}; "@@END@@";'


def unquote(s):
    s = s.strip()
    if s.startswith('"') and s.endswith('"'):
        s = s[1:-1]
    return re.sub(r'\\(["\\])', r'\1', s.replace('\\n', '\n'))


def run_model(tmp, name, text, sim=True, flags='', stop=2000.0, n=100, tol=1e-10, extra_before=()):
    """loadFile, checkModel, getErrorString, simulate; returns the check text, the error strings of the two stages and the csv."""
    (Path(tmp) / f'{name}.mo').write_text(text, encoding='utf-8')
    simf = f', simflags="{flags}"' if flags else ''
    mos = [*extra_before, f'loadFile("{name}.mo"); getErrorString();', f'cd("{tmp}");',
           stage('check', f'checkModel({name})'), stage('errcheck', 'getErrorString()')]
    if sim:
        mos += [f'simulate({name}, startTime=0, stopTime={stop}, numberOfIntervals={n}, tolerance={tol}, method="dassl", outputFormat="csv", fileNamePrefix="{name}_r"{simf});',
                stage('errsim', 'getErrorString()')]
    done = omc(tmp, mos, name)
    st = marked(done.stdout)
    rec = O._record(done.stdout)
    res = O._try_csv(Path(tmp) / f'{name}_r_res.csv') if sim else None
    return {'check': clean(unquote(st.get('check', '')), tmp), 'err_check': clean(unquote(st.get('errcheck', '')), tmp), 'err_sim': clean(unquote(st.get('errsim', '')), tmp),
            'messages': clean(rec['messages'], tmp), 'result': res}


def mo(name):
    return (MO / f'{name}.mo').read_text(encoding='utf-8')


def numbers(tmp):
    out = {}

    def rows_info(res):
        t = res['time']
        return {'rows': len(t), 'last_time_twice': t[-1] == t[-2], 'distinct_times': len(set(t)), 'columns': list(res)}

    def room(label, model_text, name, q=500.0, flags='', stop=IN.STOP, n=IN.INTERVALS):
        r = run_model(tmp, name, model_text, flags=flags, stop=stop, n=n)
        res = r['result']
        d = {'check': r['check'], 'messages': r['messages'], 'err_sim': r['err_sim']}
        if res is not None:
            d.update(rows_info(res))
            d['max_T_error_all_rows'] = max(abs(v - IN.room(t, q)) for t, v in zip(res['time'], res['T']))
            d['T_last'] = res['T'][-1]
            if 'Qloss' in res:
                d['max_Qloss_error_all_rows'] = max(abs(v - IN.G * (IN.room(t, q) - IN.TOUT)) for t, v in zip(res['time'], res['Qloss']))
            # error over the 101 grid points only (t = 0, 200, ..., 20000) and over the rows that are not on that grid
            d['max_T_error_at_multiples_of_200'] = max((abs(v - IN.room(t, q)) for t, v in zip(res['time'], res['T']) if abs(t / 200 - round(t / 200)) < 1e-9), default=None)
        return label, d

    def as_(src, name):
        return mo(src).replace(src, name)

    out.update([room('plain', as_('AnnotPlain', 'P_plain'), 'P_plain')])
    out.update([room('flags_euler', as_('AnnotFlags', 'P_flags'), 'P_flags')])
    ref = run_model(tmp, 'P_ref', as_('AnnotPlain', 'P_ref'), stop=IN.STOP, n=IN.INTERVALS)['result']
    out['differences_vs_plain'] = {}
    for src_name in ('AnnotRich', 'AnnotEval', 'AnnotVendor', 'AnnotNoExp'):
        nm = 'P_d_' + src_name
        res = run_model(tmp, nm, as_(src_name, nm), stop=IN.STOP, n=IN.INTERVALS)['result']
        out['differences_vs_plain'][src_name] = max(abs(a - b) for a, b in zip(ref['T'], res['T']))
    out.update([room('plain_override_q1000', as_('AnnotPlain', 'P_plain_o'), 'P_plain_o', q=1000.0, flags='-override=Q=1000')])
    res = run_model(tmp, 'P_eval_o', as_('AnnotEval', 'P_eval_o'), flags='-override=Q=1000', stop=IN.STOP, n=IN.INTERVALS)
    r = res['result']
    out['eval_override_q1000'] = {'T_last': r['T'][-1], 'max_error_vs_q500': max(abs(v - IN.room(t, 500.0)) for t, v in zip(r['time'], r['T'])),
                                  'max_error_vs_q1000': max(abs(v - IN.room(t, 1000.0)) for t, v in zip(r['time'], r['T'])),
                                  'sim_text': (res['messages'] + '\n' + res['err_sim']).strip()}
    # HideResult
    rh = run_model(tmp, 'P_hide', as_('AnnotHide', 'P_hide'))
    ri = run_model(tmp, 'P_hide_i', as_('AnnotHide', 'P_hide_i'), flags='-ignoreHideResult')
    out['hide'] = {'columns_default': list(rh['result']), 'columns_ignoreHideResult': list(ri['result'])}
    # unit rooms
    for label, tset in (('plain', 295.15), ('wrong', 22.0)):
        base = mo('UnitRoomPlain' if label == 'plain' else 'UnitTrapWrong').replace('UnitRoomPlain', 'P_u_plain').replace('UnitTrapWrong', 'P_u_wrong')
        nm = f'P_u_{label}'
        r = run_model(tmp, nm, base, stop=IN.USTOP, n=100)
        res = r['result']
        out[f'unit_{label}'] = {'rows': len(res['time']), 'max_T_error_all_rows': max(abs(v - IN.unit_closed(t, tset)) for t, v in zip(res['time'], res['T'])),
                                'T_last': res['T'][-1], 'Q_last': res['Q'][-1], 'max_Q_error_all_rows': max(abs(v - IN.unit_q(t, tset)) for t, v in zip(res['time'], res['Q'])), 'columns': list(res)}
    # displayUnit does not change the csv
    plain_u = run_model(tmp, 'P_u_plain2', mo('UnitRoomPlain').replace('UnitRoomPlain', 'P_u_plain2'), stop=IN.USTOP, n=100)['result']
    for src_name in ('UnitRoomDegC', 'UnitRoomDegF'):
        nm = 'P_' + src_name
        res = run_model(tmp, nm, mo(src_name).replace(src_name, nm), stop=IN.USTOP, n=100)['result']
        out[f'unit_{src_name}'] = {'max_T_error_all_rows': max(abs(v - IN.unit_closed(t, 295.15)) for t, v in zip(res['time'], res['T'])),
                                   'max_T_difference_vs_plain': max(abs(a - b) for a, b in zip(res['T'], plain_u['T'])), 'T_last': res['T'][-1]}
    return out


def vendor(tmp):
    name = 'P_vendor'
    text = mo('AnnotVendor').replace('AnnotVendor', name)
    (Path(tmp) / f'{name}.mo').write_text(text, encoding='utf-8')
    done = omc(tmp, [f'loadFile("{name}.mo"); getErrorString();', f'cd("{tmp}");', stage('save', f'saveModel("saved.mo", {name})'), stage('list', f'list({name})'), stage('err', 'getErrorString()')], name)
    st = marked(done.stdout)
    saved = (Path(tmp) / 'saved.mo').read_text(encoding='utf-8') if (Path(tmp) / 'saved.mo').is_file() else ''
    return {'save_returned': st.get('save'), 'saved_has_tool_annotation': '__Acme_tool(setting = 1, mode = "fast")' in saved, 'saved_has_plot_annotation': '__Acme_plot(color = "red", hidden = true)' in saved,
            'list_has_tool_annotation': '__Acme_tool' in unquote(st.get('list', '')), 'errors': clean(unquote(st.get('err', '')), tmp)}


UNIT_HEAD = '''model {n}
  type Temperature = Real(unit = "K");
  type Power = Real(unit = "W");
  type HeatCapacity = Real(unit = "J/K");
  type Conductance = Real(unit = "W/K");
  type WrongCapacity = Real(unit = "J");
  parameter {cap} C = 2e5;
  parameter Conductance G = 50;
  parameter Conductance Kp = 1000;
  parameter Temperature Tout = 273.15;
  parameter Temperature Tset = 295.15;
{decl}  Temperature T(start = 273.15, fixed = true);
  Power Q;
equation
  Q = Kp * (Tset - T);
  C * der(T) = Q + G * (Tout - T);
{eq}  annotation(experiment(StartTime = 0, StopTime = 2000, Tolerance = 1e-10, Interval = 20){flag});
end {n};
'''
FUN = '''  function Heat
    input Real dT(unit = "K");
    output Real q(unit = "W");
  algorithm
    q := 1000 * dT;
  end Heat;
'''
# (name, extra declarations, extra equations, capacity type, what the form is)
UNIT_FORMS = (
    ('UFunBad', FUN + '  Power Qf;\n', '  Qf = Heat(Q);\n', 'HeatCapacity', 'a W variable is passed to a function argument declared in K'),
    ('UFunGood', FUN + '  Power Qf;\n', '  Qf = Heat(Tset - T);\n', 'HeatCapacity', 'control: a K difference is passed to the K argument'),
    ('UDerBad', '  Real Tdot(unit = "K");\n', '  Tdot = der(T);\n', 'HeatCapacity', 'der(T) (K/s) is given to a variable declared in K'),
    ('UDerGood', '  Real Tdot(unit = "K/s");\n', '  Tdot = der(T);\n', 'HeatCapacity', 'control: der(T) is given to a variable declared in K/s'),
    ('UDerCap', '', '', 'WrongCapacity', 'the heat capacity is declared in J, so C der(T) is J K/s and not W'),
    ('UConstLit', '  Power Qc;\n', '  Qc = Kp * (Tset - T) + 5;\n', 'HeatCapacity', 'a literal 5 is added to a W expression'),
    ('UConstNoUnit', '  parameter Real k = 5;\n  Power Qc;\n', '  Qc = Kp * (Tset - T) + k;\n', 'HeatCapacity', 'a parameter without a unit is added to a W expression'),
    ('UConstK', '  parameter Temperature kw = 5;\n  Power Qc;\n', '  Qc = Kp * (Tset - T) + kw;\n', 'HeatCapacity', 'a parameter in K is added to a W expression'),
    ('UOneGood', '  Real r(unit = "1");\n', '  r = Q / (Kp * Tset);\n', 'HeatCapacity', 'control: W / (W/K K) assigned to unit "1"'),
    ('UOneBad', '  Real r(unit = "1");\n', '  r = Q;\n', 'HeatCapacity', 'a W variable assigned to a variable of unit "1"'),
    ('UOneExp', '  Real e;\n', '  e = exp(T / 273.15);\n', 'HeatCapacity', 'exp of a K/K ratio (control) '),
    ('UExpK', '  Real e;\n', '  e = exp(T);\n', 'HeatCapacity', 'exp of a variable in K'),
    ('UDegC', '  Real Tc(unit = "degC");\n', '  Tc = T - 273.15;\n', 'HeatCapacity', 'a K difference assigned to a variable declared in degC'),
)


def units(tmp):
    out = {}
    for name, decl, eq, cap, what in UNIT_FORMS:
        d = {'form': what}
        for flagged in (False, True):
            nm = f'{name}{"_on" if flagged else "_off"}'
            text = UNIT_HEAD.format(n=nm, cap=cap, decl=decl, eq=eq, flag=(',\n    __OpenModelica_commandLineOptions = "--unitChecking"' if flagged else ''))
            r = run_model(tmp, nm, text, sim=flagged)
            key = 'on' if flagged else 'off'
            d[key] = {'check_first_line': r['check'].splitlines()[0] if r['check'] else '', 'warns_in_check': 'INCONSISTENT' in r['err_check'] or 'Warning' in r['err_check'],
                      'err_check': r['err_check']}
            if flagged:
                d[key].update({'warns_in_sim': 'INCONSISTENT' in r['err_sim'] or 'Warning' in r['err_sim'], 'err_sim': r['err_sim'], 'has_result': r['result'] is not None})
        out[name] = d
    return out


def ignoreflags(tmp):
    """The two compiler flags that make omc ignore the annotations __OpenModelica_simulationFlags and __OpenModelica_commandLineOptions (the page cites them, the writer did not run them)."""
    out = {}
    base = run_model(tmp, 'P_fl_a', mo('AnnotFlags').replace('AnnotFlags', 'P_fl_a'), stop=IN.STOP, n=IN.INTERVALS)
    ig = run_model(tmp, 'P_fl_b', mo('AnnotFlags').replace('AnnotFlags', 'P_fl_b'), stop=IN.STOP, n=IN.INTERVALS,
                   extra_before=['setCommandLineOptions("--ignoreSimulationFlagsAnnotation=true"); getErrorString();'])
    for label, r in (('default', base), ('ignoreSimulationFlagsAnnotation', ig)):
        res = r['result']
        out['simflags_' + label] = {'max_T_error_all_rows': max(abs(v - IN.room(t, 500.0)) for t, v in zip(res['time'], res['T'])), 'statistics_in_messages': 'STATISTICS' in r['messages']}
    c0 = run_model(tmp, 'P_cl_a', mo('UnitCheckBad').replace('UnitCheckBad', 'P_cl_a'))
    c1 = run_model(tmp, 'P_cl_b', mo('UnitCheckBad').replace('UnitCheckBad', 'P_cl_b'),
                   extra_before=['setCommandLineOptions("--ignoreCommandLineOptionsAnnotation=true"); getErrorString();'])
    for label, r in (('default', c0), ('ignoreCommandLineOptionsAnnotation', c1)):
        out['cmdline_' + label] = {'warns_in_check': 'INCONSISTENT' in r['err_check'], 'warns_in_sim': 'INCONSISTENT' in r['err_sim'], 'has_result': r['result'] is not None}
    return out


def checkcause(tmp):
    name = 'P_off'
    text = UNIT_HEAD.format(n=name, cap='HeatCapacity', decl='', eq='', flag='').replace('Q = Kp * (Tset - T);', 'Q = Kp * (Tset - T) + Tset;')
    (Path(tmp) / f'{name}.mo').write_text(text, encoding='utf-8')
    cases = {
        'instantiateModel': ['', stage('x', f'instantiateModel({name})'), stage('e', 'getErrorString()')],
        'checkModel': ['', stage('x', f'checkModel({name})'), stage('e', 'getErrorString()')],
        'checkModel_unitChecking_false_set': ['setCommandLineOptions("--unitChecking=false"); getErrorString();', stage('x', f'checkModel({name})'), stage('e', 'getErrorString()')],
        'instantiateModel_after_checkModel_flag': ['setCommandLineOptions("--checkModel=true"); getErrorString();', stage('x', f'instantiateModel({name})'), stage('e', 'getErrorString()')],
        'instantiateModel_unitChecking': ['setCommandLineOptions("--unitChecking=true"); getErrorString();', stage('x', f'instantiateModel({name})'), stage('e', 'getErrorString()')],
        'instantiateModel_frontEndUnitCheck': ['setCommandLineOptions("-d=frontEndUnitCheck"); getErrorString();', stage('x', f'instantiateModel({name})'), stage('e', 'getErrorString()')],
        'checkModel_twice_read_twice': ['', stage('x', f'checkModel({name})'), stage('e1', 'getErrorString()'), stage('e2', 'getErrorString()'), stage('y', f'checkModel({name})'), stage('e3', 'getErrorString()')],
    }
    out = {}
    for label, stmts in cases.items():
        pre = [stmts[0]] if stmts[0] else []
        done = omc(tmp, [*pre, f'loadFile("{name}.mo"); getErrorString();', f'cd("{tmp}");', *stmts[1:]], f'c_{label}')
        st = marked(done.stdout)
        out[label] = {k: clean(unquote(v), tmp)[:600] for k, v in st.items() if k != 'x'}
        out[label]['unit_warning'] = {k: ('INCONSISTENT' in unquote(v)) for k, v in st.items() if k.startswith('e')}
    help_ = {}
    for flag in ('checkModel', 'unitChecking'):
        h = subprocess.run(['omc', f'--help={flag}'], capture_output=True, text=True, cwd=tmp).stdout
        help_[flag] = h.strip()
    out['help'] = help_
    return out


def uses(tmp):
    for n, v in (('AnnotUsesOld', '3.2.3'), ('AnnotUsesNone', '9.9.9'), ('AnnotPlain', '4.1.0')):
        (Path(tmp) / f'{n}.mo').write_text(mo(n), encoding='utf-8')
    cases = {
        'msl410_loaded_first_then_uses_323': ['loadModel(Modelica, {"4.1.0"}); getErrorString();', 'loadFile("AnnotUsesOld.mo")', 'AnnotUsesOld'],
        'nothing_loaded_uses_323': ['', 'loadFile("AnnotUsesOld.mo")', 'AnnotUsesOld'],
        'nothing_loaded_uses_999': ['', 'loadFile("AnnotUsesNone.mo")', 'AnnotUsesNone'],
        'uses_323_then_uses_410': ['', 'loadFile("AnnotUsesOld.mo"); getErrorString(); loadFile("AnnotPlain.mo")', 'AnnotPlain'],
        'msl323_loaded_first_then_uses_410': ['loadModel(Modelica, {"3.2.3"}); getErrorString();', 'loadFile("AnnotPlain.mo")', 'AnnotPlain'],
    }
    out = {}
    for label, (pre, load, target) in cases.items():
        mos = [pre] if pre else []
        mos += [stage('load', load), stage('errload', 'getErrorString()'), stage('version', 'getVersion(Modelica)'), f'cd("{tmp}");', stage('check', f'checkModel({target})'), stage('errcheck', 'getErrorString()')]
        done = omc(tmp, mos, f'u_{label}')
        st = marked(done.stdout)
        out[label] = {'load': st.get('load'), 'err_load': clean(unquote(st.get('errload', '')), tmp), 'version_of_Modelica': st.get('version'),
                      'check': clean(unquote(st.get('check', '')), tmp), 'err_check': clean(unquote(st.get('errcheck', '')), tmp)}
    return out


def doc(tmp):
    out = {}
    pkg = (MO / 'DocPkg.mo').read_text(encoding='utf-8')
    (Path(tmp) / 'DocPkg.mo').write_text(pkg, encoding='utf-8')
    (Path(tmp) / 'DocRoom.mo').write_text(mo('DocRoom'), encoding='utf-8')
    extra = '''model DocX
  "Documentation forms"
  Real x(start = 0, fixed = true);
equation
  der(x) = 1;
  annotation(Documentation(info = "<html><p>hello</p></html>", revisions = "<html><p>r</p></html>", __OpenModelica_infoHeader = "<style>p {color: red}</style>"));
end DocX;
model DocPlainText
  Real x(start = 0, fixed = true);
equation
  der(x) = 1;
  annotation(Documentation(info = "just text, no html", revisions = ""));
end DocPlainText;
model DocFigures
  Real x(start = 0, fixed = true);
equation
  der(x) = 1;
  annotation(Documentation(info = "<html><p>f</p></html>", figures = {Figure(title = "t", identifier = "f1", plots = {Plot(curves = {Curve(y = x)})})}));
end DocFigures;
'''
    (Path(tmp) / 'DocX.mo').write_text(extra, encoding='utf-8')
    stmts = [
        'loadFile("DocRoom.mo"); getErrorString();', 'loadFile("DocPkg.mo"); getErrorString();', 'loadFile("DocX.mo"); getErrorString();', f'cd("{tmp}");',
        stage('raw_room_size', 'size(getDocumentationAnnotation(DocRoom))'),
        stage('raw_missing', 'getDocumentationAnnotation(DocPkg.Nope)'), stage('err_missing', 'getErrorString()'),
        stage('raw_missing_top', 'getDocumentationAnnotation(NoSuchTopClass)'), stage('err_missing_top', 'getErrorString()'),
        stage('x', 'dx := getDocumentationAnnotation(DocX)'),
        'writeFile("x_info.txt", dx[1]); writeFile("x_rev.txt", dx[2]); writeFile("x_hdr.txt", dx[3]);',
        stage('x_names', 'getAnnotationNamedModifiers(DocX, "Documentation")'),
        stage('plain', 'dp := getDocumentationAnnotation(DocPlainText)'), 'writeFile("p_info.txt", dp[1]); writeFile("p_rev.txt", dp[2]);',
        stage('fig', 'df := getDocumentationAnnotation(DocFigures)'), 'writeFile("f_info.txt", df[1]);',
        stage('fig_names', 'getAnnotationNamedModifiers(DocFigures, "Documentation")'),
        stage('fig_check', 'checkModel(DocFigures)'), stage('err_fig', 'getErrorString()'),
        stage('pkg_classes', 'getClassNames(DocPkg.UsersGuide)'),
        'loadModel(Modelica, {"4.1.0"}); getErrorString();',
        stage('msl_classes', 'getClassNames(Modelica.UsersGuide)'),
        'dm := getDocumentationAnnotation(Modelica.UsersGuide); writeFile("msl_info.txt", dm[1]);',
        stage('msl_comment', 'getClassComment(Modelica.UsersGuide)'),
    ]
    (Path(tmp) / 'DocX.mo').write_text(extra, encoding='utf-8')
    # DocX.mo holds three top-level models; loadFile loads all
    done = omc(tmp, stmts, 'doc')
    st = marked(done.stdout)

    def rd(n):
        p = Path(tmp) / n
        return p.read_text(encoding='utf-8') if p.is_file() else None

    msl_info = rd('msl_info.txt') or ''
    out = {'size_of_the_returned_array': st.get('raw_room_size'), 'missing_nested_class_raw': st.get('raw_missing'), 'missing_nested_class_errors': clean(unquote(st.get('err_missing', '')), tmp),
           'missing_top_class_raw': st.get('raw_missing_top'), 'missing_top_class_errors': clean(unquote(st.get('err_missing_top', '')), tmp),
           'infoHeader_annotation': {'info': rd('x_info.txt'), 'revisions': rd('x_rev.txt'), 'infoHeader': rd('x_hdr.txt'), 'modifier_names': st.get('x_names')},
           'plain_text': {'info': rd('p_info.txt'), 'revisions': rd('p_rev.txt')},
           'figures': {'info': rd('f_info.txt'), 'modifier_names': st.get('fig_names'), 'check': clean(unquote(st.get('fig_check', '')), tmp), 'errors': clean(unquote(st.get('err_fig', '')), tmp)},
           'docpkg_users_guide_classes': st.get('pkg_classes'), 'msl_users_guide_classes': st.get('msl_classes'), 'msl_users_guide_comment': st.get('msl_comment'),
           'msl_users_guide_info_chars': len(msl_info), 'msl_users_guide_info_a_tags': len(re.findall(r'<a\s', msl_info))}
    out['msl_package_order'] = (MSL_DIR / 'UsersGuide/package.order').read_text(encoding='utf-8').split()
    return out


MSL_KEYS = {
    'headings_h4_not_h1_h3': 'the headings <code>&lt;h1&gt;</code>',
    'h4_starts': 'The utilized heading format starts with',
    'code_tag': 'For constants, parameters and variables in code segments',
    'blockquote_pre': 'Write multi or single line code segments as quoted preformatted text',
    'figures_outside_paragraph': 'Figures have to be placed <strong>outside</strong> of paragraphs',
    'figures_src_alt': 'Figures need to have <strong>at least</strong>',
    'link_text_full_package': 'The hyperlink text in between',
    'link_scheme': 'Modelica hyperlinks have to use the scheme',
    'revisions_annotation': 'annotation(Documentation(revisions=',
    'revision_version_date_author': 'Version number, date, author and comments shall be included',
}


def msl_lines():
    path = MSL_DIR / 'UsersGuide/Conventions.mo'
    lines = path.read_text(encoding='utf-8').splitlines()
    found = {k: [i for i, ln in enumerate(lines, 1) if key in ln] for k, key in MSL_KEYS.items()}
    pk = (MSL_DIR / 'UsersGuide/package.mo').read_text(encoding='utf-8').splitlines()
    found['package_mo_documentationclass'] = [i for i, ln in enumerate(pk, 1) if 'DocumentationClass=true' in ln]
    return found


def main():
    ver = O.omc_version()
    assert '1.28' in ver, ver
    work = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    out = {'omc': ver}
    with tempfile.TemporaryDirectory(prefix='annotprobe_', dir=work) as tmp:
        for key, fn in (('numbers', numbers), ('vendor', vendor), ('units', units), ('checkcause', checkcause), ('ignoreflags', ignoreflags), ('uses', uses), ('doc', doc)):
            out[key] = fn(tmp)
            OUT.write_text(json.dumps({**out, 'msl_lines': msl_lines()}, indent=1, ensure_ascii=False, default=str) + '\n', encoding='utf-8')
            print('done', key, flush=True)
    out['msl_lines'] = msl_lines()
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
