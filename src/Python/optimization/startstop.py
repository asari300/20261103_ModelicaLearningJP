"""Stopping rules, units of the objective and starting points on the chapter 33 sum of squares (S157), stdlib only.

The objective is SSE(G, C) of the seed 33 data in (ln G, ln C) (gradient.sse_log).  The reference minimum is BFGS with gtol 1e-12.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gradient as gr  # noqa: E402
import identify as idf  # noqa: E402
import search as sr  # noqa: E402

ident = idf.ident


def reference(ts, y):
    f, grad = gr.sse_log(ts, y), gr.grad_exact(ts, y)
    r = gr.minimize(f, grad, gr.START_LOG, 'bfgs', gtol=1e-12)
    return r['x'], r['f']


def rel_error(x, ref):
    """Relative errors of G and C (the log variables differ by the same amount)."""
    return [abs(math.exp(a - b) - 1.0) for a, b in zip(x, ref)]


def descent_history(ts, y, iterations=400):
    """Steepest descent with Armijo backtracking in (ln G, ln C).  Each row: iteration, f, largest |gradient|, |f_k - f_{k-1}|, largest |x_k - x_{k-1}|, and the
    distance to the minimum (largest relative error of G and C), so that stopping rules can be read off the same run."""
    f, grad = gr.sse_log(ts, y), gr.grad_exact(ts, y)
    ref, _ = reference(ts, y)
    x = list(gr.START_LOG)
    fx, g = f(*x), grad(*x)
    rows = [{'k': 0, 'f': fx, 'grad': max(abs(v) for v in g), 'df': math.inf, 'dx': math.inf, 'err': max(rel_error(x, ref))}]
    last = None
    for k in range(1, iterations + 1):
        d = [-v for v in g]
        step = 1.0 / max(1.0, max(abs(v) for v in g)) if last is None else min(1.0, 2.0 * last)
        found = gr.backtrack(f, x, fx, g, d, step=step)
        if found is None:
            break
        s, xn, fn = found
        last = s
        rows.append({'k': k, 'f': fn, 'grad': 0.0, 'df': fx - fn, 'dx': max(abs(a - b) for a, b in zip(xn, x)), 'err': max(rel_error(xn, ref))})
        x, fx, g = xn, fn, grad(*xn)
        rows[-1]['grad'] = max(abs(v) for v in g)
    return rows


def first_below(rows, key, tol):
    for r in rows:
        if r[key] < tol:
            return r
    return None


def stop_table(rows, tol=1e-6, relative=False):
    """For each rule the first iteration at which it fires and the distance to the minimum there."""
    out = []
    for name, key in (('gradient', 'grad'), ('step', 'dx'), ('f change', 'df')):
        r = first_below(rows, key, tol)
        out.append({'rule': name, 'iteration': r['k'] if r else None, 'error': r['err'] if r else None})
    return out


def unit_study(ts, y, scales=(1e-4, 1e-2, 1.0, 1e2, 1e4), gtol=1e-6):
    """BFGS with an absolute gradient tolerance on s * SSE, and with the tolerance relative to the starting gradient.  s = 1 is K^2.
    Rows: scale, iterations absolute, error absolute, iterations relative, error relative."""
    f0, grad0 = gr.sse_log(ts, y), gr.grad_exact(ts, y)
    ref, _ = reference(ts, y)
    start_grad = max(abs(v) for v in grad0(*gr.START_LOG))
    rows = []
    for s in scales:
        f = lambda u, v, s=s: s * f0(u, v)
        grad = lambda u, v, s=s: [s * a for a in grad0(u, v)]
        a = gr.minimize(f, grad, gr.START_LOG, 'bfgs', gtol=gtol)
        b = gr.minimize(f, grad, gr.START_LOG, 'bfgs', gtol=gtol * s * start_grad)
        rows.append({'scale': s, 'abs_iter': a['iterations'], 'abs_err': max(rel_error(a['x'], ref)),
                     'rel_iter': b['iterations'], 'rel_err': max(rel_error(b['x'], ref))})
    return rows


# --- starting points --------------------------------------------------------------------------------------------

G_STARTS = (20.0, 40.0, 70.0, 100.0, 150.0, 250.0, 500.0)
C_STARTS = (2.0e5, 4.0e5, 7.0e5, 1.0e6, 1.5e6, 2.5e6, 5.0e6)


def start_study(ts, y, tol=1e-3):
    """Runs from the 7 x 7 starts.  A run succeeds when it ends within `tol` (relative) of the minimum in both G and C.
    Methods: Gauss-Newton (plain), Gauss-Newton (damped), BFGS in (ln G, ln C), Nelder-Mead in (ln G, ln C).  Returns per method the
    set of failed starts and the iterations of the successful runs."""
    ref, _ = reference(ts, y)
    f, grad = gr.sse_log(ts, y), gr.grad_exact(ts, y)
    out = {m: {'fail': [], 'iters': []} for m in ('gn', 'gn-damped', 'bfgs', 'nelder-mead')}
    for g0 in G_STARTS:
        for c0 in C_STARTS:
            runs = {}
            for name, damped in (('gn', False), ('gn-damped', True)):
                try:
                    r = idf.gauss_newton(ts, y, start=(g0, c0), damped=damped, max_iter=100)
                    ok = (not r['diverged']) and math.isfinite(r['sse']) and max(rel_error((math.log(r['g']), math.log(r['c'])), ref)) < tol
                    runs[name] = (r['iterations'], ok)
                except (ZeroDivisionError, ValueError, OverflowError):      # the step left the domain (G <= 0 or an overflow)
                    runs[name] = (0, False)
            try:
                r = gr.minimize(f, grad, (math.log(g0), math.log(c0)), 'bfgs', max_iter=300)
                runs['bfgs'] = (r['iterations'], max(rel_error(r['x'], ref)) < tol)
            except (ZeroDivisionError, ValueError, OverflowError):
                runs['bfgs'] = (0, False)
            try:
                x, fv, n, why = sr.nelder_mead(f, (math.log(g0), math.log(c0)), (0.3, 0.3), max_evals=600)
                runs['nelder-mead'] = (n, max(rel_error(x, ref)) < tol)
            except (ZeroDivisionError, ValueError, OverflowError):
                runs['nelder-mead'] = (0, False)
            for name, (it, ok) in runs.items():
                if ok:
                    out[name]['iters'].append(it)
                else:
                    out[name]['fail'].append((g0, c0))
    return out
