#!/usr/bin/env python3
"""HVAC deep dive, loads (S228): L1-9 heat load calculation (the components, design days, heat gain and cooling load), L2-17 peak load and equipment capacity.

Standard library only.  No omc, no network, no third-party weather file.  The only random numbers are seeded generators (random.Random(seed)).  Every outdoor
condition, every internal gain, every schedule and every capacity below is an ASSUMPTION of the pages or a synthetic series; nothing is a measurement and nothing
is a value of a standard or of a national calculation method.  SI units inside (K, W, m, s); temperatures of the pages are in degC where a function name says so.

What is READ (not changed) from the other hvac modules: the layers and U of the wall, roof and window (envelope.py, L1-6; the G of L2-15 is vent.envelope_g()),
the sun and the window (solar.py, L1-7 and L2-14), the humid-air functions and the ventilation load (psychro.py, vent.py), the heat pump (heatpump.py, L2-9
and L2-10, which reads the R134a tables of data/hvac-refcycle-omc/).

Sign: a "load" is the rate at which heat must be removed from the room air to hold its temperature (cooling load, positive) or added (heating load, a negative
sensible load).  A "heat gain" is the rate at which heat enters the room by one path; the radiant part of a gain first warms the room surfaces (the "mass"
node below) and reaches the air later, so the cooling load of one hour is not the heat gain of that hour.
"""
import bisect
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envelope as ev  # noqa: E402
import heatpump as hp  # noqa: E402
import psychro as P  # noqa: E402
import solar as S  # noqa: E402
import vent as V  # noqa: E402

T0 = 273.15

# ---- the room (the one of L1-6 and L2-15: envelope G = 100.8 W/K, floor 40 m2, height 3 m) ---------------------------------------
FLOOR, HEIGHT = 40.0, 3.0
VOLUME = FLOOR * HEIGHT
WINDOW_AREA = 8.0
LAT, LON, TZ = 35.68, 139.77, 9.0       # latitude of the synthetic summer day; the same as solar.py (the location is NOT used for weather data)
T_COOL, PHI_COOL = 26.0, 0.50           # room condition of the cooling design (degC, relative humidity), the one of L1-2 and L2-15
T_HEAT = 20.0                           # room condition of the heating design (degC)
X_OUT_SUMMER = P.x_from_phi(32.0 + T0, 0.60)    # constant outdoor humidity ratio of the summer design day (that of 32 degC, 60 percent)
OCC = tuple(8 <= h < 18 for h in range(24))     # occupied hours: the hour [h, h+1)
N_INF, N_OCC = 0.2, 1.0                         # air changes per hour: infiltration always, total (ventilation + infiltration) when occupied
PEOPLE = 4                                      # 0.1 persons per m2
Q_PERSON_S, Q_PERSON_L = 60.0, 50.0             # W per person; the total 110 W is inside the 108 (seated, quiet) .. 117 (typing) W of the EnergyPlus table [1053]; the split is an assumption
Q_LIGHTS, Q_EQUIP = 10.0 * FLOOR, 10.0 * FLOOR  # W while occupied (10 W/m2 each, assumed)
F_RAD = {'people': 0.30, 'lights': 0.50, 'equip': 0.50, 'solar': 0.70}   # radiant share of each gain: people 0.30 is the EnergyPlus default [1053]; the others are assumptions
C_MASS, UA_MASS = 6.0e6, 480.0                  # J/K, W/K of the mass node (150 kJ/(m2 K) of floor; 160 m2 of surface at 3 W/(m2 K)): assumed, tau = 3.47 h
C_BUILDING = 12.0e6                             # J/K of the whole building as one node (300 kJ/(m2 K) of floor), used only for the warm-up of L2-17: assumed
SAMPLES = 4                                     # sun positions per hour


def envelope_parts():
    """W/K of the wall, roof and window of L1-6 (the same numbers as vent.envelope_g())."""
    wall = ev.u_value(ev.wall('inside'))
    roof = ev.u_value([ev.layer('concrete', 0.15), ev.layer('insulation', 0.10), ev.layer('gypsum', 0.0125)])
    window = ev.u_value([ev.layer('glass', 0.006)])
    return {'wall': 90.0 * wall, 'roof': 40.0 * roof, 'window': WINDOW_AREA * window}


def g_envelope():
    return sum(envelope_parts().values())


def air_changes(h):
    return N_OCC if OCC[h % 24] else N_INF


def g_vent(n_per_h, t_c=0.0):
    """W/K of a ventilation flow of n air changes per hour of the room (dry air at t_c degC, as in L2-15)."""
    return V.vol_heat_capacity(t_c + T0, 0.0) * V.flow_from_ach(n_per_h, VOLUME)


# ---- the sun on the window (solar.py), for any day -------------------------------------------------------------------------------

_GEOM = {}
_SHGC_DIFF = []


def shgc_diffuse():
    if not _SHGC_DIFF:
        _SHGC_DIFF.append(S.shgc_diffuse())
    return _SHGC_DIFF[0]


def month_day(ordinal):
    """(month, day) of the ordinal day 1 ... 365 of a non-leap year."""
    month = bisect.bisect_right(S.CUM_DAYS, ordinal - 1)
    return month, ordinal - S.CUM_DAYS[month - 1]


def geometry(month, day, azimuth, tilt=90.0):
    """Per hour [h, h+1) and per sample: (altitude deg, cos(theta) shgc(theta) of the beam), for a surface (azimuth from south toward west, tilt) at the latitude LAT."""
    key = (month, day, azimuth, tilt)
    if key not in _GEOM:
        dec, eot = S.day_dec_eot(2026, month, day, LON)
        hours = []
        for h in range(24):
            row = []
            for j in range(SAMPLES):
                om = S.hour_angle(h + (j + 0.5) / SAMPLES, LON, TZ, eot)
                alt, _ = S.altitude_azimuth(LAT, dec, om)
                c = S.cos_incidence(S.sun_vector(LAT, dec, om), tilt, azimuth)
                row.append((alt, c * S.shgc_angle(math.degrees(math.acos(min(1.0, c)))) if c > 0.0 and alt > 0.0 else 0.0))
            hours.append(row)
        _GEOM[key] = hours
    return _GEOM[key]


def window_gain(month, day, azimuth, cloud=1.0, tilt=90.0, area=WINDOW_AREA):
    """Hourly mean solar heat gain through the window (W) over the 24 hours [h, h+1): beam cos(theta) SHGC(theta) + (sky + ground) SHGC_diffuse, area * W/m2.

    The sky is the synthetic clear sky of solar.py scaled by the cloudiness factor (1 = clear).  The window is vertical (tilt 90) facing azimuth (from south toward west)."""
    sd = shgc_diffuse()
    cb = math.cos(math.radians(tilt))
    out = []
    for row in geometry(month, day, azimuth, tilt):
        acc = 0.0
        for alt, beam_f in row:
            if alt <= 0.0:
                continue
            dni, dhi = S.sky(alt, cloud)
            ghi = S.ghi_of(dni, dhi, alt)
            acc += dni * beam_f + (dhi * (1.0 + cb) / 2.0 + 0.2 * ghi * (1.0 - cb) / 2.0) * sd
        out.append(area * acc / SAMPLES)
    return out


# ---- one day of the room ----------------------------------------------------------------------------------------------------------

def summer_outdoor(tmax=33.0, tmean=29.0):
    """Hourly mean outdoor temperature (degC) of the synthetic summer design day: tmean + (tmax - tmean) cos(2 pi (h + 0.5 - 15)/24), the highest at 15 h (an assumption)."""
    return [tmean + (tmax - tmean) * math.cos(2 * math.pi * (h + 0.5 - 15.0) / 24.0) for h in range(24)]


def mass_response(rad, c_mass=C_MASS, ua_mass=UA_MASS):
    """Periodic steady state of the mass node held by the room air at a fixed temperature: C d(theta)/dt = rad(t) - UA theta, theta = T_mass - T_air, rad constant in each hour.
    Returns the hourly mean heat flow (W) from the mass node to the air.  c_mass = 0: the radiant part is a load at once."""
    if c_mass <= 0.0:
        return list(rad)
    a = math.exp(-3600.0 / (c_mass / ua_mass))
    ss = [r / ua_mass for r in rad]
    # theta at the start of hour 0 from the closed form of the 24 affine steps theta' = a theta + (1 - a) ss
    acc = 0.0
    for k in range(24):
        acc = a * acc + (1.0 - a) * ss[k]
    theta0 = acc / (1.0 - a ** 24)
    out, th = [], theta0
    for k in range(24):
        th_end = ss[k] + (th - ss[k]) * a
        out.append(rad[k] - c_mass * (th_end - th) / 3600.0)
        th = th_end
    return out


def room_day(t_out, set_c, month=7, day=23, azimuth=90.0, cloud=1.0, c_mass=C_MASS, ua_mass=UA_MASS, gains=True, f_sol=None, phi_in=PHI_COOL,
             x_out=X_OUT_SUMMER, area=WINDOW_AREA, people=PEOPLE, light_equip=1.0, vent_n=None):
    """One day (24 hourly values; the hour h is [h, h+1)) of the room kept at set_c.  Returns a dict of lists in W.

    cond: envelope conduction G (T_out - T_in), through the envelope as steady heat flow (the delay of the wall is NOT included: L2-12).  vent_s, vent_l: the sensible and
    latent load of the outside air (vent.vent_loads; the latent part only when x_out is given and set_c is the cooling set point).  solar: window solar heat gain.
    people_s, lights, equip: internal sensible gains while occupied.  rad: the radiant shares of the gains (F_RAD) that go into the mass node; conv = gains - rad goes
    to the air at once.  load_s: sensible load = cond + vent_s + conv + mass-to-air flow (positive: cooling needed).  load_l: latent load = vent_l + people latent.
    gain_s: sensible heat gain of the hour = cond + vent_s + solar + internal."""
    g = g_envelope()
    fs = F_RAD['solar'] if f_sol is None else f_sol
    sol = window_gain(month, day, azimuth, cloud, area=area) if gains else [0.0] * 24
    cond, vs, vl, ps, li, eq, pl = [], [], [], [], [], [], []
    for h in range(24):
        t = t_out[h]
        cond.append(g * (t - set_c))
        n = air_changes(h) if vent_n is None else vent_n[h]
        q = V.flow_from_ach(n, VOLUME)
        phi_o = min(1.0, P.phi_from_x(t + T0, x_out)) if x_out is not None else 0.0
        ld = V.vent_loads(q, t, phi_o, set_c, phi_in)
        vs.append(ld['sensible'])
        vl.append(ld['latent'] if x_out is not None else 0.0)
        occ = OCC[h] and gains
        ps.append(people * Q_PERSON_S if occ else 0.0)
        pl.append(people * Q_PERSON_L if occ and x_out is not None else 0.0)
        li.append(Q_LIGHTS * light_equip if occ else 0.0)
        eq.append(Q_EQUIP * light_equip if occ else 0.0)
    rad = [F_RAD['people'] * ps[h] + F_RAD['lights'] * li[h] + F_RAD['equip'] * eq[h] + fs * sol[h] for h in range(24)]
    internal = [ps[h] + li[h] + eq[h] for h in range(24)]
    conv = [internal[h] + sol[h] - rad[h] for h in range(24)]
    mass = mass_response(rad, c_mass, ua_mass)
    load_s = [cond[h] + vs[h] + conv[h] + mass[h] for h in range(24)]
    load_l = [vl[h] + pl[h] for h in range(24)]
    return {'cond': cond, 'vent_s': vs, 'vent_l': vl, 'solar': sol, 'people_s': ps, 'people_l': pl, 'lights': li, 'equip': eq, 'rad': rad, 'conv': conv, 'mass': mass,
            'internal': internal, 'gain_s': [cond[h] + vs[h] + sol[h] + internal[h] for h in range(24)], 'load_s': load_s, 'load_l': load_l,
            'load': [load_s[h] + load_l[h] for h in range(24)]}


def peak(series):
    """(maximum, index of the first hour that has it)."""
    m = max(series)
    return m, series.index(m)


# ---- the heating design (L1-9) -----------------------------------------------------------------------------------------------------

def heating_design(t_design, n=N_OCC, set_c=T_HEAT):
    """Steady design heating load (W): (G + G_vent) (set - t_design), no solar, no internal gain, ventilation sensible only (no humidification)."""
    return (g_envelope() + g_vent(n, t_design)) * (set_c - t_design)


def winter_outdoor(tmean=1.0, amp=4.0):
    """Hourly mean outdoor temperature (degC) of the synthetic winter day: tmean + amp cos(2 pi (h + 0.5 - 15)/24), the lowest at 3 h (an assumption)."""
    return [tmean + amp * math.cos(2 * math.pi * (h + 0.5 - 15.0) / 24.0) for h in range(24)]


# ---- the warm-up of the building (10 chapter RC, one node) (L2-17) -----------------------------------------------------------------

def warmup_power(t_out, t_set, hours_off, hours_warm, g_night, c=C_BUILDING):
    """Constant heating power (W) that brings the one-node building from the temperature it has after hours_off hours without heating (it started at t_set) back to t_set
    after hours_warm hours: C dT/dt = G (T_out - T) + Q.  Returns (Q, T at the start of the warm-up)."""
    tau = c / g_night / 3600.0
    t_start = t_out + (t_set - t_out) * math.exp(-hours_off / tau)
    e = math.exp(-hours_warm / tau)
    q = g_night * ((t_set - t_out) - (t_start - t_out) * e) / (1.0 - e)
    return q, t_start


def intermittent_energy(t_out, t_set, hours_warm, g_night, g_day, c=C_BUILDING, occupied_hours=10.0):
    """Heat (kWh) of one day with the heating off after the occupied period and a warm-up of hours_warm hours, against continuous heating at t_set all day."""
    off = 24.0 - occupied_hours - hours_warm
    q, _ = warmup_power(t_out, t_set, off, hours_warm, g_night, c)
    e_int = (q * hours_warm + g_day * (t_set - t_out) * occupied_hours) / 1000.0
    e_cont = (g_night * (t_set - t_out) * (24.0 - occupied_hours) + g_day * (t_set - t_out) * occupied_hours) / 1000.0
    return {'q_warm': q, 'e_int': e_int, 'e_cont': e_cont}


# ---- synthetic years, design temperatures (L2-17) --------------------------------------------------------------------------------

def year_temps(seed, tmean=16.0, amp_year=10.5, amp_day=3.5, sigma=2.0, rho=0.7, cold_day=24):
    """Hourly outdoor temperatures (degC) and a cloudiness factor per day of a synthetic year: yearly and daily sine waves (the daily one scaled by the cloudiness) and a
    seeded AR(1) daily offset.  8760 values.  Synthetic: no weather file."""
    rnd = random.Random(seed)
    off, clouds = 0.0, []
    temps = []
    for d in range(365):
        off = rho * off + rnd.gauss(0.0, sigma)
        cl = 1.0 if rnd.random() < 0.35 else 0.15 + 0.65 * rnd.random()
        clouds.append(cl)
        for h in range(24):
            temps.append(tmean - amp_year * math.cos(2 * math.pi * (d - cold_day) / 365.0) + off
                         + (1.0 + 0.5 * (cl - 0.6)) * amp_day * math.sin(2 * math.pi * (h + 0.5 - 9.0) / 24.0))
    return temps, clouds


def exceed_temp(temps, p):
    """Temperature that is exceeded in a share p of the hours: the ceil(p n)-th largest value."""
    k = math.ceil(p * len(temps))
    return sorted(temps, reverse=True)[k - 1]


def below_temp(temps, p):
    """Temperature that is undershot in a share p of the hours: the ceil(p n)-th smallest value."""
    k = math.ceil(p * len(temps))
    return sorted(temps)[k - 1]


def annual_cooling(seed, c_mass=C_MASS, ua_mass=UA_MASS):
    """Sensible cooling load (W) of every hour of a synthetic year at the room of the pages (west window, set 26 degC, occupied 8-18 h): the day model with that day's
    temperatures and cloudiness.  Only the sensible load; the outdoor humidity is not modelled (x_out=None).  Returns (loads, temps)."""
    temps, clouds = year_temps(seed)
    loads = []
    for d in range(365):
        month, day = month_day(d + 1)
        r = room_day(temps[24 * d: 24 * d + 24], T_COOL, month, day, 90.0, clouds[d], c_mass, ua_mass, x_out=None)
        loads.extend(r['load_s'])
    return loads, temps


# ---- simultaneity -----------------------------------------------------------------------------------------------------------------

def simultaneity(rooms):
    """(peak of the sum of the hourly loads, sum of the peaks, ratio) for a list of 24-hour load series (W)."""
    total = [sum(r[h] for r in rooms) for h in range(24)]
    return max(total), sum(max(r) for r in rooms), max(total) / sum(max(r) for r in rooms)


# ---- oversizing (L2-17), reading heatpump.py ------------------------------------------------------------------------------------

def rated_for_design(t_design_c, k, g_kw_per_k=0.3, tb_c=15.0):
    """Rated capacity (kW at 7 degC outdoor, 35 degC supply water: the rating point of heatpump.py) of a heat pump whose capacity at the design outdoor temperature (on
    the heating curve of heatpump.season) is k times the design load g (tb - t_design).  Returns (rated kW, design load kW)."""
    q_d = g_kw_per_k * (tb_c - t_design_c)
    t = t_design_c + T0
    tw = hp.c2k(min(60.0, max(30.0, 45.0 - t_design_c)))
    pt = hp.heating_point(t, tw)
    vsw = hp.vsw_for(k * q_d * 1000.0, pt)
    rated = hp.duty(hp.heating_point(hp.c2k(7.0), hp.c2k(35.0)), vsw)['Q_h'] / 1000.0
    return rated, q_d


def plr_histogram(clim, rated_kw, g_kw_per_k=0.3, tb_c=15.0, edges=(0.2, 0.4, 0.6, 0.8)):
    """Shares of the heating hours (load > 0) whose load factor (load / capacity) falls below 0.2, 0.2-0.4, ..., and the share of hours with the load at or above the capacity
    (backup heater).  The capacity of each hour is that of heatpump.heating_point on the heating curve."""
    vsw = hp.sized_vsw(hp.ETA, rated_kw)
    counts = [0] * (len(edges) + 2)
    n = 0
    for Toa, _ in clim:
        load = g_kw_per_k * (hp.c2k(tb_c) - Toa)
        if load <= 0:
            continue
        tw = hp.c2k(min(60.0, max(30.0, 45.0 - (Toa - T0))))
        cap = hp.duty(hp.heating_point(Toa, tw), vsw)['Q_h'] / 1000.0
        n += 1
        if load >= cap:
            counts[-1] += 1
        else:
            counts[bisect.bisect_right(edges, load / cap)] += 1
    return [c / n for c in counts]


# ---- helpers for the pages ------------------------------------------------------------------------------------------------------

def window_lag(azimuth, c_mass, ua_mass, month=7, day=23, f_sol=None):
    """The window alone: (solar heat gain per hour, cooling load per hour) in W.  The share f_sol of the gain is radiant and goes through the mass node, the rest is
    convective; c_mass = 0 gives load = gain."""
    fs = F_RAD['solar'] if f_sol is None else f_sol
    w = window_gain(month, day, azimuth)
    if c_mass <= 0.0:
        return w, list(w)
    m = mass_response([fs * x for x in w], c_mass, ua_mass)
    return w, [(1.0 - fs) * w[h] + m[h] for h in range(24)]


def design_day_peak(t_design, azimuth=90.0, c_mass=C_MASS, ua_mass=UA_MASS):
    """Peak sensible cooling load (W) of the clear summer design day whose highest hourly temperature is t_design (degC) and whose mean is 4 K lower (an assumption)."""
    return max(room_day(summer_outdoor(t_design, t_design - 4.0), T_COOL, azimuth=azimuth, c_mass=c_mass, ua_mass=ua_mass, x_out=None)['load_s'])


def shortage_hours(loads, capacity):
    """Occupied hours of a year (8760 hourly loads, W) whose load is above the capacity, and the number of occupied hours."""
    occ = [x for i, x in enumerate(loads) if OCC[i % 24]]
    return sum(1 for x in occ if x > capacity), len(occ)

