#!/usr/bin/env python3
"""Records of the independent audit of the fifth batch of the hvac deep dive (S234, tag h5): L1-9, L2-17, L2-18, L3-12.

Standard library and src/Python/hvac/ only.  No omc, no network.  `python3 build_h5_records.py` writes the CSV files of this folder (about 1 minute); the test
tests/test_hvac_bodies_h5.py reads them and recomputes the cheap ones itself.  law_check.csv and sources_check.csv are written by hand from the responses fetched on
2026-12-25 (see provenance.json and check_law_excerpt.py) and are not rebuilt here.
"""
import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import comfort as K  # noqa: E402
import heatpump as hp  # noqa: E402
import loads as L  # noqa: E402

T0 = L.T0
T_SUMMER = L.summer_outdoor()


def write_csv(name, header, rows):
    with (HERE / name).open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


# ---- L1-9: does the mass always lower the peak, and why not ------------------------------------------------------------------

def peak_s(az, f, c, ua, t=None, **kw):
    return max(L.room_day(T_SUMMER if t is None else t, L.T_COOL, azimuth=float(az), c_mass=c, ua_mass=ua, f_sol=f, **kw)['load_s'])


def scan(azimuths):
    n_all, rows = 0, []
    for az in azimuths:
        for f in (0.0, 0.3, 0.7, 1.0):
            for cm in (1e6, 3e6, 6e6, 12e6, 24e6):
                for um in (240.0, 480.0, 960.0):
                    n_all += 1
                    a = peak_s(az, f, 0.0, L.UA_MASS)
                    b = peak_s(az, f, cm, um)
                    if b > a + 1e-9:
                        rows.append((az, f, cm, um, b / a))
    return n_all, rows


def mass_rows():
    out = {}
    for name, azs in (('grid -180..180 (25 azimuths, -180 and 180 are the same direction)', range(-180, 181, 15)), ('grid -165..180 (24 distinct azimuths)', range(-165, 181, 15))):
        n_all, rows = scan(azs)
        out[name] = (n_all, rows)
    return out


def decompose(rows):
    """For each case where the mass raises the peak: does it still raise it without the internal gains, without the window sun, with a constant outdoor temperature?"""
    flat = [29.0] * 24
    res = []
    for az, f, cm, um, ratio in rows:
        kw0 = {'people': 0, 'light_equip': 0.0}
        no_int = peak_s(az, f, cm, um, **kw0) > peak_s(az, f, 0.0, L.UA_MASS, **kw0) + 1e-9
        no_sun = peak_s(az, f, cm, um, area=0.0) > peak_s(az, f, 0.0, L.UA_MASS, area=0.0) + 1e-9
        const_t = peak_s(az, f, cm, um, t=flat) > peak_s(az, f, 0.0, L.UA_MASS, t=flat) + 1e-9
        res.append((az, f, cm, um, ratio, int(no_int), int(no_sun), int(const_t)))
    return res


def first_day_sum_gap():
    """W h of radiant gain left in the mass node on the first day when the mass starts at theta = 0 (the periodic state returns all of it within the day)."""
    r = L.room_day(T_SUMMER, L.T_COOL)
    c, ua = L.C_MASS, L.UA_MASS
    a = math.exp(-3600.0 / (c / ua))
    th, got = 0.0, 0.0
    for k in range(24):
        ss = r['rad'][k] / ua
        te = ss + (th - ss) * a
        got += r['rad'][k] - c * (te - th) / 3600.0
        th = te
    return sum(r['rad']), got, c * th / 3600.0


# ---- L2-17 ------------------------------------------------------------------------------------------------------------------------

def shortage_rows():
    rows = []
    for seed in (1, 2, 3):
        loads, temps = L.annual_cooling(seed)
        td = L.exceed_temp(temps, 0.01)
        cap = L.design_day_peak(td)
        n_ge = sum(1 for x in temps if x >= td)
        n_ge_occ = sum(1 for i, x in enumerate(temps) if x >= td and L.OCC[i % 24])
        short = [i for i, x in enumerate(loads) if x > cap and L.OCC[i % 24]]
        inside = [i for i in short if temps[i] >= td]
        gaps = [td - temps[i] for i in short if temps[i] < td]
        rows.append((seed, td, cap, n_ge, n_ge_occ, len(short), len(inside), len(short) - len(inside), min(gaps) if gaps else 0.0, max(gaps) if gaps else 0.0))
    return rows


def day_mean_rows():
    loads, temps = L.annual_cooling(1)
    td = L.exceed_temp(temps, 0.01)
    rows = []
    for dm in (2.0, 4.0, 6.0):
        cap = max(L.room_day(L.summer_outdoor(td, td - dm), L.T_COOL, x_out=None)['load_s'])
        rows.append((dm, td, cap, L.shortage_hours(loads, cap)[0]))
    return rows


def capacity_rows():
    cl = hp.climate('cold-dry')
    td = L.below_temp([T - T0 for T, _ in cl], 0.01)
    tw = min(60.0, max(30.0, 45.0 - td))
    vsw = hp.sized_vsw(hp.ETA, 1.0)

    def cap(toa, w):
        return hp.duty(hp.heating_point(hp.c2k(toa), hp.c2k(w)), vsw)['Q_h'] / 1000.0
    rated = cap(7.0, 35.0)
    return [('rating point (7 degC, 35 degC water)', 7.0, 35.0, 1.0), ('design outdoor temperature only', td, 35.0, cap(td, 35.0) / rated),
            ('design outdoor temperature and the water of the heating curve', td, tw, cap(td, tw) / rated), ('water of the heating curve only', 7.0, tw, cap(7.0, tw) / rated)]


# ---- L2-18 ------------------------------------------------------------------------------------------------------------------------

def view_mc(px, py, pz, width, n):
    """Share of the directions (Fibonacci sphere) that hit the window; independent of the closed form of comfort.py."""
    lx, ly, lz = K.LX, K.LY, K.LZ
    xa, xb = (lx - width) / 2.0, (lx + width) / 2.0
    ga = math.pi * (3.0 - math.sqrt(5.0))
    n_win = 0
    for i in range(n):
        z = 1.0 - 2.0 * (i + 0.5) / n
        r = math.sqrt(1.0 - z * z)
        dx, dy, dz = r * math.cos(ga * i), r * math.sin(ga * i), z
        cands = []
        if dy < 0:
            cands.append(((0.0 - py) / dy, 'y0'))
        if dy > 0:
            cands.append(((ly - py) / dy, 'yL'))
        if dx < 0:
            cands.append(((0.0 - px) / dx, 'x0'))
        if dx > 0:
            cands.append(((lx - px) / dx, 'xL'))
        if dz < 0:
            cands.append(((0.0 - pz) / dz, 'z0'))
        if dz > 0:
            cands.append(((lz - pz) / dz, 'zL'))
        t, w = min(cands)
        if w == 'y0' and xa <= px + t * dx <= xb and K.SILL <= pz + t * dz <= K.HEAD:
            n_win += 1
    return n_win / n


def view_rows(n=200000):
    return [(d, K.view_factors(4.0, d)['window'], view_mc(4.0, d, K.PERSON_Z, 4.0, n), n) for d in (0.5, 1.0, 2.0, 3.0, 4.0)]


if __name__ == '__main__':
    scans = mass_rows()
    summary, case_rows = [], []
    for name, (n_all, rows) in scans.items():
        worst = max(r[4] for r in rows)
        summary.append((name, len(rows), n_all, worst))
    write_csv('scan_summary.csv', ('grid', 'cases_where_mass_raises_the_peak', 'cases', 'largest_ratio'), summary)
    unique_rows = scans['grid -165..180 (24 distinct azimuths)'][1]
    write_csv('scan_mass.csv', ('azimuth_deg', 'f_solar_radiant', 'c_mass_j_per_k', 'ua_mass_w_per_k', 'ratio_peak_with_mass_to_without', 'still_raises_without_internal_gains', 'still_raises_without_window_sun',
                                'still_raises_with_constant_outdoor_temperature'), decompose(unique_rows))
    sh = shortage_rows()
    write_csv('shortage_hours.csv', ('seed', 'design_degc', 'capacity_w', 'hours_at_or_above', 'occupied_hours_at_or_above', 'shortage_hours', 'shortage_inside', 'shortage_outside', 'gap_min_k', 'gap_max_k'), sh)
    write_csv('design_day_mean.csv', ('mean_below_max_k', 'design_degc_seed1', 'capacity_w', 'shortage_hours_seed1'), day_mean_rows())
    write_csv('capacity_split.csv', ('case', 'outdoor_degc', 'water_degc', 'capacity_over_rated'), capacity_rows())
    write_csv('viewfactor_mc.csv', ('distance_m', 'closed_form', 'direction_sampling', 'directions'), view_rows())
    total, got, left = first_day_sum_gap()
    write_csv('first_day_mass.csv', ('radiant_gain_wh', 'returned_first_day_wh', 'left_in_mass_wh'), [(total, got, left)])
    print('built')
