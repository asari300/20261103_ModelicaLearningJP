#!/usr/bin/env python3
"""Experiments of L2-10 (S156): sparse direct solves (fill-in, ordering) and Krylov solves (GMRES, preconditioners), standard library only.

The matrix is the Newton matrix  A = I + s L  of a 2D heat grid, m x m interior points, n = m^2 unknowns: L is the 5-point stencil (4 on the
diagonal, -1 to each neighbour), s = gamma * c * dt-like scale (the same shape as I - gamma J of L2-5 with J = -c L).  A is symmetric and
diagonally dominant, so elimination needs no pivoting and the fill-in depends only on the order.

S1  fill-in: symbolic elimination of the graph of A in three orders (natural, reverse Cuthill-McKee, minimum degree).  nnz(L+U) = n + 2 * sum of the
    number of neighbours of each vertex at the moment it is eliminated; the multiply-adds are counted as the sum of squares of those numbers.
S2  GMRES (modified Gram-Schmidt Arnoldi, Givens rotations, right preconditioning, no restart) to a relative residual 1e-8:
    iterations for no preconditioner, Jacobi (inverse diagonal) and ILU(0) (incomplete LU on the pattern of A).
"""
import math

TOL = 1e-8


def grid(m, s):
    """Rows of A as dicts {column: value}."""
    rows = []
    for i in range(m):
        for j in range(m):
            r = {i * m + j: 1.0 + 4.0 * s}
            for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                a, b = i + di, j + dj
                if 0 <= a < m and 0 <= b < m:
                    r[a * m + b] = -s
            rows.append(r)
    return rows


def graph(rows):
    return [set(c for c in r if c != i) for i, r in enumerate(rows)]


def natural(rows):
    return list(range(len(rows)))


def rcm(rows):
    """Reverse Cuthill-McKee: breadth-first order from a vertex of least degree, neighbours by increasing degree, then reversed."""
    adj, n = graph(rows), len(rows)
    seen, order = [False] * n, []
    for start in sorted(range(n), key=lambda v: (len(adj[v]), v)):
        if seen[start]:
            continue
        seen[start] = True
        queue = [start]
        while queue:
            v = queue.pop(0)
            order.append(v)
            for w in sorted(adj[v], key=lambda u: (len(adj[u]), u)):
                if not seen[w]:
                    seen[w] = True
                    queue.append(w)
    return order[::-1]


def min_degree(rows):
    """Greedy minimum degree: eliminate the vertex with the fewest neighbours in the current graph (ties: lowest index)."""
    adj = [set(a) for a in graph(rows)]
    alive, order = set(range(len(rows))), []
    while alive:
        v = min(alive, key=lambda u: (len(adj[u]), u))
        order.append(v)
        nb = adj[v]
        for a in nb:
            adj[a] |= nb
            adj[a].discard(a)
            adj[a].discard(v)
        alive.discard(v)
    return order


def fill(rows, order):
    """Symbolic elimination in `order`.  Returns (nnz(L+U), multiply-adds of the factorization)."""
    adj = [set(a) for a in graph(rows)]
    n, nnz, ops = len(rows), len(rows), 0
    for v in order:
        nb = adj[v]
        d = len(nb)
        nnz += 2 * d
        ops += d * d + d
        for a in nb:
            adj[a] |= nb
            adj[a].discard(a)
            adj[a].discard(v)
        adj[v] = set()
    return nnz, ops


def matvec(rows, x):
    return [sum(v * x[c] for c, v in r.items()) for r in rows]


def ilu0(rows):
    """Incomplete LU on the pattern of A (IKJ variant).  Returns the factor rows (L strictly lower with unit diagonal implied, U upper)."""
    lu = [dict(r) for r in rows]
    cols = [sorted(r) for r in lu]
    for i in range(len(lu)):
        for k in [c for c in cols[i] if c < i]:
            lu[i][k] /= lu[k][k]
            for j in cols[k]:
                if j > k and j in lu[i]:
                    lu[i][j] -= lu[i][k] * lu[k][j]
    return lu, cols


def ilu_apply(factor, b):
    lu, cols = factor
    n = len(lu)
    y = list(b)
    for i in range(n):
        for c in cols[i]:
            if c < i:
                y[i] -= lu[i][c] * y[c]
    for i in range(n - 1, -1, -1):
        for c in cols[i]:
            if c > i:
                y[i] -= lu[i][c] * y[c]
        y[i] /= lu[i][i]
    return y


def gmres(rows, b, precond=None, tol=TOL, max_iter=None):
    """Right-preconditioned GMRES from x0 = 0.  Returns (iterations, relative residual of the recurrence, x); iterations == max_iter + 1 if not converged."""
    n = len(b)
    max_iter = max_iter or n
    beta = math.sqrt(sum(v * v for v in b))
    apply = precond or (lambda v: v)
    basis = [[v / beta for v in b]]
    h, cs, sn, g = [], [], [], [beta]
    for j in range(max_iter):
        w = matvec(rows, apply(basis[j]))
        col = []
        for i, q in enumerate(basis):
            hij = sum(a * c for a, c in zip(w, q))
            col.append(hij)
            w = [a - hij * c for a, c in zip(w, q)]
        nrm = math.sqrt(sum(a * a for a in w))
        col.append(nrm)
        for i in range(j):
            col[i], col[i + 1] = cs[i] * col[i] + sn[i] * col[i + 1], -sn[i] * col[i] + cs[i] * col[i + 1]
        d = math.hypot(col[j], col[j + 1])
        cs.append(col[j] / d)
        sn.append(col[j + 1] / d)
        col[j], col[j + 1] = d, 0.0
        g.append(-sn[j] * g[j])
        g[j] = cs[j] * g[j]
        h.append(col)
        if abs(g[j + 1]) / beta < tol or j == max_iter - 1:
            k = j + 1
            y = [0.0] * k
            for i in range(k - 1, -1, -1):
                y[i] = (g[i] - sum(h[c][i] * y[c] for c in range(i + 1, k))) / h[i][i]
            u = [sum(y[i] * basis[i][r] for i in range(k)) for r in range(n)]
            done = abs(g[j + 1]) / beta < tol
            return (k if done else max_iter + 1), abs(g[j + 1]) / beta, apply(u)
        basis.append([a / nrm for a in w])


def rhs(n):
    return [1.0 + 0.5 * math.sin(i) for i in range(n)]


def fill_table(sizes=(10, 20, 40)):
    out = []
    for m in sizes:
        rows = grid(m, 1.0)
        n = len(rows)
        entry = {'m': m, 'n': n, 'nnz_a': sum(len(r) for r in rows), 'dense_ops': (n ** 3 - n) // 3}
        for name, order in (('natural', natural(rows)), ('rcm', rcm(rows)), ('mindeg', min_degree(rows))):
            entry[name] = fill(rows, order)
        out.append(entry)
    return out


def scale_table(m=20, scales=(0.1, 1.0, 10.0, 100.0)):
    rows_out = []
    for s in scales:
        rows = grid(m, s)
        b = rhs(len(rows))
        diag = [r[i] for i, r in enumerate(rows)]
        jac = lambda v, d=diag: [a / c for a, c in zip(v, d)]
        fac = ilu0(rows)
        ilu = lambda v, f=fac: ilu_apply(f, v)
        rows_out.append((s, gmres(rows, b)[0], gmres(rows, b, jac)[0], gmres(rows, b, ilu)[0]))
    return rows_out


def size_table(sizes=(10, 20, 30), s=10.0):
    out = []
    for m in sizes:
        rows = grid(m, s)
        b = rhs(len(rows))
        fac = ilu0(rows)
        out.append((m, len(rows), gmres(rows, b)[0], gmres(rows, b, lambda v, f=fac: ilu_apply(f, v))[0]))
    return out
