#!/usr/bin/env python3
"""S265 audit: probes on the local omc (1.28.0-dev.beta.2) for the claims that the records do not cover.  Writes omc_probes.json.

Every probe is guarded (idle CPU, no other omc: refresh_language_arrays.guard).  The probes with models in probes/ are run through
omc_run.run_language_model with a `share` that points at the probes folder; the band-less thermostat (NoBand) is built with buildModel and its executable is
run by this script with a time limit (Popen in its own session, killed by process group after the limit; the output file is capped by RLIMIT_FSIZE).
Only the processes that this script started are ever stopped.  Run with TMPDIR set to a folder inside the worktree.

Sections (argv[1], default all): start | reinit | solver | events | noband
"""
import json
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
sys.path.insert(0, str(HERE))
import language_events as EV  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402
import indep_numbers as IN  # noqa: E402

PROBES = '../../../data/language-events-audit-2026-12/probes'      # relative to src/Modelica/language-experiments
OUT = HERE / 'omc_probes.json'


def scrub(s):
    return re.sub(r"\[/(?:var|opt|usr)/[^\]\n]*?:writable\]", "[<OMC-SRC>:writable]", s)


def run(share, model, stop, tol, n, method='dassl', mods='', flags='-lv=LOG_STATS'):
    R.guard(f'{model}{mods} {method}')
    r = O.run_language_model(share, model, mods=mods, stop_time=stop, tolerance=tol, intervals=n, method=method, flags=flags)
    res = r['result']
    out = {'ok': r['ok'], 'check_text': r['check_text'], 'diag': scrub(r['diag']), 'stages': {k: scrub(v) for k, v in r['stages'].items()}, 'has_result': res is not None,
           'stats': EV.parse_stats(r['sim_messages']), 'sim_messages': scrub(r['sim_messages'])[:3000], 'omc': r['omc']}
    if res:
        out['rows'] = len(res['time'])
        out['last_time'] = res['time'][-1]
        out['last_row'] = {k: v[-1] for k, v in res.items()}
        out['max_row'] = {k: max(v) for k, v in res.items()}
        out['series'] = {k: v for k, v in res.items() if k in ('time', 'T', 'onTime', 'heater', 'x', 'n', 'nOn', 'nSwitch')}
    return out


def start_probes(out):
    for model, mods in (('ThermoStartMismatch', ''), ('ThermoStartMismatchOn', ''), ('IfEdge', 'lowStart=true'), ('IfEdge', 'lowStart=false')):
        r = run(PROBES, model, 20000, 1e-10, 200, mods=mods)
        r.pop('series', None)
        out[f'start:{model}({mods})'] = r
    r = run(PROBES, 'ThermoCountFixed', 20000, 1e-10, 200)
    r['series_nOn_last'] = r.pop('series', {}).get('nOn', [None])[-1]
    out['start:ThermoCountFixed'] = r
    for model in ('ThermoNoInit', 'ThermoIfPre', 'ThermoStartOn'):
        r = run('events', model, 20000, 1e-10, 200)
        r.pop('series', None)
        out[f'start:{model}'] = r


def reinit_probes(out):
    for model in ('ReinitTwoWhens', 'ReinitElsewhen'):
        r = run(PROBES, model, 5, 1e-8, 50)
        out[f'reinit:{model}'] = r


def exact_step(t):
    return IN.duhamel(t, IN.step_force(6000.0), [6000.0], 8)


def solver_probes(out):
    """StepTime and Ramp models with a loose tolerance and with fixed-step methods.  Error = max |T - exact| over all rows, exact from indep_numbers (Duhamel / piecewise)."""
    cfgs = [('dassl', 1e-10, 'N'), ('dassl', 1e-6, 'N'), ('dassl', 1e-3, 'N'), ('dassl', 1e-1, 'N'),
            ('euler', 1e-10, 'N'), ('euler', 1e-10, 'odd'), ('rungekutta', 1e-10, 'N'), ('rungekutta', 1e-10, 'odd')]
    for model, stop, base_n in (('StepTimeIf', 12000, 120), ('StepTimeNoEvent', 12000, 120), ('StepTimeSmooth', 12000, 120), ('RampIf', 20000, 200), ('RampNoEvent', 20000, 200), ('RampSmooth0', 20000, 200)):
        for method, tol, kind in cfgs:
            n = base_n if kind == 'N' else (83 if stop == 12000 else 131)         # 'odd': the output grid (= the fixed step) does not put a grid point on 6000 s
            r = run('events', model, stop, tol, n, method=method)
            s = r.pop('series', None)
            if s:
                if model.startswith('StepTimeSmooth'):
                    sm = IN.smooth_force(6000.0, 100.0)
                    exact = [IN.duhamel(t, sm, [5900.0, 6100.0], 8) for t in s['time']]
                elif model.startswith('StepTime'):
                    exact = [exact_step(t) for t in s['time']]
                else:
                    exact = [IN.ramp_T(t) for t in s['time']]
                r['max_err_all_rows'] = max(abs(v - x) for v, x in zip(s['T'], exact))
                r['T_last_err'] = s['T'][-1] - exact[-1]
            out[f'solver:{model}:{method}:tol={tol:g}:n={n}'] = r


def events_probes(out):
    for model, mods in (('ThermoWhen', ''), ('StepTimeIf', ''), ('RampIf', ''), ('RampSmooth0', '')):
        r = run('events', model, 20000 if not model.startswith('StepTime') else 12000, 1e-10, 200 if not model.startswith('StepTime') else 120, mods=mods, flags='-lv=LOG_STATS,LOG_EVENTS')
        r.pop('series', None)
        r['sim_messages'] = r['sim_messages'][:3000]
        out[f'events:{model}'] = r


def limited(cmd, cwd, seconds, outfile, max_bytes):
    """Run `cmd` in its own session with a time limit; kill the group (only ours) at the limit.  Returns (returncode or None when killed, elapsed seconds)."""
    def limits():
        resource.setrlimit(resource.RLIMIT_FSIZE, (max_bytes, max_bytes))
    t0 = time.time()
    with open(outfile, 'wb') as f:
        p = subprocess.Popen(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=limits)
        try:
            rc = p.wait(timeout=seconds)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)       # our own session only (pgid == pid)
            p.wait()
            rc = None
    return rc, round(time.time() - t0, 1)


def noband_probes(out):
    omc = O.omc_path()
    R.guard('NoBand build')
    tmp = tempfile.mkdtemp(prefix='noband_')
    try:
        mos = Path(tmp) / 'b.mos'
        mos.write_text(f'loadFile("{HERE / "probes/NoBand.mo"}");\ngetErrorString();\nbuildModel(NoBand, startTime=0, stopTime=3000, numberOfIntervals=30, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="nb");\ngetErrorString();\n', encoding='utf-8')
        done = subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=300)
        exe = Path(tmp) / 'nb'
        out['noband:build'] = {'stdout_tail': scrub(O.scrub(done.stdout, ((tmp, '<TMP>'),)))[-600:], 'exe': exe.is_file()}
        if not exe.is_file():
            return
        for stop in (1, 10, 100, 1000, 3000):
            R.guard(f'NoBand run {stop}')
            log = Path(tmp) / f'log_{stop}.txt'
            rc, secs = limited(['./nb', '-lv=LOG_STATS', f'-override=stopTime={stop},numberOfIntervals=30'], tmp, 60, log, 20 * 1024 * 1024)
            text = log.read_text(errors='replace') if log.is_file() else ''
            out[f'noband:stop={stop}'] = {'returncode': rc, 'killed_at_limit': rc is None, 'seconds': secs, 'log_bytes': log.stat().st_size if log.is_file() else 0,
                                          'stats': EV.parse_stats(text), 'log_tail': O.scrub(text, ((tmp, '<TMP>'),))[-800:]}
            out['omc'] = O.omc_version()
            OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            if rc is None:
                break
        # what the first events look like (1 s)
        R.guard('NoBand events')
        log = Path(tmp) / 'log_events.txt'
        rc, secs = limited(['./nb', '-lv=LOG_EVENTS', '-override=stopTime=1,numberOfIntervals=10'], tmp, 30, log, 5 * 1024 * 1024)
        text = log.read_text(errors='replace') if log.is_file() else ''
        out['noband:events_1s'] = {'returncode': rc, 'seconds': secs, 'log_bytes': len(text), 'event_lines': text.count('event'), 'log_head': O.scrub(text, ((tmp, '<TMP>'),))[:2500]}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    out = json.loads(OUT.read_text(encoding='utf-8')) if OUT.is_file() else {}
    for name, fn in (('start', start_probes), ('reinit', reinit_probes), ('solver', solver_probes), ('events', events_probes), ('noband', noband_probes)):
        if which in ('all', name):
            fn(out)
            out['omc'] = O.omc_version()
            OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            print('done', name, flush=True)


if __name__ == '__main__':
    main()
