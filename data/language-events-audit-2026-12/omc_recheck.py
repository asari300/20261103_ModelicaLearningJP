#!/usr/bin/env python3
"""S265 audit: run the 18 models of the `events` share again on the local omc (1.28.0-dev.beta.2) with run_language_model, with -lv=LOG_STATS, and keep what the audit reads:
the stages (load / wrap / check / sim) in which a diagnostic comes out, the counts of checkModel, the columns, the statistics line, and every row of the states
(time, T, onTime, E, ...) of the models whose numbers the pages quote.

Writes data/language-events-audit-2026-12/omc_recheck.json.  Run it with TMPDIR set to a folder inside the worktree, when the CPU is idle and no other omc runs.
The absolute paths of the machine are not written (the diagnostics are already scrubbed to <REPO>, <MSL>, <TMP>).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'src/marimo'))
sys.path.insert(0, str(ROOT / 'src/Python/language'))
import _dd_language as dd  # noqa: E402
import language_events as EV  # noqa: E402
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
import refresh_language_arrays as R  # noqa: E402  guard(): waits for an idle CPU and for no other omc

RUNS = [('ThermoWhen', ''), ('ThermoWhen', 'Tlow=4,Thigh=5'), ('ThermoWhen', 'Tlow=4.4,Thigh=4.6'), ('ThermoWhen', 'Tlow=4.45,Thigh=4.55'), ('ThermoIfPre', ''), ('ThermoCount', ''),
        ('ThermoReinit', ''), ('ThermoNoInit', ''), ('ThermoStartOn', ''), ('BrokenTwoWhens', ''), ('BrokenDerInWhen', ''), ('BrokenNoEventWhen', ''), ('BrokenLoop', ''),
        ('RampIf', ''), ('RampMinMax', ''), ('RampNoEvent', ''), ('RampSmooth0', ''), ('RampSmoothStep', ''), ('StepTimeIf', ''), ('StepTimeNoEvent', ''), ('StepTimeSmooth', ''),
        ('StepTimeSmooth', 'h=25'), ('StepTimeSmooth', 'h=50'), ('StepTimeSmooth', 'h=200'), ('StepTimeSmooth', 'h=400')]


def scrub(s):
    return re.sub(r"\[/(?:var|opt|usr)/[^\]\n]*?:writable\]", "[<OMC-SRC>:writable]", s)


def main():
    out = {'runs': {}}
    for model, mods in RUNS:
        R.guard(model + mods)
        run = dd.run_language_model('events', model, mods=mods, flags='-lv=LOG_STATS')
        res = run['result']
        key = model + (f'({mods})' if mods else '')
        entry = {'ok': run['ok'], 'check': run['check'], 'check_text': run['check_text'], 'stages': {k: scrub(v) for k, v in run['stages'].items()},
                 'stats': EV.parse_stats(run['sim_messages']), 'sim_messages': scrub(run['sim_messages'])[:2500], 'has_result': res is not None, 'columns': list(res) if res else None}
        if res:
            entry['rows'] = len(res['time'])
            entry['last_row'] = {k: v[-1] for k, v in res.items()}
            entry['series'] = {k: v for k, v in res.items() if k in ('time', 'T', 'onTime', 'E', 'nReset', 'nOn', 'nSwitch', 'heater', 'P', 'x')}
        out['runs'][key] = entry
        out['omc'] = run['omc']
    p = Path(__file__).with_name('omc_recheck.json')
    p.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    print('wrote', p.name, out['omc'], round(p.stat().st_size / 1024), 'KB')


if __name__ == '__main__':
    main()
