#!/usr/bin/env python3
"""HVAC deep dive, sun and weather (S222): L1-7 solar position and incidence angle, L1-8 weather data, L2-14 window solar gain.

Standard library only.  Angles in the public functions are in degrees (latitude, longitude, tilt, azimuth, altitude); hours in hours; irradiance in W/m2.
Conventions: hour angle omega is 0 at apparent solar noon and positive in the afternoon; surface and sun azimuth are measured from SOUTH and are
positive toward WEST (south 0, west +90, east -90, north +-180); tilt is from the horizontal (0 horizontal, 90 vertical).  The sun and the surface
normal are unit vectors in the (south, west, up) frame.  The "reference" sun position is the low-precision Almanac algorithm quoted on the
Wikipedia page "Position of the Sun" (stated accuracy 0.01 deg for 1950-2050); it is checked against values of the U.S. Naval Observatory in
data/hvac-solar-ref/usno_celnav.csv.  The clear-sky model and all weather values below are SYNTHETIC (assumed numbers, not measurements, not a
standard model).  No omc, no network, no third-party weather file.
"""
import math
import random

D2R = math.pi / 180.0
CUM_DAYS = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)     # non-leap year


def wrap180(x):
    return (x + 180.0) % 360.0 - 180.0


# --- calendar -------------------------------------------------------------------------------------------------------

def ordinal_day(month, day):
    """Day of the year, 1 January = 1, in a non-leap year."""
    return CUM_DAYS[month - 1] + day


def julian_day(year, month, day, ut_hours=0.0):
    """Julian date (Gregorian calendar) at ut_hours UT of the given date."""
    a = (14 - month) // 12
    y, m = year + 4800 - a, month + 12 * a - 3
    jdn = day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045      # Julian day number at noon
    return jdn - 0.5 + ut_hours / 24.0


# --- reference position (Almanac low-precision algorithm) --------------------------------------------------------------

def almanac(jd):
    """Declination (deg) and equation of time E = apparent minus mean solar time (minutes, positive when a sundial is fast) at Julian date jd."""
    n = jd - 2451545.0
    mean_lon = (280.460 + 0.9856474 * n) % 360.0
    anomaly = (357.528 + 0.9856003 * n) % 360.0
    lam = (mean_lon + 1.915 * math.sin(anomaly * D2R) + 0.020 * math.sin(2 * anomaly * D2R)) * D2R
    eps = (23.439 - 0.0000004 * n) * D2R
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam)) / D2R
    dec = math.asin(math.sin(eps) * math.sin(lam)) / D2R
    return dec, 4.0 * wrap180(mean_lon - ra)


def hour_angle(hours_std, lon, tz, eot_min):
    """Hour angle (deg) from standard clock time hours_std (zone tz hours east of UT), longitude lon (deg east) and the equation of time (min)."""
    return wrap180(15.0 * (hours_std - tz - 12.0) + lon + eot_min / 4.0)


def solar_time(hours_std, lon, tz, eot_min):
    """Apparent solar time (hours) = standard time + (lon - 15 tz)/15 + E/60."""
    return hours_std + (lon - 15.0 * tz) / 15.0 + eot_min / 60.0


def sun_vector(lat, dec, omega):
    """Unit vector toward the sun in the (south, west, up) frame."""
    p, d, w = lat * D2R, dec * D2R, omega * D2R
    return (math.cos(d) * math.cos(w) * math.sin(p) - math.sin(d) * math.cos(p), math.cos(d) * math.sin(w),
            math.sin(p) * math.sin(d) + math.cos(p) * math.cos(d) * math.cos(w))


def altitude_azimuth(lat, dec, omega):
    """(altitude deg, azimuth from south toward west deg)."""
    s, w, u = sun_vector(lat, dec, omega)
    return math.asin(max(-1.0, min(1.0, u))) / D2R, math.atan2(w, s) / D2R


def sun_at(lat, lon, tz, year, month, day, hours_std):
    """Reference sun position at a clock time: dict(dec, eot, omega, alt, az)."""
    jd = julian_day(year, month, day, hours_std - tz)
    dec, eot = almanac(jd)
    om = hour_angle(hours_std, lon, tz, eot)
    alt, az = altitude_azimuth(lat, dec, om)
    return {'dec': dec, 'eot': eot, 'omega': om, 'alt': alt, 'az': az}


def day_dec_eot(year, month, day, lon):
    """(dec deg, E min) of a day, taken at local mean noon (UT = 12 - lon/15)."""
    return almanac(julian_day(year, month, day, 12.0 - lon / 15.0))


# --- simple approximations (formulas of the Wikipedia pages "Position of the Sun" and "Equation of time") -------------------

def decl_cosine(n_days):
    """-23.44 deg cos(360/365 (N + 10)); N = days since 1 January 00:00 UT (the ordinal day minus 1, plus a fraction)."""
    return -23.44 * math.cos(360.0 / 365.0 * (n_days + 10.0) * D2R)


def decl_eccentric(n_days, shift=0.0):
    """The same with the eccentricity term: asin(sin(-23.44) cos(360/365.24 (N+10) + 360/pi 0.0167 sin(360/365.24 (N-2)))).
    shift (days) moves both dates: the page says the 10 may be adjusted for the year."""
    n_days = n_days + shift
    a = 360.0 / 365.24 * (n_days + 10.0) + 360.0 / math.pi * 0.0167 * math.sin(360.0 / 365.24 * (n_days - 2.0) * D2R)
    return math.asin(math.sin(-23.44 * D2R) * math.cos(a * D2R)) / D2R


def eot_two_sines(jd):
    """E in minutes: -7.659 sin(M) + 9.863 sin(2M + 3.5932), M = 6.24004077 + 0.01720197 D, D = days since J2000.0 (page "Equation of time")."""
    m = 6.24004077 + 0.01720197 * (jd - 2451545.0)
    return -7.659 * math.sin(m) + 9.863 * math.sin(2 * m + 3.5932)


def eot_alternative(ordinal):
    """The 'alternative calculation' of the same page (D = ordinal day, 1 January = 1), minutes."""
    n = 360.0 / 365.24
    a = (ordinal + 9.0) * n
    b = a + 1.914 * math.sin((ordinal - 3.0) * n * D2R)
    c = (a - math.atan(math.tan(b * D2R) / math.cos(23.44 * D2R)) / D2R) / 180.0
    return 720.0 * (c - round(c))


# --- geometry of a surface ---------------------------------------------------------------------------------------------

def normal_vector(tilt, azimuth):
    b, g = tilt * D2R, azimuth * D2R
    return (math.sin(b) * math.cos(g), math.sin(b) * math.sin(g), math.cos(b))


def cos_incidence(sun, tilt, azimuth):
    """Cosine of the angle between the sun vector and the surface normal (negative: the sun is behind the surface)."""
    n = normal_vector(tilt, azimuth)
    return sun[0] * n[0] + sun[1] * n[1] + sun[2] * n[2]


def cos_incidence_expanded(lat, dec, omega, tilt, azimuth):
    """The expanded textbook form of the same cosine (an independent algebraic check of the vector product)."""
    p, d, w, b, g = lat * D2R, dec * D2R, omega * D2R, tilt * D2R, azimuth * D2R
    return (math.sin(d) * math.sin(p) * math.cos(b) - math.sin(d) * math.cos(p) * math.sin(b) * math.cos(g)
            + math.cos(d) * math.cos(p) * math.cos(b) * math.cos(w) + math.cos(d) * math.sin(p) * math.sin(b) * math.cos(g) * math.cos(w)
            + math.cos(d) * math.sin(b) * math.sin(g) * math.sin(w))


def sunset_hour_angle(lat, dec):
    """Sunset hour angle (deg) of the sun's centre on the geometric horizon; 0 in polar night, 180 in polar day."""
    x = -math.tan(lat * D2R) * math.tan(dec * D2R)
    return 180.0 if x <= -1.0 else 0.0 if x >= 1.0 else math.acos(x) / D2R


def day_length(lat, dec):
    return 2.0 * sunset_hour_angle(lat, dec) / 15.0


def sunlit_hours(lat, dec, tilt, azimuth, step_min=1.0):
    """Hours with the sun above the horizon and in front of the surface (no obstruction, no refraction, centre of the disc)."""
    ws = sunset_hour_angle(lat, dec)
    dw = step_min / 4.0
    count, w = 0, -ws + dw / 2
    while w < ws:
        if cos_incidence(sun_vector(lat, dec, w), tilt, azimuth) > 0.0:
            count += 1
        w += dw
    return count * step_min / 60.0


def daily_integral(lat, dec, tilt, azimuth, beam, step_min=1.0):
    """Wh/m2 of beam * cos(theta) over a day: beam(alt_deg) -> W/m2 normal to the rays.  Geometry only: no cloud, no obstruction."""
    ws = sunset_hour_angle(lat, dec)
    dw = step_min / 4.0
    total, w = 0.0, -ws + dw / 2
    while w < ws:
        sun = sun_vector(lat, dec, w)
        c = cos_incidence(sun, tilt, azimuth)
        if c > 0.0:
            total += beam(math.asin(max(-1.0, min(1.0, sun[2]))) / D2R) * c * step_min / 60.0
        w += dw
    return total


# --- SYNTHETIC clear sky and weather (assumed numbers) -----------------------------------------------------------------------

def dni_clear(alt, d0=1100.0, k=0.2):
    """Synthetic direct normal irradiance D0 exp(-k m) with m = 1/sin(alt) (m capped at 20).  An assumed Beer-Lambert shape, not a standard model."""
    if alt <= 0.0:
        return 0.0
    return d0 * math.exp(-k * min(1.0 / math.sin(alt * D2R), 20.0))


def dhi_clear(alt):
    """Synthetic diffuse horizontal irradiance 120 sin(alt)."""
    return 120.0 * math.sin(alt * D2R) if alt > 0.0 else 0.0


def sky(alt, cloud):
    """(DNI, DHI) for a cloudiness factor cloud in (0, 1]: DNI x cloud^2, DHI x (1 + 2 (1 - cloud)).  1 = clear.  Synthetic."""
    return dni_clear(alt) * cloud ** 2, dhi_clear(alt) * (1.0 + 2.0 * (1.0 - cloud))


def ghi_of(dni, dhi, alt):
    return dni * math.sin(alt * D2R) + dhi if alt > 0.0 else 0.0


def plane_components(dni, dhi, alt, cos_theta, tilt, albedo=0.2):
    """(beam, sky diffuse, ground reflected) on a tilted plane, isotropic sky: dhi (1+cos tilt)/2 and albedo ghi (1-cos tilt)/2."""
    if alt <= 0.0:
        return 0.0, 0.0, 0.0
    b = tilt * D2R
    return (dni * max(cos_theta, 0.0), dhi * (1.0 + math.cos(b)) / 2.0, albedo * ghi_of(dni, dhi, alt) * (1.0 - math.cos(b)) / 2.0)


def day_cloudiness(year_days=365, seed=7):
    """Seeded synthetic daily cloudiness factors (0.15 ... 1.0): clear with probability 0.35, otherwise uniform in 0.15 ... 0.80."""
    rnd = random.Random(seed)
    return [1.0 if rnd.random() < 0.35 else 0.15 + 0.65 * rnd.random() for _ in range(year_days)]


def outdoor_temperature(day, hour, cloud, offset):
    """Synthetic outdoor temperature in deg C: annual mean 15.5, amplitude 10.5 (coldest about 25 January), daily swing 3.5 sin (peak at 15 h) scaled by clearness,
    plus a seeded daily offset.  day = 0 ... 364, hour = 0 ... 24 (clock)."""
    annual = 15.5 - 10.5 * math.cos(2 * math.pi * (day - 24) / 365.0)
    return annual + offset + (1.0 + 0.5 * (cloud - 0.6)) * 3.5 * math.sin(2 * math.pi * (hour - 9.0) / 24.0)


def day_offsets(year_days=365, seed=11):
    """Seeded AR(1) daily temperature offsets (K)."""
    rnd = random.Random(seed)
    x, out = 0.0, []
    for _ in range(year_days):
        x = 0.7 * x + rnd.gauss(0.0, 2.0)
        out.append(x)
    return out


def minute_state(lat, lon, tz, dec, eot, hours_std, cloud):
    """(altitude, azimuth, DNI, DHI) at a clock time of a day whose declination and E are given."""
    om = hour_angle(hours_std, lon, tz, eot)
    alt, az = altitude_azimuth(lat, dec, om)
    dni, dhi = sky(alt, cloud)
    return alt, az, dni, dhi


def synthetic_year(lat=35.68, lon=139.77, tz=9.0, year=2026, seed=7, step_min=6):
    """Synthetic hourly records of a year: temperature at the stamped time (instant), and irradiance as the mean over the hour ENDING at the stamp
    (Wh/m2 = mean W/m2 x 1 h; numerical mean of the model at step_min steps).  Returns a list of dicts, hour = 1 ... 24 (hour 1 = 00:01 - 01:00)."""
    clouds, offs = day_cloudiness(365, seed), day_offsets(365, seed + 4)
    rows = []
    for mo in range(1, 13):
        for d in range(1, [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1] + 1):
            day = ordinal_day(mo, d) - 1
            dec, eot = day_dec_eot(year, mo, d, lon)
            cl = clouds[day]
            for hr in range(1, 25):
                n = int(60 / step_min)
                ghi = dni_sum = dhi_sum = 0.0
                for i in range(n):
                    t = hr - 1 + (i + 0.5) / n
                    alt, _, dni, dhi = minute_state(lat, lon, tz, dec, eot, t, cl)
                    dni_sum += dni
                    dhi_sum += dhi
                    ghi += ghi_of(dni, dhi, alt)
                temp = outdoor_temperature(day, hr, cl, offs[day])
                rows.append({'year': year, 'month': mo, 'day': d, 'hour': hr, 'minute': 60, 'temp_c': temp, 'rh': 60.0,
                             'ghi': ghi / n, 'dni': dni_sum / n, 'dhi': dhi_sum / n, 'cloud': cl})
    return rows


# --- EPW layout (field order of the public data dictionary; all values here are synthetic) -----------------------------------

EPW_FIELDS = 35
EPW_MISSING = {13: '9999', 17: '999999', 18: '999999', 19: '999999', 20: '9999', 21: '999', 22: '999', 23: '99', 24: '99', 25: '9999', 26: '99999',
               27: '9', 28: '999999999', 29: '999', 30: '.999', 31: '999', 32: '99', 33: '999', 34: '999', 35: '99'}


def epw_header(lat, lon, tz, elevation, first='1/1', last='12/31'):
    return ['LOCATION,Synthetic,-,JPN,SYNTHETIC-TEACHING-DATA,000000,%g,%g,%g,%g' % (lat, lon, tz, elevation),
            'DESIGN CONDITIONS,0', 'TYPICAL/EXTREME PERIODS,0', 'GROUND TEMPERATURES,0', 'HOLIDAYS/DAYLIGHT SAVING,No,0,0,0',
            'COMMENTS 1,SYNTHETIC data made by src/Python/hvac/solar.py for teaching. Not a measurement. Not any station.',
            'COMMENTS 2,Only the field order follows the public EnergyPlus weather file data dictionary.',
            'DATA PERIODS,1,1,Data,Sunday,%s,%s' % (first, last)]


def dew_point_c(temp_c, rh):
    """Dew point (deg C) by the Magnus-type relation of L1-1's psychro module (imported lazily to keep this module standalone)."""
    import psychro
    return psychro.t_dew(psychro.x_from_phi(temp_c + 273.15, rh / 100.0)) - 273.15


def epw_line(r):
    f = [''] * EPW_FIELDS
    f[0], f[1], f[2], f[3], f[4] = str(r['year']), str(r['month']), str(r['day']), str(r['hour']), str(r['minute'])
    f[5] = 'SYNTH'
    f[6] = '%.1f' % r['temp_c']
    f[7] = '%.1f' % dew_point_c(r['temp_c'], r['rh'])
    f[8] = '%d' % round(r['rh'])
    f[9] = '101325'
    f[10], f[11], f[12] = '9999', '9999', '9999'
    f[13], f[14], f[15] = '%d' % round(r['ghi']), '%d' % round(r['dni']), '%d' % round(r['dhi'])
    for idx, val in EPW_MISSING.items():
        f[idx - 1] = val
    return ','.join(f)


def epw_text(rows, lat=35.68, lon=139.77, tz=9.0, elevation=10.0):
    return '\n'.join(epw_header(lat, lon, tz, elevation) + [epw_line(r) for r in rows]) + '\n'


def epw_read(text):
    """Parse header lines (8) and data lines.  Returns (header lines, rows with the fields this module uses).  Missing values stay as written."""
    lines = [l for l in text.splitlines() if l.strip()]
    header, body = lines[:8], lines[8:]
    rows = []
    for l in body:
        f = l.split(',')
        if len(f) != EPW_FIELDS:
            raise ValueError('an EPW data line has %d fields, not %d' % (len(f), EPW_FIELDS))
        rows.append({'year': int(f[0]), 'month': int(f[1]), 'day': int(f[2]), 'hour': int(f[3]), 'minute': int(f[4]), 'temp_c': float(f[6]),
                     'dew_c': float(f[7]), 'rh': float(f[8]), 'ghi': float(f[13]), 'dni': float(f[14]), 'dhi': float(f[15])})
    return header, rows


# --- one room (chapter 36) -------------------------------------------------------------------------------------------------

def room_step(t, t_out, q_w, g=500.0, c_j_per_k=3.0 * 3.6e6, dt_s=3600.0):
    """Exact step of C dT/dt = G (Tout - T) + Q over dt with Tout and Q constant: chapter 36 has C = 3 kWh/K and R = 2 K/kW, i.e. G = 500 W/K, tau = 6 h."""
    t_ss = t_out + q_w / g
    return t_ss + (t - t_ss) * math.exp(-g * dt_s / c_j_per_k)


# --- window (L2-14) -----------------------------------------------------------------------------------------------------------

N_GLASS = 1.526


def fresnel_unpolarized(theta_deg, n=N_GLASS):
    """Reflectance of one air-glass interface for unpolarized light: (Rs + Rp)/2, and the refraction angle (deg)."""
    ti = theta_deg * D2R
    st = math.sin(ti) / n
    tt = math.asin(st)
    ci, ct = math.cos(ti), math.cos(tt)
    rs = ((ci - n * ct) / (ci + n * ct)) ** 2
    rp = ((ct - n * ci) / (ct + n * ci)) ** 2
    return rs, rp, tt / D2R


def pane(theta_deg, n=N_GLASS, k_ext=30.0, d=0.006):
    """Single pane, multiple reflections inside, absorption exp(-K d / cos(theta_t)) (Beer's law): (tau, rho, alpha) averaged over the two polarizations.
    theta_deg < 90.  Per polarization with one-surface reflectance r and internal transmittance a: T = (1-r)^2 a / (1 - r^2 a^2), R = r + (1-r)^2 r a^2 / (1 - r^2 a^2)."""
    if theta_deg >= 90.0:
        return 0.0, 1.0, 0.0
    rs, rp, tt = fresnel_unpolarized(theta_deg, n)
    a = math.exp(-k_ext * d / math.cos(tt * D2R))
    tau = rho = 0.0
    for r in (rs, rp):
        den = 1.0 - (r * a) ** 2
        tau += 0.5 * (1.0 - r) ** 2 * a / den
        rho += 0.5 * (r + (1.0 - r) ** 2 * r * a * a / den)
    return tau, rho, 1.0 - tau - rho


def inward_fraction(r_se=0.04, r_si=0.13):
    """N: share of the absorbed solar energy that flows to the room, for a thin pane between film resistances (R_se, R_si of L1-6): h_i/(h_i + h_o)."""
    return r_se / (r_se + r_si)


def shgc_angle(theta_deg, n=N_GLASS, k_ext=30.0, d=0.006, r_se=0.04, r_si=0.13):
    """SHGC = tau + N alpha at an incidence angle (single pane)."""
    tau, _, alpha = pane(theta_deg, n, k_ext, d)
    return tau + inward_fraction(r_se, r_si) * alpha


def shgc_diffuse(n=N_GLASS, k_ext=30.0, d=0.006, steps=900):
    """SHGC for a uniform (isotropic) hemisphere of radiance: integral of SHGC(theta) cos sin over theta 0 ... 90 deg, divided by the integral of cos sin."""
    num = den = 0.0
    for i in range(steps):
        th = (i + 0.5) * 90.0 / steps
        w = math.cos(th * D2R) * math.sin(th * D2R)
        num += shgc_angle(th, n, k_ext, d) * w
        den += w
    return num / den


def iam_ashrae(theta_deg, b=0.05):
    """1 - b (1/cos(theta) - 1), 0 at theta >= 90 or when negative (the form documented for pvlib's ashrae model)."""
    if theta_deg >= 90.0:
        return 0.0
    return max(0.0, 1.0 - b * (1.0 / math.cos(theta_deg * D2R) - 1.0))


def profile_angle(alt, sun_az, wall_az):
    """Vertical profile angle (deg) of the sun on a vertical wall: atan(tan(alt) / cos(sun azimuth - wall azimuth)); 90 when the sun is behind the wall plane."""
    c = math.cos((sun_az - wall_az) * D2R)
    if c <= 1e-9 or alt <= 0.0:
        return 90.0
    return math.atan(math.tan(alt * D2R) / c) / D2R


def sunlit_fraction(prof, depth, gap, height):
    """Sunlit fraction of a window of height h below an overhang of projection P whose underside is a gap g above the window top
    (overhang wide enough that its ends do not matter, flush with the wall): 1 - clip((P tan(profile) - g)/h, 0, 1)."""
    if prof >= 89.999:
        return 0.0
    shade = depth * math.tan(prof * D2R) - gap
    return 1.0 - min(1.0, max(0.0, shade / height))
