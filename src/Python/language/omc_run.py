#!/usr/bin/env python3
"""Run one model of src/Modelica/language-experiments/<share>/ with omc and return what a page needs (language series, S249).

Standard library only.  This is the one place that calls omc for the language series; the notebook helper (src/marimo/_dd_language.py), the
refresh scripts (src/Modelica/language-experiments/<share>/refresh_*.py) and nobody else (the tests never call omc).

What `run_language_model` does, in one omc process in a temporary folder that is removed afterwards:

  loadModel(Modelica, {"4.1.0"}), loadFile(<model>.mo), optionally a derived class made with loadString (`mods`, e.g. `N=8`),
  checkModel (text and getErrorString kept), and simulate (explicit method, tolerance, number of intervals; csv result).

A broken model is a normal case, not an exception: `ok` is False, `result` is None, and `diag` holds the messages.
`FileNotFoundError` means omc is not installed (the notebook reports "not run"; a STRICT run fails).  Paths in messages are replaced by
`<REPO>`, `<MSL>` and `<TMP>` before anything is kept.
"""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXPERIMENTS = ROOT / 'src/Modelica/language-experiments'
MSL = '4.1.0'

# checkModel prints different words in different versions: 1.27.2 "Class X has N equation(s) and N variable(s).", 1.28.0-dev "The model is globally balanced with N equation(s) and variable(s)."
# and, for an unbalanced model, "The model has N equation(s) and M variables(s)." (sic)
COUNT_PATTERNS = (
    re.compile(r'globally balanced with (\d+) equation\(s\) and variable\(s\)'),
    re.compile(r'has (\d+) equation\(s\) and (\d+) variables?\(s\)'),
)


def omc_path():
    return shutil.which('omc')


def omc_version(omc=None):
    omc = omc or omc_path()
    if omc is None:
        raise FileNotFoundError('omc')
    done = subprocess.run([omc, '--version'], capture_output=True, text=True, timeout=60)
    return (done.stdout + done.stderr).strip().splitlines()[0]


def scrub(text, extra=()):
    """Replace absolute paths by <REPO>, <MSL>, <TMP>.  `extra` are more (path, label) pairs, longest first."""
    pairs = [(str(ROOT), '<REPO>'), *extra]
    for path, label in pairs:
        text = text.replace(path, label)
    text = re.sub(r'(?:/[^\s/"\]\[]+)+/\.openmodelica/libraries/Modelica ' + re.escape(MSL) + r'[^/\s]*', '<MSL>', text)
    text = re.sub(r'(?:/[^\s/"\]\[]+)+/\.openmodelica/libraries', '<OMLIB>', text)
    text = re.sub(r'/(?:tmp|var/tmp|home)/[^\s"\]\[]+', '<TMP>', text)
    return text


def parse_check(text):
    """checkModel text -> {'completed': bool, 'equations': int|None, 'variables': int|None, 'balanced': bool|None, 'too_few': bool, 'too_many': bool, 'failed': bool}.

    `balanced` is None when the text has no counts.  Only the words that every version prints are used: "equation(s)", "variable(s)" and the number before them.
    """
    eq = var = None
    m = COUNT_PATTERNS[0].search(text)
    if m:
        eq = var = int(m.group(1))
    else:
        m = COUNT_PATTERNS[1].search(text)
        if m:
            eq, var = int(m.group(1)), int(m.group(2))
    low = text.lower()
    return {'completed': 'completed successfully' in low, 'failed': 'failed with' in low,
            'equations': eq, 'variables': var, 'balanced': None if eq is None else eq == var,
            'too_few': 'too few' in low, 'too_many': 'too many' in low}


def read_csv_result(path):
    """omc csv result -> {'time': [...], column: [...]}.  Rows are kept as written (a time can repeat at an event)."""
    import csv
    with Path(path).open(newline='', encoding='utf-8') as f:
        rows = list(csv.reader(f))
    names = rows[0]
    out = {n: [] for n in names}
    for row in rows[1:]:
        for n, v in zip(names, row):
            out[n].append(float(v))
    return out


def _mos(model, wrapper, mods, tmp, sim):
    target = wrapper if mods else model
    lines = [f'loadModel(Modelica, {{"{MSL}"}}); getErrorString();',
             f'loadFile("{EXPERIMENTS / sim["share"] / (model + ".mo")}"); writeFile("err_load.txt", getErrorString());']
    if mods:
        lines.append(f'loadString("model {wrapper} = {model}({mods});"); writeFile("err_wrap.txt", getErrorString());')
    lines += [f'cd("{tmp}");',
              f'writeFile("check.txt", checkModel({target}));',
              'writeFile("err_check.txt", getErrorString());']
    if sim['simulate']:
        args = ', '.join(f'{k}={v}' for k, v in sim['args'].items())
        lines += [f'r := simulate({target}, {args}, outputFormat="csv", fileNamePrefix="run", simflags="{sim["flags"]}");',
                  'writeFile("err_sim.txt", getErrorString());',
                  'writeFile("sim_msg.txt", r.messages);',
                  'writeFile("sim_file.txt", r.resultFile);',
                  'writeFile("sim_opts.txt", r.simulationOptions);']
    return '\n'.join(lines) + '\n'


def _read(tmp, name):
    p = Path(tmp) / name
    return p.read_text(encoding='utf-8', errors='replace') if p.is_file() else ''


def run_language_model(share, model, *, mods='', stop_time=None, tolerance=None, intervals=None, method='dassl', simulate=True, flags='', omc=None, keep=False):
    """Check (and simulate) src/Modelica/language-experiments/<share>/<model>.mo.  Returns a dict:

    model, mods, omc (version), check_text, check (parse_check), diag (all messages joined, scrubbed), ok (check completed, balanced if counts exist, and the run produced a result),
    result ({'time': ..., col: ...} or None), sim_options, sim_messages, method.
    `mods` makes a derived class (`model W = Model(N=8);`), which is how the page changes N.  `method` is passed unless it is None (None only for the one probe of the default of the version);
    `stop_time`, `tolerance`, `intervals` are given by the caller, who takes them from the experiment annotation of the model.
    """
    omc = omc or omc_path()
    if omc is None:
        raise FileNotFoundError('omc')
    wrapper = f'{model}_{re.sub(r"[^A-Za-z0-9]", "_", mods)}' if mods else model
    sim = {'share': share, 'simulate': simulate,
           'args': {'stopTime': stop_time, 'tolerance': tolerance, 'numberOfIntervals': intervals, **({'method': f'"{method}"'} if method else {})}, 'flags': flags}
    if simulate and None in (stop_time, tolerance, intervals):
        raise ValueError('stop_time, tolerance and intervals are required (take them from the experiment annotation)')
    tmp = tempfile.mkdtemp(prefix='lang_')
    try:
        mos = Path(tmp) / 'run.mos'
        mos.write_text(_mos(model, wrapper, mods, tmp, sim), encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=900)
        check_text = _read(tmp, 'check.txt')
        # checkModel と simulate は同じ誤りを 2 回言うので、同じ段落は 1 回だけ残す
        diag = '\n'.join(dict.fromkeys(s.strip() for s in (_read(tmp, 'err_load.txt'), _read(tmp, 'err_wrap.txt'), _read(tmp, 'err_check.txt'), _read(tmp, 'err_sim.txt')) if s.strip()))
        sim_file = _read(tmp, 'sim_file.txt').strip().strip('"')
        result = read_csv_result(Path(tmp) / 'run_res.csv') if simulate and (Path(tmp) / 'run_res.csv').is_file() and sim_file else None
        check = parse_check(check_text)
        ok = check['completed'] and check['balanced'] is not False and (result is not None or not simulate)
        extra = ((tmp, '<TMP>'),)
        out = {'model': model, 'mods': mods, 'omc': omc_version(omc), 'method': method,
               'check_text': scrub(check_text, extra).strip(), 'check': check, 'diag': scrub(diag, extra),
               'ok': ok, 'result': result, 'sim_options': scrub(_read(tmp, 'sim_opts.txt'), extra),
               'sim_messages': scrub(_read(tmp, 'sim_msg.txt'), extra), 'returncode': done.returncode}
        return out
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)
