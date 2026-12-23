#!/usr/bin/env python3
"""手元の omc で、章の外の資料の「理由は調べていません」のうち実行で切り分けられるものを実行し、data/open-causes-2026-12b/ の CSV に書く（S194）。

使い方（リポジトリ直下）: .venv/bin/python src/Modelica/open-causes-2026-12b/refresh_open_causes_2026_12b.py [gbode init ...]
- omc を呼ぶのはこのスクリプトだけ。試験は書いた CSV を読むだけで、omc を要らない
- 作業用のビルド物とログは一時フォルダに置き、終わりに消す。実行時間は CSV に入れない
- omc は 1 つずつ順に動かす（並列にしない）
- 部分:
  gbode: Robertson・van der Pol・Lotka-Volterra・Linear2 を dassl・cvode・gbode の複数の方法で動かし、tight な dassl との差と歩数・f の回数を取る（L1-8、L2-11）
  init: 非線形の初期化を 3 つのモデル・7 つの開始値・5 つの -nls で動かす（L1-9）
"""
import csv
import datetime
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'data/open-causes-2026-12b'
MODEL_FILE = ROOT / 'src/Modelica/open-causes-2026-12b/OpenCauses.mo'
TIMEOUT = 300


def omc_version():
    return subprocess.run(['omc', '--version'], capture_output=True, text=True, check=True).stdout.strip()


def build(folder, models, stop, intervals=50, tolerance=1e-6, extra_files=(), options=(), model_file=None, method=None, fmt="csv"):
    """buildModel して実行体の名前を返す。models: 'Package.Model' のリスト、stop: モデルごとの終了時刻の辞書。"""
    lines = [f'setCommandLineOptions("{o}"); getErrorString();' for o in options] + [f'loadFile("{model_file or MODEL_FILE}"); getErrorString();'] + [f'loadFile("{p}"); getErrorString();' for p in extra_files] + [f'cd("{folder}");']
    for m in models:
        lines.append(f'buildModel({m}, stopTime={stop[m]:g}, numberOfIntervals={intervals}, tolerance={tolerance:g}, outputFormat="{fmt}"' + (f', method="{method}"' if method else '') + '); getErrorString();')
    mos = Path(folder) / 'build.mos'
    mos.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    done = subprocess.run(['omc', str(mos)], cwd=folder, capture_output=True, text=True, timeout=1800)
    for m in models:
        if not (Path(folder) / m).is_file():
            raise RuntimeError(f'build failed: {m}\n{(done.stdout + done.stderr)[-2000:]}')


def run(folder, model, flags, tag, lv='LOG_STATS'):
    """実行体を 1 回動かす。(完了か, ログ, 結果の行) を返す。"""
    result = Path(folder) / f'{tag}.csv'
    result.unlink(missing_ok=True)
    cmd = [str(Path(folder) / model), *flags, f'-lv={lv}', f'-r={result}', '-outputFormat=csv']
    done = subprocess.run(cmd, cwd=folder, capture_output=True, text=True, timeout=TIMEOUT)
    log = done.stdout + done.stderr
    rows = []
    if result.is_file():
        with result.open(newline='') as f:
            rows = list(csv.DictReader(f))
    return 'The simulation finished successfully' in log, log, rows


def stat(log, pattern):
    m = re.search(pattern, log)
    return int(m.group(1)) if m else ''


def max_diff(rows, ref, columns):
    worst = 0.0
    if len(rows) != len(ref):
        return math.nan
    for a, b in zip(rows, ref):
        for c in columns:
            d = abs(float(a[c]) - float(b[c]))
            if not math.isfinite(d):
                return math.inf
            worst = max(worst, d)
    return worst


def write_csv(name, columns, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows([r.get(c, '') for c in columns] for r in rows)


# ---------------------------------------------------------------------------------------------------------------------------------
GBODE_MODELS = {'OpenCauses.Robertson': (40.0, ('y1', 'y2', 'y3')), 'OpenCauses.VanDerPol': (100.0, ('x', 'y')),
                'OpenCauses.LotkaVolterra': (20.0, ('x', 'y')), 'OpenCauses.Linear2': (5.0, ('a', 'b')),
                'StiffExperiments.Chain': (0.5, tuple(f'u[{i}]' for i in range(1, 11)))}
GBODE_CASES = (('dassl', ''), ('cvode', ''), ('gbode', 'esdirk4'), ('gbode', 'radauIIA3'), ('gbode', 'radauIIA2'), ('gbode', 'dopri45'))
GBODE_TOLS = (1e-6, 1e-8)
GBODE_COLUMNS = ('model', 'solver', 'gbm', 'tolerance', 'completed', 'steps', 'f_calls', 'jac_calls', 'error_test_failures', 'max_diff_from_reference')


def gbode_part(tmp):
    folder = Path(tmp) / 'gbode'
    folder.mkdir()
    stop = {m: v[0] for m, v in GBODE_MODELS.items()}
    build(folder, list(GBODE_MODELS), stop, extra_files=(ROOT / 'src/Modelica/solver-experiments/StiffExperiments.mo',))
    rows = []
    for model, (_, cols) in GBODE_MODELS.items():
        ok_d, _, ref_d = run(folder, model, ['-s=dassl', '-tolerance=1e-12'], 'ref_dassl')
        ok_c, _, ref_c = run(folder, model, ['-s=cvode', '-tolerance=1e-12'], 'ref_cvode')
        if not (ok_d and ok_c):
            raise SystemExit(f'reference failed: {model} {ok_d} {ok_c}')
        rows.append({'model': model, 'solver': 'reference check', 'gbm': 'dassl 1e-12 vs cvode 1e-12', 'tolerance': 1e-12, 'completed': 'yes',
                     'max_diff_from_reference': f'{max_diff(ref_d, ref_c, cols):.3e}'})
        for solver, gbm in GBODE_CASES:
            for tol in GBODE_TOLS:
                flags = [f'-s={solver}', f'-tolerance={tol:g}'] + ([f'-gbm={gbm}'] if gbm else [])
                ok, log, res = run(folder, model, flags, 'r')
                block = log[log.index(f'solver: {solver}'):] if f'solver: {solver}' in log else log
                rows.append({'model': model, 'solver': solver, 'gbm': gbm, 'tolerance': f'{tol:g}', 'completed': 'yes' if ok else 'no',
                             'steps': stat(block, r'(\d+) steps taken'), 'f_calls': stat(block, r'(\d+) calls of functionODE'),
                             'jac_calls': stat(block, r'(\d+) evaluations of jacobian'), 'error_test_failures': stat(block, r'(\d+) error test failures'),
                             'max_diff_from_reference': f'{max_diff(res, ref_d, cols):.3e}' if ok else ''})
                print('gbode', rows[-1], flush=True)
    write_csv('gbode_other_models.csv', GBODE_COLUMNS, rows)


# ---------------------------------------------------------------------------------------------------------------------------------
INIT_MODELS = ('OpenCauses.Cubic', 'OpenCauses.Plateau', 'OpenCauses.TwoRooms')
INIT_STARTS = (-30.0, -5.0, 0.0, 0.5773502691896258, 3.0, 5.0, 10.0, 30.0)     # 0.57735 = 1/sqrt(3): the Jacobian of the Cubic is 0 there
INIT_NLS = ('mixed', 'newton', 'hybrid', 'kinsol', 'homotopy')
INIT_COLUMNS = ('model', 'nls', 'start', 'completed', 'initial_y', 'nls_iterations_note')


def init_part(tmp):
    folder = Path(tmp) / 'init'
    folder.mkdir()
    build(folder, list(INIT_MODELS), {m: 1.0 for m in INIT_MODELS}, intervals=10)
    rows = []
    for model in INIT_MODELS:
        first = 'a' if model.endswith('TwoRooms') else 'y'
        for nls in INIT_NLS:
            for x0 in INIT_STARTS:
                ok, log, res = run(folder, model, [f'-nls={nls}', f'-override=x0={x0:.16g}'], 'r')
                y0 = res[0][first] if res else ''
                rows.append({'model': model, 'nls': nls, 'start': f'{x0:.10g}', 'completed': 'yes' if ok else 'no', 'initial_y': y0})
                print('init', rows[-1], flush=True)
    write_csv('init_other_models.csv', INIT_COLUMNS[:5], rows)


# ---------------------------------------------------------------------------------------------------------------------------------
OVERRIDE_NAMES = ('a', 'e', 'c', 'f') + tuple(f'p{i}' for i in range(1, 14))      # y[i] integrates the parameter number i
OVERRIDE_COLUMNS = ('name', 'binding', 'default_value', 'value_after_override', 'changed', 'followers', 'warning')
OVERRIDE_BINDINGS = {'a': 'plain', 'e': 'Evaluate', 'c': 'constant', 'f': 'final', 'p1': '2*e (e Evaluate)', 'p2': '2*7', 'p3': '2*c (constant)', 'p4': '2*a (a plain)',
                     'p5': 'a+e', 'p6': 'e', 'p7': '2*e, Evaluate on itself', 'p8': '3*p1', 'p9': 'sin(e)', 'p10': '2*f (final)', 'p11': 'if e>5 then 1 else 0',
                     'p12': '2*p2', 'p13': 'literal 5, unbound'}


def override_part(tmp):
    folder = Path(tmp) / 'override'
    folder.mkdir()
    build(folder, ['OpenCauses.OverrideMap'], {'OpenCauses.OverrideMap': 1.0}, intervals=10)
    model = 'OpenCauses.OverrideMap'
    ok, _, base = run(folder, model, [], 'base')
    if not ok:
        raise SystemExit('base run failed')
    default = [float(base[-1][f'y[{i}]']) for i in range(1, 18)]
    rows = []
    for k, name in enumerate(OVERRIDE_NAMES):
        ok, log, res = run(folder, model, [f'-override={name}=11'], 'r')
        warn = ' / '.join(sorted({re.sub(r'\s+', ' ', ln.strip())[:110] for ln in log.splitlines() if 'override' in ln.lower()}))
        vals = [float(res[-1][f'y[{i}]']) for i in range(1, 18)] if res else []
        changed = bool(vals) and abs(vals[k] - 11.0) < 1e-6
        followers = [OVERRIDE_NAMES[i] for i in range(17) if vals and i != k and abs(vals[i] - default[i]) > 1e-9]
        rows.append({'name': name, 'binding': OVERRIDE_BINDINGS[name], 'default_value': f'{default[k]:.6g}', 'value_after_override': f'{vals[k]:.6g}' if vals else '',
                     'changed': 'yes' if changed else 'no', 'followers': ' '.join(followers), 'warning': warn})
        print('override', rows[-1], flush=True)
    write_csv('override_map.csv', OVERRIDE_COLUMNS, rows)


# ---------------------------------------------------------------------------------------------------------------------------------
OPT_FILE = ROOT / 'src/Modelica/open-causes-2026-12b/OptimalCauses.mo'
OPT_CASES = (('V0', 'x2', 'u'), ('V1', 'x2', 'u'), ('V2', 'x2', 'u'), ('V3', 'x2', 'u'), ('V4', 'x2', 'u'), ('R0', 'J', 'q'), ('R1', 'J', 'q'), ('R2', 'T', 'q'))
OPT_COLUMNS = ('class', 'np', 'build', 'build_error', 'completed', 'ipopt_exit', 'iterations', 'ipopt_objective', 'final_state', 'control_min', 'control_max')


def ipopt_facts(log):
    exit_line = re.search(r'EXIT: ([^\n]+)', log)
    iters = re.search(r'Number of Iterations\.*: (\d+)', log)
    obj = re.search(r'Objective\.*:\s+(\S+)\s+(\S+)', log)
    return {'exit': exit_line.group(1).strip() if exit_line else '', 'iterations': iters.group(1) if iters else '', 'objective': f'{float(obj.group(2)):.6e}' if obj else ''}


def optimize_part(tmp):
    folder = Path(tmp) / 'opt'
    folder.mkdir()
    rows = []
    for cls, state, ctrl in OPT_CASES:
        name = f'OptimalCauses.{cls}'
        try:
            build(folder, [name], {name: 1.0 if cls.startswith('V') else 24.0}, intervals=16 if cls.startswith('V') else 96, tolerance=1e-8, options=('-g=Optimica',), model_file=OPT_FILE, method='optimization')
        except RuntimeError as e:
            msg = re.search(r'Error: ([^\n"]+)', str(e))
            rows.append({'class': cls, 'np': '', 'build': 'failed', 'build_error': msg.group(1).strip() if msg else 'unknown'})
            print('optimize', rows[-1], flush=True)
            continue
        for np_ in (1, 3):
            ok, log, res = run(folder, name, ['-s=optimization', f'-optimizerNP={np_}'], f'{cls}_np{np_}', lv='LOG_IPOPT')
            facts = ipopt_facts(log)
            qs = [float(r[ctrl]) for r in res[1:]] if res else []
            rows.append({'class': cls, 'np': np_, 'build': 'ok', 'completed': 'yes' if ok else 'no', 'ipopt_exit': facts['exit'], 'iterations': facts['iterations'],
                         'ipopt_objective': facts['objective'], 'final_state': f'{float(res[-1][state]):.6g}' if res else '',
                         'control_min': f'{min(qs):.6g}' if qs else '', 'control_max': f'{max(qs):.6g}' if qs else ''})
            print('optimize', rows[-1], flush=True)
    write_csv('objective_forms.csv', OPT_COLUMNS, rows)


# ---------------------------------------------------------------------------------------------------------------------------------
LS_MODELS = (('OpenCauses.LinLoop', ('x',), 'algebraic loop of 40 unknowns'), ('OpenCauses.ChainOde', ('u[1]', 'u[100]', 'u[200]'), 'ODE with 200 states, no algebraic system'))
LS_FLAGS = ((), ('-ls=lapack',), ('-ls=klu',), ('-ls=umfpack',), ('-ls=totalpivot',), ('-ls=klu', '-lssMinSize=10'), ('-ls=lis', '-lssMinSize=10'))
LS_COLUMNS = ('model', 'what', 'flags', 'completed', 'steps', 'f_calls', 'jac_calls', 'max_diff_from_default', 'log_ls_lines', 'solver_words_in_log_ls', 'note')
LS_WORDS = ('lapack', 'klu', 'umfpack', 'totalpivot', 'lis', 'sparse', 'dense')


def ls_part(tmp):
    folder = Path(tmp) / 'ls'
    folder.mkdir()
    models = [m for m, _, _ in LS_MODELS]
    build(folder, models, {m: 1.0 for m in models}, intervals=50, tolerance=1e-8)
    rows = []
    for model, cols, what in LS_MODELS:
        _, _, ref = run(folder, model, ['-s=dassl'], 'ref')
        for flags in LS_FLAGS:
            ok, log, res = run(folder, model, ['-s=dassl', *flags], 'r', lv='LOG_STATS,LOG_LS')
            ls_lines = [ln for ln in log.splitlines() if 'LOG_LS' in ln]
            words = sorted({w for w in LS_WORDS if any(w in ln.lower() for ln in ls_lines)})
            rows.append({'model': model, 'what': what, 'flags': ' '.join(flags) or '(default)', 'completed': 'yes' if ok else 'no',
                         'steps': stat(log, r'(\d+) steps taken'), 'f_calls': stat(log, r'(\d+) calls of functionODE'), 'jac_calls': stat(log, r'(\d+) evaluations of jacobian'),
                         'max_diff_from_default': f'{max_diff(res, ref, cols):.3e}' if ok else '', 'log_ls_lines': len(ls_lines), 'solver_words_in_log_ls': ' '.join(words),
                         'note': '' if ok else [ln.strip() for ln in log.splitlines() if ln.strip()][-1][:120]})
            print('ls', rows[-1], flush=True)
            if flags == () and ls_lines:
                print('sample LOG_LS lines:', *ls_lines[:6], sep='\n  ', flush=True)
    write_csv('ls_scope.csv', LS_COLUMNS, rows)


# ---------------------------------------------------------------------------------------------------------------------------------
THREAD_COLUMNS = ('flags', 'completed', 'steps', 'f_calls', 'jac_calls', 'max_diff_from_default', 'best_wall_s_of_5', 'note')


def threads_part(tmp):
    """-jacobianThreads と --parmodauto で速くなるか（L3-11）。1500 状態の鎖を dassl で動かし、旗ごとに 5 回測って最短を残す（時間は記録で、試験は比べない）。"""
    import time
    folder = Path(tmp) / 'threads'
    folder.mkdir()
    model = 'OpenCauses.ChainBig'
    build(folder, [model], {model: 1.0}, intervals=50, tolerance=1e-8)
    _, _, ref = run(folder, model, ['-s=dassl'], 'ref')
    cols = ('u[1]', 'u[750]', 'u[1500]')
    helped = subprocess.run([str(folder / model), '-help'], cwd=folder, capture_output=True, text=True, timeout=TIMEOUT)
    thread_lines = [ln.strip()[:160] for ln in (helped.stdout + helped.stderr).splitlines() if 'hread' in ln or 'parmod' in ln.lower()]
    print('help lines mentioning threads:', *thread_lines, sep='\n  ', flush=True)
    rows = []
    for flags in ((), ('-jacobianThreads=2',), ('-jacobianThreads=4',), ('-jacobianThreads=8',)):
        best = None
        for _ in range(5):
            t0 = time.perf_counter()
            ok, log, res = run(folder, model, ['-s=dassl', *flags], 'r')
            dt = time.perf_counter() - t0
            best = dt if best is None else min(best, dt)
        rows.append({'flags': ' '.join(flags) or '(default)', 'completed': 'yes' if ok else 'no', 'steps': stat(log, r'(\d+) steps taken'), 'f_calls': stat(log, r'(\d+) calls of functionODE'),
                     'jac_calls': stat(log, r'(\d+) evaluations of jacobian'), 'max_diff_from_default': f'{max_diff(res, ref, cols):.3e}' if ok else '', 'best_wall_s_of_5': f'{best:.3f}',
                     'note': '' if ok else ' | '.join(ln.strip()[:140] for ln in log.splitlines() if ln.strip())[:300]})
        print('threads', rows[-1], flush=True)
    write_csv('jacobian_threads.csv', THREAD_COLUMNS, rows)


# ---------------------------------------------------------------------------------------------------------------------------------
ACCEPT_ITERS = (None, 3, 8, 15, 30)
ACCEPT_COLUMNS = ('acceptable_iter_in_ipopt_opt', 'completed', 'ipopt_exit', 'iterations', 'ipopt_objective')


def accept_part(tmp):
    """tol を到達できない値にし、acceptable_tol を大きくすると、Ipopt は「許容の条件を満たした反復が acceptable_iter 回続いた」ときに止まる。acceptable_iter を明示した値で止まる反復と、書かないときを比べる。"""
    folder = Path(tmp) / 'accept'
    folder.mkdir()
    name = 'OptimalCauses.V0'
    build(folder, [name], {name: 1.0}, intervals=16, tolerance=1e-8, options=('-g=Optimica',), model_file=OPT_FILE, method='optimization')
    rows = []
    for it in ACCEPT_ITERS:
        text = 'tol 1e-30\nacceptable_tol 1e10\nacceptable_constr_viol_tol 1e10\nacceptable_dual_inf_tol 1e10\nacceptable_compl_inf_tol 1e10\n' + ('' if it is None else f'acceptable_iter {it}\n')
        (folder / 'ipopt.opt').write_text(text, encoding='utf-8')
        ok, log, res = run(folder, name, ['-s=optimization', '-optimizerNP=1'], 'r', lv='LOG_IPOPT')
        facts = ipopt_facts(log)
        rows.append({'acceptable_iter_in_ipopt_opt': 'not written' if it is None else it, 'completed': 'yes' if ok else 'no', 'ipopt_exit': facts['exit'],
                     'iterations': facts['iterations'], 'ipopt_objective': facts['objective']})
        print('accept', rows[-1], flush=True)
    write_csv('acceptable_iter.csv', ACCEPT_COLUMNS, rows)


FMU_MODELS = ('OpenCauses.Linear2', 'OpenCauses.VanDerPol', 'OpenCauses.LinLoop', 'OpenCauses.Robertson')
FMU_COLUMNS = ('model', 'options', 'built', 'provides_directional_derivative', 'stub_text_in_binary', 'has_get_directional_derivative')


def fmu_part(tmp):
    """omc が書き出した CS の FMU の方向微分が、モデルによって違うか（L3-2）。FMU を呼ぶのでなく、modelDescription の宣言と、共有ライブラリの中の未実装の文言の有無を読む。"""
    import zipfile
    rows = []
    for option in ('', '--generateDynamicJacobian=symbolic'):
        for model in FMU_MODELS:
            folder = Path(tmp) / f'fmu_{abs(hash((model, option)))}'
            folder.mkdir()
            opts = f'setCommandLineOptions("{option}"); getErrorString();\n' if option else ''
            (folder / 'b.mos').write_text(opts + f'loadFile("{MODEL_FILE}"); getErrorString();\ncd("{folder}");\nbuildModelFMU({model}, version="2.0", fmuType="cs"); getErrorString();\n', encoding='utf-8')
            subprocess.run(['omc', str(folder / 'b.mos')], cwd=folder, capture_output=True, text=True, timeout=1800)
            fmus = list(folder.glob('*.fmu'))
            row = {'model': model, 'options': option or '(default)', 'built': 'yes' if fmus else 'no', 'provides_directional_derivative': '', 'stub_text_in_binary': '', 'has_get_directional_derivative': ''}
            if fmus:
                with zipfile.ZipFile(fmus[0]) as z:
                    xml = z.read('modelDescription.xml').decode('utf-8', 'replace')
                    m = re.search(r'providesDirectionalDerivative\w*="(\w+)"', xml)
                    row['provides_directional_derivative'] = m.group(1) if m else 'absent'
                    so = [n for n in z.namelist() if n.endswith('.so')]
                    data = z.read(so[0]) if so else b''
                    row['stub_text_in_binary'] = 'yes' if b'Function not implemented' in data else 'no'
                    row['has_get_directional_derivative'] = 'yes' if b'fmi2GetDirectionalDerivative' in data else 'no'
            rows.append(row)
            print('fmu', row, flush=True)
    write_csv('fmu_directional.csv', FMU_COLUMNS, rows)


PARTS = {'gbode': gbode_part, 'init': init_part, 'override': override_part, 'optimize': optimize_part, 'ls': ls_part, 'accept': accept_part, 'threads': threads_part, 'fmu': fmu_part}


def main():
    if shutil.which('omc') is None:
        print('omc not found', file=sys.stderr)
        return 1
    only = sys.argv[1:] or list(PARTS)
    unknown = [p for p in only if p not in PARTS]
    if unknown:
        print('unknown part', unknown, file=sys.stderr)
        return 2
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for p in only:
            PARTS[p](tmp)
    prov_path = OUT / 'provenance.json'
    prov = json.loads(prov_path.read_text()) if prov_path.is_file() else {'parts': {}}
    prov.update({'omc': omc_version(), 'msl': '4.1.0', 'command': 'python3 src/Modelica/open-causes-2026-12b/refresh_open_causes_2026_12b.py [part ...]',
                 'timing': 'wall times are not stored (they change from run to run)'})
    for p in only:
        prov['parts'][p] = datetime.date.today().isoformat()
    prov_path.write_text(json.dumps(prov, indent=2) + '\n', encoding='utf-8')
    print('wrote', OUT, omc_version())
    return 0


if __name__ == '__main__':
    sys.exit(main())
