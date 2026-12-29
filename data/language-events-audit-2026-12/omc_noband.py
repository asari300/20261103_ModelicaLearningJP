#!/usr/bin/env python3
"""S265 audit, second look at the thermostat without a band (probes/NoBand.mo): what happens to the time when the events do not stop.

The first probe (omc_probes.py noband) was cut by the file-size limit (the result file grows by one row per event).  Here the executable is run with -noEventEmit
(no event rows in the result file), with -lv=LOG_EVENTS written to a log that is capped at 200 MB, and with a time limit of 30 s.  A run that is still going at the limit is
killed by process group (only the process started here).  The log is read for the times of the events: how many events, and which times.
Writes omc_noband.json.  Run with TMPDIR inside the worktree.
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
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402


def limited(cmd, cwd, seconds, outfile, max_bytes):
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


def event_times(path):
    n, first, last, uniq = 0, None, None, set()
    with open(path, errors='replace') as f:
        for line in f:
            m = re.search(r'(?:state|time) event at time=([0-9.eE+-]+)', line)
            if m:
                n += 1
                t = m.group(1)
                first = first or t
                last = t
                if len(uniq) < 1000:
                    uniq.add(t)
    return {'events_in_log': n, 'first_event_time': first, 'last_event_time': last, 'distinct_event_times_up_to_1000': len(uniq)}


def main():
    omc = O.omc_path()
    R.guard('NoBand build')
    tmp = tempfile.mkdtemp(prefix='noband2_')
    out = {'omc': O.omc_version()}
    try:
        mos = Path(tmp) / 'b.mos'
        mos.write_text(f'loadFile("{HERE / "probes/NoBand.mo"}");\ngetErrorString();\nbuildModel(NoBand, startTime=0, stopTime=3000, numberOfIntervals=30, tolerance=1e-10, method="dassl", outputFormat="csv", fileNamePrefix="nb");\ngetErrorString();\n', encoding='utf-8')
        subprocess.run([omc, str(mos)], cwd=tmp, capture_output=True, text=True, timeout=300)
        exe = Path(tmp) / 'nb'
        for name, args, seconds in (('stop2000_noEventEmit', ['-noEventEmit', '-lv=LOG_STATS', '-override=stopTime=2000'], 30),
                                    ('stop3000_noEventEmit', ['-noEventEmit', '-lv=LOG_STATS'], 30),
                                    ('stop3000_events_noEventEmit', ['-noEventEmit', '-lv=LOG_EVENTS'], 20)):
            R.guard('NoBand ' + name)
            log = Path(tmp) / f'{name}.txt'
            rc, secs = limited(['./nb', *args], tmp, seconds, log, 200 * 1024 * 1024)
            text = log.read_text(errors='replace')[:100000] if log.stat().st_size < 3_000_000 else log.read_text(errors='replace')[:2000]
            out[name] = {'args': args, 'returncode': rc, 'killed_at_limit': rc is None, 'limit_s': seconds, 'seconds': secs, 'log_bytes': log.stat().st_size, **event_times(log),
                         'log_head_chars': O.scrub(text[:1500], ((tmp, '<TMP>'),)), 'result_file_bytes': (Path(tmp) / 'nb_res.csv').stat().st_size if (Path(tmp) / 'nb_res.csv').is_file() else None}
            if (Path(tmp) / 'nb_res.csv').is_file():
                (Path(tmp) / 'nb_res.csv').unlink()
            log.unlink()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (HERE / 'omc_noband.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('wrote omc_noband.json')


if __name__ == '__main__':
    main()
