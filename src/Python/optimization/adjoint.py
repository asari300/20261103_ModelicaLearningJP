"""Forward sensitivity and adjoint gradients on the chapter 33 room and on the room of L3-4 (S140), stdlib only.

Part 1: the 1R1C room of chapter 33, C dT/dt = G (Tout - T) + Q.  The sensitivity s_p = dT/dp obeys s' = f_T s + f_p; it is integrated
together with the state by RK4 and compared with the closed form (fig_identification.sensitivities), a central difference of the same
solver and the IDA numbers of L3-4's sibling page L3-3 (data/optimization-om/sens_ida.csv, read only).

Part 2: the room of L3-4 (R = C = 3, 24 h, J = integral of (T - 21)^2 + 0.002 q^2) with explicit Euler, the heat q piecewise constant
in N groups of steps (N parameters).  Four ways to the gradient of J with respect to the N levels: forward and central differences,
forward sensitivity, discrete adjoint.  Every model evaluation goes through f, jvp or vjp, which count themselves.

Part 3: the adjoint ODE integrated by the same Euler scheme (differentiate, then discretize) against the exact gradient of the computed
J (discretize, then differentiate).
"""
import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import identify as idf  # noqa: E402

ident = idf.ident
ROOT = Path(__file__).resolve().parents[3]


# --- part 1: the 1R1C room of chapter 33 ------------------------------------------------------------------------------

def rk4(rhs, y, t_end, steps):
    h = t_end / steps
    for _ in range(steps):
        k1 = rhs(y)
        k2 = rhs([a + 0.5 * h * b for a, b in zip(y, k1)])
        k3 = rhs([a + 0.5 * h * b for a, b in zip(y, k2)])
        k4 = rhs([a + h * b for a, b in zip(y, k3)])
        y = [a + h / 6.0 * (b + 2.0 * c + 2.0 * d + e) for a, b, c, d, e in zip(y, k1, k2, k3, k4)]
    return y


def room_1r1c(t_end, steps, c=ident.C, g=ident.G):
    """RK4 of [T, dT/dG, dT/dC] with T(0) = Tout, so both sensitivities start at 0.  Returns T, dT/dG, dT/dC."""
    def rhs(y):
        t, sg, sc = y
        dt = (g * (ident.TOUT - t) + ident.Q) / c
        return [dt, (-g * sg + (ident.TOUT - t)) / c, (-g * sc - dt) / c]    # s' = f_T s + f_p, f_T = -G/C
    return rk4(rhs, [ident.TOUT, 0.0, 0.0], t_end, steps)


def temperature(t_end, steps, c=ident.C, g=ident.G):
    def rhs(y):
        return [(g * (ident.TOUT - y[0]) + ident.Q) / c]
    return rk4(rhs, [ident.TOUT], t_end, steps)[0]


def scaled(t_end, steps):
    """(S_G, S_C) = (G dT/dG, C dT/dC) from the forward sensitivity."""
    _, sg, sc = room_1r1c(t_end, steps)
    return ident.G * sg, ident.C * sc


def central_difference(t_end, steps, h=1e-5):
    """(S_G, S_C) from a central difference in ln p of the same RK4 solver."""
    sg = (temperature(t_end, steps, g=ident.G * (1 + h)) - temperature(t_end, steps, g=ident.G * (1 - h))) / (2 * h)
    sc = (temperature(t_end, steps, c=ident.C * (1 + h)) - temperature(t_end, steps, c=ident.C * (1 - h))) / (2 * h)
    return sg, sc


def ida_scaled(tolerance='1e-10'):
    """(S_G, S_C) of the omc IDA run of L3-3 (rows with the given tolerance), scaled by G and C, and the relative errors L3-3 lists."""
    with (ROOT / 'data/optimization-om/sens_ida.csv').open(newline='', encoding='utf-8') as fh:
        rows = {(r['tolerance'], r['parameter']): r for r in csv.DictReader(fh)}
    g, c = rows[(tolerance, 'G')], rows[(tolerance, 'C')]
    return (ident.G * float(g['ida']), ident.C * float(c['ida'])), (float(g['rel_error']), float(c['rel_error']))


def step_study(t_end=ident.C / ident.G, steps=(5, 10, 20, 40, 80)):
    exact = ident.sensitivities(t_end)
    rows = []
    for n in steps:
        sg, sc = scaled(t_end, n)
        rows.append({'steps': n, 'sg': sg, 'sc': sc, 'err_g': abs(sg - exact[0]) / abs(exact[0]), 'err_c': abs(sc - exact[1]) / abs(exact[1])})
    return rows


def comparison(t_end=ident.C / ident.G, steps=20):
    exact = ident.sensitivities(t_end)
    fwd, fd = scaled(t_end, steps), central_difference(t_end, steps)
    ida, ida_err = ida_scaled()
    rel = lambda v, i: abs(v[i] - exact[i]) / abs(exact[i])
    rows = [{'name': name, 'sg': v[0], 'sc': v[1], 'err_g': rel(v, 0), 'err_c': rel(v, 1)}
            for name, v in (('closed form', exact), ('forward sensitivity (RK4, 20 steps)', fwd), ('central difference (RK4, h = 1e-5)', fd))]
    rows.append({'name': 'omc IDA (tolerance 1e-10, L3-3)', 'sg': ida[0], 'sc': ida[1], 'err_g': ida_err[0], 'err_c': ida_err[1]})
    return rows


# --- part 2: the room of L3-4 with N parameters -----------------------------------------------------------------------

R, C, W, SET, T0, HOURS = 3.0, 3.0, 0.002, 21.0, 19.0, 24.0


def outdoor(t):
    return 5.0 + 4.0 * math.sin(2.0 * math.pi * (t - 8.0) / 24.0)


class Counter:
    def __init__(self):
        self.f = self.jvp = self.vjp = 0

    def passes(self):
        return self.f + self.jvp + self.vjp


class Room:
    """Explicit Euler  T_{k+1} = T_k + h f(T_k, q_k, t_k),  J = h sum_k (T_k - 21)^2 + 0.002 q_k^2,  q_k = p[group(k)].

    f, jvp (forward mode: f_T s + f_p dp) and vjp (reverse mode: lam f_T and lam f_p) each count one pass through the model equations."""

    def __init__(self, steps=96, groups=None):
        self.steps, self.h = steps, HOURS / steps
        self.n = groups or steps
        if steps % self.n:
            raise ValueError('groups must divide steps')
        self.size = steps // self.n
        self.count = Counter()

    def group(self, k):
        return k // self.size

    def f(self, t, q, time):
        self.count.f += 1
        return ((outdoor(time) - t) / R + 0.6 + q) / C

    def simulate(self, p):
        """T_0 ... T_n and J."""
        t, temps, j = T0, [T0], 0.0
        for k in range(self.steps):
            q = p[self.group(k)]
            j += self.h * ((t - SET) ** 2 + W * q * q)
            t = t + self.h * self.f(t, q, k * self.h)
            temps.append(t)
        return temps, j

    def cost(self, p):
        return self.simulate(p)[1]

    def gradient_fd(self, p, central=False, step=1e-6):
        """Differences in each parameter: N + 1 simulations (forward) or 2 N (central)."""
        j0 = self.cost(p) if not central else None
        out = []
        for i in range(self.n):
            up = list(p)
            up[i] += step
            if central:
                dn = list(p)
                dn[i] -= step
                out.append((self.cost(up) - self.cost(dn)) / (2.0 * step))
            else:
                out.append((self.cost(up) - j0) / step)
        return out

    def jvp(self, s, i, k):
        """d/dp_i of the step and of the stage cost, along the sensitivity s of T_k: (ds, dl) with ds = h (f_T s + f_q [group(k) = i])."""
        self.count.jvp += 1
        dq = 1.0 if self.group(k) == i else 0.0
        return self.h * (-s / (R * C) + dq / C), self.h * (2.0 * (self.temps[k] - SET) * s + 2.0 * W * self.q[k] * dq)

    def gradient_forward(self, p):
        """Forward sensitivity: the state and N sensitivities s_i = dT/dp_i integrated together."""
        self.temps, _ = self.simulate(p)
        self.q = [p[self.group(k)] for k in range(self.steps)]
        s = [0.0] * self.n
        grad = [0.0] * self.n
        for k in range(self.steps):
            for i in range(self.n):
                ds, dl = self.jvp(s[i], i, k)
                grad[i] += dl
                s[i] += ds
        return grad

    def vjp(self, lam, k):
        """Reverse mode of one step: (lam_T of the step, dJ/dq_k of the step) for the incoming adjoint lam = lam_{k+1}."""
        self.count.vjp += 1
        return (2.0 * self.h * (self.temps[k] - SET) + (1.0 - self.h / (R * C)) * lam,
                2.0 * self.h * W * self.q[k] + lam * self.h / C)

    def gradient_adjoint(self, p):
        """Discrete adjoint: one forward pass (the states are stored), one backward pass for all N parameters."""
        self.temps, _ = self.simulate(p)
        self.q = [p[self.group(k)] for k in range(self.steps)]
        lam, grad = 0.0, [0.0] * self.n
        for k in reversed(range(self.steps)):
            lam_next = lam
            lam, dq = self.vjp(lam_next, k)
            grad[self.group(k)] += dq
        return grad


def test_point(n):
    return [2.0 + 0.5 * math.sin(i + 1.0) for i in range(n)]


def count_study(groups=(1, 2, 4, 8, 16, 32, 96), steps=96):
    """Passes through the model equations and agreement of the four gradients, for N parameters."""
    rows = []
    for n in groups:
        p = test_point(n)
        counts, grads = {}, {}
        for name in ('fd_forward', 'fd_central', 'forward', 'adjoint'):
            room = Room(steps, n)
            if name == 'fd_forward':
                grads[name] = room.gradient_fd(p)
            elif name == 'fd_central':
                grads[name] = room.gradient_fd(p, central=True)
            elif name == 'forward':
                grads[name] = room.gradient_forward(p)
            else:
                grads[name] = room.gradient_adjoint(p)
            counts[name] = room.count.passes()
        ref = grads['adjoint']
        scale = max(abs(v) for v in ref)
        gap = lambda g: max(abs(a - b) for a, b in zip(g, ref)) / scale
        rows.append({'n': n, 'fd_forward': counts['fd_forward'], 'fd_central': counts['fd_central'], 'forward': counts['forward'], 'adjoint': counts['adjoint'],
                     'gap_forward': gap(grads['forward']), 'gap_central': gap(grads['fd_central']), 'gap_forward_fd': gap(grads['fd_forward'])})
    return rows


# --- part 3: differentiate then discretize, against discretize then differentiate -------------------------------------

def continuous_adjoint(steps, p):
    """Gradient density (per hour) from the adjoint ODE  lam' = lam/(R C) - 2 (T - 21), lam(24) = 0, integrated backward by explicit Euler,
    g(t_k) = 2 w q_k + lam_k / C at the left node of each interval."""
    room = Room(steps)
    temps, _ = room.simulate(p)
    h = room.h
    lam = [0.0] * (steps + 1)
    for k in reversed(range(steps)):
        lam[k] = lam[k + 1] - h * (lam[k + 1] / (R * C) - 2.0 * (temps[k + 1] - SET))
    return [2.0 * W * p[k] + lam[k] / C for k in range(steps)]


def adjoint_study(step_counts=(24, 48, 96, 192, 384)):
    rows = []
    for steps in step_counts:
        p = [2.0 + 0.5 * math.sin(0.25 * (k + 1)) for k in range(steps)]
        room = Room(steps)
        discrete = room.gradient_adjoint(p)
        h = room.h
        cont = continuous_adjoint(steps, p)
        dens = [v / h for v in discrete]
        scale = max(abs(v) for v in dens)
        direction = [1.0 + 0.3 * math.sin(0.1 * k) for k in range(steps)]
        eps = 1e-4
        up = room.cost([a + eps * d for a, d in zip(p, direction)])
        dn = room.cost([a - eps * d for a, d in zip(p, direction)])
        fd = (up - dn) / (2.0 * eps)
        rows.append({'steps': steps, 'h': h, 'diff': max(abs(a - b) for a, b in zip(dens, cont)) / scale,
                     'err_discrete': abs(sum(g * d for g, d in zip(discrete, direction)) - fd) / abs(fd),
                     'err_continuous': abs(sum(g * h * d for g, d in zip(cont, direction)) - fd) / abs(fd)})
    return rows


if __name__ == '__main__':
    for r in step_study():
        print(r)
    for r in comparison():
        print(r)
    for r in count_study():
        print(r)
    for r in adjoint_study():
        print(r)
