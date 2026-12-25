#!/usr/bin/env python3
"""HVAC deep dive, sun and weather (S222): L1-7 solar position, L1-8 weather data, L2-14 window solar gain.

Standard library only; src/Python/hvac/solar.py does the physics (and imports psychro of L1-1 and envelope of L1-6 only for the dew point and the window U).
No omc.  The USNO values in data/hvac-solar-ref/usno_celnav.csv are public values fetched once (see its README); this module only READS them.
build() writes data/hvac-solar/ (CSV, SVG, a 3-day sample in the EPW field order, README.md) and returns the table rows that the pages contain verbatim.
Every weather number is SYNTHETIC (seeded, assumed model), none comes from a measurement or from a third-party file.

    python3 src/Python/figures/fig_hvac_solar.py --rows      # print the table rows of the pages
"""
import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import envelope as ev  # noqa: E402
import solar as S  # noqa: E402
import svgplot  # noqa: E402

TOPIC = 'hvac-solar'
REF = ROOT / 'data' / 'hvac-solar-ref' / 'usno_celnav.csv'
CHAPTERS = ('book/deep-dive/hvac/l1-7-solar-position.md', 'book/deep-dive/hvac/l1-8-weather-data.md', 'book/deep-dive/hvac/l2-14-window-solar-gain.md')

LAT, LON, TZ = 35.68, 139.77, 9.0          # the latitude and longitude of Tokyo; the weather below is synthetic, not Tokyo's
YEAR = 2026
DATES = (('spring', 3, 20), ('summer', 6, 21), ('autumn', 9, 23), ('winter', 12, 21))
SURFACES = (('south wall', 90, 0), ('east wall', 90, -90), ('west wall', 90, 90), ('north wall', 90, 180), ('horizontal', 0, 0), ('tilt 35 south', 35, 0))
MONTH_DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
ALBEDO = 0.2
G_ROOM, SETPOINT = 500.0, 21.0
WIN_AREA, WIN_H, OVERHANG, GAP = 6.0, 1.5, 0.6, 0.1


def g(x, digits=4):
    return f'{x:.{digits}g}'


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


# --- L1-7 -------------------------------------------------------------------------------------------------------

def usno_check():
    rows = list(csv.DictReader(REF.open(encoding='utf-8')))
    out = []
    for r in rows:
        h, m, s = (int(x) for x in r['time_ut1'].split(':'))
        ut = h + m / 60 + s / 3600
        dec, eot = S.almanac(S.julian_day(int(r['year']), int(r['month']), int(r['day']), ut))
        lat, lon = float(r['lat_deg']), float(r['lon_deg_east'])
        om = S.wrap180(15 * (ut - 12) + lon + eot / 4)
        alt, az = S.altitude_azimuth(lat, dec, om)
        out.append({'n': len(out), 'd_dec': dec - float(r['dec_deg']), 'd_alt': alt - float(r['hc_geocentric_altitude_deg']),
                    'd_az': S.wrap180((180 + az) % 360 - float(r['zn_azimuth_from_north_deg'])), 'alt': alt})
    return {'rows': out, 'max_dec': max(abs(r['d_dec']) for r in out), 'max_alt': max(abs(r['d_alt']) for r in out),
            'max_az': max(abs(r['d_az']) for r in out), 'n': len(out), 'min_alt': min(r['alt'] for r in out)}


def simple_vs_reference():
    """Max differences of the simple formulas against the reference over the 365 days (UT noon), and the resulting altitude and azimuth
    differences at Tokyo (15th of each month, every full hour of the clock from 6 to 18, sun above 5 deg)."""
    dd = {'cos': 0.0, 'ecc': 0.0}
    ee = {'two': 0.0, 'alt': 0.0}
    for mo in range(1, 13):
        for d in range(1, MONTH_DAYS[mo - 1] + 1):
            jd = S.julian_day(YEAR, mo, d, 12.0)
            dec, eot = S.almanac(jd)
            n = S.ordinal_day(mo, d) - 1 + 0.5
            dd['cos'] = max(dd['cos'], abs(S.decl_cosine(n) - dec))
            dd['ecc'] = max(dd['ecc'], abs(S.decl_eccentric(n) - dec))
            ee['two'] = max(ee['two'], abs(S.eot_two_sines(jd) - eot))
            ee['alt'] = max(ee['alt'], abs(S.eot_alternative(S.ordinal_day(mo, d)) - eot))
    combo = {'cos+alt': (S.decl_cosine, S.eot_alternative, 'ord'), 'ecc+two': (S.decl_eccentric, S.eot_two_sines, 'jd')}
    ang = {k: {'alt': 0.0, 'az': 0.0} for k in combo}
    for mo in range(1, 13):
        d = 15
        for hr in range(6, 19):
            ref = S.sun_at(LAT, LON, TZ, YEAR, mo, d, float(hr))
            if ref['alt'] < 5.0:
                continue
            jd = S.julian_day(YEAR, mo, d, hr - TZ)
            n = S.ordinal_day(mo, d) - 1 + (hr - TZ) / 24.0
            for k, (fd, fe, kind) in combo.items():
                dec = fd(n)
                eot = fe(S.ordinal_day(mo, d)) if kind == 'ord' else fe(jd)
                om = S.hour_angle(float(hr), LON, TZ, eot)
                alt, az = S.altitude_azimuth(LAT, dec, om)
                ang[k]['alt'] = max(ang[k]['alt'], abs(alt - ref['alt']))
                ang[k]['az'] = max(ang[k]['az'], abs(S.wrap180(az - ref['az'])))
    days = [(S.ordinal_day(mo, d) - 1 + 0.5, S.almanac(S.julian_day(YEAR, mo, d, 12.0))[0]) for mo in range(1, 13) for d in range(1, MONTH_DAYS[mo - 1] + 1)]
    shifts = [(round(0.05 * i, 2), max(abs(S.decl_eccentric(n, 0.05 * i) - dec) for n, dec in days)) for i in range(-40, 61)]
    best = min(shifts, key=lambda s: s[1])
    return {'dec': dd, 'eot': ee, 'ang': ang, 'shift': best}


def sun_path():
    rows = []
    for name, mo, d in DATES:
        dec, eot = S.day_dec_eot(YEAR, mo, d, LON)
        ws = S.sunset_hour_angle(LAT, dec)
        noon = 12.0 - (LON - 15 * TZ) / 15.0 - eot / 60.0
        sun_rise = S.sun_vector(LAT, dec, -ws)
        rise_az_north = (180.0 + math.atan2(sun_rise[1], sun_rise[0]) / S.D2R) % 360.0
        rows.append({'name': name, 'dec': dec, 'eot': eot, 'len': S.day_length(LAT, dec), 'noon': noon, 'alt_noon': 90.0 - abs(LAT - dec),
                     'rise': noon - ws / 15.0, 'rise_az': rise_az_north})
    return rows


def surface_rows():
    out = []
    for sname, tilt, az in SURFACES:
        row = {'name': sname}
        for dname, mo, d in DATES:
            dec, _ = S.day_dec_eot(YEAR, mo, d, LON)
            c = S.cos_incidence(S.sun_vector(LAT, dec, 0.0), tilt, az)
            row[dname] = (c, S.sunlit_hours(LAT, dec, tilt, az), S.daily_integral(LAT, dec, tilt, az, lambda a: 1000.0))
        out.append(row)
    return out



def lat_scan():
    """Daily beam on a vertical south wall at the two solstices, geometry only (constant normal irradiance 1000 W/m2) and with the synthetic extinction."""
    dec_s, _ = S.day_dec_eot(YEAR, 6, 21, LON)
    dec_w, _ = S.day_dec_eot(YEAR, 12, 21, LON)
    const = lambda a: 1000.0  # noqa: E731

    def pair(lat, tilt, az, beam):
        return S.daily_integral(lat, dec_s, tilt, az, beam, 2.0), S.daily_integral(lat, dec_w, tilt, az, beam, 2.0)

    def crossing(tilt, az, beam):
        lo, hi = 30.0, 66.0                  # winter > summer at lo, summer > winter at hi for the south wall
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            s, w = pair(mid, tilt, az, beam)
            lo, hi = (mid, hi) if w > s else (lo, mid)
        return 0.5 * (lo + hi)
    def all_sky(lat, dec):
        """Daily beam + sky + ground on the vertical south wall under the synthetic clear sky (Wh/m2, 2-minute steps)."""
        ws = S.sunset_hour_angle(lat, dec)
        tot, w = 0.0, -ws + 0.25
        while w < ws:
            sun = S.sun_vector(lat, dec, w)
            alt = math.asin(max(-1.0, min(1.0, sun[2]))) / S.D2R
            dni, dhi = S.sky(alt, 1.0)
            tot += sum(S.plane_components(dni, dhi, alt, S.cos_incidence(sun, 90, 0), 90, ALBEDO))
            w += 0.5
        return tot * 2.0 / 60.0

    lo, hi = 30.0, 66.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if all_sky(mid, dec_w) > all_sky(mid, dec_s) else (lo, mid)
    cross_all = 0.5 * (lo + hi)
    table = []
    for lat in (0, 10, 20, 26.2, 30, 35.68, 40, 45, 50, 55, 60, 64):
        sg, wg = pair(lat, 90, 0, const)
        ss, ws = pair(lat, 90, 0, S.dni_clear)
        table.append({'lat': lat, 'geo_s': sg, 'geo_w': wg, 'syn_s': ss, 'syn_w': ws})
    others = {}
    for name, tilt, az in (('east wall', 90, -90), ('west wall', 90, 90), ('horizontal', 0, 0)):
        sw = [(lat, pair(lat, tilt, az, const)) for lat in range(5, 66, 5)]
        others[name] = all(s > w for _, (s, w) in sw)
    return {'table': table, 'cross_geo': crossing(90, 0, const), 'cross_syn': crossing(90, 0, S.dni_clear), 'cross_all': cross_all, 'others_summer_larger': others,
            'curve': [(lat, *pair(lat, 90, 0, S.dni_clear), *pair(lat, 90, 0, const)) for lat in range(0, 71, 2)]}


def components():
    """Beam, sky and ground components on four surfaces at solar noon with ASSUMED DNI 800 and DHI 100 W/m2, albedo 0.2."""
    rows = []
    for dname, mo, d in (DATES[1], DATES[3]):
        dec, _ = S.day_dec_eot(YEAR, mo, d, LON)
        sun = S.sun_vector(LAT, dec, 0.0)
        alt = math.asin(sun[2]) / S.D2R
        for sname, tilt, az in SURFACES[:5]:
            b, s, gr = S.plane_components(800.0, 100.0, alt, S.cos_incidence(sun, tilt, az), tilt, ALBEDO)
            rows.append({'date': dname, 'name': sname, 'alt': alt, 'beam': b, 'sky': s, 'ground': gr, 'total': b + s + gr})
    return rows


PLACES = (('Tokyo', 35.68, 139.77), ('Nemuro', 43.33, 145.58), ('Nagasaki', 32.75, 129.87))


def time_mistakes():
    rows = []
    for pname, lat, lon in PLACES:
        for dname, mo, d in (DATES[1], DATES[3]):
            dec, eot = S.day_dec_eot(YEAR, mo, d, lon)
            noon = 12.0 - (lon - 15 * TZ) / 15.0 - eot / 60.0
            right = S.altitude_azimuth(lat, dec, S.hour_angle(12.0, lon, TZ, eot))[0]
            wrong = S.altitude_azimuth(lat, dec, 0.0)[0]            # the clock read as solar time
            no_lon = S.altitude_azimuth(lat, dec, S.hour_angle(12.0, 15 * TZ, TZ, eot))[0]    # longitude correction forgotten, E kept
            om_r = S.hour_angle(15.0, lon, TZ, eot)
            cw_r = S.cos_incidence(S.sun_vector(lat, dec, om_r), 90, 90)
            cw_w = S.cos_incidence(S.sun_vector(lat, dec, 45.0), 90, 90)
            rows.append({'place': pname, 'date': dname, 'noon': noon, 'right': right, 'wrong': wrong, 'no_lon': no_lon, 'cw_right': cw_r, 'cw_wrong': cw_w, 'omega15': om_r})
    return rows


# --- L1-8 -------------------------------------------------------------------------------------------------------

def plane_hour(r, dec, eot, tilt, az, mode):
    """Irradiance (W/m2) on a plane for an hourly record that holds the mean of the hour ENDING at its stamp; the sun position is taken at the
    middle of that hour ('mid'), at the stamp ('stamp') or at the start ('start')."""
    t = {'mid': r['hour'] - 0.5, 'stamp': float(r['hour']), 'start': r['hour'] - 1.0}[mode]
    om = S.hour_angle(t, LON, TZ, eot)
    sun = S.sun_vector(LAT, dec, om)
    alt = math.asin(max(-1.0, min(1.0, sun[2]))) / S.D2R
    if alt <= 0.0:
        return 0.0
    b, s, gr = S.plane_components(r['dni'], r['dhi'], alt, S.cos_incidence(sun, tilt, az), tilt, ALBEDO)
    return b + s + gr


def truth_hour(r, dec, eot, tilt, az, cloud, step_min=6):
    """The same plane irradiance averaged over the hour with the model itself at step_min steps (what the hourly record is a mean of)."""
    n = int(60 / step_min)
    tot = 0.0
    for i in range(n):
        t = r['hour'] - 1 + (i + 0.5) / n
        om = S.hour_angle(t, LON, TZ, eot)
        sun = S.sun_vector(LAT, dec, om)
        alt = math.asin(max(-1.0, min(1.0, sun[2]))) / S.D2R
        if alt <= 0.0:
            continue
        dni, dhi = S.sky(alt, cloud)
        b, s, gr = S.plane_components(dni, dhi, alt, S.cos_incidence(sun, tilt, az), tilt, ALBEDO)
        tot += b + s + gr
    return tot / n


def internal_gain_kw(hour_end):
    """Chapter 36: 1.0 kW from 8 to 18 h, 0.3 kW otherwise (hour = the clock hour the step starts in)."""
    return 1.0 if 8 <= hour_end - 1 < 18 else 0.3


def weather_study(year_rows):
    """Annual and daily numbers of the synthetic year: temperature, irradiance, time-convention error, heating demand of the chapter-36 room."""
    days = {}
    for r in year_rows:
        days.setdefault((r['month'], r['day']), []).append(r)
    day_par = {k: S.day_dec_eot(YEAR, k[0], k[1], LON) for k in days}
    tot = {name: {'truth': 0.0, 'mid': 0.0, 'stamp': 0.0, 'start': 0.0} for name, _, _ in SURFACES[:5]}
    clear_days = 0
    for k, rs in days.items():
        cl = rs[0]['cloud']
        clear_days += cl == 1.0
        dec, eot = day_par[k]
        for sname, tilt, az in SURFACES[:5]:
            for r in rs:
                tot[sname]['truth'] += truth_hour(r, dec, eot, tilt, az, cl)
                for mode in ('mid', 'stamp', 'start'):
                    tot[sname][mode] += plane_hour(r, dec, eot, tilt, az, mode)
    # heating demand: hourly steady balance G (T_set - Tout) - Qint - Qsol, window = south 6 m2, SHGC at normal incidence (L2-14 model)
    shgc0 = S.shgc_angle(0.0)
    heat = {'no_sun': 0.0, 'sun_mid': 0.0, 'sun_stamp': 0.0}
    for k, rs in days.items():
        dec, eot = day_par[k]
        for r in rs:
            base = G_ROOM * (SETPOINT - r['temp_c']) - 1000.0 * internal_gain_kw(r['hour'])
            heat['no_sun'] += max(0.0, base)
            for key, mode in (('sun_mid', 'mid'), ('sun_stamp', 'stamp')):
                q = WIN_AREA * shgc0 * plane_hour(r, dec, eot, 90, 0, mode)
                heat[key] += max(0.0, base - q)
    ghi = sum(r['ghi'] for r in year_rows)
    temps = [r['temp_c'] for r in year_rows]
    jan = [r for r in year_rows if r['month'] == 1]
    return {'sums': tot, 'clear_days': clear_days, 'heat': {k: v / 1000.0 for k, v in heat.items()}, 'ghi_kwh': ghi / 1000.0,
            'temp_mean': sum(temps) / len(temps), 'temp_min': min(temps), 'temp_max': max(temps), 'n': len(year_rows), 'jan_mean': sum(r['temp_c'] for r in jan) / len(jan),
            'shgc0': shgc0}


def free_floating(year_rows, month=1, day0=12, ndays=7):
    """Chapter-36 room without heating, 7 days from 15 C: with and without the south window's solar gain."""
    rs = [r for r in year_rows if r['month'] == month and day0 <= r['day'] < day0 + ndays]
    shgc0 = S.shgc_angle(0.0)
    t_a = t_b = 15.0
    out = {'max_diff': 0.0, 'mean_diff': 0.0, 'end_a': 0.0, 'end_b': 0.0, 'max_b': -99.0}
    s = 0.0
    for r in rs:
        dec, eot = S.day_dec_eot(YEAR, r['month'], r['day'], LON)
        q_int = 1000.0 * internal_gain_kw(r['hour'])
        q_sun = WIN_AREA * shgc0 * plane_hour(r, dec, eot, 90, 0, 'mid')
        t_a = S.room_step(t_a, r['temp_c'], q_int, G_ROOM)
        t_b = S.room_step(t_b, r['temp_c'], q_int + q_sun, G_ROOM)
        out['max_diff'] = max(out['max_diff'], t_b - t_a)
        out['max_b'] = max(out['max_b'], t_b)
        s += t_b - t_a
    out['mean_diff'] = s / len(rs)
    out['end_a'], out['end_b'] = t_a, t_b
    out['tau_h'] = 3.0 * 3.6e6 / G_ROOM / 3600.0
    out['hours'] = len(rs)
    return out


def epw_study(year_rows):
    text = S.epw_text(year_rows, LAT, LON, TZ)
    header, back = S.epw_read(text)
    lines = text.splitlines()
    d = {'lines': len(lines), 'header_lines': len(header), 'data_lines': len(back), 'fields': len(lines[9].split(',')), 'bytes': len(text.encode('utf-8')),
         'max_ghi': max(abs(a['ghi'] - b['ghi']) for a, b in zip(year_rows, back)), 'max_t': max(abs(a['temp_c'] - b['temp_c']) for a, b in zip(year_rows, back)),
         'max_dni': max(abs(a['dni'] - b['dni']) for a, b in zip(year_rows, back)), 'sample': lines[:8] + lines[8:8 + 72]}
    return d


def hour_example(year_rows):
    """First sunlit hour of 21 December in the synthetic file: the stamp, the instantaneous-looking misreading and the sun position at the middle."""
    dec, eot = S.day_dec_eot(YEAR, 12, 21, LON)
    out = []
    for r in year_rows:
        if (r['month'], r['day']) == (12, 21) and r['hour'] in (7, 8, 9, 16, 17):
            alt_mid = S.altitude_azimuth(LAT, dec, S.hour_angle(r['hour'] - 0.5, LON, TZ, eot))[0]
            alt_stamp = S.altitude_azimuth(LAT, dec, S.hour_angle(float(r['hour']), LON, TZ, eot))[0]
            out.append({'hour': r['hour'], 'ghi': r['ghi'], 'alt_mid': alt_mid, 'alt_stamp': alt_stamp, 'cloud': r['cloud']})
    return out


# --- L2-14 ------------------------------------------------------------------------------------------------------

def pane_rows():
    rows = []
    t0 = S.pane(0.0)[0]
    for th in (0, 30, 45, 60, 70, 80, 85):
        tau, rho, alpha = S.pane(float(th))
        rows.append({'th': th, 'tau': tau, 'rho': rho, 'alpha': alpha, 'shgc': S.shgc_angle(float(th)), 'iam': tau / t0, 'ashrae': S.iam_ashrae(float(th))})
    return rows


def iam_fit():
    """ASHRAE form 1 - b (1/cos - 1) against the pane's tau/tau(0) on a 0.1 deg grid: the b that minimises the largest difference over 0-60 deg
    and over 0-85 deg (coarse search at 1e-3, refined at 1e-4), and the differences of b = 0.05 and of those fits over both ranges."""
    ratio = [S.pane(0.1 * i)[0] / S.pane(0.0)[0] for i in range(851)]

    def err(b, hi):
        return max(abs(ratio[i] - S.iam_ashrae(0.1 * i, b)) for i in range(int(round(hi * 10)) + 1))

    def minimax(hi):
        coarse = min(range(1, 201), key=lambda i: err(i * 1e-3, hi))
        fine = min(range(max(1, coarse * 10 - 10), coarse * 10 + 11), key=lambda i: err(i * 1e-4, hi))
        return fine * 1e-4, err(fine * 1e-4, hi)
    b60, e60 = minimax(60)
    b85, e85 = minimax(85)
    return {'b_fit': b60, 'err_fit': e60, 'err_005_60': err(0.05, 60), 'err_005_85': err(0.05, 85), 'err_fit_85': err(b60, 85),
            'b_fit_85': b85, 'err_b85': e85}


def glass_sensitivity():
    rows = []
    for k_ext in (4.0, 30.0, 60.0):
        t0, r0, a0 = S.pane(0.0, k_ext=k_ext)
        t60 = S.pane(60.0, k_ext=k_ext)[0]
        rows.append({'k': k_ext, 'tau0': t0, 'rho0': r0, 'alpha0': a0, 'shgc0': S.shgc_angle(0.0, k_ext=k_ext), 'ratio60': t60 / t0, 'diffuse': S.shgc_diffuse(k_ext=k_ext)})
    return rows


def window_gain(lat, dec, eot_deg_unused, tilt, az, cloud, overhang=False, step_min=6.0):
    """Daily solar heat gain through a window per m2 of glazing (Wh/m2) on a day with cloudiness factor cloud; direct beam with SHGC(theta) and sunlit fraction,
    sky and ground diffuse with the diffuse SHGC (the overhang is assumed not to shade the diffuse part)."""
    shgc_d = S.shgc_diffuse()
    ws = S.sunset_hour_angle(lat, dec)
    dw = step_min / 4.0
    w, gain_b, gain_d = -ws + dw / 2, 0.0, 0.0
    while w < ws:
        sun = S.sun_vector(lat, dec, w)
        alt = math.asin(max(-1.0, min(1.0, sun[2]))) / S.D2R
        dni, dhi = S.sky(alt, cloud)
        c = S.cos_incidence(sun, tilt, az)
        b, s, gr = S.plane_components(dni, dhi, alt, c, tilt, ALBEDO)
        frac = 1.0
        if overhang and b > 0.0:
            frac = S.sunlit_fraction(S.profile_angle(alt, math.atan2(sun[1], sun[0]) / S.D2R, az), OVERHANG, GAP, WIN_H)
        if b > 0.0:
            gain_b += S.shgc_angle(math.acos(min(1.0, c)) / S.D2R) * b * frac * step_min / 60.0
        gain_d += shgc_d * (s + gr) * step_min / 60.0
        w += dw
    return gain_b, gain_d


def window_orientations():
    rows = []
    for dname, mo, d in DATES:
        dec, _ = S.day_dec_eot(YEAR, mo, d, LON)
        row = {'date': dname}
        for name, tilt, az, oh in (('S', 90, 0, False), ('S_oh', 90, 0, True), ('E', 90, -90, False), ('W', 90, 90, False), ('N', 90, 180, False)):
            b, dd = window_gain(LAT, dec, 0.0, tilt, az, 1.0, oh)
            row[name] = (b, dd, b + dd)
        rows.append(row)
    return rows


def overhang_profile():
    rows = []
    for dname, mo, d in DATES:
        dec, eot = S.day_dec_eot(YEAR, mo, d, LON)
        sun = S.sun_vector(LAT, dec, 0.0)
        alt = math.asin(sun[2]) / S.D2R
        prof = S.profile_angle(alt, 0.0, 0.0)
        rows.append({'date': dname, 'alt': alt, 'prof': prof, 'lit': S.sunlit_fraction(prof, OVERHANG, GAP, WIN_H)})
    return rows


def overhang_latitudes():
    """South window with the same overhang at the two solstices, daily direct gain with / without the overhang (clear synthetic sky), several latitudes."""
    rows = []
    for lat in (10.0, 26.2, 35.68, 45.0, 55.0):
        row = {'lat': lat}
        for dname, mo, d in (DATES[1], DATES[3]):
            dec, _ = S.day_dec_eot(YEAR, mo, d, LON)
            b0, _ = window_gain(lat, dec, 0.0, 90, 0, 1.0, False)
            b1, _ = window_gain(lat, dec, 0.0, 90, 0, 1.0, True)
            row[dname] = (b0, b1, b1 / b0 if b0 > 0 else None)
        rows.append(row)
    return rows


def winter_balance():
    """21 December, 20 C inside, outdoor 5 + 4 sin(2 pi (t - 8)/24) as in chapter 36, 6 mm single pane U of L1-6 and an assumed better glazing.
    Hourly net heat flow through 1 m2 of window: SHGC-weighted solar gain minus U (T_in - T_out); sunny and overcast day."""
    u1 = ev.u_value([ev.layer('glass', 0.006)])
    dec, eot = S.day_dec_eot(YEAR, 12, 21, LON)
    shgc_d = S.shgc_diffuse()
    out = {'u1': u1, 'cases': []}
    for glazing, u, scale in (('single', u1, 1.0), ('assumed better', 2.0, 0.6 / S.shgc_angle(0.0))):
        for orient, tilt, az in (('south', 90, 0), ('north', 90, 180)):
            for sky_name, cloud in (('clear', 1.0), ('overcast', 0.15)):
                gain = loss = 0.0
                pos = []
                for h in range(24):
                    t = h + 0.5
                    om = S.hour_angle(t, LON, TZ, eot)
                    sun = S.sun_vector(LAT, dec, om)
                    alt = math.asin(max(-1.0, min(1.0, sun[2]))) / S.D2R
                    dni, dhi = S.sky(alt, cloud)
                    c = S.cos_incidence(sun, tilt, az)
                    b, s, gr = S.plane_components(dni, dhi, alt, c, tilt, ALBEDO)
                    q_sun = scale * ((S.shgc_angle(math.acos(min(1.0, c)) / S.D2R) * b if b > 0 else 0.0) + shgc_d * (s + gr))
                    t_out = 5.0 + 4.0 * math.sin(2 * math.pi * (t - 8.0) / 24.0)
                    q_loss = u * (20.0 - t_out)
                    gain += q_sun
                    loss += q_loss
                    if q_sun > q_loss:
                        pos.append(h)
                out['cases'].append({'glazing': glazing, 'orient': orient, 'sky': sky_name, 'gain': gain, 'loss': loss, 'net': gain - loss,
                                     'hours_gain': len(pos), 'first': pos[0] if pos else None, 'last': pos[-1] if pos else None})
    thresholds = []
    for dt in (5.0, 10.0, 15.0, 20.0):
        thresholds.append({'dt': dt, 'single': u1 * dt / S.shgc_angle(0.0), 'better': 2.0 * dt / 0.6})
    out['thresholds'] = thresholds
    return out


def data():
    year = S.synthetic_year(LAT, LON, TZ, YEAR)
    return {'usno': usno_check(), 'simple': simple_vs_reference(), 'path': sun_path(), 'surf': surface_rows(), 'scan': lat_scan(), 'comp': components(),
            'time': time_mistakes(), 'weather': weather_study(year), 'free': free_floating(year), 'epw': epw_study(year), 'hours': hour_example(year),
            'pane': pane_rows(), 'fit': iam_fit(), 'glass': glass_sensitivity(), 'orient': window_orientations(), 'prof': overhang_profile(),
            'ohlat': overhang_latitudes(), 'winter': winter_balance(), 'year': year}


# --- table rows of the pages -------------------------------------------------------------------------------------

DJ = {'spring': '春分（3/20）', 'summer': '夏至（6/21）', 'autumn': '秋分（9/23）', 'winter': '冬至（12/21）'}
PJ = {'Tokyo': '東京', 'Nemuro': '根室', 'Nagasaki': '長崎'}
SJ = {'south wall': '南壁', 'east wall': '東壁', 'west wall': '西壁', 'north wall': '北壁', 'horizontal': '水平面', 'tilt 35 south': '南向き 35°'}


def hhmm(x):
    m = int(round(x * 60))
    return f'{m // 60}:{m % 60:02d}'


def cz(x):
    return 0.0 if abs(x) < 1e-9 else x


def rows_l17(d):
    rows = {}
    u, s = d['usno'], d['simple']
    rows['acc'] = [
        f"| Almanac 式 と USNO（{u['n']} 点） | {g(u['max_dec'], 2)}° | —（高度と方位に含まれる） | {g(u['max_alt'], 2)}° | {g(u['max_az'], 2)}° |",
        f"| 簡易 A（余弦形の赤緯 + 代替の均時差） と Almanac 式 | {g(s['dec']['cos'], 3)}° | {g(s['eot']['alt'], 2)} 分 | {g(s['ang']['cos+alt']['alt'], 2)}° | {g(s['ang']['cos+alt']['az'], 2)}° |",
        f"| 簡易 B（離心率つき赤緯 + 2 つの正弦の均時差） と Almanac 式 | {g(s['dec']['ecc'], 2)}° | {g(s['eot']['two'], 2)} 分 | {g(s['ang']['ecc+two']['alt'], 2)}° | {g(s['ang']['ecc+two']['az'], 2)}° |"]
    rows['path'] = [f"| {DJ[r['name']]} | {g(r['dec'], 4)} | {g(r['eot'], 3)} | {hhmm(r['rise'])} | {hhmm(r['noon'])} | {g(r['alt_noon'], 3)} | {g(r['len'], 3)} | {g(r['rise_az'], 3)} |" for r in d['path']]
    rows['hours'], rows['geo'] = [], []
    for r in d['surf']:
        rows['hours'].append(f"| {SJ[r['name']]} | " + ' | '.join(f"{g(cz(r[k][0]), 3)} / {g(r[k][1], 3)}" for k in DJ) + ' |')
        if r['name'] != 'tilt 35 south':
            rows['geo'].append(f"| {SJ[r['name']]} | " + ' | '.join(f"{g(r[k][2], 4)}" for k in DJ) + ' |')
    rows['scan'] = [f"| {g(r['lat'], 4)} | {g(r['geo_s'], 4)} | {g(r['geo_w'], 4)} | {g(r['syn_s'], 4)} | {g(r['syn_w'], 4)} |" for r in d['scan']['table']]
    rows['comp'] = [f"| {DJ[r['date']]} | {SJ[r['name']]} | {g(cz(r['beam']), 4)} | {g(r['sky'], 3)} | {g(r['ground'], 3)} | {g(r['total'], 4)} |" for r in d['comp']]
    rows['time'] = []
    for r in d['time']:
        rows['time'].append(f"| {PJ[r['place']]} | {DJ[r['date']]} | {hhmm(r['noon'])} | {g(r['cw_right'], 3)} | {g(r['cw_wrong'], 3)} | {g(100 * (r['cw_wrong'] / r['cw_right'] - 1), 2)} |")
    return rows


def rows_l18(d):
    rows = {}
    w, e = d['weather'], d['epw']
    rows['year'] = [f"| 行数（ヘッダ 8 + データ） | {e['lines']} |", f"| データ行 | {e['data_lines']} |", f"| 1 行の項目数 | {e['fields']} |",
                    f"| 外気温の平均・最低・最高 (℃) | {g(w['temp_mean'], 3)}・{g(w['temp_min'], 3)}・{g(w['temp_max'], 3)} |",
                    f"| 水平面全天日射の年積算 (kWh/m²) | {g(w['ghi_kwh'], 4)} |", f"| 雲量の係数が 1 の日（晴天）の数 | {w['clear_days']} |"]
    rows['conv'] = []
    for name, r in w['sums'].items():
        t = r['truth']
        rows['conv'].append(f"| {SJ[name]} | {g(t / 1000, 4)} | {g(r['mid'] / 1000, 4)}（{g(100 * (r['mid'] / t - 1), 2)} %） | {g(r['stamp'] / 1000, 4)}（{g(100 * (r['stamp'] / t - 1), 2)} %） | {g(r['start'] / 1000, 4)}（{g(100 * (r['start'] / t - 1), 2)} %） |")
    rows['hours'] = [f"| {r['hour']} | {g(r['ghi'], 3)} | {g(r['alt_mid'], 3)} | {g(r['alt_stamp'], 3)} |" for r in d['hours']]
    h, f = w['heat'], d['free']
    rows['heat'] = [f"| 日射なし | {g(h['no_sun'], 5)} | |", f"| 南窓の日射あり（中央の時刻） | {g(h['sun_mid'], 5)} | {g(100 * (h['sun_mid'] / h['no_sun'] - 1), 3)} % |",
                    f"| 南窓の日射あり（正時の時刻） | {g(h['sun_stamp'], 5)} | {g(100 * (h['sun_stamp'] / h['no_sun'] - 1), 3)} % |"]
    return rows


def rows_l214(d):
    rows = {}
    rows['pane'] = [f"| {r['th']} | {g(r['tau'], 3)} | {g(r['rho'], 3)} | {g(r['alpha'], 3)} | {g(r['shgc'], 3)} | {g(r['iam'], 3)} | {g(r['ashrae'], 3)} |" for r in d['pane']]
    rows['glass'] = [f"| {g(r['k'], 3)} | {g(r['tau0'], 3)} | {g(r['alpha0'], 3)} | {g(r['shgc0'], 3)} | {g(r['ratio60'], 3)} | {g(r['diffuse'], 3)} |" for r in d['glass']]
    rows['orient'] = [f"| {DJ[r['date']]} | {g(r['S'][2], 4)} | {g(r['S_oh'][2], 4)} | {g(r['E'][2], 4)} | {g(r['W'][2], 4)} | {g(r['N'][2], 4)} |" for r in d['orient']]
    rows['prof'] = [f"| {DJ[r['date']]} | {g(r['alt'], 3)} | {g(100 * r['lit'], 3)} |" for r in d['prof']]
    rows['ohlat'] = [f"| {g(r['lat'], 3)} | {g(r['summer'][0], 4)} | {'—' if r['summer'][2] is None else g(100 * r['summer'][2], 3)} | {g(r['winter'][0], 4)} | {g(100 * r['winter'][2], 3)} |" for r in d['ohlat']]
    jp = {'south': '南', 'north': '北'}
    rows['winter'] = []
    for c in d['winter']['cases']:
        rows['winter'].append(f"| {'単板ガラス（U 5.682）' if c['glazing'] == 'single' else '仮定の窓（U 2.0、SHGC 0.6）'} | {jp[c['orient']]} | {'晴天' if c['sky'] == 'clear' else '曇天'} | {g(c['gain'], 4)} | "
                              f"{g(c['loss'], 4)} | {g(c['net'], 4)} | {c['hours_gain']} |")
    rows['thr'] = [f"| {g(r['dt'], 3)} | {g(r['single'], 4)} | {g(r['better'], 3)} |" for r in d['winter']['thresholds']]
    return rows


def prose_tokens(d):
    """Numbers that the prose of the pages quotes."""
    u, s, sc, w, fr = d['usno'], d['simple'], d['scan'], d['weather'], d['free']
    pane = {r['th']: r for r in d['pane']}
    win = {(c['glazing'], c['orient'], c['sky']): c for c in d['winter']['cases']}
    surf = {r['name']: r for r in d['surf']}
    return {
        'l17': [g(sc['cross_geo'], 3), g(sc['cross_syn'], 3), g(sc['cross_all'], 3), g(s['shift'][1], 2), g(s['shift'][0], 2),
                g(surf['south wall']['winter'][2] / surf['south wall']['summer'][2], 2),
                g(surf['horizontal']['summer'][2] / surf['horizontal']['winter'][2], 2)],
        'l18': [g(100 * (w['heat']['sun_mid'] / w['heat']['no_sun'] - 1), 3), g(fr['mean_diff'], 2), g(fr['max_diff'], 2), str(d['epw']['bytes']), g(d['epw']['max_ghi'], 2)],
        'l214': [g(pane[60]['iam'], 3), g(d['fit']['b_fit'], 3), g(d['fit']['err_fit'], 2), g(d['fit']['err_005_60'], 2), g(d['fit']['err_005_85'], 2), g(d['fit']['err_fit_85'], 2), g(d['fit']['b_fit_85'], 2), g(d['fit']['err_b85'], 2),
                 g(win[('single', 'south', 'clear')]['net'] / 1000, 3), g(-win[('single', 'south', 'overcast')]['net'] / 1000, 3), g(d['winter']['u1'], 4)],
    }


def all_rows(d):
    return {**rows_l17(d), **{'w_' + k: v for k, v in rows_l18(d).items()}, **{'x_' + k: v for k, v in rows_l214(d).items()},
            **{f'prose_{k}': v for k, v in prose_tokens(d).items()}}


# --- figures -----------------------------------------------------------------------------------------------------

def figures(out, d):
    c = d['scan']['curve']
    lats = [r[0] for r in c]
    svgplot.line_chart(out / 'l17_latitude.svg', [
        {'name': 'winter solstice, synthetic sky', 'x': lats, 'y': [r[2] for r in c], 'color': '#1f6fb2', 'dash': ''},
        {'name': 'summer solstice, synthetic sky', 'x': lats, 'y': [r[1] for r in c], 'color': '#c1121f', 'dash': ''},
        {'name': 'winter solstice, geometry only', 'x': lats, 'y': [r[4] for r in c], 'color': '#1f6fb2', 'dash': '7 4'},
        {'name': 'summer solstice, geometry only', 'x': lats, 'y': [r[3] for r in c], 'color': '#c1121f', 'dash': '7 4'}],
        title='Daily beam on a vertical south wall against latitude', desc='Daily beam irradiation (Wh/m2) on a vertical south wall on the winter solstice (blue) and the summer solstice (red) against latitude, for a synthetic clear sky (solid) and for a constant normal irradiance of 1000 W/m2 (dashed).',
        x_label='latitude (deg N)', y_label='Wh/m2 per day', y_min=0.0)
    paths = []
    for name, mo, dd in DATES:
        dec, _ = S.day_dec_eot(YEAR, mo, dd, LON)
        ws = S.sunset_hour_angle(LAT, dec)
        xs = [(-ws + 2 * ws * i / 48) / 15.0 for i in range(49)]
        paths.append((name, xs, [S.altitude_azimuth(LAT, dec, 15.0 * x)[0] for x in xs]))
    cols = {'spring': '#2a9d8f', 'summer': '#c1121f', 'autumn': '#e9a100', 'winter': '#1f6fb2'}
    svgplot.line_chart(out / 'l17_path.svg', [{'name': n, 'x': [12 + x for x in xs], 'y': ys, 'color': cols[n], 'dash': '' if n in ('summer', 'winter') else '7 4'} for n, xs, ys in paths],
                       title='Sun altitude through the day at 35.68 N', desc='Solar altitude against apparent solar time at latitude 35.68 N for the equinoxes and solstices.',
                       x_label='apparent solar time (h)', y_label='altitude (deg)', y_min=0.0)
    year = d['year']
    clear = [r for r in year if r['month'] == 6 and r['cloud'] == 1.0][:24]
    day = (clear[0]['month'], clear[0]['day'])
    dec, eot = S.day_dec_eot(YEAR, day[0], day[1], LON)
    rs = [r for r in year if (r['month'], r['day']) == day]
    xs = [r['hour'] for r in rs]
    svgplot.line_chart(out / 'l18_hours.svg', [
        {'name': 'mean of the hour (sun at the middle)', 'x': xs, 'y': [plane_hour(r, dec, eot, 90, 90, 'mid') for r in rs], 'color': '#1f6fb2', 'dash': ''},
        {'name': 'sun taken at the stamp', 'x': xs, 'y': [plane_hour(r, dec, eot, 90, 90, 'stamp') for r in rs], 'color': '#c1121f', 'dash': '7 4'},
        {'name': 'sun taken at the start of the hour', 'x': xs, 'y': [plane_hour(r, dec, eot, 90, 90, 'start') for r in rs], 'color': '#2a9d8f', 'dash': '2 3'}],
        title='West wall irradiance of one clear synthetic day', desc='Irradiance on a vertical west wall for each hourly record of a clear synthetic June day, with the sun position taken at the middle of the hour, at the stamp and at the start of the hour.',
        x_label='hour stamp (the hour ends at the stamp)', y_label='W/m2', y_min=0.0)
    ths = [float(t) for t in range(0, 90)]
    svgplot.line_chart(out / 'l214_pane.svg', [
        {'name': 'transmittance', 'x': ths, 'y': [S.pane(t)[0] for t in ths], 'color': '#1f6fb2', 'dash': ''},
        {'name': 'reflectance', 'x': ths, 'y': [S.pane(t)[1] for t in ths], 'color': '#c1121f', 'dash': ''},
        {'name': 'SHGC', 'x': ths, 'y': [S.shgc_angle(t) for t in ths], 'color': '#2a9d8f', 'dash': '7 4'}],
        title='Single pane against the incidence angle', desc='Transmittance, reflectance and solar heat gain coefficient of a single 6 mm pane (refractive index 1.526, assumed extinction 30 per m) against the angle of incidence.',
        x_label='angle of incidence (deg)', y_label='fraction', y_min=0.0, y_max=1.0)
    dec, eot = S.day_dec_eot(YEAR, 12, 21, LON)
    shgc_d = S.shgc_diffuse()
    hrs = [h + 0.5 for h in range(24)]
    gain, loss = [], []
    for t in hrs:
        sun = S.sun_vector(LAT, dec, S.hour_angle(t, LON, TZ, eot))
        alt = math.asin(max(-1.0, min(1.0, sun[2]))) / S.D2R
        dni, dhi = S.sky(alt, 1.0)
        cc = S.cos_incidence(sun, 90, 0)
        b, s, gr = S.plane_components(dni, dhi, alt, cc, 90, ALBEDO)
        gain.append((S.shgc_angle(math.acos(min(1.0, cc)) / S.D2R) * b if b > 0 else 0.0) + shgc_d * (s + gr))
        loss.append(d['winter']['u1'] * (20.0 - (5.0 + 4.0 * math.sin(2 * math.pi * (t - 8.0) / 24.0))))
    svgplot.line_chart(out / 'l214_winter.svg', [
        {'name': 'solar gain through the south window', 'x': hrs, 'y': gain, 'color': '#c1121f', 'dash': ''},
        {'name': 'conduction loss U (20 C - outdoor)', 'x': hrs, 'y': loss, 'color': '#1f6fb2', 'dash': '7 4'}],
        title='South single-pane window on a clear 21 December', desc='Hourly solar heat gain and conduction loss per m2 of the 6 mm single pane of L1-6 on a clear synthetic 21 December, room 20 C, outdoor 5 + 4 sin(2 pi (t - 8)/24) C.',
        x_label='clock time (h)', y_label='W per m2 of glazing', y_min=0.0)


def check(d):
    """Things the pages say; build() raises when one is false."""
    errors = []
    u = d['usno']
    if not (u['max_dec'] < 0.01 and u['max_alt'] < 0.01 and u['max_az'] < 0.02):
        errors.append('the Almanac formulas disagree with USNO by more than 0.01 deg (0.02 deg in azimuth)')
    sc = d['scan']
    if not (50.0 < sc['cross_syn'] < 51.5 and 62.0 < sc['cross_geo'] < 63.5):
        errors.append('latitude where the summer south wall beam overtakes the winter one')
    if not all(sc['others_summer_larger'].values()):
        errors.append('east, west and horizontal: summer must be larger than winter between 5 and 65 deg')
    w = d['weather']
    if not (w['sums']['east wall']['stamp'] < w['sums']['east wall']['truth'] < w['sums']['east wall']['start']):
        errors.append('east wall: stamp reading must under- and start reading over-estimate')
    if not (abs(w['sums']['south wall']['mid'] / w['sums']['south wall']['truth'] - 1) < 0.005):
        errors.append('mid-hour reading must be within 0.5 % of the truth on the south wall')
    if not (d['epw']['max_ghi'] <= 0.5 + 1e-6 and d['epw']['fields'] == 35 and d['epw']['data_lines'] == 8760):
        errors.append('EPW round trip')
    pane = d['pane']
    if any(abs(r['tau'] + r['rho'] + r['alpha'] - 1) > 1e-12 for r in pane):
        errors.append('tau + rho + alpha must be 1')
    for c in d['winter']['cases']:
        if abs(c['net'] - (c['gain'] - c['loss'])) > 1e-9:
            errors.append('net = gain - loss')
    return errors


def build(out):
    out = Path(out)
    d = data()
    errors = check(d)
    if errors:
        raise AssertionError('; '.join(errors))
    figures(out, d)
    u = d['usno']
    write_csv(out / 'l17_usno_check.csv', ('row', 'd_dec_deg', 'd_alt_deg', 'd_az_deg', 'alt_deg'), [(r['n'], repr(r['d_dec']), repr(r['d_alt']), repr(r['d_az']), repr(r['alt'])) for r in u['rows']])
    write_csv(out / 'l17_latitude.csv', ('lat_deg', 'summer_synthetic_wh_m2', 'winter_synthetic_wh_m2', 'summer_geometry_wh_m2', 'winter_geometry_wh_m2'), [tuple(repr(x) for x in r) for r in d['scan']['curve']])
    write_csv(out / 'l17_surfaces.csv', ('surface', 'date', 'cos_noon', 'sunlit_hours', 'geometry_wh_m2'),
              [(r['name'], k, repr(cz(r[k][0])), repr(r[k][1]), repr(r[k][2])) for r in d['surf'] for k in DJ])
    write_csv(out / 'l18_conventions.csv', ('surface', 'truth_wh_m2', 'sun_at_middle', 'sun_at_stamp', 'sun_at_start'),
              [(k, repr(v['truth']), repr(v['mid']), repr(v['stamp']), repr(v['start'])) for k, v in d['weather']['sums'].items()])
    write_csv(out / 'l214_pane.csv', ('angle_deg', 'tau', 'rho', 'alpha', 'shgc', 'tau_ratio', 'ashrae_b005'), [(r['th'], repr(r['tau']), repr(r['rho']), repr(r['alpha']), repr(r['shgc']), repr(r['iam']), repr(r['ashrae'])) for r in d['pane']])
    write_csv(out / 'l214_winter.csv', ('glazing', 'orientation', 'sky', 'gain_wh_m2', 'loss_wh_m2', 'net_wh_m2', 'hours_gain_exceeds_loss'),
              [(c['glazing'], c['orient'], c['sky'], repr(c['gain']), repr(c['loss']), repr(c['net']), c['hours_gain']) for c in d['winter']['cases']])
    (out / 'l18_sample_epw_layout.csv').write_text('\n'.join(d['epw']['sample']) + '\n', encoding='utf-8')
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-solar', '',
        'Sun, weather and window experiments of the hvac deep dive (L1-7, L1-8, L2-14), standard library only (src/Python/hvac/solar.py), written by src/Python/figures/fig_hvac_solar.py.', '',
        '- All weather values are SYNTHETIC (seeded, an assumed clear-sky shape and an assumed temperature curve). Nothing here is a measurement or comes from a third-party weather file.',
        '- l18_sample_epw_layout.csv: the first 3 days of the synthetic year in the field order of the public EnergyPlus weather file data dictionary (8 header lines, 35 fields).',
        '- The public Naval Observatory values are in data/hvac-solar-ref/usno_celnav.csv (fetched once, 2026-12-25); build() only reads them.',
        '- build() stops when the Almanac formulas differ from those values by more than 0.01 deg (0.02 deg in azimuth), when the latitude crossings of the south wall change, '
        'when the EPW round trip or the 35-field layout fails, or when tau + rho + alpha is not 1.', ''
    ]), encoding='utf-8')
    return {'rows': all_rows(d), 'data': d}


def CLAIMS(values):
    return [line for lines in values['rows'].values() for line in lines]


if __name__ == '__main__':
    dd = data()
    if '--rows' in sys.argv:
        for name, lines in all_rows(dd).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
        print('simple', dd['simple'])
        print('free', dd['free'])
        print('weather', {k: v for k, v in dd['weather'].items() if k != 'sums'})
        print('fit', dd['fit'])
        print('scan', dd['scan']['cross_geo'], dd['scan']['cross_syn'], dd['scan']['cross_all'])
    else:
        (ROOT / 'data' / TOPIC).mkdir(parents=True, exist_ok=True)
        build(ROOT / 'data' / TOPIC)
