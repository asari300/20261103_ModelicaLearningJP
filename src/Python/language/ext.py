#!/usr/bin/env python3
"""L3-3 外部関数（S285）: 4 つの動くモデルと 3 つの壊したモデルの、厳密に決まる量と、止まった段の読み取り。標準ライブラリだけ。omc は呼ばない（呼ぶのは omc_run だけ）。

モデルは src/Modelica/language-experiments/data/ext/（share は 'data/ext'）。どれも L1-7・L2-11 の室で、状態 T は閉じた式の厳密解と比べ、同じ計算を Modelica の関数で書いた状態 Tmo と全部の行で比べる。
- ExtLoss      熱損失 G (T - Tout) を、Include に本体を書いた C の関数で（ファイルなしで動く形）。厳密解は ResultRoom と同じ（T0 = 0、20000 s）
- ExtLossH     同じ関数を IncludeDirectory のヘッダから読む形（版・配置で動かないことがありうるので、CI では観察）
- ExtInterp    表（L2-11 の 6 行）の線形補間を C で。配列と size(x, 1)（size_t）を渡す。厳密解は表を線形で読んだ室（18000 s）
- ExtObject    ExternalObject: constructor が表を確保し、destructor が解放する。C の側で呼ばれた回数を数え、ModelicaFormatMessage で出す
- BrokenExt*   Modelica が渡す型と C の引数が合わない／関数が無い（リンク）／Include の C が構文の誤り。どれも checkModel は通り、C のビルドで止まる
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_io as D  # noqa: E402

SHARE = 'data/ext'
TOLERANCE = 1e-10
# model: (stop time s, number of intervals).  Both of a pair of runs use the experiment annotation of the model.
RUNS = {'ExtLoss': (20000.0, 20), 'ExtLossH': (20000.0, 20), 'ExtInterp': (18000.0, 180), 'ExtObject': (18000.0, 180)}
BROKEN = {'BrokenExtType': (20000.0, 20), 'BrokenExtName': (20000.0, 20), 'BrokenExtC': (20000.0, 20)}
REQUIRED = ('ExtLoss', 'ExtInterp', 'ExtObject')        # S285: the models whose C is written in the Include annotation; ExtLossH is observed
TABLE_MODELS = ('ExtInterp', 'ExtObject')


def exact(model, times):
    """T of `model` at `times`: ExtLoss/ExtLossH are the room of ResultRoom (T0 = 0), the others read the 6-row table of L2-11 linearly (T0 = 10)."""
    if model in TABLE_MODELS:
        return D.room_exact(D.TABLE, list(times), mode='linear', T0=10.0, t_end=RUNS[model][0])
    return [D.result_room_exact(t) for t in times]


def errors(model, res):
    """{'T_exact': max |T - exact|, 'T_twin': max |T - Tmo|, plus 'Tout_twin' and 'Q_twin' for the table models} over every row."""
    out = {'T_exact': max(abs(a - b) for a, b in zip(res['T'], exact(model, res['time']))),
           'T_twin': max(abs(a - b) for a, b in zip(res['T'], res['Tmo']))}
    if model in TABLE_MODELS and all(c in res for c in ('Tout', 'ToutMo', 'Q', 'QMo')):       # algebraic variables: a version may leave them out of the csv
        out['Tout_twin'] = max(abs(a - b) for a, b in zip(res['Tout'], res['ToutMo']))
        out['Q_twin'] = max(abs(a - b) for a, b in zip(res['Q'], res['QMo']))
    return out


def object_messages(text):
    """The lines of the ExternalObject's C code in the messages of a run: ({'new': [points of each constructed table]}, {'free': [evaluations counted by each destructed table]})."""
    made = [int(m.group(1)) for m in re.finditer(r'ext_tab_new: (\d+) points', text)]
    freed = [int(m.group(1)) for m in re.finditer(r'ext_tab_free: (\d+) evaluations', text)]
    return made, freed


STAGE_LINE = re.compile(r'error:|undefined reference to')


def failure(run):
    """Where a run that gave no result stopped: {'stage', 'line'}.  stage: 'check' (checkModel failed), 'c-compile' (clang or gcc rejected the C),
    'link' (undefined reference), 'build' (omc said it could not build, no line read), 'run' (built, no result), 'ok' (a result exists).
    `line` is the first line of the build log that says why (the compiler's words differ between compilers and versions)."""
    if not run['check']['completed']:
        return {'stage': 'check', 'line': (run['check_text'] or run['diag']).splitlines()[0] if (run['check_text'] or run['diag']) else ''}
    if run['result'] is not None:
        return {'stage': 'ok', 'line': ''}
    text = run['diag'] + '\n' + run['build_log']
    lines = [l.strip() for l in text.splitlines() if STAGE_LINE.search(l) and 'Build log:' not in l]
    first = lines[0] if lines else ''
    if 'undefined reference to' in first:
        return {'stage': 'link', 'line': first}
    if 'error:' in first:
        return {'stage': 'c-compile', 'line': first}
    return {'stage': 'build' if 'Error building simulator' in text else 'run', 'line': first}


def compiler_of(run):
    """The C compiler omc called, read from the first line of its build log (the diagnostic says `Build log: <compiler> -O2 ...`)."""
    m = re.search(r'Build log: (\S+)', run['diag'])
    return m.group(1) if m else ''


def row_major_offset(dims, index):
    """The offset (from 0) in the C array of the element `index` (from 1, as in Modelica) of an array with sizes `dims`: arrays go to C in row-major order (the last index runs fastest)."""
    if len(dims) != len(index) or any(not 1 <= i <= n for i, n in zip(index, dims)):
        raise ValueError(f'index {index} is outside the array of sizes {dims}')
    off = 0
    for i, n in zip(index, dims):
        off = off * n + (i - 1)
    return off


# Modelica 3.6, 12.9.1.1 and 12.9.1.2: the default mapping of arguments to C (input, output).  An array adds one size_t per dimension; a size(...) argument is a size_t.
TYPE_MAP = {'Real': ('double', 'double *'), 'Integer': ('int', 'int *'), 'Boolean': ('int', 'int *'), 'String': ('const char *', 'const char **'),
            'enumeration': ('int', 'int *'), 'Real[n]': ('const double *, size_t', 'double *, size_t'), 'Real[m, n]': ('const double *, size_t, size_t', 'double *, size_t, size_t'),
            'ExternalObject': ('void *', 'void *')}
