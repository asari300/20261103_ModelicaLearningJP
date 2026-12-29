#!/usr/bin/env python3
"""S265 audit: the exact quantities of the events pages, computed again without src/Python/language/language_events.py.

How this differs from the writer's module:
  * the thermostat is not a list of "segments": the switching times are the cumulative sums of  tau * log1p(...)  stretches that are written from the
    ODE  C T' = Q h + G (Tout - T)  (a stretch from a to b, target Tinf: t = tau * log((Tinf - a)/(Tinf - b)) is evaluated with log1p of the relative gap);
    T(t) is found by bisection over the switching times; the on-time is the sum of the on stretches (cumulative).
  * the proportional band: its three stretches are written from the ODE with the time constant and the equilibrium of the band written as separate numbers.
  * the smooth step (time and state): there is no antiderivative here.  The time version is the Duhamel integral  T(t) = integral of P(s)/C exp(-(t - s)/tau) ds
    by composite 5-point Gauss-Legendre on every subinterval between the break points (t1 - h, t1 + h); the state version (RampSmoothStep) is RK4 with dt = 0.25 s
    written for the variable x directly.
  * the duty limit: written as the limit of rise/(rise + fall) for a band of width d around c, with d -> 0.
The rows of omc (omc_recheck.json, local omc 1.28.0-dev.beta.2) are compared with them on EVERY row.  Writes indep_numbers.csv (quantity,value).  Standard library only.
"""
import bisect
import csv
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
C, G, TOUT, Q = 2e5, 50.0, 0.0, 500.0
TAU = C / G
TINF_ON, TINF_OFF = TOUT + Q / G, TOUT


def stretch_up(a, b):
    """time to go from a to b toward TINF_ON (heater on), written with log1p of the relative gap (b - a)/(TINF_ON - b)."""
    return -TAU * math.log1p(-(b - a) / (TINF_ON - a))


def stretch_down(a, b):
    """time to go from a down to b toward TINF_OFF (heater off)."""
    return -TAU * math.log1p(-(a - b) / (a - TINF_OFF))


def thermostat(lo, hi, t_end=20000.0):
    """switching times [t1, t2, ...] (before t_end), the temperature at each of them, and whether the heater is on after it.  T(0) = 0 < lo so the heater is on."""
    times, temps, on_after = [], [], []
    t, on = 0.0, True
    temp = 0.0
    while True:
        dt = stretch_up(temp, hi) if on else stretch_down(temp, lo)
        t += dt
        if t >= t_end:
            break
        temp = hi if on else lo
        on = not on
        times.append(t)
        temps.append(temp)
        on_after.append(on)
    return times, temps, on_after


def T_at(t, lo, hi):
    times, temps, on_after = thermostat(lo, hi, max(t, 1.0) + 1e-9)
    i = bisect.bisect_right(times, t)
    t0 = times[i - 1] if i else 0.0
    start = temps[i - 1] if i else 0.0
    on = on_after[i - 1] if i else True
    target = TINF_ON if on else TINF_OFF
    return target + (start - target) * math.exp(-(t - t0) / TAU)


def on_time_at(t, lo, hi):
    times, _, on_after = thermostat(lo, hi, t + 1e-9)
    total, prev, on = 0.0, 0.0, True
    for s, o in zip(times, on_after):
        if s >= t:
            break
        total += (s - prev) if on else 0.0
        prev, on = s, o
    total += (t - prev) if on else 0.0
    return total


def band_row(lo, hi):
    times, _, on_after = thermostat(lo, hi, 20000.0)
    rise, fall = stretch_up(lo, hi), stretch_down(hi, lo)
    return len(times), sum(1 for o in on_after if o), rise + fall, rise / (rise + fall)


def duty_limit_numbers():
    """duty(c, d) for a band [c - d/2, c + d/2]: tends to c / TINF_ON as d -> 0 (rise ~ tau d/(TINF_ON - c), fall ~ tau d/c)."""
    out = []
    for d in (3.0, 1.0, 0.2, 0.1, 1e-2, 1e-4):
        c = 4.5
        rise, fall = stretch_up(c - d / 2, c + d / 2), stretch_down(c + d / 2, c - d / 2)
        out.append((d, rise / (rise + fall)))
    return out


# --- L2-7 -------------------------------------------------------------------------------------------------------------------------------------------

def ramp_T(t, ts=4.0, w=0.5):
    """full power until a = ts - w, then  T' = -(T - eq)/tau2  with tau2 = C/(G + k), eq = k (ts + w)/(G + k), k = Q/(2w)."""
    a, k = ts - w, Q / (2 * w)
    ta = -TAU * math.log1p(-a / TINF_ON)
    if t <= ta:
        return TINF_ON * -math.expm1(-t / TAU)
    eq, tau2 = k * (ts + w) / (G + k), C / (G + k)
    return eq + (a - eq) * math.exp(-(t - ta) / tau2)


def ramp_eq(ts=4.0, w=0.5):
    k = Q / (2 * w)
    return k * (ts + w) / (G + k)


def sstep(x):
    return 0.0 if x <= 0 else (1.0 if x >= 1 else x * x * (3 - 2 * x))


def smoothstep_series(times, ts=4.0, w=0.5, dt=0.25):
    """RK4 for T' = (Q (1 - sstep((T - (ts - w))/(2w))) - G T)/C, dt = 0.25 s, sampled at the (sorted) times."""
    def f(T):
        return (Q * (1 - sstep((T - (ts - w)) / (2 * w))) - G * T) / C

    T, now, out = 0.0, 0.0, []
    for t in times:
        while now < t - 1e-12:
            h = min(dt, t - now)
            k1 = f(T)
            k2 = f(T + h / 2 * k1)
            k3 = f(T + h / 2 * k2)
            k4 = f(T + h * k3)
            T += h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            now += h
        out.append(T)
    return out


def smoothstep_equilibrium(ts=4.0, w=0.5):
    """Newton on  F(T) = Q (1 - sstep(x)) - G T = 0,  x = (T - (ts - w))/(2 w)."""
    T = ts
    for _ in range(60):
        x = (T - (ts - w)) / (2 * w)
        F = Q * (1 - sstep(x)) - G * T
        dF = -Q * (6 * x - 6 * x * x) / (2 * w) - G if 0 < x < 1 else -G
        T -= F / dF
    return T


GL5 = ((0.0, 0.5688888888888889), (-0.5384693101056831, 0.4786286704993665), (0.5384693101056831, 0.4786286704993665),
       (-0.9061798459386640, 0.2369268850561891), (0.9061798459386640, 0.2369268850561891))


def duhamel(t_end, force, breaks, pieces=40):
    """T(t_end) = integral_0^t_end force(s)/C * exp(-(t_end - s)/tau) ds by composite Gauss-Legendre 5 points; `breaks` are where force is not smooth."""
    pts = sorted(set([0.0, t_end] + [b for b in breaks if 0 < b < t_end]))
    total = 0.0
    for a, b in zip(pts, pts[1:]):
        n = pieces
        for i in range(n):
            lo, hi = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            mid, half = (lo + hi) / 2, (hi - lo) / 2
            total += half * sum(w * force(mid + half * x) / C * math.exp(-(t_end - (mid + half * x)) / TAU) for x, w in GL5)
    return total


def step_force(t1):
    return lambda s: Q if s < t1 else 0.0


def smooth_force(t1, h):
    return lambda s: Q * (1 - sstep((s - (t1 - h)) / (2 * h)))


def main():
    rec = json.loads((HERE / 'omc_recheck.json').read_text(encoding='utf-8'))['runs']
    out = []

    def add(name, value):
        out.append((name, f'{value:.10g}' if isinstance(value, float) else value))

    # 1. the thermostat: the four bands
    for lo, hi, key in ((3.0, 6.0, 'ThermoWhen'), (4.0, 5.0, 'ThermoWhen(Tlow=4,Thigh=5)'), (4.4, 4.6, 'ThermoWhen(Tlow=4.4,Thigh=4.6)'), (4.45, 4.55, 'ThermoWhen(Tlow=4.45,Thigh=4.55)')):
        n, ons, period, duty = band_row(lo, hi)
        r = rec[key]
        s = r['series']
        add(f'{key} switchings', n)
        add(f'{key} switch-ons', ons)
        add(f'{key} period', period)
        add(f'{key} duty', duty)
        add(f'{key} on-time at 20000 (exact)', on_time_at(20000.0, lo, hi))
        add(f'{key} onTime last (omc)', s['onTime'][-1])
        add(f'{key} rows', len(s['time']))
        add(f'{key} max |T omc - exact| over all rows', max(abs(v - T_at(t, lo, hi)) for t, v in zip(s['time'], s['T'])))
        add(f'{key} max |onTime omc - exact| over all rows', max(abs(v - on_time_at(t, lo, hi)) for t, v in zip(s['time'], s['onTime'])))
        add(f'{key} state events (omc)', r['stats']['state_events'])
        add(f'{key} expected events 2n+1', 2 * n + 1)
        add(f'{key} steps (omc)', r['stats']['steps'])
        add(f'{key} switchings x width', n * (hi - lo))
    # first switching times of the page band
    times, _, _ = thermostat(3.0, 6.0)
    for i, t in enumerate(times):
        add(f'band 3-6 switch {i + 1} time', t)
    add('first rise 4000 ln 2.5', TAU * math.log(2.5))
    add('fall 6 -> 3', TAU * math.log(2.0))
    add('rise 3 -> 6', TAU * math.log(7 / 4))
    for d, v in duty_limit_numbers():
        add(f'duty of band width {d:g} around 4.5', v)
    add('duty limit 4.5/10', 0.45)
    add('ratios: switchings 0.1 vs 3 band', 218 / 7)
    add('ratios: steps 0.1 vs 3 band', rec['ThermoWhen(Tlow=4.45,Thigh=4.55)']['stats']['steps'] / rec['ThermoWhen']['stats']['steps'])
    # 2. when and if-pre on every row
    a, b = rec['ThermoWhen']['series'], rec['ThermoIfPre']['series']
    add('ThermoWhen vs ThermoIfPre: max |T difference| over all rows', max(abs(x - y) for x, y in zip(a['T'], b['T'])))
    add('ThermoWhen vs ThermoIfPre: max |onTime difference| over all rows', max(abs(x - y) for x, y in zip(a['onTime'], b['onTime'])))
    add('ThermoWhen vs ThermoIfPre: same stats', rec['ThermoWhen']['stats'] == rec['ThermoIfPre']['stats'])
    c = rec['ThermoStartOn']['series']
    add('ThermoStartOn vs ThermoWhen: max |T difference| over all rows', max(abs(x - y) for x, y in zip(a['T'], c['T'])))
    # 3. reinit
    total = Q * on_time_at(20000.0, 3.0, 6.0)
    n = int(total // 2e6)
    add('ThermoReinit total heat Q x onTime', total)
    add('ThermoReinit resets', n)
    add('ThermoReinit E last (exact)', total - n * 2e6)
    r = rec['ThermoReinit']['series']
    add('ThermoReinit E last (omc)', r['E'][-1])
    add('ThermoReinit E max (omc, all rows)', max(r['E']))
    add('ThermoReinit nReset last (omc)', r['nReset'][-1])
    add('ThermoReinit stats', json.dumps(rec['ThermoReinit']['stats']))
    r = rec['ThermoCount']['series']
    add('ThermoCount nOn last / nSwitch last (omc)', f"{r['nOn'][-1]:g} / {r['nSwitch'][-1]:g}")
    # 4. L2-7: the ramp models and the step models, every row
    for m in ('RampIf', 'RampMinMax', 'RampNoEvent', 'RampSmooth0'):
        s = rec[m]['series']
        add(f'{m} max |T omc - exact| over all rows', max(abs(v - ramp_T(t)) for t, v in zip(s['time'], s['T'])))
        add(f'{m} T last (omc)', s['T'][-1])
        add(f'{m} stats', json.dumps(rec[m]['stats']))
    s = rec['RampSmoothStep']['series']
    ref = smoothstep_series(s['time'])
    add('RampSmoothStep max |T omc - RK4(0.25 s)| over all rows', max(abs(v - x) for v, x in zip(s['T'], ref)))
    add('RampSmoothStep T last (omc)', s['T'][-1])
    add('RampSmoothStep equilibrium (Newton)', smoothstep_equilibrium())
    add('ramp equilibrium', ramp_eq())
    add('RampSmoothStep stats', json.dumps(rec['RampSmoothStep']['stats']))
    # step models
    def step_T(t):
        return duhamel(t, step_force(6000.0), [6000.0], 8)
    for m in ('StepTimeIf', 'StepTimeNoEvent'):
        s = rec[m]['series']
        add(f'{m} max |T omc - exact| over all rows', max(abs(v - step_T(t)) for t, v in zip(s['time'], s['T'])))
        add(f'{m} T last (omc)', s['T'][-1])
        add(f'{m} stats', json.dumps(rec[m]['stats']))
    s = rec['StepTimeSmooth']['series']
    sm = smooth_force(6000.0, 100.0)
    add('StepTimeSmooth max |T omc - Duhamel| over all rows', max(abs(v - duhamel(t, sm, [5900.0, 6100.0], 8)) for t, v in zip(s['time'], s['T'])))
    add('StepTimeSmooth T last (omc)', s['T'][-1])
    add('StepTimeSmooth stats', json.dumps(rec['StepTimeSmooth']['stats']))
    # the five differences and their ratios
    exact_sharp = step_T(12000.0)
    prev = None
    for h in (25.0, 50.0, 100.0, 200.0, 400.0):
        d = duhamel(12000.0, smooth_force(6000.0, h), [6000.0 - h, 6000.0 + h], 8) - exact_sharp
        add(f'smooth minus sharp at 12000 s, h = {h:g}', d)
        if prev is not None:
            add(f'ratio h = {h:g} / h = {h / 2:g}', d / prev)
        prev = d
        key = 'StepTimeSmooth' + (f'(h={h:g})' if h != 100.0 else '')
        if key in rec:
            add(f'   omc T last, {key}', rec[key]['series']['T'][-1])
            add(f'   omc T last - sharp (exact), {key}', rec[key]['series']['T'][-1] - exact_sharp)
    # ramp: time at which the band is reached, the L2-7 exercise (4 +- 1)
    add('exercise L2-7-1: lower end of the band (3) reached at', -TAU * math.log1p(-3.0 / 10.0))
    add('exercise L2-7-1: equilibrium', ramp_eq(4.0, 1.0))
    add('exercise L2-7-1: offset from 4', ramp_eq(4.0, 1.0) - 4.0)
    with (HERE / 'indep_numbers.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['quantity', 'value'])
        w.writerows(out)
    for k, v in out:
        print(k, '=', v)


if __name__ == '__main__':
    main()
