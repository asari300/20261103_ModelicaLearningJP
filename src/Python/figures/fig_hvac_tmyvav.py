#!/usr/bin/env python3
"""HVAC deep dive, the weather reader and a small air handling system (L3-6, L3-7; S235): tables, figures and the numbers the pages must contain.

Standard library only; src/Python/hvac/tmyvav.py does the Python side.  The omc results are read from data/hvac-tmyvav-omc/
(written by src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py with omc 1.28.0-dev.beta.2, MSL 4.1.0, Buildings 12.1.2).
This module never calls omc.  The Buildings weather file of Denver is never read here (only the summary the refresh script stored).

    python3 src/Python/figures/fig_hvac_tmyvav.py --values   # print every value that build() returns
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nominal as nm  # noqa: E402
import tmyvav as tv  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-tmyvav'
CHAPTERS = (
    'book/deep-dive/hvac/l3-6-weather-reader.md',
    'book/deep-dive/hvac/l3-7-ahu-vav-assembly.md',
)
OMC = ROOT / 'data/hvac-tmyvav-omc'
DAY = 171           # 21 June (zero-based day 171, cloud factor 0.48), the sample day drawn
SAMPLE_DAYS = (79, 171, 354)


def read_csv(name):
    with (OMC / name).open(newline='') as f:
        return list(csv.DictReader(f))


def write_csv(path, columns, rows):
    with Path(path).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def f(x, n=2):
    return f'{x:.{n}f}'


def g(x, n=3):
    return f'{x:.{n}g}'


def sci(x):
    """2 significant digits in scientific form, 'e-07' written as 'e-7'."""
    return f'{x:.1e}'.replace('e-0', 'e-').replace('e+0', 'e+')


def stat(rows, key):
    return float(next(r['value'] for r in rows if r['key'] == key))


def l3_6(out, v):
    # 1. Denver (summaries stored by the refresh script)
    den = {r['quantity']: r for r in read_csv('den_year.csv')}
    t_mean = den['dry-bulb temperature mean']
    ghi, dni, dif = (den[k] for k in ('global horizontal irradiation of a year', 'direct normal irradiation of a year', 'diffuse horizontal irradiation of a year'))
    v['den_tmean'] = f(float(t_mean['omc']), 3)
    v['den_tmean_file'] = f(float(t_mean['file']), 3)
    v['den_tmax'] = f(float(den['dry-bulb temperature maximum (hourly grid)']['omc']), 1)
    v['den_tmin'] = f(float(den['dry-bulb temperature minimum (hourly grid)']['omc']), 1)
    v['den_ghi'] = f(float(ghi['omc']), 1)
    v['den_ghi_file'] = f(float(ghi['file']), 1)
    v['den_ghi_pct'] = f(100.0 * (float(ghi['omc']) - float(ghi['file'])) / float(ghi['file']), 3)
    v['den_dni'] = f(float(dni['omc']), 1)
    v['den_dni_file'] = f(float(dni['file']), 1)
    v['den_dif'] = f(float(dif['omc']), 1)
    v['den_dif_file'] = f(float(dif['file']), 1)
    run = next(r for r in read_csv('stats.csv') if r['run'].startswith('Denver year'))
    v['den_steps'] = f"{int(run['steps']):,}"
    v['den_fail'] = f"{int(run['error_test_failures']):,}"
    sky = {r['option']: r for r in read_csv('den_sky.csv')}
    s1, s2 = sky['TemperaturesAndSkyCover'], sky['HorizontalRadiation']
    v['sky1_mean'] = f(float(s1['mean_degC']), 2)
    v['sky2_mean'] = f(float(s2['mean_degC']), 2)
    v['sky1_min'] = f(float(s1['min_degC']), 1)
    v['sky1_max'] = f(float(s1['max_degC']), 1)
    v['sky_copy_diff'] = sci(float(s1['python_copy_max_diff_K']))
    v['sky_ir_noshift'] = sci(float(s2['python_ir_no_shift_max_diff_K']))
    v['sky_ir_shift'] = f(float(s2['python_ir_shift_1800_max_diff_K']), 1)
    wrap = {r['quantity']: float(r['value']) for r in read_csv('den_wrap.csv')}
    v['wrap_T'] = sci(next(x for k, x in wrap.items() if k.startswith('max |T')) or 1e-300)
    # 2. synthetic year
    st = read_csv('syn_stats.csv')
    for key, tag in (('reader', 'rd'), ('akiNo', 'an'), ('linSh', 'ls'), ('linNo', 'ln')):
        v[f'syn_{tag}_rms'] = f(stat(st, f'{key}_vs_truth_rms'), 1)
        v[f'syn_{tag}_max'] = f(stat(st, f'{key}_vs_truth_max'), 1)
    v['syn_neg_n'] = str(int(stat(st, 'akiSh_negative_points')))
    v['syn_neg_min'] = f(stat(st, 'akiSh_minimum'), 2)
    v['syn_neg_of'] = f"{int(next(r['n'] for r in st if r['key'] == 'akiSh_negative_points')):,}"
    v['py_alt'] = sci(stat(st, 'py_alt_py'))
    v['py_soltim'] = sci(stat(st, 'py_solTim_py'))
    v['py_linG'] = sci(stat(st, 'py_lin_G'))
    v['ref_alt'] = f(stat(st, 'ref_alt_bld_max_deg'), 2)
    v['ref_alt_dec'] = f(stat(st, 'ref_alt_ref_dec_max_deg'), 2)
    v['ref_alt_eot'] = f(stat(st, 'ref_alt_ref_eot_max_deg'), 2)
    v['reader_vs_max0'] = '0' if stat(st, 'py_reader_vs_max0') == 0 else sci(stat(st, 'py_reader_vs_max0'))
    syn_file = {r['quantity']: r['value'] for r in read_csv('syn_file.csv')}
    v['syn_bytes'] = f"{int(syn_file['bytes']):,}"
    v['syn_sha'] = syn_file['sha256'][:12]
    tail = read_csv('syn_tail.csv')
    v['tail_T_30'] = f(float(tail[2]['TDryBul_degC']), 2)
    v['tail_lin_30'] = f(float(tail[2]['linNo_T']), 3)
    v['tail_last'] = f(float(tail[0]['TDryBul_degC']), 2)
    short = read_csv('syn_short.csv')[0]
    v['short_end'] = str(int(float(short['last_time'])))
    v['short_fail_t'] = short['first_message'].split(':')[0].replace('t=', '').split('.')[0]
    # 3. samples of three days: the day drawn, with the truth
    sm = read_csv('syn_samples.csv')
    truth = tv.Truth()
    day = [r for r in sm if DAY * 86400 <= int(r['time']) < (DAY + 1) * 86400]
    hrs = [(int(r['time']) - DAY * 86400) / 3600.0 for r in day]
    tr = [truth.ghi(float(r['time'])) for r in day]
    rd = [float(r['HGloHor']) for r in day]
    un = [float(r['akiNo_G']) for r in day]

    def peak_hour(ys):
        return hrs[ys.index(max(ys))]
    v['peak_truth'] = f(peak_hour(tr), 2)
    v['peak_reader'] = f(peak_hour(rd), 2)
    v['peak_noshift'] = f(peak_hour(un), 2)
    v['peak_val'] = f(max(tr), 0)
    # a counter-example: where the shifted linear reading is closer to the truth than ReaderTMY3 (daylight points of the three sample days)
    n_day = better = 0
    for r in sm:
        truth_v = truth.ghi(float(r['time']))
        if truth_v > 0 or float(r['HGloHor']) > 0:
            n_day += 1
            better += abs(float(r['linSh_G']) - truth_v) < abs(float(r['HGloHor']) - truth_v)
    v['cex_lin_better'] = str(better)
    v['cex_lin_of'] = str(n_day)
    # figures
    series = [{'name': 'underlying model (truth)', 'x': hrs, 'y': tr}, {'name': 'ReaderTMY3 (30 min shift)', 'x': hrs, 'y': rd},
              {'name': 'same table without the shift', 'x': hrs, 'y': un}]
    svgplot.line_chart(out / 'reader_shift.svg', series,
                       title='Global horizontal irradiance on 21 June of the synthetic year (cloud factor 0.48), three readings of one hourly table',
                       desc='Irradiance in W per square metre against the clock hour of 21 June (a day with a constant cloud factor of 0.48, not a clear day) for the synthetic year. The underlying model peaks near hour 12; ReaderTMY3 follows it closely because it reads the hourly mean 30 minutes ahead; the same table read without the shift is late by about half an hour.',
                       x_label='clock hour of the day', y_label='global horizontal irradiance (W/m2)')
    rows_alt = []
    series = []
    for d in SAMPLE_DAYS:
        dd = [r for r in sm if d * 86400 <= int(r['time']) < (d + 1) * 86400]
        xs = [(int(r['time']) - d * 86400) / 3600.0 for r in dd]
        ys = [float(r['solAlt_deg']) - math.degrees(tv.ref_altitude(float(r['time']))) for r in dd]
        series.append({'name': f'day {d + 1}', 'x': xs, 'y': ys})
        rows_alt.append([d + 1, f(max(ys), 3), f(min(ys), 3)])
    svgplot.line_chart(out / 'altitude_diff.svg', series,
                       title='Solar altitude of ReaderTMY3 minus the reference position of L1-7',
                       desc='Difference in degrees against the clock hour for three days of the synthetic year (Tokyo latitude and longitude). The difference stays within about one degree and changes sign with the season.',
                       x_label='clock hour of the day', y_label='altitude difference (deg)')
    write_csv(out / 'altitude_diff.csv', ['day_of_year', 'max_deg', 'min_deg'], rows_alt)
    write_csv(out / 'reader_errors.csv', ['reading', 'rms_W_m2', 'max_W_m2'],
              [['ReaderTMY3 (ContinuousDerivative, shifted)', v['syn_rd_rms'], v['syn_rd_max']], ['linear, shifted', v['syn_ls_rms'], v['syn_ls_max']],
               ['ContinuousDerivative, no shift', v['syn_an_rms'], v['syn_an_max']], ['linear, no shift', v['syn_ln_rms'], v['syn_ln_max']]])


def python_vav():
    return tv.Vav()


def l3_7(out, v):
    vav = python_vav()
    # 1. the damper alone
    dm = read_csv('damper.csv')
    worst = 0.0
    for r in dm:
        y = float(r['y'])
        k = tv.damper_k(y, 0.3, 40.0)
        m = nm.bld_flow_dp(100.0, k, 0.3 * tv.DELTA_M)      # the omc model sets from_dp = true: the flow is a function of the pressure difference
        worst = max(worst, abs(m - float(r['m_flow'])))
    v['dam_maxdiff'] = sci(worst)
    v['dam_m_open'] = f(float(dm[0]['m_flow']), 4)
    v['dam_k_open'] = f(float(dm[0]['kDam']), 5)
    v['dam_k_open_py'] = f(tv.damper_k(1.0, 0.3, 40.0), 5)
    mid = next(r for r in dm if abs(float(r['y']) - 0.5) < 1e-9)
    v['dam_m_half'] = f(float(mid['m_flow']), 4)
    v['dam_ratio_half'] = f(float(mid['m_flow']) / float(dm[0]['m_flow']), 2)
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid_m = 0.5 * (lo + hi)
        if tv.resistance_dp(mid_m, tv.damper_k(0.5, 0.3, 40.0), 0.3) < 100.0:
            lo = mid_m
        else:
            hi = mid_m
    v['dam_m_half_m_form'] = f(0.5 * (lo + hi), 4)
    # 2. fixed speed, damper 2 closing
    sw = read_csv('sweep.csv')
    wd = {'m1': 0.0, 'm2': 0.0, 'mFan': 0.0, 'pNode': 0.0, 'dpFan': 0.0}
    xs, m1s, m2s, mfs = [], [], [], []
    for r in sw:
        y2 = 1.0 + (0.1 - 1.0) * float(r['time'])
        s = vav.solve_fixed_speed(1.0, y2)
        for k, key in (('m1', 'm1'), ('m2', 'm2'), ('mFan', 'm_fan'), ('pNode', 'p_node')):
            wd[k] = max(wd[k], abs(float(r[k]) - s[key]))
        wd['dpFan'] = max(wd['dpFan'], abs(-float(r['dpFan']) - s['dp_fan']))
        xs.append(y2)
        m1s.append(float(r['m1']))
        m2s.append(float(r['m2']))
        mfs.append(float(r['mFan']))
    v['sw_diff_m'] = sci(max(wd['m1'], wd['m2'], wd['mFan']))
    v['sw_diff_p'] = sci(max(wd['pNode'], wd['dpFan']))
    first, last = sw[0], sw[-1]
    v['sw_m1_open'] = f(float(first['m1']), 3)
    v['sw_m1_end'] = f(float(last['m1']), 3)
    v['sw_m1_pct'] = f(100.0 * (float(last['m1']) / float(first['m1']) - 1.0), 0)
    v['sw_m2_end'] = f(float(last['m2']), 5)
    v['sw_mfan_open'] = f(float(first['mFan']), 2)
    v['sw_mfan_end'] = f(float(last['mFan']), 3)
    v['sw_p_open'] = f(float(first['pNode']), 0)
    v['sw_p_end'] = f(float(last['pNode']), 1)
    v['sw_dpfan_end'] = f(-float(last['dpFan']), 1)
    v['sw_P_end'] = f(float(last['PFan']), 1)
    v['sw_P_open'] = f(float(first['PFan']), 1)
    # regularization: the same sweep end point with a pure square-root law
    pure = tv.Vav(delta_m=1e-6).solve_fixed_speed(1.0, 0.1)
    v['pure_m2_end'] = f(pure['m2'], 5)
    v['reg_m2_ratio'] = f(float(last['m2']) / pure['m2'], 2)
    # 3. held duct pressure
    pi = read_csv('pi.csv')
    wpi = 0.0
    wsp = 0.0
    maxdev = 0.0
    pi_t, pi_m1, pi_m2 = [], [], []
    for r in pi:
        t = float(r['time'])
        y2 = 1.0 + (0.1 - 1.0) * min(1.0, max(0.0, (t - 20.0) / 100.0))
        pi_t.append(t)
        pi_m1.append(float(r['m1']))
        pi_m2.append(float(r['m2']))
        maxdev = max(maxdev, abs(float(r['pNode']) - 100.0))
    s_end = vav.solve_held_pressure(1.0, 0.1, 100.0)
    rl = pi[-1]
    wpi = max(abs(float(rl['m1']) - s_end['m1']), abs(float(rl['m2']) - s_end['m2']))
    v['pi_end_m1'] = f(float(rl['m1']), 4)
    v['pi_end_m2'] = f(float(rl['m2']), 5)
    v['pi_end_speed'] = f(float(rl['ySpeed']), 4)
    v['pi_end_speed_py'] = f(s_end['speed'], 4)
    v['pi_end_diff'] = sci(wpi)
    v['pi_end_P'] = f(float(rl['PFan']), 1)
    v['pi_cube_W'] = f(float(rl['ySpeed']) ** 3 * float(first['PFan']), 1)
    v['pi_cube_pct'] = f(100.0 * (float(rl['PFan']) / (float(rl['ySpeed']) ** 3 * float(first['PFan'])) - 1.0), 1)
    v['pi_dev'] = f(maxdev, 2)
    v['pi_P_ratio'] = f(float(rl['PFan']) / float(last['PFan']), 2)
    v['pi_m1_max'] = f(max(pi_m1), 4)
    # 4. heat
    heat = read_csv('heat.csv')
    wh = 0.0
    for r in heat:
        m1, m2 = float(r['m1']), float(r['m2'])
        q1, q2 = (0.0, 0.0) if r['case'].startswith('no') else (2000.0, 1000.0)
        cp = float(r['cpRoom'])
        wh = max(wh, abs(float(r['T1']) - (286.15 + q1 / (m1 * cp))), abs(float(r['T2']) - (286.15 + q2 / (m2 * cp))))
    v['heat_diff'] = sci(wh)
    for i, tag in ((1, 'b'), (2, 'c')):
        r = heat[i]
        v[f'heat_{tag}_T1'] = f(float(r['T1']) - 273.15, 2)
        v[f'heat_{tag}_T2'] = f(float(r['T2']) - 273.15, 2)
        v[f'heat_{tag}_m1'] = f(float(r['m1']), 3)
        v[f'heat_{tag}_m2'] = f(float(r['m2']), 4)
    v['heat_cp'] = f(float(heat[0]['cpRoom']), 2)
    coil = heat[0]
    p_fan = float(coil['PFan'])
    m_tot = float(coil['m1']) + float(coil['m2'])
    cp = float(coil['cpSup'])
    t_in = 303.15 + p_fan / (m_tot * cp)
    q_py = m_tot * cp * (286.15 - t_in)
    v['coil_q'] = f(-float(coil['QCoil']), 0)
    v['coil_q_py'] = f(-q_py, 0)
    v['coil_q_nofan'] = f(m_tot * cp * (303.15 - 286.15), 0)
    v['coil_diff'] = sci(abs(float(coil['QCoil']) - q_py))
    v['coil_fan_pct'] = f(100.0 * (-float(coil['QCoil']) / (m_tot * cp * (303.15 - 286.15)) - 1.0), 1)
    v['fan_heat_K'] = f(t_in - 303.15, 2)
    v['dry_cp_pct'] = f(100.0 * (1.0 - 1006.0 / cp), 2)
    v['rho_ideal'] = f(101325.0 / (287.05 * 303.15), 3)
    v['rho_med'] = f(tv.RHO_AIR, 1)
    v['rho_omc'] = f(float(first['mFan']) / float(first['VFan']), 2)
    # 5. nominal mass flow of the dampers
    fd = read_csv('fdam.csv')
    wf = 0.0
    for r in fd:
        s = tv.Vav(f_dam=float(r['fDam'])).solve_fixed_speed(1.0, 1.0)
        wf = max(wf, abs(float(r['mFan']) - s['m_fan']), abs(float(r['pNode']) - s['p_node']) / 100.0)
    v['fdam_diff'] = sci(wf)
    for r, tag in zip(fd, ('half', 'one', 'two')):
        v[f'fdam_m_{tag}'] = f(float(r['mFan']), 3)
        v[f'fdam_p_{tag}'] = f(float(r['pNode']), 1)
    # 6. loops, the large example
    lp = read_csv('loops.csv')
    v['loop_m'] = f(float(lp[0]['m_flow']), 4)
    vr = {r['quantity']: r['value'] for r in read_csv('vavreheat.csv')}
    v['vr_warn'] = vr['warnings']
    v['vr_eq'] = f"{int(vr['equations (variables)']):,}"
    v['vr_trivial'] = f"{int(vr['trivial equations']):,}"
    v['vr_mb'] = f"{int(vr['peak resident memory (MB)']):,}"
    # fan curve points of the nominal pair
    xs_fan, ys_fan = tv.fan_curve_points(0.6, 230.0)
    v['fan_v1'] = f(xs_fan[1], 2)
    v['fan_dp0'] = f(ys_fan[0], 1)
    # counter-examples in the same Python formulas: the rise of branch 1 depends on the main duct, not on the fan speed; the set point can be out of reach
    rise = {}
    for dpm in (20.0, 400.0):
        w = tv.Vav()
        w.dp_main = dpm       # the fan curve stays the one of the nominal pair
        a, b = w.solve_fixed_speed(1.0, 1.0), w.solve_fixed_speed(1.0, 0.1)
        rise[dpm] = 100.0 * (b['m1'] / a['m1'] - 1.0)
    v['cex_rise_main20'] = f(rise[20.0], 0)
    v['cex_rise_main400'] = f(rise[400.0], 0)
    a6, b6 = vav.solve_fixed_speed(1.0, 1.0, 0.6), vav.solve_fixed_speed(1.0, 0.1, 0.6)
    v['cex_rise_speed06'] = f(100.0 * (b6['m1'] / a6['m1'] - 1.0), 1)
    v['cex_pset300_speed'] = f(vav.solve_held_pressure(1.0, 0.1, 300.0)['speed'], 2)
    # figures
    held = [vav.solve_held_pressure(1.0, y, 100.0) for y in xs]
    svgplot.line_chart(out / 'branch_split.svg',
                       [{'name': 'branch 1, fixed fan speed (omc)', 'x': xs, 'y': m1s}, {'name': 'branch 2, fixed fan speed (omc)', 'x': xs, 'y': m2s},
                        {'name': 'branch 1, duct pressure held (Python)', 'x': xs, 'y': [s['m1'] for s in held]},
                        {'name': 'branch 2, duct pressure held (Python)', 'x': xs, 'y': [s['m2'] for s in held]}],
                       title='Branch flows while damper 2 closes: fixed fan speed against a held duct pressure',
                       desc='Mass flow of the two branches in kg per second against the opening of damper 2 from 1 to 0.1, with damper 1 open. With the fan at a fixed speed the flow of branch 1 rises from 0.30 to about 0.41 kg/s. With the duct pressure held at 100 Pa it stays at 0.30.',
                       x_label='opening of damper 2', y_label='mass flow (kg/s)')
    svgplot.line_chart(out / 'pi_run.svg',
                       [{'name': 'branch 1', 'x': pi_t, 'y': pi_m1}, {'name': 'branch 2', 'x': pi_t, 'y': pi_m2},
                        {'name': 'fan speed signal x 0.3', 'x': pi_t, 'y': [0.3 * float(r['ySpeed']) for r in pi]}],
                       title='A PI controller holds the duct pressure while damper 2 closes (omc)',
                       desc='Mass flows of the two branches and the fan speed signal, scaled by 0.3, against time. Damper 2 closes between 20 s and 120 s. Branch 1 stays near 0.30 kg/s, branch 2 falls to almost zero, and the fan speed signal settles at 0.73.',
                       x_label='time (s)', y_label='mass flow (kg/s)')
    write_csv(out / 'sweep_check.csv', ['quantity', 'max_difference_python_vs_omc'],
              [['mass flows (kg/s)', v['sw_diff_m']], ['pressures (Pa)', v['sw_diff_p']], ['damper alone, mass flow (kg/s)', v['dam_maxdiff']]])


def build(out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    values = {}
    l3_6(out, values)
    l3_7(out, values)
    return values


CLAIM_KEYS = (
    'den_tmean', 'den_tmean_file', 'den_tmax', 'den_tmin', 'den_ghi', 'den_ghi_file', 'den_ghi_pct', 'den_dni', 'den_dni_file',
    'den_dif', 'den_dif_file', 'den_steps', 'den_fail', 'sky1_mean', 'sky2_mean', 'sky_copy_diff', 'sky_ir_shift', 'wrap_T',
    'syn_rd_rms', 'syn_rd_max', 'syn_an_rms', 'syn_an_max', 'syn_ls_rms', 'syn_ls_max', 'syn_ln_rms', 'syn_ln_max', 'syn_neg_n',
    'syn_neg_min', 'syn_neg_of', 'py_alt', 'py_soltim', 'ref_alt', 'ref_alt_dec', 'ref_alt_eot', 'reader_vs_max0', 'syn_bytes',
    'syn_sha', 'short_end', 'short_fail_t', 'peak_truth', 'peak_reader', 'peak_noshift', 'cex_lin_better', 'cex_lin_of',
    'dam_maxdiff', 'dam_m_open', 'dam_k_open', 'dam_k_open_py', 'dam_m_half', 'dam_ratio_half', 'dam_m_half_m_form', 'sw_diff_m',
    'sw_diff_p', 'sw_m1_open', 'sw_m1_end', 'sw_m1_pct', 'sw_m2_end', 'sw_mfan_open', 'sw_mfan_end', 'sw_p_open', 'sw_p_end',
    'sw_dpfan_end', 'sw_P_end', 'sw_P_open', 'pi_end_m1', 'pi_end_speed', 'pi_end_speed_py', 'pi_end_diff', 'pi_end_P', 'pi_dev',
    'pi_P_ratio', 'pi_m1_max', 'heat_diff', 'heat_b_T1', 'heat_b_T2', 'heat_b_m1', 'heat_b_m2', 'heat_c_T2', 'heat_c_m2',
    'heat_cp', 'coil_q', 'coil_q_py', 'coil_q_nofan', 'coil_diff', 'coil_fan_pct', 'fan_heat_K', 'dry_cp_pct', 'rho_ideal',
    'rho_med', 'rho_omc', 'fdam_m_half', 'fdam_p_half', 'fdam_m_one', 'fdam_p_one', 'fdam_m_two', 'fdam_p_two', 'loop_m',
    'vr_warn', 'vr_eq', 'vr_trivial', 'vr_mb', 'fan_dp0', 'cex_rise_main20', 'cex_rise_main400', 'cex_rise_speed06',
    'cex_pset300_speed',
)
SIGNED_KEYS = ()


def CLAIMS(values):
    return [values[k] for k in CLAIM_KEYS] + ['+' + values[k] for k in SIGNED_KEYS]


if __name__ == '__main__':
    if '--values' in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            for key, val in build(tmp).items():
                print(key, val)
    else:
        svgplot.main(build, TOPIC)
