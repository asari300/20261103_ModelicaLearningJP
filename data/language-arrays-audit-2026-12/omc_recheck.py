#!/usr/bin/env python3
"""S259 audit: re-run, on the local omc, the omc claims of the three arrays pages that the writers' tests only read from a record.

Uses run_language_model of src/marimo/_dd_language.py (no mos of its own).  The version is written to the output.
Writes data/language-arrays-audit-2026-12/omc_recheck.json.  Run only when the CPU is idle and no other omc runs (CLAUDE.md section 3).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import _dd_language as dd  # noqa: E402

ARR = 'arrays'


def counts(model, n):
    run = dd.run_language_model(ARR, model, mods=f'N={n}', simulate=False)
    return {'ok': run['ok'], 'equations': run['check']['equations'], 'variables': run['check']['variables']}


def main():
    out = {}
    # claim: "the checkModel count agrees with the prediction for every N" (the page tests N = 2, 4, 8, 16, 32 only)
    out['wall_counts'] = {}
    for n in (3, 5, 6, 7, 10, 12, 20, 33, 64):
        out['wall_counts'][str(n)] = {'WallDirect': counts('WallDirect', n), 'WallFaceFlux': counts('WallFaceFlux', n),
                                      'predicted': {'WallDirect': [n, n], 'WallFaceFlux': [2 * n + 1, 2 * n + 1]}}
    # claim: -override of the structural N is a warning and the result keeps 8 cells
    run = dd.run_language_model(ARR, 'WallSlice', flags='-override=N=16')
    out['override_N16'] = {'omc': run['omc'], 'result_columns': [c for c in (run['result'] or {}) if c.startswith('T[')], 'sim_messages': run['sim_messages'][:600], 'diag': run['diag'][:600]}
    # claim: a value below `min` of a type is not stopped, y = k is -1.4, the start value below min is not stopped
    run = dd.run_language_model(ARR, 'TypeMinViolated')
    out['type_min'] = {'omc': run['omc'], 'ok': run['ok'], 'diag': run['diag'], 'y': (run['result'] or {}).get('y', [None])[-1], 'x': (run['result'] or {}).get('x', [None])[-1],
                       'columns': list(run['result'] or {})}
    # claim of L2-1: the diagnostic of BrokenIfVarying names x (not y) in the warning line
    run = dd.run_language_model(ARR, 'BrokenIfVarying')
    out['if_varying'] = {'omc': run['omc'], 'check_text': run['check_text'], 'diag': run['diag'], 'result_is_none': run['result'] is None}
    # claim of L2-1: the omitted dimension / `end` / table slices take the values the page gives
    run = dd.run_language_model(ARR, 'SliceEnd')
    out['slice_end'] = {k: v[-1] for k, v in (run['result'] or {}).items() if k != 'time'}
    run = dd.run_language_model(ARR, 'SliceProbe')
    out['slice_probe'] = {k: v[-1] for k, v in (run['result'] or {}).items() if k != 'time'}
    run = dd.run_language_model(ARR, 'SizeInferred')
    out['size_inferred'] = {k: v[-1] for k, v in (run['result'] or {}).items() if k != 'time'}
    run = dd.run_language_model(ARR, 'EnumProbe')
    out['enum_probe'] = {k: v[-1] for k, v in (run['result'] or {}).items() if k != 'time'}
    # RangeProbeOriginal and the four split models: do they all build on this version?
    out['range_models'] = {}
    for m in ('RangeProbe', 'RangeProbeOriginal', 'RangeSizeA', 'RangeSizeB', 'RangeSubscriptLast', 'RangeSubscriptFirst'):
        run = dd.run_language_model(ARR, m)
        out['range_models'][m] = {'result': run['result'] is not None, 'columns': list(run['result'] or {}), 'last': {k: v[-1] for k, v in (run['result'] or {}).items() if k != 'time'}}
    out['omc'] = run['omc']
    p = Path(__file__).with_name('omc_recheck.json')
    p.write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
