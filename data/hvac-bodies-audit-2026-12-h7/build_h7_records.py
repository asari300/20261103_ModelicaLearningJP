#!/usr/bin/env python3
"""S239 (hvac seventh pages audit, symbol h7): the recomputations behind the audit of L3-6 (weather file) and L3-7 (AHU and VAV).
Standard library and src/Python/hvac/ only; no omc, no network.  The Denver part reads the Buildings 12.1.2 file of the local OpenModelica library
(never copied; only sums are written) and is skipped when that file is absent.

Usage (repository root): python3 data/hvac-bodies-audit-2026-12-h7/build_h7_records.py     writes the CSV files next to this script.
tests/test_hvac_bodies_h7.py imports the functions and recomputes the values (the CSV files are the record the audit report cites).
"""
import csv
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import psychro as ps  # noqa: E402
import tmyvav as tv  # noqa: E402

DENVER = Path.home() / '.openmodelica/libraries/Buildings 12.1.2/Resources/weatherdata/USA_CO_Denver.Intl.AP.725650_TMY3.mos'
SLOTS = 52560       # 10 minute slots of a 365 day year
_BASE = {}


def write_csv(name, columns, rows):
    with (HERE / name).open('w', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


# --- L3-6: the cloud factor of the synthetic year -----------------------------------------------------------------------------------------

def cloud_rows():
    """The synthetic year of L1-8 multiplies a clear-sky model by one cloudiness factor per day (0.15 ... 1, constant within the day)."""
    clouds = tv.Truth().clouds
    return [['day_171_zero_based_is_21_June', tv.clock_to_ymdh(171 * 86400.0)[:2] == (6, 21)],
            ['cloud_factor_day_171', round(clouds[171], 4)],
            ['cloud_factor_day_79', round(clouds[79], 4)], ['cloud_factor_day_354', round(clouds[354], 4)],
            ['days_with_factor_1', sum(1 for c in clouds if c == 1.0)], ['days', len(clouds)],
            ['smallest_factor', round(min(clouds), 4)]]


# --- L3-6: how much the shift matters when the irradiance varies inside the hour -----------------------------------------------------------

def _lin(vals, u):
    k = min(max(int(u // 3600.0), 0), len(vals) - 2)
    w = (u - 3600.0 * k) / 3600.0
    return vals[k] * (1 - w) + vals[k + 1] * w


def _rms(v):
    return math.sqrt(sum(x * x for x in v) / len(v))


def _base():
    if not _BASE:
        truth = tv.Truth()
        _BASE['g'] = [truth.ghi(600.0 * j) for j in range(SLOTS)]
    return _BASE['g']


def fluct_run(block, seed):
    """Linear readings of an hourly table, with and without the 30 minute shift, against the instantaneous 10 minute values.
    block = 0: the smooth model; block = n: a factor drawn from 0.4 ... 1 and held for n ten-minute slots multiplies it (the table is the hourly mean of that).
    Returns (rms shifted, rms unshifted)."""
    base = _base()
    if block:
        rnd = random.Random(seed)
        fac = [0.4 + 0.6 * rnd.random() for _ in range(SLOTS // block + 2)]
        tr = [base[j] * fac[j // block] for j in range(SLOTS)]
    else:
        tr = list(base)
    tr.append(tr[-1])
    tab = [0.0] * 8761
    for k in range(1, 8760):
        tab[k] = (0.5 * tr[6 * (k - 1)] + sum(tr[6 * (k - 1) + 1: 6 * k]) + 0.5 * tr[6 * k]) / 6.0
    tab[0] = tab[1]
    n = 8759 * 6 + 1
    return (_rms([_lin(tab, 600.0 * j + 1800.0) - tr[j] for j in range(n)]), _rms([_lin(tab, 600.0 * j) - tr[j] for j in range(n)]))


def fluct_rows(seeds=range(1, 11)):
    rows = []
    for block, label in ((0, 'smooth'), (1, '10 min'), (3, '30 min')):
        for seed in ((0,) if block == 0 else seeds):
            a, b = fluct_run(block, seed)
            rows.append([label, seed, round(a, 3), round(b, 3), round(b / a, 3)])
    return rows


# --- L3-7: the coil of the page takes out sensible heat only ---------------------------------------------------------------------------------

def dehumid_rows():
    """Air of the model (30 degC, mass fraction of water 0.01, 0.6 kg/s of moist air) cooled to 13 degC: dew point and the latent heat of a coil that reaches saturation."""
    x = ps.x_from_X(0.01)
    r = ps.cool_dehumidify(303.15, x, 286.15, 1.0)
    m_da = 0.6 * (1 - 0.01)
    return [['humidity_ratio_kg_per_kg_DA', round(x, 6)], ['dew_point_degC', round(ps.t_dew(x) - 273.15, 2)],
            ['relative_humidity_at_30_degC', round(ps.phi_from_x(303.15, x), 3)], ['saturation_ratio_at_13_degC', round(ps.x_sat(286.15), 6)],
            ['sensible_W', round(m_da * r['q_s'], 0)], ['latent_W', round(m_da * r['q_l'], 0)], ['condensate_kg_per_s', round(m_da * r['w'], 5)],
            ['latent_over_sensible', round(r['q_l'] / r['q_s'], 3)]]


# --- L3-7: the power of the fan against the speed cube --------------------------------------------------------------------------------------------

def read_omc(name):
    with (ROOT / 'data/hvac-tmyvav-omc' / name).open(newline='') as f:
        return list(csv.DictReader(f))


def power_rows():
    """Operating points of the page from the stored omc runs: open, closed at speed 1, closed with the PI (speed 0.7323), hydraulic and electric power."""
    sw, pi = read_omc('sweep.csv'), read_omc('pi.csv')
    pts = (('both dampers open, speed 1', sw[0], 1.0), ('damper 2 at 0.1, speed 1', sw[-1], 1.0), ('damper 2 at 0.1, PI holds 100 Pa', pi[-1], float(pi[-1]['ySpeed'])))
    rows = []
    for lab, r, speed in pts:
        hyd = float(r['VFan']) * -float(r['dpFan'])
        rows.append([lab, round(speed, 5), round(float(r['VFan']), 5), round(-float(r['dpFan']), 3), round(hyd, 3), round(float(r['PFan']), 3), round(hyd / float(r['PFan']), 4)])
    return rows


def denver_rows():
    """Sums over the Denver table (Wh/m2 per row = W/m2 mean over the hour, summed to kWh/m2), and the integral of the Akima reading shifted by 1800 s
    with and without the clip at 0 (what ReaderTMY3 does), from a Python Akima spline.  Not run when the library file is absent."""
    if not DENVER.is_file():
        return None
    rows = []
    for line in DENVER.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#') and not line.startswith('double'):
            rows.append([float(x) for x in line.split('\t') if x.strip()])
    H = 3600.0

    def derivs(y):
        n = len(y)
        ext = [0.0] * (n + 3)
        for i in range(n - 1):
            ext[i + 2] = (y[i + 1] - y[i]) / H
        ext[1] = 2 * ext[2] - ext[3]
        ext[0] = 2 * ext[1] - ext[2]
        ext[n + 1] = 2 * ext[n] - ext[n - 1]
        ext[n + 2] = 2 * ext[n + 1] - ext[n]
        out = []
        for i in range(n):
            m2, m1, p0, p1 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            w1, w2 = abs(p1 - p0), abs(m1 - m2)
            out.append((m1 + p0) / 2 if w1 + w2 < 1e-12 else (w1 * m1 + w2 * p0) / (w1 + w2))
        return out

    def integral(col, shift, clip, step=60.0, span=31536000.0):
        y = [r[col - 1] for r in rows]
        d = derivs(y)
        n = len(y)
        total = 0.0
        t = step / 2
        while t < span:
            u = t + shift
            k = min(int(u // H), n - 2)
            s = (u - H * k) / H
            v = ((2 * s ** 3 - 3 * s ** 2 + 1) * y[k] + (s ** 3 - 2 * s ** 2 + s) * H * d[k] + (-2 * s ** 3 + 3 * s ** 2) * y[k + 1] + (s ** 3 - s ** 2) * H * d[k + 1])
            total += (max(0.0, v) if clip else v) * step
            t += step
        return total

    out = [['row_0_equals_row_1_in_columns_2_to_30', all(rows[0][j] == rows[1][j] for j in range(1, 30))],
           ['rows', len(rows)]]
    for name, col in (('global', 9), ('direct', 10), ('diffuse', 11)):
        out.append([f'{name}_table_sum_kWh_m2', round(sum(r[col - 1] for r in rows) / 1000.0, 3)])
        out.append([f'{name}_akima_integral_kWh_m2', round(integral(col, 1800.0, False) / 3.6e6, 3)])
        out.append([f'{name}_akima_clipped_integral_kWh_m2', round(integral(col, 1800.0, True) / 3.6e6, 3)])
    out.append(['temperature_table_mean_degC', round(sum(r[1] for r in rows) / len(rows), 5)])
    out.append(['temperature_akima_mean_no_shift_degC', round(integral(2, 0.0, False) / 31536000.0, 5)])
    return out


def main():
    write_csv('cloud_days.csv', ['quantity', 'value'], cloud_rows())
    write_csv('shift_with_fluctuation.csv', ['fluctuation_held_for', 'seed', 'rms_shifted_W_m2', 'rms_unshifted_W_m2', 'ratio_unshifted_over_shifted'], fluct_rows())
    write_csv('dehumidification.csv', ['quantity', 'value'], dehumid_rows())
    write_csv('fan_power_points.csv', ['point', 'speed', 'V_m3_s', 'dp_Pa', 'hydraulic_W', 'electric_W', 'hydraulic_over_electric'], power_rows())
    den = denver_rows()
    if den is not None:
        write_csv('denver_checks.csv', ['quantity', 'value'], den)
    print('written', HERE)


if __name__ == '__main__':
    main()
