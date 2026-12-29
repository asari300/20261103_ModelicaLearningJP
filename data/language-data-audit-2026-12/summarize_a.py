#!/usr/bin/env python3
"""S290 audit: read what omc_probes_a.py left in a work folder, measure it with indep_data.py, and write omc_probes_a.json (the numbers the audit test reads).

usage: summarize_a.py <work folder>.  Standard library only.  Everything is measured over ALL the rows of a result (the last time is a double row).
"""
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import indep_data as I  # noqa: E402
import omc_probes_a as A  # noqa: E402

JUMP = [(0, 10, 0), (1, 4, 0), (1, 4, 600), (3, 8, 600), (3, 8, 0), (5, 6, 0)]
# key -> (rows of the table, smoothness, extrapolation, shift) for the runs that have an exact solution
EXACT = {
    'linear': (I.TABLE, 'linear', 'last2', 0.0), 'noevents': (I.TABLE, 'linear', 'last2', 0.0), 'file_txt': (I.TABLE, 'linear', 'last2', 0.0), 'file_csv': (I.TABLE, 'linear', 'last2', 0.0),
    'constant': (I.TABLE, 'constant', 'last2', 0.0), 'hold': (I.TABLE, 'linear', 'hold', 0.0), 'last2': (I.TABLE, 'linear', 'last2', 0.0),
    'periodic': (I.TABLE, 'linear', 'periodic', 0.0), 'shift': (I.TABLE, 'linear', 'last2', 7200.0), 'jump': (JUMP, 'linear', 'last2', 0.0),
    'x_cs_hold': (I.TABLE, 'constant', 'hold', 0.0), 'x_cs_last2': (I.TABLE, 'constant', 'last2', 0.0), 'x_cs_per': (I.TABLE, 'constant', 'periodic', 0.0),
    'x_lin_none': (I.TABLE, 'linear', 'last2', 0.0),
}


def sections(log):
    out, cur = {}, None
    for line in log.splitlines():
        m = re.match(r'@@CASE (\S+) (.*)', line)
        if m:
            cur = out.setdefault(m.group(1), {'check': [m.group(2)], 'sim': []})
            mode = 'check'
            continue
        if cur is None:
            continue
        if line.startswith('@@CHECKERR'):
            mode = 'ce'
        elif line.startswith('@@MESSAGES'):
            mode = 'sim'
        elif line.startswith('@@END'):
            mode = 'after'
        elif line.startswith('@@SIM '):
            cur['result'] = line.split(' ', 2)[2].strip()
        elif mode == 'check':
            cur['check'].append(line)
        elif mode == 'sim':
            cur['sim'].append(line)
    return out


def numbers(sec):
    sim, chk = '\n'.join(sec['sim']), '\n'.join(sec['check'])
    g = lambda pat, s=sim: (int(re.search(pat, s).group(1)) if re.search(pat, s) else None)   # noqa: E731
    return {'equations': g(r'with (\d+) equation\(s\) and variable', chk) or g(r'has (\d+) equation', chk),
            'state_events': g(r'(\d+) state events'), 'time_events': g(r'(\d+) time events'), 'steps': g(r'(\d+) steps taken'),
            'error_test_failures': g(r'(\d+) error test failures'), 'finished': 'The simulation finished successfully' in sim}


def measure_table(key, work, sec):
    res = work / f'{key}_res.csv'      # omc leaves the file of a run that stopped on an assertion (the record's resultFile is then empty)
    d = numbers(sec)
    first = next((i for i, l in enumerate(sec['sim']) if 'LOG_ASSERT' in l), None)
    # the sentence of an assertion goes on in the lines that start with the `|` markers: join them, without the markers
    d['message'] = '' if first is None else re.sub(r'\s+', ' ', ' '.join(re.sub(r'^[|\s]+', '', l) for l in sec['sim'][first:] if l.strip()))[:1500]
    d['message'] = re.sub(r'/home/[^/\s]+/', '~/', d['message'])      # the home folder of the machine is not written into the record
    if not res.exists():
        d['has_result'] = False
        return d
    c = I.read_csv_result(res)
    t = c['time']
    if not t:
        d['has_result'] = False
        return d
    d.update(has_result=True, rows=len(t), last_time=t[-1], repeated_times=sum(1 for i in range(len(t) - 1) if t[i] == t[i + 1]), T_last=c['T'][-1], Tout_last=c['Tout'][-1], Q_last=c['Q'][-1])
    if key in EXACT:
        rows, smooth, extra, shift = EXACT[key]
        segs = I.u_segments(rows, t[-1], smooth, extra, shift)
        d['max_T_error'] = max(abs(a - b) for a, b in zip(I.room_at(segs, t), c['T']))
        # Tout, Q against the table, a row at a jump may be either side
        errs = {}
        for name, col in (('Tout', 1), ('Q', 2)):
            e = 0.0
            for tt, y in zip(t, c[name]):
                e = max(e, min(abs(y - I.tab_eval(rows, col, tt, smooth, extra, shift, side=s)) for s in ('left', 'right')))
            errs[name] = e
        d['max_Tout_error'], d['max_Q_error'] = errs['Tout'], errs['Q']
    return d


def main(work):
    work = Path(work)
    log = (work / 'a.log').read_text(encoding='utf-8')
    ver = log.splitlines()[0]
    secs = sections(log)
    out = {'omc': ver, 'cases': {}}
    for key, (model, mods, stop, n, fmt) in A.cases().items():
        sec = secs[key]
        if model == 'TableRoom':
            out['cases'][key] = measure_table(key, work, sec)
        elif model == 'TableByHand':
            d = measure_table(key, work, sec)
            c = I.read_csv_result(work / f'{key}_res.csv')
            segs = I.u_segments(I.TABLE, 28800, 'linear', 'hold')
            d['max_T_error'] = max(abs(a - b) for a, b in zip(I.room_at(segs, c['time']), c['T']))
            out['cases'][key] = d
    # the two results of L1-7
    files = {}
    for name, stem in (('ResultRoom', 'res'), ('ThermoWhen', 'thermo')):
        c = I.read_csv_result(work / f'{stem}_csv_res.csv')
        mat = I.mat_variables(work / f'{stem}_mat_res.mat')
        diffs = {k: max(abs(a - b) for a, b in zip(c[k], mat[k]['values'])) for k in c}
        rel = {k: max(abs(a - b) / max(1.0, abs(a)) for a, b in zip(c[k], mat[k]['values'])) for k in c}
        t = c['time']
        raw = (work / f'{stem}_csv_res.csv').read_text(encoding='utf-8')
        digits = max(len(re.sub(r'[^0-9]', '', f.split('e')[0].lstrip('-')).lstrip('0')) for line in raw.splitlines()[1:] for f in line.split(','))
        files[name] = {'csv_bytes': len(raw.encode()), 'mat_bytes': (work / f'{stem}_mat_res.mat').stat().st_size, 'rows': len(t), 'csv_columns': len(c), 'mat_variables': len(mat),
                       'mat_only': [k for k in mat if k not in c], 'max_abs_diff': max(diffs.values()), 'worst_abs_column': max(diffs, key=diffs.get),
                       'max_rel_diff': max(rel.values()), 'worst_rel_column': max(rel, key=rel.get), 'repeated_times': sum(1 for i in range(len(t) - 1) if t[i] == t[i + 1]),
                       'max_significant_digits_in_csv': digits, 'csv_columns_names': list(c),
                       'mat_sha256': hashlib.sha256((work / f'{stem}_mat_res.mat').read_bytes()).hexdigest()}
    out['files'] = files
    for name, stem in (('csv', 'resfilt_csv'), ('mat', 'resfilt_mat')):
        p = work / (f'{stem}_res.csv' if name == 'csv' else f'{stem}_res.mat')
        out.setdefault('filter', {})[name] = list(I.read_csv_result(p)) if name == 'csv' else list(I.mat_variables(p))
    # smooth against linear at common times
    lin, sm = I.read_csv_result(work / 'linear_res.csv'), I.read_csv_result(work / 'smooth_res.csv')
    common = sorted(set(lin['time']) & set(sm['time']))
    li = {t: i for i, t in reversed(list(enumerate(lin['time'])))}
    si = {t: i for i, t in reversed(list(enumerate(sm['time'])))}
    out['smooth_vs_linear'] = {'common_times': len(common),
                               'max_T_difference': max(abs(lin['T'][li[t]] - sm['T'][si[t]]) for t in common),
                               'max_Tout_difference': max(abs(lin['Tout'][li[t]] - sm['Tout'][si[t]]) for t in common),
                               'node_values_Tout': [sm['Tout'][si[3600.0 * k]] for k in range(6)]}
    json.dump(out, open(HERE / 'omc_probes_a.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('written', len(out['cases']), 'cases')


if __name__ == '__main__':
    main(sys.argv[1])
