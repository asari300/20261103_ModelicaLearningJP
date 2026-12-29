#!/usr/bin/env python3
"""S278 audit (L2-9, L3-2): runs of the Init* models and of variants of them with the local omc (1.28.0-dev), own mos files (omc_run.py is read, not changed).

Usage (repository root, TMPDIR inside the worktree, CPU idle, no other omc): .venv/bin/python data/language-diag-init-audit-2026-12/omc_probes.py
Writes omc_probes.json.  Groups:
  base      the cases of the page, measured over all rows against indep_numbers.py
  over      InitOver with fixed = true and start near 10 (the consistent-but-over-specified case)
  count     conditions that are counted but sit on one variable, and two conditions on the other variable
  params    fixed of a parameter (default) and a free parameter
  nlstart   InitNonlin: which root omc finds for many start values; the heater power at which the roots disappear
  flags     -d=initialization, -lv=LOG_INIT, LOG_INIT_V, LOG_NLS, -w, --tearingMethod on the failing cases
  errstr    getErrorString() read twice
"""
import json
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

MO = ROOT / 'src/Modelica/language-experiments/diag'
STOP, N, TOL = 20000.0, 100, 1e-10
OUT = HERE / 'omc_probes.json'


def src(model):
    return (MO / f'{model}.mo').read_text(encoding='utf-8')


def edit(model, *pairs, name=None, initial=None):
    """Model text with (old, new) edits; `initial` lines are added to (or make) the initial equation section."""
    t = src(model)
    for old, new in pairs:
        assert old in t, (model, old)
        t = t.replace(old, new)
    if initial:
        extra = ''.join(f'  {s};\n' for s in initial)
        if '\ninitial equation\n' in t:
            t = t.replace('\ninitial equation\n', '\ninitial equation\n' + extra, 1)
        else:
            t = t.replace('\n  annotation(', '\ninitial equation\n' + extra + '  annotation(', 1)
    if name:
        t = t.replace(f'model {model}', f'model {name}', 1).replace(f'end {model};', f'end {name};')
    return t


def run(tmp, name, text, options='', flags='', stop=STOP, n=N, errstr_twice=False):
    p = Path(tmp) / f'{name}.mo'
    p.write_text(text, encoding='utf-8')
    simf = f', simflags="{flags}"' if flags else ''
    mos = ([f'setCommandLineOptions("{options}"); getErrorString();'] if options else []) + [
        f'loadFile("{p}"); getErrorString();', f'cd("{tmp}");',
        f'"@@LANGERR:checkmodel@@"; checkModel({name}); "@@LANGEND@@";', '"@@LANGERR:check1@@"; getErrorString(); "@@LANGEND@@";',
        f'simulate({name}, startTime=0, stopTime={stop}, numberOfIntervals={n}, tolerance={TOL}, method="dassl", outputFormat="csv", fileNamePrefix="{name}_r"{simf});',
        '"@@LANGERR:sim@@"; getErrorString(); "@@LANGEND@@";']
    if errstr_twice:
        mos += ['"@@LANGERR:sim2@@"; getErrorString(); "@@LANGEND@@";']
    (Path(tmp) / 'p.mos').write_text('\n'.join(mos) + '\n', encoding='utf-8')
    done = subprocess.run(['omc', 'p.mos'], cwd=tmp, capture_output=True, text=True, timeout=900)
    stages = O._stages(done.stdout)
    rec = O._record(done.stdout)
    res = O._try_csv(Path(tmp) / f'{name}_r_res.csv')
    clean = lambda s: O.scrub(s.replace(tmp, '<TMP>')).strip()          # noqa: E731
    return {'check': clean(stages.get('checkmodel', '')), 'diag': clean(stages.get('check1', '') + stages.get('sim', '')), 'diag_second_read': clean(stages.get('sim2', '')),
            'messages': clean(rec['messages']), 'result': res}


def few_error(res):
    """The largest |TA - exact| and |TW - exact| over all rows, at the times of the time column."""
    return max(max(abs(a - e[0]), abs(b - e[1])) for t, a, b in zip(res['time'], res['TA'], res['TW']) for e in [IN.few_at(t)])


def summary(r, cols=None):
    """What goes into the json: the diagnostics and, if there is a result, rows and first/last values."""
    out = {'has_result': r['result'] is not None, 'check': r['check'], 'diag': r['diag'], 'messages': r['messages']}
    if r['result'] is not None:
        res = r['result']
        out['rows'] = len(res['time'])
        out['distinct_times'] = len(set(res['time']))
        out['repeated_times'] = sorted({v for v in res['time'] if res['time'].count(v) > 1})
        out['columns'] = list(res)
        out['first'] = {k: v[0] for k, v in res.items()}
        out['last'] = {k: v[-1] for k, v in res.items()}
    return out


def main():
    ver = O.omc_version()
    assert '1.28' in ver, ver
    out = {'omc': ver, 'groups': {}}
    g = out['groups']
    with tempfile.TemporaryDirectory(prefix='initprobe_', dir=Path(sys.argv[1]) if len(sys.argv) > 1 else None) as tmp:
        # ---- base: the cases of the page over all rows
        base = {}
        few = run(tmp, 'InitFew', src('InitFew'))
        s = summary(few)
        s['max_error_TA_TW'] = few_error(few['result'])
        base['few'] = s
        for label, model, pairs in (('few_fixed', 'InitFew', [('TW(start = 8)', 'TW(start = 8, fixed = true)')]),
                                    ('over_start10', 'InitOver', [('T(start = 0, fixed = true)', 'T(start = 10, fixed = true)')]),
                                    ('over_free', 'InitOver', [('T(start = 0, fixed = true)', 'T(start = 0)')]),
                                    ('alg_free', 'InitAlg', [('Qh(start = 0, fixed = true)', 'Qh(start = 0)')]),
                                    ('alg_tfree', 'InitAlg', [('T(start = 0, fixed = true)', 'T(start = 0)')]),
                                    ('start', 'InitStart', []), ('nl', 'InitNonlin', []), ('nl_neg', 'InitNonlin', [('T(start = 300)', 'T(start = -300)')]),
                                    ('over', 'InitOver', []), ('alg', 'InitAlg', []), ('start_fixed', 'InitStart', [('T(start = 3)', 'T(start = 3, fixed = true)')]),
                                    ('nl_none', 'InitNonlin', [('Q = 100', 'Q = -1000')])):
            r = run(tmp, f'P_{label}', edit(model, *pairs, name=f'P_{label}'))
            s = summary(r)
            res = r['result']
            if res is not None and label == 'few_fixed':
                s['max_error_TA_TW'] = few_error(res)
            if res is not None and label in ('over_start10', 'over_free'):
                s['max_abs_T_minus_10'] = max(abs(v - 10.0) for v in res['T'])
            if res is not None and label == 'alg_free':
                s['max_error_T'] = max(abs(v - IN.heater(t)[0]) for t, v in zip(res['time'], res['T']))
                s['max_error_Qh'] = max(abs(v - IN.heater(t)[1]) for t, v in zip(res['time'], res['Qh']))
            if res is not None and label == 'start':
                s['max_error_T'] = max(abs(v - IN.room(t, 0.0)) for t, v in zip(res['time'], res['T']))
            base[label] = s
        g['base'] = base
        # ---- over: fixed = true with start near the steady value 10
        over = {}
        for st in ('10', '10.000000001', '10.000001', '10.000005', '10.00001', '10.00002', '10.00005', '10.0001', '10.001', '10.1', '9.99999', '9.9999', '11', '20'):
            r = run(tmp, 'P_ov', edit('InitOver', ('T(start = 0, fixed = true)', f'T(start = {st}, fixed = true)'), name='P_ov'))
            over[st] = summary(r)
        g['over'] = over
        # ---- count: the difference (given - states) does not see which variable a condition sits on
        count = {}
        cases = {'few_eq_der_TW': ('InitFew', [], ['der(TW) = 0']),                              # TA fixed + der(TW) = 0 : TW from the balance
                 'few_twice_on_TA': ('InitFew', [], ['TA = 3']),                                 # TA fixed + TA = 3 : two conditions on TA, none on TW
                 'few_fixed_and_der_TW': ('InitFew', [('TW(start = 8)', 'TW(start = 8, fixed = true)')], ['der(TW) = 0']),
                 'few_both_fixed_and_eq_TA': ('InitFew', [('TW(start = 8)', 'TW(start = 8, fixed = true)')], ['TA = 3'])}
        for label, (model, pairs, initial) in cases.items():
            r = run(tmp, 'P_ct', edit(model, *pairs, initial=initial, name='P_ct'))
            count[label] = summary(r)
        g['count'] = count
        # ---- params: fixed of a parameter
        params = {}
        pm = ('model P_pm\n  parameter Real p(start = 2) "no binding, fixed not written";\n  Real T(start = 3, fixed = true);\nequation\n  der(T) = p - T;\n'
              '  annotation(experiment(StartTime = 0, StopTime = 20, Tolerance = 1e-10));\nend P_pm;\n')
        r = run(tmp, 'P_pm', pm, stop=20, n=20)
        params['param_start_only'] = summary(r)
        pm2 = ('model P_pm2\n  parameter Real p(start = 2, fixed = false) "free parameter";\n  Real T(start = 3, fixed = true);\nequation\n  der(T) = p - T;\n'
               'initial equation\n  p = 7;\n  annotation(experiment(StartTime = 0, StopTime = 20, Tolerance = 1e-10));\nend P_pm2;\n')
        r = run(tmp, 'P_pm2', pm2, stop=20, n=20)
        params['param_free_with_initial_equation'] = summary(r)
        pm3 = ('model P_pm3\n  parameter Real p(start = 2, fixed = false) "free parameter without an equation";\n  Real T(start = 3, fixed = true);\nequation\n  der(T) = p - T;\n'
               '  annotation(experiment(StartTime = 0, StopTime = 20, Tolerance = 1e-10));\nend P_pm3;\n')
        r = run(tmp, 'P_pm3', pm3, stop=20, n=20)
        params['param_free_without_equation'] = summary(r)
        g['params'] = params
        # ---- nlstart
        nl = {'start': {}, 'q': {}, 'q_minus890_start': {}}
        for st in ('-1000', '-500', '-325', '-324', '-200', '-108', '-107.9', '-107.8', '-107.73', '-107.7218', '-107.721734502', '-107.7217', '-107.72', '-107', '-100', '-50', '0', '50', '100', '200', '299', '300', '400', '1000', '10000'):
            r = run(tmp, 'P_nl', edit('InitNonlin', ('T(start = 300)', f'T(start = {st})'), name='P_nl'))
            nl['start'][st] = summary(r)
        for q in ('-890', '-892', '-892.6', '-892.7', '-893', '-895', '-900'):
            r = run(tmp, 'P_nq', edit('InitNonlin', ('Q = 100', f'Q = {q}'), name='P_nq'))
            nl['q'][q] = summary(r)
        for st in ('-130', '-100', '-80', '300'):
            r = run(tmp, 'P_nq2', edit('InitNonlin', ('Q = 100', 'Q = -890'), ('T(start = 300)', f'T(start = {st})'), name='P_nq2'))
            nl['q_minus890_start'][st] = summary(r)
        g['nlstart'] = nl
        # ---- flags
        fl = {}
        specs = {'few -d=initialization': ('InitFew', [], '-d=initialization', ''), 'few -lv=LOG_INIT': ('InitFew', [], '', '-lv=LOG_INIT'), 'few -lv=LOG_INIT_V': ('InitFew', [], '', '-lv=LOG_INIT_V'),
                 'few -lv=LOG_INIT -w': ('InitFew', [], '', '-lv=LOG_INIT -w'), 'few -w': ('InitFew', [], '', '-w'), 'few -lv=-LOG_STDOUT': ('InitFew', [], '', '-lv=-LOG_STDOUT'),
                 'over -d=initialization': ('InitOver', [], '-d=initialization', ''), 'over -lv=LOG_INIT_V': ('InitOver', [], '', '-lv=LOG_INIT_V'),
                 'alg -d=initialization': ('InitAlg', [], '-d=initialization', ''), 'start_fixed -d=initialization': ('InitStart', [('T(start = 3)', 'T(start = 3, fixed = true)')], '-d=initialization', ''),
                 'nl_none -lv=LOG_NLS': ('InitNonlin', [('Q = 100', 'Q = -1000')], '', '-lv=LOG_NLS'), 'nl_none -lv=LOG_INIT': ('InitNonlin', [('Q = 100', 'Q = -1000')], '', '-lv=LOG_INIT'),
                 'nl_none -d=initialization': ('InitNonlin', [('Q = 100', 'Q = -1000')], '-d=initialization', ''), 'nl_none -lv=LOG_NLS_V': ('InitNonlin', [('Q = 100', 'Q = -1000')], '', '-lv=LOG_NLS_V'),
                 'nl_none --tearingMethod=omcTearing': ('InitNonlin', [('Q = 100', 'Q = -1000')], '--tearingMethod=omcTearing', ''),
                 'nl -lv=LOG_NLS': ('InitNonlin', [], '', '-lv=LOG_NLS'), 'nl -lv=LOG_INIT': ('InitNonlin', [], '', '-lv=LOG_INIT')}
        for label, (model, pairs, options, flags) in specs.items():
            r = run(tmp, 'P_fl', edit(model, *pairs, name='P_fl'), options=options, flags=flags)
            fl[label] = summary(r)
            if r['result'] is not None and model == 'InitFew':
                fl[label]['TA_TW_last'] = [r['result']['TA'][-1], r['result']['TW'][-1]]
        g['flags'] = fl
        # ---- errstr: is getErrorString() emptied by a read?
        r = run(tmp, 'P_es', edit('InitFew', name='P_es'), errstr_twice=True)
        g['errstr'] = {'first_read_has_text': bool(r['diag']), 'second_read': r['diag_second_read']}
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
