"""How regression tests keep results the same (language L3-6, S287): what this book's CI compares, counted from the files, and what two outside libraries keep.

Standard library only.  omc is not run (the omc calls of the notebooks are counted with a stand-in that never starts a process), no network.
Records under data/language-regress/:
- notebooks.csv, callsites.csv, tolerances.csv, ci_copies.csv, ledger.csv: counted from this repository's own files by `refresh()`.
  Counts grow when other pages add notebooks and checks, so the tests compare the page with the record, and the record with a fresh count (`>=`, see
  tests/test_language_regress.py); `refresh_regress.py` writes them again (run it after merging main).
- buildings.csv, library_lines.csv: counted by `refresh(buildings=..., msl=...)` in a local copy of Buildings 12.1.2 and of Modelica 4.1.0 (the OpenModelica
  library folder).  CI has no copy, so tests read the records only; library_lines.csv keeps the line and the text that must be on it.
"""
import ast
import csv
import io
import json
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'data/language-regress'
MARIMO = ROOT / 'src/marimo'
DD = MARIMO / '_dd_language.py'
DATA_IO = ROOT / 'src/Python/language/data_io.py'
CI_COPIES = ROOT / 'data/language-ci-1272'
LEDGER = ROOT / 'data/ci-run-numbers-2026-12'
BUILDINGS = 'Buildings 12.1.2'
MSL = 'Modelica 4.1.0+maint.om'

CALLS = ('compare', 'at_most', 'Check', 'guarded', 'require', 'tolerance_of')      # the names counted in _dd_language.py
# the kind of every tolerance constant of _dd_language.py (and data_io.NODE_TOL).  A new constant that is not here makes the test fail: classify it.
TOL_KINDS = {
    'SAFETY': 'Tolerance 倍',
    'TOL_L12': '絶対（値）', 'TOL_NAMES': '絶対（値）', 'DATA_TOL_Y': '絶対（値）', 'AL_RESP_OMC_TOL': '絶対（値）',
    'EV_TOL_T': '絶対（K）', 'ANNOT_UNIT_TOL': '絶対（K）', 'AL_RAD_TOL': '絶対（K）', 'DATA_TOL_T': '絶対（K）',
    'EV_TOL_TIME': '時刻（s）', 'EV_TOL_ENERGY': '絶対（J）', 'CMP_TIME_TOL': '時刻（s）', 'SM_TOL_SWITCH': '時刻（s）', 'NODE_TOL': '時刻（s）',
    'AL_LIN_RTOL': '相対', 'AL_SYMBOLIC_RTOL': '相対', 'MD_FILE_TOL': '相対',
    'BL_TOL_COMPLEX': '絶対（値）', 'BL_TOL_P': '絶対（K）',
}
TOL_NAME = re.compile(r'^[A-Z][A-Z_0-9]*$')      # and 'TOL' or 'SAFETY' in the name

# the three layers (the notebook reads this table; tests check each row against the files)
LAYERS = (
    ('record', '記録と、ページの数字・厳密解', 'core ジョブ（omc なし）。tests/test_language_*.py と、ノートの「記録の照合」', '手元の omc の記録を書き換えた。ページが記録と違う数字を書いた'),
    ('strict', 'CI の omc 1.27.2 で動かした結果と、記録・厳密解', 'openmodelica ジョブ（STRICT のノート。必須の照合）', '版が違っても同じはずの量が変わった。omc が結果を出さなかった'),
    ('observe', '版で変わる量の写し（LANG-DIAG の行）', 'openmodelica ジョブのログ。落とさない', '落ちない。次の run の写しを読んで、必須にするかを決める'),
)


def read_rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def value(name, key):
    return int({r['key']: r['value'] for r in read_rows(name)}[key])


# --- reading the notebooks and the shared part -------------------------------------------------------------------------------------------

def notebooks():
    return sorted(MARIMO.glob('dd_language_*.py'))


def _attrs(tree, owner='dd'):
    return [n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == owner]


def omc_cell_functions_of(text):
    """Names of the `dd.*` live/observe functions in the cell that starts with `mo.stop(not (run_omc.value or dd.STRICT))`.  [] for a notebook without omc."""
    tree = ast.parse(text)
    out = []
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef) and 'run_omc.value or dd.STRICT' in (ast.get_source_segment(text, fn) or ''):
            out += [a for a in _attrs(fn) if '_live_' in a or 'observe' in a or 'version_dependent' in a]
    return list(dict.fromkeys(out))


def omc_cell_functions(path):
    return omc_cell_functions_of(Path(path).read_text(encoding='utf-8'))


def record_functions(path):
    tree = ast.parse(Path(path).read_text(encoding='utf-8'))
    return list(dict.fromkeys(a for a in _attrs(tree) if a.endswith('record_checks')))


def _dd():
    if str(MARIMO) not in sys.path:
        sys.path.insert(0, str(MARIMO))
    import _dd_language as dd
    return dd


def _fake_run(calls, dd):
    def run(share, model, **kw):
        calls.append((share, model, kw.get('mods', '')))
        return {'model': model, 'mods': kw.get('mods', ''), 'omc': 'stand-in', 'method': 'dassl', 'check_text': '', 'check': dd.O.parse_check(''), 'diag': '', 'ok': False,
                'result': None, 'simulate': kw.get('simulate', True), 'sim_options': '', 'sim_messages': '', 'omc_stdout': '', 'omc_stderr': '', 'build_log': '',
                'returncode': 1, 'output_format': 'csv', 'stages': {}, 'linearized': '', 'result_bytes': None}

    def query(share, model, statements, **kw):
        calls.append((share, model, len(statements)))
        return {'omc': 'stand-in', 'outputs': ['' for _ in statements], 'files': {n: None for n in kw.get('files', ())}, 'load_error': '', 'returncode': 1}
    return run, query


def count_omc_calls(names):
    """How many times the omc cell of a notebook starts omc: run the live functions with a stand-in that returns "no result" and records each call.
    Returns (calls, raised).  A stand-in that never succeeds may skip a branch that needs a result, so this is a count of the calls that are reached; raised is the
    number of functions that stopped on an exception (0 when the count is trustworthy).  The notebooks of analysis (10) and data (12) have their own tests with a richer stand-in, and agree."""
    dd = _dd()
    calls, raised = [], 0
    saved = (dd.O.run_language_model, dd.O.query_language_model, dd.O.omc_version)
    dd.O.run_language_model, dd.O.query_language_model = _fake_run(calls, dd)
    dd.O.omc_version = lambda omc=None: 'stand-in'
    try:
        for n in names:
            with redirect_stdout(io.StringIO()):
                try:
                    getattr(dd, n)()
                except Exception:      # noqa: BLE001
                    raised += 1
    finally:
        dd.O.run_language_model, dd.O.query_language_model, dd.O.omc_version = saved
    return len(calls), raised


def count_record_checks(names):
    dd = _dd()
    checks = [c for n in names for c in getattr(dd, n)()]
    return len(checks), sum(1 for c in checks if not c.ok)


def notebook_rows():
    """[(notebook, omc_cell, omc_calls, raised, record_checks, record_failures)]"""
    out = []
    for p in notebooks():
        names = omc_cell_functions(p)
        calls, raised = count_omc_calls(names) if names else (0, 0)
        checks, bad = count_record_checks(record_functions(p))
        out.append((p.name, int(bool(names)), calls, raised, checks, bad))
    return out


def callsite_rows():
    """[(key, value, note)] counted on the syntax tree of _dd_language.py: call sites, not the checks that run (one site in a loop is many checks)."""
    tree = ast.parse(DD.read_text(encoding='utf-8'))
    n = dict.fromkeys(CALLS, 0)
    always_true = always_false = computed = 0
    prints = 0
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else '')
        if name in n:
            n[name] += 1
        if name == 'Check' and node.args:
            last = node.args[-1]
            if isinstance(last, ast.Constant) and last.value is True:
                always_true += 1
            elif isinstance(last, ast.Constant) and last.value is False:
                always_false += 1
            else:
                computed += 1
        if name == 'print' and node.args and 'LANG-DIAG' in ast.unparse(node.args[0]):
            prints += 1
    uses = len(re.findall(r'\bSAFETY\b', DD.read_text(encoding='utf-8')))
    return [('compare', n['compare'], 'compare( の呼び出しの箇所（|今 - 記録| <= tol）'), ('at_most', n['at_most'], 'at_most( の呼び出しの箇所（今 <= 上限。厳密に決まる量との差）'),
            ('Check', n['Check'], 'Check( を直接呼ぶ箇所'), ('Check_computed', computed, 'そのうち、合否を計算した式で渡す箇所'),
            ('Check_always_pass', always_true, 'そのうち、常に通る印（ok が True の定数）。見えた値を残すだけで、落とさない'),
            ('Check_always_fail', always_false, 'そのうち、常に落ちる印（ok が False の定数）。結果が出ない・例外で止まった'),
            ('guarded', n['guarded'], 'guarded( の箇所。予想外の例外を、落ちる Check 1 つにして残りを動かす'),
            ('tolerance_of', n['tolerance_of'], 'tolerance_of( の箇所（SAFETY × Tolerance の許容を読む）'),
            ('safety_mentions', uses, '_dd_language.py に SAFETY が出る回数（定義・コメントを含む）'),
            ('lang_diag_prints', prints, 'print に LANG-DIAG を渡す箇所（観察の行を CI のログに出す）')]


def _tol_constants():
    """{name: value} of the module-level tolerance constants of _dd_language.py, evaluated by importing it, and data_io.NODE_TOL."""
    tree = ast.parse(DD.read_text(encoding='utf-8'))
    names = [t.id for node in tree.body if isinstance(node, ast.Assign) for t in node.targets if isinstance(t, ast.Name) and TOL_NAME.match(t.id) and ('TOL' in t.id or t.id == 'SAFETY')]
    dd = _dd()
    out = {n: getattr(dd, n) for n in names}
    io_tree = ast.parse(DATA_IO.read_text(encoding='utf-8'))
    for node in io_tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'NODE_TOL' for t in node.targets):
            out['NODE_TOL'] = ast.literal_eval(node.value)
    return out


def _uses(name):
    """How many times the name is read (a Name or an attribute) in _dd_language.py and data_io.py, not counting its own definition or comments."""
    n = 0
    for p in (DD, DATA_IO):
        for node in ast.walk(ast.parse(p.read_text(encoding='utf-8'))):
            if isinstance(node, ast.Name) and node.id == name and isinstance(node.ctx, ast.Load):
                n += 1
            elif isinstance(node, ast.Attribute) and node.attr == name:
                n += 1
    return n


def tolerance_rows():
    """[(name, value, kind, uses)].  kind comes from TOL_KINDS; a constant that is not there gets '未分類' (the test of the record fails on it, add it to TOL_KINDS)."""
    return [(name, repr(float(v)), TOL_KINDS.get(name, '未分類'), _uses(name)) for name, v in _tol_constants().items()]


def ci_copy_rows():
    """[(file, rows)] of the copies of the LANG-DIAG lines of omc 1.27.2 (header not counted)."""
    out = []
    for p in sorted(CI_COPIES.glob('*.csv')):
        with p.open(newline='', encoding='utf-8') as f:
            out.append((p.name, sum(1 for _ in csv.DictReader(f))))
    return out


def ledger_rows():
    """[(key, value, note)] counted from the run ledger data/ci-run-numbers-2026-12/ci_runs.csv."""
    with (LEDGER / 'ci_runs.csv').open(newline='', encoding='utf-8') as f:
        runs = list(csv.DictReader(f))
    lang = [r for r in runs if int(r['run']) >= 52433045849]       # the first run with a copy of the 1.27.2 lines
    om_failed = [r for r in lang if 'openmodelica:failure' in r['jobs_not_success']]
    return [('runs', len(runs), 'ci_runs.csv の run の数'), ('runs_failure', sum(r['conclusion'] == 'failure' for r in runs), 'そのうち結論が failure'),
            ('runs_cancelled', sum(r['conclusion'] == 'cancelled' for r in runs), 'そのうち cancelled'),
            ('lang_runs', len(lang), '言語の系列の LANG-DIAG の写しが始まった run（52433045849）以後の run の数'),
            ('lang_runs_failure', sum(r['conclusion'] == 'failure' for r in lang), 'そのうち結論が failure'),
            ('lang_runs_cancelled', sum(r['conclusion'] == 'cancelled' for r in lang), 'そのうち cancelled'),
            ('lang_runs_success', sum(r['conclusion'] == 'success' for r in lang), 'そのうち結論が success'),
            ('lang_openmodelica_failure', len(om_failed), 'そのうち openmodelica ジョブが failure'),
            ('lang_openmodelica_cancelled', sum('openmodelica:cancelled' in r['jobs_not_success'] for r in lang), 'そのうち openmodelica ジョブが cancelled（時間切れ）'),
            ('lang_core_failure', sum('core:failure' in r['jobs_not_success'] for r in lang), 'そのうち core ジョブが failure')]


# --- counting in the two outside libraries (refresh only) ---------------------------------------------------------------------------------

BUILDINGS_ANCHORS = (
    ('reference_dir', 'Resources/ReferenceResults/Dymola', 'directory'),
    ('compare_vars_dir', 'Resources/Scripts/OpenModelica/compareVars', 'directory'),
    ('conf_yml', 'Resources/Scripts/BuildingsPy/conf.yml', 'file'),
)
# file (under the library folder), line, text that must be on that line.  The page cites these as path:line of the local copy.
MSL_ANCHORS = (
    ('notes_tested_with', 'UsersGuide/ReleaseNotes.mo', 1401, 'has been tested with the'),
    ('notes_regression_322', 'UsersGuide/ReleaseNotes.mo', 1411, 'Regression testing of 3.2.2+build.0-beta.2 using Dymola'),
    ('notes_reference_files', 'UsersGuide/ReleaseNotes.mo', 1412, '3.2.1+build.4 reference files'),
    ('media_modelica_test', 'Media/package.mo', 1120, 'ModelicaTest.Media.TestsWithFluid'),
    ('engine_regression', 'Mechanics/MultiBody/Examples/Loops/EngineV6_analytic.mo', 81, '(automatic) regression testing'),
)
# the 6 fetches of S287 (2026-12-30, plain `curl -sL`; the files are not kept in the repository)
FETCHES = [
    {'n': 1, 'url': 'https://api.github.com/repos/modelica/ReferenceResults/readme', 'http': 404, 'used': False},
    {'n': 2, 'url': 'https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md', 'http': 200, 'sha256': '1f876fc79e1133ba9bb24e986f94260ea1820ce9a40f3941e4b5c69c674afb36', 'used': 'the ModelicaTest regression-test badge'},
    {'n': 3, 'url': 'https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/CONTRIBUTING.md', 'http': 200, 'sha256': '9402452fcaf4323ef5bddd8a24dd8deab39bbc5a40dfbab95df89c2b18fbe3a3', 'used': False},
    {'n': 4, 'url': 'https://api.github.com/repos/modelica/MAP-LIB_ReferenceResults/readme', 'http': 200, 'sha256': '1942a5381f7074e6224b352d3366074e532c36f42773b5934511e176890cde29', 'used': 'the repository is read-only; the results moved into the ModelicaStandardLibrary'},
    {'n': 5, 'url': 'https://api.github.com/repos/modelica/ModelicaStandardLibrary/contents/ReferenceResults', 'http': 200, 'sha256': '822a30b4b51b8ed6b79bb98e99cc5e6003a1850d7f813a6f5c42360b9b2f7e62', 'used': 'two folders: Modelica and ModelicaTest'},
    {'n': 6, 'url': 'https://raw.githubusercontent.com/lbl-srg/BuildingsPy/master/buildingspy/development/regressiontest.py', 'http': 200, 'sha256': '5932abffb3097a836acdeff788c67d2416d0e935853ac2dad4d21437923b1193', 'used': 'Tester: tol, funnel, the 101-point grid, compareVars'},
]
POINTS = re.compile(r'^([^=\s{}"]+)=\[(.*)\]\s*$')


def buildings_counts(lib):
    """[(key, value, note)] for the Resources folder of a Buildings copy."""
    refs = sorted((lib / 'ReferenceResults/Dymola').glob('*.txt'))
    with_stats = variables = max_points = timed = 0
    for p in refs:
        text = p.read_text(encoding='utf-8', errors='replace')
        with_stats += 'statistics-simulation=' in text
        for line in text.splitlines():
            m = POINTS.match(line)
            if not m:
                continue
            n = m.group(2).count(',') + 1
            if m.group(1) == 'time':
                timed += n == 2
            else:
                variables += 1
                max_points = max(max_points, n)
    mos = sorted((lib / 'Scripts/Dymola').rglob('*.mos'))
    sim = [p for p in mos if 'simulate' in p.read_text(encoding='utf-8', errors='replace')]
    cmp_ = sorted((lib / 'Scripts/OpenModelica/compareVars').glob('*.mos'))
    sample = (lib / 'ReferenceResults/Dymola/Buildings_Air_Systems_SingleZone_VAV_Examples_ChillerDXHeatingEconomizer.txt').read_text(encoding='utf-8')
    sample_vars = [m.group(1) for m in map(POINTS.match, sample.splitlines()) if m and m.group(1) != 'time']
    sample_cmp = (lib / 'Scripts/OpenModelica/compareVars/Buildings.Air.Systems.SingleZone.VAV.Examples.ChillerDXHeatingEconomizer.mos').read_text(encoding='utf-8')
    conf = (lib / 'Scripts/BuildingsPy/conf.yml').read_text(encoding='utf-8')
    return [('reference_files', len(refs), 'Resources/ReferenceResults/Dymola/*.txt'),
            ('reference_with_statistics', with_stats, 'そのうち statistics-simulation= の行を持つ'),
            ('reference_time_two_values', timed, 'そのうち time=[…] が 2 つの値（最初と最後の時刻）だけのファイル'),
            ('reference_variables', variables, 'time 以外の変数の行（name=[…]）の合計'),
            ('reference_max_points', max_points, '1 つの変数の行の点の数の最大'),
            ('dymola_scripts', len(mos), 'Resources/Scripts/Dymola の .mos'),
            ('dymola_scripts_simulate', len(sim), 'そのうち simulate の語を含む'),
            ('compare_vars_files', len(cmp_), 'Resources/Scripts/OpenModelica/compareVars の .mos'),
            ('conf_models', conf.count('- model_name:'), 'Resources/Scripts/BuildingsPy/conf.yml の model_name'),
            ('sample_variables', len(sample_vars), '見本の参照ファイル（ChillerDXHeatingEconomizer）の変数の行'),
            ('sample_lines', len(sample.splitlines()), '見本の参照ファイルの行数'),
            ('sample_compare_vars', sample_cmp.count('"') // 2, '見本の compareVars に並ぶ名前の数')]


def msl_rows(msl, root):
    """[(key, present, note)] and the anchor lines.  ModelicaTest is looked for by name in the library folder and in its parent."""
    found = [p for base in (msl, root) for p in base.glob('ModelicaTest*')]
    return [('modelica_test_in_copy', int(bool(found)), 'OpenModelica の library の下に ModelicaTest がある（1）・無い（0）')]


def check_msl_anchors(msl):
    bad = []
    for key, rel, line, expect in MSL_ANCHORS:
        lines = (msl / rel).read_text(encoding='utf-8').splitlines()
        if expect not in lines[line - 1]:
            bad.append((key, rel, line, expect))
    return bad


def _write(name, header, rows, out):
    out.mkdir(parents=True, exist_ok=True)
    with (out / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def refresh(out=DATA, library_root=None):
    """Write the records.  `library_root` is the OpenModelica library folder (the one that holds `Buildings 12.1.2` and `Modelica 4.1.0+maint.om`); without it only the
    records counted in this repository are written."""
    _write('notebooks.csv', ['notebook', 'omc_cell', 'omc_calls', 'raised', 'record_checks', 'record_failures'], notebook_rows(), out)
    _write('callsites.csv', ['key', 'value', 'note'], callsite_rows(), out)
    _write('tolerances.csv', ['name', 'value', 'kind', 'uses'], tolerance_rows(), out)
    _write('ci_copies.csv', ['file', 'rows'], ci_copy_rows(), out)
    _write('ledger.csv', ['key', 'value', 'note'], ledger_rows(), out)
    if library_root:
        root = Path(library_root)
        bad = check_msl_anchors(root / MSL)
        assert not bad, bad
        _write('buildings.csv', ['key', 'value', 'note'], buildings_counts(root / BUILDINGS / 'Resources') + msl_rows(root / MSL, root), out)
        _write('library_lines.csv', ['key', 'file', 'line', 'text'], MSL_ANCHORS, out)
        (out / 'provenance.json').write_text(json.dumps({
            'date': '2026-12-30', 'buildings': BUILDINGS, 'msl': MSL,
            'command': 'python3 src/Python/language/refresh_regress.py [<OpenModelica の library のフォルダ>]',
            'note': 'notebooks.csv ... ledger.csv are counted in this repository by AST and by file (omc is not run; omc_calls come from a stand-in that records the calls and returns no result). '
                    'buildings.csv and library_lines.csv were counted in a local copy of Buildings 12.1.2 and Modelica 4.1.0+maint.om; the copies were not compared with the upstream tags (not checked). '
                    'The MSL copy has no ModelicaTest, so no count of test models is written. The facts about BuildingsPy (default tol, the 101-point grid, the funnel comparison) were read in '
                    'regressiontest.py of the master branch fetched on 2026-12-30 (sha256 in `fetches`); the page does not copy its text.',
            'fetches': FETCHES,
        }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


# --- small demonstrations (the notebook; no omc) ------------------------------------------------------------------------------------------

def tolerance_table():
    """{name: (value, kind, uses)} from the record."""
    return {r['name']: (float(r['value']), r['kind'], int(r['uses'])) for r in read_rows('tolerances.csv')}


def margin(tol, measured):
    """How many times larger the tolerance is than the largest measured difference (inf for an exact 0)."""
    return float('inf') if measured == 0 else tol / measured


def allowed_difference(tolerance, kind='safety', value=None, safety=1000):
    """The allowed difference for a result computed with `Tolerance`: `safety` times it, or a fixed value."""
    return safety * tolerance if kind == 'safety' else value


def passes(measured, tol):
    return measured <= tol


# what each run taught (the run numbers are in data/ci-run-numbers-2026-12/ci_runs.csv; the story is in the page and in the session notes of S265, S274, S276, S284)
RUN_NOTES = {
    '52464546783': '`names` の 1 件が落ちた。`events` の照合は通った（S265）',
    '52475830341': '`arrays` の `FnHoldExt` の照合が合わず、後ろのノートが 1.27.2 で動かなかった（S274 が、残りを回す形に直した）',
    '52487171643': '`FnHoldExt` の値（`Q` が 112.259 W ずれた）を、観察の行で読めた',
    '52509959547': '`openmodelica` ジョブが 20 分の制限に当たって cancelled（S276。ランナーの速さのばらつき）',
    '52511427736': '同じ中身が成功した（制限を上げる根拠）',
    '52545461330': '一定の補間の表の節点で、`Tout`・`Q` の最大差が 8 と 600（S284 が、節点の近くの行を左右どちらでも通す形に直した）',
    '52555870175': '直したあと、15 ジョブとも成功',
}


def lang_runs():
    """The ledger rows of the language series (from the first run with a copy of the 1.27.2 lines)."""
    with (LEDGER / 'ci_runs.csv').open(newline='', encoding='utf-8') as f:
        return [r for r in csv.DictReader(f) if int(r['run']) >= 52433045849]


def ledger_run(run):
    """The ledger row of a run: {run, conclusion, jobs_not_success, branch, sha, created_at}."""
    with (LEDGER / 'ci_runs.csv').open(newline='', encoding='utf-8') as f:
        return next(r for r in csv.DictReader(f) if r['run'] == str(run))


def openmodelica_seconds(run):
    with (LEDGER / 'ci_jobs.csv').open(newline='', encoding='utf-8') as f:
        return next(int(r['duration_s']) for r in csv.DictReader(f) if r['run'] == str(run) and r['job'] == 'openmodelica')


if __name__ == '__main__':
    refresh()
