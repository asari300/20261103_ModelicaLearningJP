#!/usr/bin/env python3
"""S262 audit: run all 19 models of the `diag` share again on the local omc (1.28.0-dev.beta.2) with run_language_model and keep what the audit reads:
the stages (load / wrap / check / sim) in which a diagnostic comes out, the counts of checkModel, the columns and the last row of the result, and (for the three
models whose rows the page quotes) every row of T.

Writes data/language-diag-audit-2026-12/omc_recheck.json.  Run it with TMPDIR set to a folder inside the worktree, when the CPU is idle and no other omc runs.
The absolute paths of the machine are not written (the diagnostics are already scrubbed to <REPO>, <MSL>, <TMP>).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import _dd_language as dd  # noqa: E402
import re  # noqa: E402


def scrub(s):
    """The build path of the development omc (a position in '[/var/...:writable]') is written as <OMC-SRC>, as in data/language-diag/."""
    return re.sub(r"\[/(?:var|opt|usr)/[^\]\n]*?:writable\]", "[<OMC-SRC>:writable]", s)

MODELS = ['Grow1', 'Grow2', 'Grow3', 'ReduceFull', 'ReduceHalf', 'ReduceMin', 'ReduceCut', 'BrokenSyntax', 'BrokenName', 'BrokenType', 'BrokenAssert', 'WarnStart',
          'SingFixed', 'SingFew', 'SingMany', 'SingSquare', 'ConnOk', 'ConnForgot', 'ConnDoubleFix']
FULL_ROWS = ('Grow1', 'BrokenAssert', 'WarnStart')


def main():
    out = {'models': {}}
    for m in MODELS:
        run = dd.run_language_model('diag', m)
        res = run['result']
        entry = {'ok': run['ok'], 'check': run['check'], 'check_text': run['check_text'], 'stages': {k: scrub(v) for k, v in run['stages'].items()}, 'sim_messages': scrub(run['sim_messages']),
                 'has_result': res is not None, 'columns': list(res) if res else None}
        if res:
            entry['rows'] = len(res['time'])
            entry['last_row'] = {k: v[-1] for k, v in res.items()}
            entry['first_row'] = {k: v[0] for k, v in res.items()}
            if m in FULL_ROWS:
                entry['time'] = res['time']
                entry['T'] = res['T']
        out['models'][m] = entry
        out['omc'] = run['omc']
    p = Path(__file__).with_name('omc_recheck.json')
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote', p.name, out['omc'])


if __name__ == '__main__':
    main()
