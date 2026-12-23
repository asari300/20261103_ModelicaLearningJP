#!/usr/bin/env python3
"""Causes of open items of the deep dives that a recomputation, a local omc run or a source reading settled (S178).

Computed here (standard library only, no omc, no network, no Rumoca): horizon_cut.csv and horizon_tolerance.csv (L1-9), stall_study.csv (L1-12),
nm_clip.csv (L2-6), phase_info.csv (L2-10), velimplicit_dt.csv (L3-4).
Copied from data/open-causes-2026-12/, which src/Modelica/open-causes-2026-12/refresh_open_causes_2026_12.py wrote with the local omc 1.27.2:
euler_steps.csv (L3-1) and provenance.json.
The pages quote these tables; CLAIMS lists the strings that must be in them.
"""
import csv
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for sub in ('src/Python/optimization', 'src/Python/solvers'):
    sys.path.insert(0, str(ROOT / sub))
import open_causes_opt as oo  # noqa: E402
import open_causes_solvers as osv  # noqa: E402

TOPIC = 'open-causes-2026-12'
SOURCE = ROOT / 'data' / TOPIC
CHAPTERS = ('book/deep-dive/optimization/l1-9-multistep-mpc.md', 'book/deep-dive/optimization/l1-12-stop-scale-start.md', 'book/deep-dive/optimization/l2-6-gp-bo.md',
            'book/deep-dive/optimization/l2-10-experiment-design.md', 'book/deep-dive/solvers/l3-1-openmodelica-solvers.md', 'book/deep-dive/solvers/l3-4-rumoca-solvers.md')


def read_csv(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def g(x, digits=6):
    return f'{x:.{digits}g}'


def build(out):
    out = Path(out)
    if out != SOURCE:
        for name in ('euler_steps.csv', 'provenance.json'):
            shutil.copyfile(SOURCE / name, out / name)
    hz = oo.horizon_rows()
    write_csv(out / 'horizon_cut.csv', ('horizon_end', 'n', 'deviation_kh', 'sq_deviation_k2h', 'energy_kwh', 'j_first_72', 'j_last_24'),
              [(r['horizon_end'], r['n'], g(r['deviation_kh']), g(r['sq_deviation_k2h']), g(r['energy_kwh']), g(r['j_first_72']), g(r['j_last_24'])) for r in hz])
    tol = oo.tolerance_rows()
    write_csv(out / 'horizon_tolerance.csv', ('tol', 'n', 'deviation_kh', 'evals_per_solve'), [(g(r['tol']), r['n'], g(r['deviation_kh']), g(r['evals_per_solve'])) for r in tol])
    st = oo.stall_study()
    rows = [(f'scale {r["scale"]:g}', r['iterations'], r['stopped'], g(r['last_gradient'])) for r in st['runs']]
    rows += [('raw gradient at the stall point (s = 1)', '', '', g(st['raw_gradient'])), ('Newton step (largest component)', '', '', g(st['newton_step'])),
             ('gradient after the Newton step (s = 1)', '', '', g(st['gradient_after_newton'])), ('f at the stall point', '', '', g(st['f'])),
             ('f(x + Newton step) - f(x) in floating point', '', '', g(st['f_change_float'])), ('decrease that the step should give', '', '', g(st['f_change_predicted'])),
             ('spacing of floating point numbers at f', '', '', g(st['ulp_f'])), ('Armijo step accepted at the stall point (s = 10000)', '', '', g(st['armijo_step'])),
             ('x unchanged by that step', '', '', str(st['armijo_x_unchanged'])), ('stall point equals the reference minimum of startstop.reference', '', '', str(st['same_as_reference'])),
             ('scale above which 1e-6 cannot be reached', '', '', g(st['cutoff_scale'], 4))]
    write_csv(out / 'stall_study.csv', ('item', 'iterations', 'stopped', 'value'), rows)
    nm = oo.nm_clip_rows()
    write_csv(out / 'nm_clip.csv', ('seed', 'edge', 'best_minus_floor', 'outside', 'repeats', 'evaluations'),
              [(r['seed'], r['edge'], g(r['best_minus_floor'], 5), r['outside'], r['repeats'], r['evaluations']) for r in nm])
    ph = oo.phase_rows()
    write_csv(out / 'phase_info.csv', ('hours', 'f_gg', 'f_cc', 'cool_share_gg', 'cool_share_cc', 'corr', 'sd_g_percent'),
              [(r['hours'], g(r['f_gg'], 5), g(r['f_cc'], 5), g(r['cool_share_gg'], 4), g(r['cool_share_cc'], 4), g(r['corr'], 4), g(r['sd_g_percent'], 4)) for r in ph])
    vd = osv.velimplicit_dt_rows()
    write_csv(out / 'velimplicit_dt.csv', ('dt', 'rows', 'max_error', 'time_of_max_error'), [(g(r['dt']), r['rows'], g(r['max_error'], 4), g(r['time_of_max_error'])) for r in vd])
    (out / 'README.md').write_text('\n'.join([
        '# data/open-causes-2026-12', '',
        'Causes of open items ("cause not isolated") of the deep dives, settled by a recomputation, a local omc run or a source reading (S178).', '',
        '- omc: OpenModelica 1.27.2, MSL 4.1.0, run on 2026-12-23 on the local machine (not CI). `python3 src/Modelica/open-causes-2026-12/refresh_open_causes_2026_12.py` writes euler_steps.csv; build and result files live in a temporary folder.',
        '- euler_steps.csv (L3-1): RoomControl with `-s=euler` and `-s=rungekutta`, 50 / 500 / 5000 intervals. `main_loop_calls` counts the "call solver from" lines of LOG_SOLVER; '
        '`predicted_steps` is the sum over the state events of the calls made until the event, plus the calls (the statistics add the running total again at every event, '
        'perform_simulation.c.inc `saveIntegratorStats`); it equals `reported_steps` in all six runs.',
        '- horizon_cut.csv, horizon_tolerance.csv (L1-9): N-step MPC with the forecast repeated every 24 h past midnight (repeat) and with the horizon cut at midnight (cut); '
        'the cost of the first 72 steps and the last 24 steps; N = 16 with the inner tolerance 1e-5 and 1e-9.',
        '- stall_study.csv (L1-12): BFGS with the absolute gradient tolerance 1e-6 on s times the sum of squares; the stall point, the Newton step, the change of f in floating point.',
        '- nm_clip.csv (L2-6): Nelder-Mead on the room problem, 16 seeds, first edge of the simplex pointing out (+0.25) and in (-0.25); evaluations outside the unit square and repeated points.',
        '- phase_info.csv (L2-10): information of ln G and ln C in a 3000 W pulse of 1 to 6 hours, the share from the cool down, the correlation, the standard deviation of G.',
        '- velimplicit_dt.csv (L3-4): backward Euler with the fixed step 1e-3 s on Stiff2, the largest error at the output times of --dt 0.1, 0.01, 0.001. Rumoca is not run; the step is the default of rumoca-solver-velimplicit.',
        '- Python code: src/Python/optimization/open_causes_opt.py, src/Python/solvers/open_causes_solvers.py; this module imports no omc.', ''
    ]), encoding='utf-8')
    return {'hz': hz, 'tol': tol, 'st': st, 'nm': nm, 'ph': ph, 'vd': vd, 'euler': read_csv(out / 'euler_steps.csv')}


def CLAIMS(values):
    """Strings that the pages quote from the tables above."""
    hz = {(r['horizon_end'], r['n']): r for r in values['hz']}
    st, ph, vd = values['st'], {r['hours']: r for r in values['ph']}, values['vd']
    nm = {(r['seed'], r['edge']): r for r in values['nm']}
    out = [f'{hz[("cut", 8)]["deviation_kh"]:.2f}', f'{values["tol"][1]["deviation_kh"]:.3f}', f'{st["raw_gradient"] * 1e9:.1f}e-9',
           f'約 {st["cutoff_scale"]:.0f} 未満', f'{st["f_change_predicted"] * 1e20:.1f}e-20', f'{vd[0]["max_error"]:.3g}']
    out += [f'{ph[h]["f_gg"]:.0f}' for h in (4, 5, 6)] + [f'{ph[h]["corr"]:.2f}' for h in (4, 5, 6)]
    out += [f'{(1 - ph[3]["cool_share_cc"]) * 100:.0f} %', f'{ph[3]["cool_share_gg"] * 100:.0f} %']
    out += [f'{nm[(143, "out")]["repeats"]}・{nm[(150, "out")]["repeats"]} 回', f'{nm[(143, "in")]["best_minus_floor"]:.2f}・{nm[(150, "in")]["best_minus_floor"]:.2f}']
    e = {(r['method'], r['intervals']): r for r in values['euler']}
    out += [f'{e[("euler", "500")]["main_loop_calls"]} 回', f'{e[("euler", "500")]["reported_steps"]}']
    return out


if __name__ == '__main__':
    import svgplot
    svgplot.main(build, TOPIC)
