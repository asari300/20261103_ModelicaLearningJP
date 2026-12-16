"""Variance based sensitivity (Sobol indices) with the Saltelli sampling scheme (S140), stdlib only.

Two matrices A and B of N points in the unit cube, and for each input i the matrix AB_i = A with column i taken from B.  The model is run
N (k + 2) times.  First order index (Saltelli et al. 2010): S_i = mean(f(B) (f(AB_i) - f(A))) / Var;  total effect (Jansen 1999):
ST_i = mean((f(A) - f(AB_i))^2) / (2 Var), Var = the population variance of f over A and B pooled.  These are the estimators
SALib's sobol.analyze uses (v1.5.2 source, read).  The points are plain pseudo-random numbers (random.Random(seed).random()), not a
Sobol' sequence; the sequence of random() is the part of Python's random that is guaranteed across versions.

Test function: Ishigami f = sin x1 + a sin^2 x2 + b x3^4 sin x1 on [-pi, pi]^3 with a = 7, b = 0.1 (Homma and Saltelli 1996); the exact
indices follow from  V = 1/2 + a^2/8 + b pi^4/5 + b^2 pi^8/18,  V1 = (1 + b pi^4/5)^2 / 2,  V2 = a^2/8,  V3 = 0,  V13 = 8 b^2 pi^8 / 225.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sensitivity as sens  # noqa: E402

ISHIGAMI_A, ISHIGAMI_B = 7.0, 0.1


def ishigami(u, a=ISHIGAMI_A, b=ISHIGAMI_B):
    """u in the unit cube, mapped to [-pi, pi]^3.  Returns a 1-tuple (the estimators work on tuples of outputs)."""
    x1, x2, x3 = (math.pi * (2.0 * v - 1.0) for v in u)
    return (math.sin(x1) + a * math.sin(x2) ** 2 + b * x3 ** 4 * math.sin(x1),)


def ishigami_exact(a=ISHIGAMI_A, b=ISHIGAMI_B):
    v13 = 8.0 * b * b * math.pi ** 8 / 225.0
    v1 = 0.5 * (1.0 + b * math.pi ** 4 / 5.0) ** 2
    v2 = a * a / 8.0
    var = 0.5 + a * a / 8.0 + b * math.pi ** 4 / 5.0 + b * b * math.pi ** 8 / 18.0
    return {'var': var, 's1': [v1 / var, v2 / var, 0.0], 'st': [(v1 + v13) / var, v2 / var, v13 / var]}


def estimate(f, k, n, seed):
    """Saltelli scheme for f(unit cube point) -> tuple of outputs.  Returns per output: (S list, ST list), and the number of model runs."""
    rng = random.Random(seed)
    a = [[rng.random() for _ in range(k)] for _ in range(n)]
    b = [[rng.random() for _ in range(k)] for _ in range(n)]
    fa, fb = [f(x) for x in a], [f(x) for x in b]
    fab = []
    for i in range(k):
        fab.append([f(row_a[:i] + [row_b[i]] + row_a[i + 1:]) for row_a, row_b in zip(a, b)])
    out = []
    for o in range(len(fa[0])):
        ya, yb = [v[o] for v in fa], [v[o] for v in fb]
        var = statistics.pvariance(ya + yb)
        s, st = [], []
        for i in range(k):
            yab = [v[o] for v in fab[i]]
            s.append(sum(vb * (vab - va) for va, vb, vab in zip(ya, yb, yab)) / n / var)
            st.append(0.5 * sum((va - vab) ** 2 for va, vab in zip(ya, yab)) / n / var)
        out.append((s, st))
    return out, n * (k + 2)


def ishigami_study(sizes=(100, 1000, 10000), reps=10, seed=140):
    """Per N: mean over reps of the six estimates, their standard deviation over reps, the largest error of the mean and the model runs of one estimate."""
    exact = ishigami_exact()
    truth = exact['s1'] + exact['st']
    rows = []
    for n in sizes:
        est = []
        for r in range(reps):
            (s, st), = estimate(ishigami, 3, n, seed + r)[0]
            est.append(s + st)
        mean = [statistics.fmean(e[j] for e in est) for j in range(6)]
        sd = [statistics.stdev(e[j] for e in est) for j in range(6)]
        rows.append({'n': n, 'runs': n * 5, 'mean': mean, 'sd': sd, 'worst_sd': max(sd),
                     'rms_error': math.sqrt(statistics.fmean((e[j] - truth[j]) ** 2 for e in est for j in range(6)))})
    return rows, exact


# --- the chapter 36 room: the five parameters and ranges of L1-2 -------------------------------------------------------

NAMES = tuple(name for name, _, _ in sens.PARAMS)


def room_study(n_main=1024, n_rep=256, reps=10, seed=140):
    """One estimate at n_main (seed) for both outputs (energy, deviation), the mean and standard deviation over reps estimates at n_rep (the
    spread of one estimate at that size), and the Morris mu* of L1-2 (72 runs).  Returns a dict."""
    main, runs = estimate(sens.room_outputs, 5, n_main, seed)
    spread = [estimate(sens.room_outputs, 5, n_rep, seed + 1 + r)[0] for r in range(reps)]
    sd = []
    for o in range(2):
        sd.append(([statistics.stdev(sp[o][0][i] for sp in spread) for i in range(5)], [statistics.stdev(sp[o][1][i] for sp in spread) for i in range(5)]))
    morris, morris_runs = sens.room_morris()
    return {'main': main, 'runs': runs, 'sd': sd, 'n_main': n_main, 'n_rep': n_rep, 'reps': reps, 'runs_rep': n_rep * 7,
            'morris': [[m[0] for m in factor] for factor in morris], 'morris_runs': morris_runs}


if __name__ == '__main__':
    import time
    t = time.perf_counter()
    rows, exact = ishigami_study()
    print(exact)
    for r in rows:
        print(r['n'], [round(v, 3) for v in r['mean']], [round(v, 3) for v in r['sd']], r['rms_error'])
    print(time.perf_counter() - t)
    t = time.perf_counter()
    rs = room_study()
    print(time.perf_counter() - t)
    for o in range(2):
        print(rs['main'][o])
        print(rs['sd'][o])
    print(rs['morris'])
