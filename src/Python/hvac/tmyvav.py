#!/usr/bin/env python3
"""HVAC deep dive, the weather reader and a small air handling system (S235): L3-6 ReaderTMY3, L3-7 an AHU with two VAV branches.

Standard library only.  This module is the Python side of two omc experiments (src/Modelica/hvac-experiments/tmyvav/TmyVavExperiments.mo):

* weather: a SYNTHETIC year (src/Python/hvac/solar.py, Tokyo latitude and longitude, assumed weather) written in the layout of the Buildings .mos
  weather files, and the formulas that Buildings 12.1.2 uses for the time conversion, the declination, the equation of time and the sky temperature.
  The formulas are copies of the library source, so a match with omc is a check of the implementation (a copy against the original),
  not an independent check of the formulas.
* the air side: the fan curve of Buildings.Fluid.Movers.Preconfigured.SpeedControlled_y (three points from the nominal values, a monotone cubic Hermite
  spline), the exponential damper of Buildings.Fluid.Actuators.Dampers.Exponential, and the flow split of two branches behind one duct node.

No omc, no network, no third-party weather file is read here.  Units: SI (K, Pa, kg/s, W/m2), angles in rad unless a name says deg.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solar  # noqa: E402

# --- the synthetic year and the Buildings .mos layout ---------------------------------------------------------------------------------

LAT, LON, TZ, ALT = 35.68, 139.77, 9.0, 10.0
HOUR = 3600.0
NCOL = 30       # time + 29 data columns of a Buildings TMY3 .mos table


def synthetic_rows(seed=7):
    """The synthetic hourly year of L1-8 (solar.synthetic_year): temperature at the stamped time, irradiance as the mean over the hour ending at the stamp."""
    return solar.synthetic_year(LAT, LON, TZ, 2026, seed, 6)


def table_rows(rows):
    """The 8760 rows of the .mos table as lists of 30 floats.  Row k (k >= 1) at time 3600 k holds the record stamped hour k of the year (the hour ending at that time);
    row 0 at time 0 repeats row 1 (the converter of the Buildings library does the same and drops the record stamped 24:00 on 31 December)."""
    out = []
    for i in range(len(rows) - 1):
        r = rows[i]
        dew = solar.dew_point_c(r['temp_c'], r['rh'])
        line = [(i + 1) * HOUR, round(r['temp_c'], 2), round(dew, 2), round(r['rh']), 101325, 0, 0, 300.0, round(r['ghi'], 1), round(r['dni'], 1), round(r['dhi'], 1),
                0, 0, 0, 0, 0, 2.0, 5, 5, 20.0, 2000, 9, 999999999, 30, 0.05, 0, 0, 0.2, 999.0, 99.0]
        out.append(line)
    first = list(out[0])
    first[0] = 0.0
    return [first] + out


def fmt(x):
    x = float(x)
    return '%d' % x if x == int(x) else ('%.3f' % x).rstrip('0').rstrip('.')


def mos_text(table, name='Synthetic'):
    """A Buildings-style .mos: '#1', 'double tab1(n,30)', the header comment lines the reader parses (#LOCATION ...), then tab separated rows."""
    n = len(table)
    head = ['#1', 'double tab1(%d,%d)' % (n, NCOL),
            '#LOCATION,%s,-,JPN,SYNTHETIC-TEACHING-DATA,000000,%g,%g,%g,%g' % (name, LAT, LON, TZ, ALT),
            '#COMMENTS 1,SYNTHETIC data made by src/Python/hvac/tmyvav.py for teaching. Not a measurement. Not any station.',
            '#COMMENTS 2,Column order of the Buildings TMY3 .mos tables; columns 12 to 15 and 22 to 30 are placeholders.',
            '#C1 Time in seconds. Beginning of a year is 0s.']
    lines = ['\t'.join(fmt(x) for x in row) for row in table]
    return '\n'.join(head + lines) + '\n'


def short_table(table, days):
    """The first `days` days of a table, rows 0 ... 24 days (the last row is at the start of day days+1)."""
    return table[:24 * days + 1]


def parse_mos(text):
    """Table rows (lists of floats) of a .mos text, header lines skipped."""
    rows = []
    for line in text.splitlines():
        if line and not line.startswith('#') and not line.startswith('double'):
            rows.append([float(x) for x in line.split('\t') if x.strip()])
    return rows


# --- how the reader turns the table into signals ---------------------------------------------------------------------------------------

def interp_linear(times, values, u):
    """Linear interpolation, constant outside (u inside the table in every use here)."""
    if u <= times[0]:
        return values[0]
    if u >= times[-1]:
        return values[-1]
    k = int((u - times[0]) // (times[1] - times[0]))
    k = min(k, len(times) - 2)
    w = (u - times[k]) / (times[k + 1] - times[k])
    return values[k] * (1.0 - w) + values[k + 1] * w


def column(table, j):
    """Column j (1 = time) of a table."""
    return [r[j - 1] for r in table]


def read_at(table, j, t, shift=0.0, kind='linear'):
    """Value of column j at clock time t.  shift = 1800 is the half-hour shift ReaderTMY3 applies to the three irradiance columns (9 to 11).
    Only kind 'linear' is implemented; the reader itself interpolates with CombiTable1Ds smoothness ContinuousDerivative."""
    if kind != 'linear':
        raise ValueError(kind)
    return interp_linear(column(table, 1), column(table, j), t + shift)


# --- the time and sun formulas of Buildings.BoundaryConditions (v12.1.2) ------------------------------------------------------------

def bld_declination(t):
    """Declination (rad) of Buildings.BoundaryConditions.SolarGeometry.BaseClasses.Declination: asin(-sin 23.45 deg cos((t/86400 + 10) 2 pi/365.25)); t clock seconds."""
    k1 = math.sin(math.radians(23.45))
    k2 = 2.0 * math.pi / 365.25
    return math.asin(-k1 * math.cos((t / 86400.0 + 10.0) * k2))


def bld_equation_of_time(t):
    """Equation of time in seconds of WeatherData.BaseClasses.EquationOfTime (apparent minus mean solar time)."""
    bt = math.pi * ((t + 86400.0) / 86400.0 - 81.0) / 182.0
    return 60.0 * (9.87 * math.sin(2.0 * bt) - 7.53 * math.cos(bt) - 1.5 * math.sin(bt))


def bld_local_civil_time(t, lon_deg, tz_hours):
    """LocalCivilTime: clock time - time zone + lon 43200/pi (seconds; lon in rad inside the source)."""
    return t - tz_hours * 3600.0 + math.radians(lon_deg) * 43200.0 / math.pi


def bld_solar_time(t, lon_deg, tz_hours):
    return bld_local_civil_time(t, lon_deg, tz_hours) + bld_equation_of_time(t)


def bld_solar_hour_angle(sol_tim):
    return (sol_tim / 3600.0 - 12.0) * 2.0 * math.pi / 24.0


def bld_altitude(t, lat_deg=LAT, lon_deg=LON, tz_hours=TZ):
    """Solar altitude (rad) as the reader computes it: pi/2 - zenith, zenith from the declination, the hour angle of the solar time and the latitude."""
    lat = math.radians(lat_deg)
    dec = bld_declination(t)
    ha = bld_solar_hour_angle(bld_solar_time(t, lon_deg, tz_hours))
    zen = math.acos(math.cos(lat) * math.cos(dec) * math.cos(ha) + math.sin(lat) * math.sin(dec))
    return math.pi / 2.0 - zen


def clock_to_ymdh(t):
    """(month, day, hours) of clock seconds t of a 365 day year."""
    day = int(t // 86400.0)
    hours = (t - day * 86400.0) / 3600.0
    month = max(i for i in range(12) if solar.CUM_DAYS[i] <= day) + 1
    return month, day - solar.CUM_DAYS[month - 1] + 1, hours


def ref_altitude(t, lat_deg=LAT, lon_deg=LON, tz_hours=TZ, year=2026):
    """Altitude (rad) of the reference position of solar.py (the low-precision Almanac algorithm) at clock seconds t."""
    mo, d, h = clock_to_ymdh(t)
    return math.radians(solar.sun_at(lat_deg, lon_deg, tz_hours, year, mo, d, h)['alt'])


def ref_eot_seconds(t, lon_deg=LON, tz_hours=TZ, year=2026):
    mo, d, h = clock_to_ymdh(t)
    return solar.sun_at(LAT, lon_deg, tz_hours, year, mo, d, h)['eot'] * 60.0


def ref_declination(t, year=2026):
    mo, d, h = clock_to_ymdh(t)
    return math.radians(solar.sun_at(LAT, LON, TZ, year, mo, d, h)['dec'])


def altitude_from(dec, eot_s, t, lat_deg=LAT, lon_deg=LON, tz_hours=TZ):
    """Altitude (rad) from a given declination (rad) and equation of time (s): the reader's geometry with the two inputs replaced."""
    lat = math.radians(lat_deg)
    ha = bld_solar_hour_angle(bld_local_civil_time(t, lon_deg, tz_hours) + eot_s)
    zen = math.acos(math.cos(lat) * math.cos(dec) * math.cos(ha) + math.sin(lat) * math.sin(dec))
    return math.pi / 2.0 - zen


# --- sky temperature (BlackBody) ---------------------------------------------------------------------------------------------------------

def bld_sky_temperature(t_dry, t_dew, n_opa):
    """Black-body sky temperature (K) of Buildings.BoundaryConditions.SkyTemperature.BlackBody, option TemperaturesAndSkyCover (smoothMin replaced by min).
    n_opa in 0 ... 1."""
    t_d = min(t_dry, t_dew)
    n10 = 10.0 * n_opa
    eps = (0.787 + 0.764 * math.log(t_d / 273.15)) * (1.0 + 0.0224 * n10 - 0.0035 * n10 ** 2 + 0.00028 * n10 ** 3)
    return t_dry * eps ** 0.25


def sky_from_ir(h_ir):
    """Sky temperature (K) from the horizontal infrared irradiation (W/m2), option HorizontalRadiation: (H/sigma)^(1/4)."""
    return (h_ir / 5.670374419e-8) ** 0.25


# --- the underlying instantaneous irradiance of the synthetic year (the "truth" the hourly rows were averaged from) ---------------------------------

class Truth:
    """Instantaneous synthetic global horizontal irradiance (W/m2) at clock seconds t, from the same model as solar.synthetic_year (same seed, same declination and
    equation of time per day).  The hourly rows are the means of this function over the hour ending at the stamp."""

    def __init__(self, seed=7, year=2026):
        self.clouds = solar.day_cloudiness(365, seed)
        self.year = year
        self.cache = {}

    def ghi(self, t):
        day = int(t // 86400.0)
        mo, d, hours = clock_to_ymdh(t)
        if day not in self.cache:
            self.cache[day] = solar.day_dec_eot(self.year, mo, d, LON)
        dec, eot = self.cache[day]
        alt, _, dni, dhi = solar.minute_state(LAT, LON, TZ, dec, eot, hours, self.clouds[day])
        return solar.ghi_of(dni, dhi, alt)


# --- the air side: fan curve, exponential damper, duct resistances, two branches ------------------------------------------------------------------

import nominal as nm  # noqa: E402  (bld_dp_flow: the regularized dp = f(m_flow) of Buildings PressureDrop and dampers)

RHO_AIR = 1.2                       # Buildings.Media.Air: d = dStp p/pStp = 1.2 kg/m3 at 101325 Pa for every temperature
DELTA_M = 0.3                       # PressureDrop.deltaM and Dampers.deltaM default
SIGMA_TOL = 1e-12


def spline_derivatives(x, y):
    """Buildings.Utilities.Math.Functions.splineDerivatives with ensureMonotonicity = true (end points one-sided, inner points the mean of the two secants,
    then the Fritsch-Carlson limit alpha^2 + beta^2 <= 9)."""
    n = len(x)
    delta = [(y[i + 1] - y[i]) / (x[i + 1] - x[i]) for i in range(n - 1)]
    d = [delta[0]] + [(delta[i - 1] + delta[i]) / 2.0 for i in range(1, n - 1)] + [delta[-1]]
    for i in range(n - 1):
        if abs(delta[i]) < 1e-60:
            d[i] = 0.0
            d[i + 1] = 0.0
        else:
            a, b = d[i] / delta[i], d[i + 1] / delta[i]
            if a * a + b * b > 9.0:
                tau = 3.0 / math.sqrt(a * a + b * b)
                d[i], d[i + 1] = delta[i] * a * tau, delta[i] * b * tau
    return d


def hermite_linear_extrapolation(x, x1, x2, y1, y2, y1d, y2d):
    """cubicHermiteLinearExtrapolation: a cubic Hermite spline on [x1, x2], straight continuation with the end slopes outside."""
    if x <= x1:
        return y1 + (x - x1) * y1d
    if x >= x2:
        return y2 + (x - x2) * y2d
    h = x2 - x1
    t = (x - x1) / h
    h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h00 * y1 + h10 * h * y1d + h01 * y2 + h11 * h * y2d


def fan_curve_points(m_nom, dp_nom, rho=RHO_AIR):
    """The three points of Buildings.Fluid.Movers.Preconfigured.SpeedControlled_y for a gas: V = m_nom/rho {0, 1, 2}, dp = dp_nom {1.12, 1, 0}."""
    v = m_nom / rho
    return [0.0, v, 2.0 * v], [1.12 * dp_nom, dp_nom, 0.0]


def fan_dp(v_flow, m_nom, dp_nom, speed=1.0, rho=RHO_AIR):
    """Pressure rise (Pa) at volume flow v_flow (m3/s) and relative speed r_N: dp = r^2 s(V/r) with s the monotone cubic Hermite spline of the three points
    (Characteristics.pressure for r_N > 0.05)."""
    xs, ys = fan_curve_points(m_nom, dp_nom, rho)
    d = spline_derivatives(xs, ys)
    rat = v_flow / speed
    i = 0
    for j in range(len(xs) - 1):
        if rat > xs[j]:
            i = j
    return speed ** 2 * hermite_linear_extrapolation(rat, xs[i], xs[i + 1], ys[i], ys[i + 1], d[i], d[i + 1])


def damper_ksqrt(y, dp_dam, a=-1.51, b=0.105 * 90.0, yl=15.0 / 90.0, yu=55.0 / 90.0, k1=0.45, leak=1e-4):
    """sqrt of the loss coefficient of Buildings.Fluid.Actuators.BaseClasses.exponentialDamper: exp(a + b (1 - y)) between yL and yU, quadratic fits of
    ln k outside.  The quadratic coefficients cL and cU are those of PartialDamperExponential (k0 = k1 / l^2, from kDamMin = l kDamMax)."""
    k0 = k1 / leak ** 2
    ln0, ln1 = math.log(k0), math.log(k1)
    cl = [(ln0 - b - a) / yl ** 2, (-b * yl - 2 * ln0 + 2 * b + 2 * a) / yl, ln0]
    den = yu ** 2 - 2 * yu + 1
    cu = [(ln1 - a) / den, (-b * yu ** 2 - 2 * ln1 * yu - (-2 * b - 2 * a) * yu - b) / den,
          (ln1 * yu ** 2 + b * yu ** 2 + (-2 * b - 2 * a) * yu + b + a) / den]
    yc = min(1.0, max(0.0, y))
    if y < yl:
        return math.sqrt(math.exp(cl[2] + yc * (cl[1] + yc * cl[0])))
    if y > yu:
        return math.sqrt(math.exp(cu[2] + yc * (cu[1] + yc * cu[0])))
    return math.sqrt(math.exp(a + b * (1.0 - y)))


def damper_k(y, m_nom, dp_dam, k1=0.45, **kw):
    """Flow coefficient k = m_flow/sqrt(dp) of the damper at opening y: m_nom sqrt(k1/dpDamper_nominal)/sqrt(loss coefficient).  The face area and the density
    cancel, so k(1) = m_nom/sqrt(dpDamper_nominal)."""
    return m_nom * math.sqrt(k1 / dp_dam) / damper_ksqrt(y, dp_dam, k1=k1, **kw)


def resistance_dp(m, k, m_nom, delta_m=DELTA_M):
    """dp = f(m_flow) of a Buildings PressureDrop or damper: (m/k)^2 above deltaM m_nom, the C2 polynomial inside."""
    return nm.bld_dp_flow(m, k, delta_m * m_nom)


def _bisect(f, lo, hi, n=200):
    flo = f(lo)
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


class Vav:
    """The model VavBase of TmyVavExperiments.mo: fan -> coil -> main duct -> node -> two branches (damper + duct) ending at ambient pressure.
    All pressures are gauge pressures above the ambient 101325 Pa, flows in kg/s."""

    def __init__(self, m_br=0.3, f_dam=1.0, dp_dam=40.0, dp_br=60.0, dp_main=80.0, dp_coil=50.0, rho=RHO_AIR, delta_m=DELTA_M):
        self.delta_m = delta_m
        self.m_br, self.f_dam, self.dp_dam, self.dp_br, self.dp_main, self.dp_coil, self.rho = m_br, f_dam, dp_dam, dp_br, dp_main, dp_coil, rho
        self.m_nom = 2.0 * m_br
        self.dp_fan_nom = dp_coil + dp_main + dp_dam + dp_br

    def branch_dp(self, m, y):
        """Damper plus duct behind it at mass flow m."""
        k_d = damper_k(y, self.f_dam * self.m_br, self.dp_dam)
        k_b = self.m_br / math.sqrt(self.dp_br)
        return resistance_dp(m, k_d, self.f_dam * self.m_br, self.delta_m) + resistance_dp(m, k_b, self.m_br, self.delta_m)

    def branch_flow(self, p_node, y):
        """Mass flow of a branch at node pressure p_node (Pa above ambient)."""
        hi = 2.0 * self.m_br
        return _bisect(lambda m: self.branch_dp(m, y) - p_node, 0.0, hi) if p_node > 0 else 0.0

    def main_dp(self, m):
        """Coil plus main duct at total mass flow m."""
        k_c = self.m_nom / math.sqrt(self.dp_coil)
        k_m = self.m_nom / math.sqrt(self.dp_main)
        return resistance_dp(m, k_c, self.m_nom, self.delta_m) + resistance_dp(m, k_m, self.m_nom, self.delta_m)

    def fan_dp_at(self, m, speed=1.0):
        return fan_dp(m / self.rho, self.m_nom, self.dp_fan_nom, speed, self.rho)

    def solve_fixed_speed(self, y1, y2, speed=1.0):
        """Fan at a fixed speed: the node pressure is where the fan pressure minus the main losses equals the branch pressure."""
        def total(p):
            return self.branch_flow(p, y1) + self.branch_flow(p, y2)

        def residual(p):
            m = total(p)
            return self.fan_dp_at(m, speed) - self.main_dp(m) - p
        p = _bisect(residual, 0.0, 1.2 * self.dp_fan_nom)
        m1, m2 = self.branch_flow(p, y1), self.branch_flow(p, y2)
        return {'m1': m1, 'm2': m2, 'm_fan': m1 + m2, 'p_node': p, 'dp_fan': self.fan_dp_at(m1 + m2, speed)}

    def _p_node_at(self, y1, y2, speed):
        """Node pressure of the fixed-speed fan like solve_fixed_speed, but with a bracket wide enough for speeds up to the held-pressure limit."""
        def residual(p):
            m = self.branch_flow(p, y1) + self.branch_flow(p, y2)
            return self.fan_dp_at(m, speed) - self.main_dp(m) - p
        return _bisect(residual, 0.0, 4.0 * self.dp_fan_nom)

    def solve_held_pressure(self, y1, y2, p_set):
        """An ideal controller keeps the node at p_set: each branch flow follows from p_set alone; the speed that gives the needed fan pressure follows."""
        m1, m2 = self.branch_flow(p_set, y1), self.branch_flow(p_set, y2)
        m = m1 + m2
        need = p_set + self.main_dp(m)
        lo, hi = 0.2, 1.5
        f = lambda r: self.fan_dp_at(m, r) - need
        held = f(lo) <= 0.0 <= f(hi)
        # held is False when p_set is out of reach in [lo, hi]: the speed is then the end value and p_node_actual is the pressure the fan really gives there
        speed = _bisect(f, lo, hi) if held else (lo if f(lo) > 0.0 else hi)
        p_actual = p_set if held else self._p_node_at(y1, y2, speed)
        return {'m1': m1, 'm2': m2, 'm_fan': m, 'p_node': p_set, 'dp_fan': need, 'speed': speed, 'held': held, 'p_node_actual': p_actual}
