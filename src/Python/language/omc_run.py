#!/usr/bin/env python3
"""Run one model of src/Modelica/language-experiments/<share>/ with omc and return what a page needs (language series, S249).

Standard library only.  This is the one place that calls omc for the language series; the notebook helper (src/marimo/_dd_language.py), the
refresh scripts (src/Modelica/language-experiments/<share>/refresh_*.py) and nobody else (the tests never call omc).

What `run_language_model` does, in one omc process in a temporary folder that is removed afterwards:

  loadModel(Modelica, {"4.1.0"}), loadFile(<model>.mo), optionally a derived class made with loadString (`mods`, e.g. `N=8`),
  checkModel (text and getErrorString kept), and simulate (explicit method, tolerance, number of intervals; csv result, or a MATv4 `.mat` result with `output_format='mat'`, S280).

`model` may be a dotted class name (`NameLab.Examples.FromLocal`): the file is the first name (`NameLab.mo`, one package in one file) and the class that is checked and run is the whole name (S257).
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
    if len(rows) < 2:
        return None
    names = rows[0]
    out = {n: [] for n in names}
    for row in rows[1:]:
        for n, v in zip(names, row):
            out[n].append(float(v))
    return out


def _stage(name, tail=''):
    """段のあとに、目印・getErrorString()・終わりの目印を標準出力へ出す文（S254）。CI の 1.27.2 では、writeFile("...", getErrorString()) が空を書き、診断が 1 行も取れなかった。
    getErrorString() は読むと消えるので、標準出力の形を先に置き、あとの writeFile の形（`tail`）は、標準出力に出なかった分だけを拾う。"""
    return f'"@@LANGERR:{name}@@"; getErrorString(); "@@LANGEND@@";' + (f' {tail}' if tail else '')


def _mos(model, wrapper, mods, tmp, sim):
    target = wrapper if mods else model
    # options: compile-time flags such as `-d=initialization` (setCommandLineOptions), set before anything is loaded (S270)
    lines = ([f'setCommandLineOptions("{sim["options"]}"); getErrorString();'] if sim.get('options') else []) + [
             f'loadModel(Modelica, {{"{MSL}"}}); getErrorString();',
             f'loadFile("{EXPERIMENTS / sim["share"] / (model.split(".")[0] + ".mo")}");',
             _stage('load', 'writeFile("err_load.txt", getErrorString());')]
    if mods:
        quoted = mods.replace('\\', '\\\\').replace('"', '\\"')        # a string in a modification (`fileName="t.txt"`) is escaped inside the string of loadString (S280)
        lines += [f'loadString("model {wrapper} = {model}({quoted});");', _stage('wrap', 'writeFile("err_wrap.txt", getErrorString());')]
    lines += [f'cd("{tmp}");',
              # checkModel の文を標準出力にも（失敗のとき戻り値が空になる版がある）。続く getErrorString() で、この呼び出しの分を消す
              f'"@@LANGERR:checkmodel@@"; checkModel({target}); "@@LANGEND@@";', _stage('check1'),
              f'writeFile("check.txt", checkModel({target}));',
              _stage('check', 'writeFile("err_check.txt", getErrorString());')]
    if sim['simulate']:
        # None の引数は書かない（defaults=True のとき、モデルの experiment 注釈に任せる。S266）。defaults=False では None が来ないので、今までと同じ文になる
        args = ''.join(f'{k}={v}, ' for k, v in sim['args'].items() if v is not None)
        # simulate は代入せず式として書く（omc が結果のレコードを標準出力に印字する）。CI の 1.27.2 で、代入とフィールド参照のあとに result が None になった（原因は【未確認】。S252）。
        # 結果の有無は run_res.csv の中身で決め、レコードの resultFile・messages・simulationOptions は標準出力から読む
        flags = f', simflags="{sim["flags"]}"' if sim['flags'] else ''
        fmt = sim.get('format', 'csv')
        lines += [f'simulate({target}, {args}outputFormat="{fmt}", fileNamePrefix="run"{flags});',
                  _stage('sim', 'writeFile("err_sim.txt", getErrorString());')]
    if sim.get('linearize_at') is not None:
        # linearize は、stopTime までの実行のあと、その時刻で線形化し、作業フォルダに linearized_model.mo を書く（S275）。実行の記録は <モデル>_res.mat で、simulate の run_res.csv とは別
        args = ''.join(f'{k}={v}, ' for k, v in sim['args'].items() if v is not None and k != 'stopTime')
        lines += [f'linearize({target}, {args}stopTime={sim["linearize_at"]});', _stage('lin', 'writeFile("err_lin.txt", getErrorString());')]
    return '\n'.join(lines) + '\n'


def _stages(stdout):
    """標準出力の目印の間の文字列 -> {段の名前: 文字列}。omc の文字列の印字は、版によって改行が生か `\\n` で、引用符が `\\"` なので戻す。"""
    out = {}
    for m in re.finditer(r'^"@@LANGERR:(\w+)@@"\n"(.*?)"\n"@@LANGEND@@"$', stdout, re.S | re.M):
        out[m.group(1)] = re.sub(r'\\(["n\\])', lambda k: '\n' if k.group(1) == 'n' else k.group(1), m.group(2))
    return out


def _record(stdout):
    """The SimulationResult record that omc prints for `simulate(...)`: {'resultFile', 'simulationOptions', 'messages'} (empty strings when not printed)."""
    out = {}
    for key in ('resultFile', 'simulationOptions', 'messages'):
        m = re.search(rf'^\s*{key} = "(.*?)"(?:,\n|\n)', stdout, re.S | re.M)
        out[key] = m.group(1) if m else ''
    return out


def _try_csv(path):
    try:
        return read_csv_result(path)
    except (ValueError, OSError, IndexError):
        return None


def _try_result(path, fmt):
    if fmt == 'csv':
        return _try_csv(path)
    import data_io      # the MATv4 reader of the result-file page (S280); imported here so that omc_run does not need it for csv
    try:
        return data_io.read_mat_result(path)
    except (ValueError, OSError, IndexError):
        return None


def _read(tmp, name):
    p = Path(tmp) / name
    return p.read_text(encoding='utf-8', errors='replace') if p.is_file() else ''


BUILD_LOG_TAIL = 40      # 結果が出なかったときに残す、作業フォルダの *.log それぞれの末尾の行数


def _build_logs(tmp):
    """作業フォルダの *.log（omc の make・コンパイラの出力）の末尾。フォルダを消す前に読む。無ければ空文字（S253）。"""
    parts = []
    for p in sorted(Path(tmp).glob('*.log')):
        lines = p.read_text(encoding='utf-8', errors='replace').splitlines()[-BUILD_LOG_TAIL:]
        parts.append('\n'.join([f'[{p.name}]', *lines]))
    return '\n'.join(parts)


def run_language_model(share, model, *, mods='', stop_time=None, tolerance=None, intervals=None, method='dassl', simulate=True, flags='', options='', omc=None, keep=False, defaults=False, linearize_at=None,
                       output_format='csv', variable_filter=None, inputs=(), result_bytes=False):
    """Check (and simulate) src/Modelica/language-experiments/<share>/<model>.mo.  Returns a dict:

    model, mods, omc (version), check_text, check (parse_check), diag (all messages joined, scrubbed), ok (check completed, balanced if counts exist, and the run produced a result),
    result ({'time': ..., col: ...} or None; decided by the run_res.csv that omc wrote, not by the fields of the record), simulate (was it asked for),
    sim_options, sim_messages (read from the record that omc printed), omc_stdout, omc_stderr (scrubbed, whole), method,
    build_log (the tail of every *.log that omc left in the work folder, scrubbed; only when a requested result is missing, else '').
    `mods` makes a derived class (`model W = Model(N=8);`), which is how the page changes N.  `method` is passed unless it is None (None only for the one probe of the default of the version);
    `stop_time`, `tolerance`, `intervals` are given by the caller, who takes them from the experiment annotation of the model.
    `linearize_at=<time>` (S275, the analysis pages) adds `linearize(model, ..., stopTime=<time>)` after the simulate: the dict then also has `linearized` (the text of the linearized_model.mo that omc wrote, scrubbed; '' when omc wrote none), and `ok` needs it.
    `defaults=True` (S266, the annotation page) lets any of them be None: that argument is left out of `simulate(...)`, so omc uses the experiment annotation of the model, or its own default.
    S280 (the result-file page, the time-table page), all with defaults that keep the calls above as they were: `output_format` is the `outputFormat` of `simulate` ('csv' or 'mat'; a 'mat' result is read by
    data_io.read_mat_result into the same {'time': ..., col: ...} shape), `variable_filter` is the `variableFilter` regular expression of `simulate`, `inputs` are names of files in the share folder that are
    copied into the work folder first (a table that a model reads with `fileName`), and `result_bytes=True` adds the bytes of the result file as `out['result_bytes']`.
    """
    omc = omc or omc_path()
    if omc is None:
        raise FileNotFoundError('omc')
    wrapper = f'{model.replace(".", "_")}_{re.sub(r"[^A-Za-z0-9]", "_", mods)}' if mods else model
    if output_format not in ('csv', 'mat'):
        raise ValueError(f'output_format must be csv or mat, not {output_format!r}')
    sim = {'share': share, 'simulate': simulate, 'format': output_format,
           'args': {'stopTime': stop_time, 'tolerance': tolerance, 'numberOfIntervals': intervals, **({'method': f'"{method}"'} if method else {}),
                    **({'variableFilter': f'"{variable_filter}"'} if variable_filter else {})}, 'flags': flags, 'options': options, 'linearize_at': linearize_at}
    if simulate and None in (stop_time, tolerance, intervals) and not defaults:
        raise ValueError('stop_time, tolerance and intervals are required (take them from the experiment annotation)')
    tmp = tempfile.mkdtemp(prefix='lang_')
    try:
        for name in inputs:
            shutil.copyfile(EXPERIMENTS / share / name, Path(tmp) / name)
        mos = Path(tmp) / 'run.mos'
        mos.write_text(_mos(model, wrapper, mods, tmp, sim), encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=900)
        stages = _stages(done.stdout)
        check_text = _read(tmp, 'check.txt') or stages.get('checkmodel', '')
        # 段ごとに、標準出力の形（_stage）→ 書いたファイルの順。checkModel と simulate は同じ誤りを 2 回言うので、同じ段落は 1 回だけ残す
        diag = '\n'.join(dict.fromkeys(s.strip() for s in (stages.get('load', ''), _read(tmp, 'err_load.txt'), stages.get('wrap', ''), _read(tmp, 'err_wrap.txt'),
                                                         stages.get('check1', ''), stages.get('check', ''), _read(tmp, 'err_check.txt'), stages.get('sim', ''), _read(tmp, 'err_sim.txt')) if s.strip()))
        # 段ごとの診断（S256。diag は全部の段を 1 つにつなぐので、どの段で出たかが失われる）。load・wrap・check・sim の 4 段
        by_stage = {'load': (stages.get('load', ''), _read(tmp, 'err_load.txt')), 'wrap': (stages.get('wrap', ''), _read(tmp, 'err_wrap.txt')),
                    'check': (stages.get('check1', ''), stages.get('check', ''), _read(tmp, 'err_check.txt')),
                    'sim': (stages.get('sim', ''), _read(tmp, 'err_sim.txt'))}
        if linearize_at is not None:
            by_stage['lin'] = (stages.get('lin', ''), _read(tmp, 'err_lin.txt'))
        linearized = _read(tmp, 'linearized_model.mo')
        record = _record(done.stdout)
        csv_path = Path(tmp) / f'run_res.{output_format}'
        result = _try_result(csv_path, output_format) if simulate and csv_path.is_file() else None
        check = parse_check(check_text)
        ok = check['completed'] and check['balanced'] is not False and (result is not None or not simulate) and (linearize_at is None or bool(linearized))
        extra = ((tmp, '<TMP>'),)
        build_log = _build_logs(tmp) if simulate and result is None else ''
        out = {'model': model, 'mods': mods, 'omc': omc_version(omc), 'method': method,
               'check_text': scrub(check_text, extra).strip(), 'check': check, 'diag': scrub(diag, extra),
               'ok': ok, 'result': result, 'simulate': simulate, 'sim_options': scrub(record['simulationOptions'], extra),
               'sim_messages': scrub(record['messages'], extra), 'omc_stdout': scrub(done.stdout, extra).strip(), 'omc_stderr': scrub(done.stderr, extra).strip(),
               'build_log': scrub(build_log, extra).strip(), 'returncode': done.returncode, 'output_format': output_format,
               **({'linearized': scrub(linearized, extra)} if linearize_at is not None else {}),
               'stages': {k: scrub('\n'.join(dict.fromkeys(s.strip() for s in v if s.strip())), extra) for k, v in by_stage.items()}}
        if result_bytes:
            out['result_bytes'] = csv_path.read_bytes() if csv_path.is_file() else None
        return out
    finally:
        if not keep:
            shutil.rmtree(tmp, ignore_errors=True)


def query_language_model(share, model, statements, *, files=(), omc=None, timeout=300):
    """Load src/Modelica/language-experiments/<share>/<model>.mo (the first name of a dotted class name is the file) and run omc API statements on it (S273, the Documentation page).

    A new function: `run_language_model` is not touched.  `statements` are omc script statements without the final semicolon (`getClassComment(DocPkg.Room)`,
    `doc := getDocumentationAnnotation(DocPkg.Room)`, `writeFile("info.html", doc[1])`); the printed value of each one is kept as written by omc (strings in quotes, escaped).
    `files` are names of files the statements wrote in the work folder; their text is returned exactly (a string written by `writeFile` is not escaped).
    Returns {'omc', 'outputs': [one printed text per statement], 'files': {name: text or None}, 'load_error', 'returncode'}; paths are scrubbed.  MSL is not loaded.
    """
    omc = omc or omc_path()
    if omc is None:
        raise FileNotFoundError('omc')
    tmp = tempfile.mkdtemp(prefix='lang_q_')
    try:
        lines = [f'loadFile("{EXPERIMENTS / share / (model.split(".")[0] + ".mo")}");', _stage('load'), f'cd("{tmp}");']
        lines += [f'"@@Q{i}@@"; {s}; "@@QEND@@";' for i, s in enumerate(statements)]
        mos = Path(tmp) / 'query.mos'
        mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=timeout)
        extra = ((tmp, '<TMP>'),)
        found = {int(m.group(1)): m.group(2).strip() for m in re.finditer(r'^"@@Q(\d+)@@"\n(.*?)"@@QEND@@"$', done.stdout, re.S | re.M)}
        return {'omc': omc_version(omc), 'outputs': [scrub(found.get(i, ''), extra) for i in range(len(statements))],
                'files': {n: (Path(tmp) / n).read_text(encoding='utf-8') if (Path(tmp) / n).is_file() else None for n in files},
                'load_error': scrub(_stages(done.stdout).get('load', ''), extra).strip(), 'returncode': done.returncode}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
