"""Forward mode automatic differentiation with dual numbers, applied to the room models of this deep dive (S160), stdlib only.

Dual(v, d) carries a value v and the derivative d of that value with respect to ONE chosen input (the seed).  Arithmetic follows the product, quotient and
chain rules, so running unchanged model code on Dual inputs returns the derivative of exactly the code that ran: the branch that was taken, the loop that
was unrolled.  A gradient of N inputs takes N runs (one seed each), the same count as the forward sensitivities of L2-3.
Comparisons look at the values only (that is why the derivative of a step that depends on `t > limit` is the derivative of the branch taken, and nothing
about the position of the switch).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adjoint  # noqa: E402
import eventnoise  # noqa: E402


def value(x):
    return x.v if isinstance(x, Dual) else x


class Dual:
    __slots__ = ('v', 'd')

    def __init__(self, v, d=0.0):
        self.v, self.d = v, d

    def __add__(self, o):
        return Dual(self.v + o.v, self.d + o.d) if isinstance(o, Dual) else Dual(self.v + o, self.d)

    __radd__ = __add__

    def __sub__(self, o):
        return Dual(self.v - o.v, self.d - o.d) if isinstance(o, Dual) else Dual(self.v - o, self.d)

    def __rsub__(self, o):
        return Dual(o - self.v, -self.d)

    def __neg__(self):
        return Dual(-self.v, -self.d)

    def __mul__(self, o):
        return Dual(self.v * o.v, self.v * o.d + self.d * o.v) if isinstance(o, Dual) else Dual(self.v * o, self.d * o)

    __rmul__ = __mul__

    def __truediv__(self, o):
        if isinstance(o, Dual):
            return Dual(self.v / o.v, (self.d * o.v - self.v * o.d) / (o.v * o.v))
        return Dual(self.v / o, self.d / o)

    def __rtruediv__(self, o):
        return Dual(o / self.v, -o * self.d / (self.v * self.v))

    def __pow__(self, n):                       # an integer or float constant exponent
        return Dual(self.v ** n, n * self.v ** (n - 1) * self.d)

    def __abs__(self):
        return self if self.v >= 0 else -self

    def __lt__(self, o):
        return self.v < value(o)

    def __le__(self, o):
        return self.v <= value(o)

    def __gt__(self, o):
        return self.v > value(o)

    def __ge__(self, o):
        return self.v >= value(o)

    def __repr__(self):
        return f'Dual({self.v!r}, {self.d!r})'


def exp(x):
    return Dual(math.exp(x.v), math.exp(x.v) * x.d) if isinstance(x, Dual) else math.exp(x)


def sin(x):
    return Dual(math.sin(x.v), math.cos(x.v) * x.d) if isinstance(x, Dual) else math.sin(x)


def derivative(f, x):
    """d f / d x at x for a function of one number, by one forward run."""
    return f(Dual(x, 1.0)).d


def gradient(f, point):
    """Gradient of f (a function of a list) by len(point) forward runs, one seed each.  Returns (gradient, number of runs)."""
    out = []
    for i in range(len(point)):
        out.append(f([Dual(v, 1.0 if k == i else 0.0) for k, v in enumerate(point)]).d)
    return out, len(point)


def room_gradient(p, steps=96):
    """The gradient of adjoint.Room's J with respect to its N inputs by dual numbers; adjoint.Room.simulate is run unchanged on Dual inputs."""
    room = adjoint.Room(steps, len(p))
    return gradient(lambda q: room.simulate(q)[1], p)[0]


def thermostat_gradient(p, dt, detect):
    """dJ/dp of eventnoise.day (the thermostat room) by one run with a Dual threshold."""
    return getattr(eventnoise.day(Dual(p, 1.0), dt, detect)[0], 'd', 0.0)   # 'step end': J does not depend on p in the code, the derivative is 0
