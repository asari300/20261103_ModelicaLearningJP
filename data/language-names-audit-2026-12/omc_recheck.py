#!/usr/bin/env python3
"""S267 audit: run every model of the `names` share again on the local omc (1.28.0-dev.beta.2) with run_language_model and keep what the audit reads:
the stages (load / wrap / check / sim) in which a diagnostic comes out, the counts of checkModel, the columns, the rows and the last row of the result,
and (for the room models) every row of the temperature.  Writes omc_recheck.json next to this file.

Run it with TMPDIR set to a folder inside the worktree, with the CPU idle and no other omc.  The absolute paths of the machine are not written
(the diagnostics are already scrubbed to <REPO>, <MSL>, <TMP>).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import _dd_language as dd  # noqa: E402


MODELS = (['NameLab.Examples.' + m for m in ('FromEnclosing', 'FromLocal', 'FromInherited', 'ImportQualified', 'ImportRenamed', 'ImportUnqualified', 'ImportMulti',
                                             'QualifiedBeatsUnqualified', 'LocalBeatsUnqualified', 'ImportNotInherited', 'LeadingDot')]
          + ['NameLab.Sealed.WithImport', 'NameLab.Sealed.WithDot', 'ImportClash.Use']
          + ['InnerLab.' + m for m in ('Nested', 'InnerOuterBare', 'InnerOuterOffset', 'InnerStructural', 'SubtypeInner', 'Redeclared', 'DeclModifier', 'ConstrModifier', 'EachWall')]
          + ['NoInner.Use', 'BrokenConstrainedAccess.UseInsulated']
          + [m + '.Use' for m in ('BrokenNotFound', 'BrokenAmbiguous', 'BrokenQualifiedClash', 'BrokenShadowed', 'BrokenOuterMod', 'BrokenInnerType', 'BrokenRedeclareType',
                                  'BrokenConstrainedAccess', 'BrokenEachOrder', 'BrokenFinalRedeclare')]
          + ['BrokenEncapsulated.Sealed.Use'])
ROOMS = ('InnerLab.', 'NoInner.')


def scrub(s):
    """The build path of the development omc (a position in '[/var/...:writable]') is written as <OMC-SRC>."""
    return re.sub(r"\[/(?:var|opt|usr)/[^\]\n]*?:writable\]", "[<OMC-SRC>:writable]", s)


def main():
    out = {'models': {}}
    for m in MODELS:
        run = dd.run_language_model('names', m)
        res = run['result']
        entry = {'ok': run['ok'], 'check': run['check'], 'check_text': run['check_text'], 'stages': {k: scrub(v) for k, v in run['stages'].items()},
                 'sim_messages': scrub(run['sim_messages']), 'has_result': res is not None, 'columns': list(res) if res else None}
        if res:
            entry['rows'] = len(res['time'])
            entry['last_row'] = {k: v[-1] for k, v in res.items()}
            if m.startswith(ROOMS):
                entry['time'] = res['time']
                entry['T'] = {k: v for k, v in res.items() if k.endswith('.T')}
        out['models'][m] = entry
        out['omc'] = run['omc']
        print(m, 'ok' if run['ok'] else 'no', flush=True)
    p = HERE / 'omc_recheck.json'
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    print('wrote', p.name, out['omc'])


if __name__ == '__main__':
    main()
