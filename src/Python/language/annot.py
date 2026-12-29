"""Annotations and units (language L1-4 and L2-5, S266): the exact things that the omc models of src/Modelica/language-experiments/annot/ are checked against.

Standard library only.  Two rooms, both with closed-form solutions:

- L1-4 (the `Annot*` models): C dT/dt = Q - G (T - Tout) with C = 2e5 J/K, G = 50 W/K, Tout = 0, Q = 500 W, T(0) = 0.  T(t) = (Tout + Q/G)(1 - exp(-G t / C)), and the loss is Qloss = G (T - Tout).
  All the `Annot*` models have the same equations; only their annotations differ.  A value of Q can be changed at run time (`-override=Q=1000`) and the exact solution follows.
- L2-5 (the `Unit*` models): a room with a proportional heater, Q = Kp (Tset - T), C dT/dt = Q + G (Tout - T), written in kelvin.
  T(t) = Tinf + (T0 - Tinf) exp(-t / tau), Tinf = (Kp Tset + G Tout) / (Kp + G), tau = C / (Kp + G).
  `Tset` can be the right value in kelvin (295.15 K for 22 degC) or the number 22 read as kelvin (the trap).
"""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MODELS = ROOT / 'src/Modelica/language-experiments/annot'

# L1-4
C, G, TOUT, Q = 2e5, 50.0, 0.0, 500.0
STOP, INTERVAL, TOLERANCE = 20000.0, 200.0, 1e-10
NOEXP_STOP, NOEXP_INTERVALS, NOEXP_TOLERANCE = 1.0, 500, 1e-6      # what omc itself uses when the model has no experiment annotation (observed, version-dependent)

# L2-5
UC, UG, KP = 2e5, 50.0, 1000.0
ZERO_C = 273.15          # K, 0 degC
UTOUT, UT0 = ZERO_C, ZERO_C
TSET_K = ZERO_C + 22.0   # 295.15 K: 22 degC written in kelvin
TSET_WRONG = 22.0        # the number 22 meant as degC but read as kelvin
USTOP, UINTERVAL = 2000.0, 20.0


def room_exact(t, q=Q):
    """T(t) of the L1-4 room with heater power q (W)."""
    return (TOUT + q / G) * (1.0 - math.exp(-G * t / C))


def qloss_exact(t, q=Q):
    return G * (room_exact(t, q) - TOUT)


def room_error(result, q=Q, column='T'):
    """Largest |T - exact| over every row of the omc result."""
    return max(abs(v - room_exact(t, q)) for t, v in zip(result['time'], result[column]))


def max_difference(a, b, column='T'):
    """Largest |a - b| over every row of two results of the same length (0.0 when they are the same numbers)."""
    if len(a['time']) != len(b['time']):
        raise ValueError('results of different lengths')
    return max(abs(x - y) for x, y in zip(a[column], b[column]))


def unit_inf(tset):
    return (KP * tset + UG * UTOUT) / (KP + UG)


def unit_tau():
    return UC / (KP + UG)


def unit_room_exact(t, tset=TSET_K):
    """T(t) in kelvin of the L2-5 room."""
    inf = unit_inf(tset)
    return inf + (UT0 - inf) * math.exp(-t / unit_tau())


def unit_room_error(result, tset=TSET_K, column='T'):
    return max(abs(v - unit_room_exact(t, tset)) for t, v in zip(result['time'], result[column]))


def unit_q_exact(t, tset=TSET_K):
    return KP * (tset - unit_room_exact(t, tset))


def to_celsius(kelvin):
    return kelvin - ZERO_C


def parse_options(text):
    """The `simulationOptions` string of omc's simulate record -> {'startTime': '0.0', 'stopTime': '2e4', 'numberOfIntervals': '100', 'tolerance': '1e-10', 'method': 'dassl', ...}."""
    out = {}
    flags = re.search(r"simflags = '(.*)'\s*$", text)       # simflags は最後の項目で、中に引用符とコンマが入りうる（`-lv=\\'LOG_STATS\\' -s=\\'euler\\'`）
    head = text[:flags.start()] if flags else text
    for key, value in re.findall(r"(\w+) = ('[^']*'|[^,]+)", head):
        out[key] = value.strip().strip("'")
    if flags:
        out['simflags'] = flags.group(1).replace("\\\\'", "'")
    return out


def equation_section(model):
    """The equation section of a model file (from `equation` to the `annotation(` of the class): the text that must be the same in models that differ only by annotations."""
    text = (MODELS / f'{model}.mo').read_text(encoding='utf-8')
    m = re.search(r'^equation\n(.*?)^  annotation\(', text, re.S | re.M)
    return m.group(1).strip() if m else ''


# L3-4 (S273): the strings of the Documentation annotations as written in the .mo files, to compare with what omc returns
_CLASS = re.compile(r'^\s*(?:partial\s+)?(?:model|class|package|block|record)\s+(\w+)\b|^\s*end\s+(\w+)\s*;|Documentation\(', re.M)


def _string_at(text, pos):
    """The Modelica string literal that starts at text[pos] == '"': (value, end).  Only \\" and \\\\ are unescaped (the documents use nothing else)."""
    assert text[pos] == '"'
    out, i = [], pos + 1
    while True:
        c = text[i]
        if c == '\\' and text[i + 1] in '"\\':
            out.append(text[i + 1])
            i += 2
        elif c == '"':
            return ''.join(out), i + 1
        else:
            out.append(c)
            i += 1


def documentation_sources(model_file):
    """{class path: {'info': str, 'revisions': str}} for every class of the file that has a Documentation annotation (nesting is followed, the first name is the file's package)."""
    text = (MODELS / f'{model_file}.mo').read_text(encoding='utf-8')
    stack, found = [], {}
    for m in _CLASS.finditer(text):
        if m.group(1):
            stack.append(m.group(1))
        elif m.group(2):
            stack.pop()
        else:
            nxt = re.search(r'Documentation\(', text[m.end():])
            body = text[m.end():m.end() + nxt.start()] if nxt else text[m.end():]       # up to the next Documentation annotation (the next class's)
            entry = {}
            for key in ('info', 'revisions'):
                k = re.search(rf'\b{key}\s*=\s*"', body)
                if k:
                    entry[key], _ = _string_at(body, k.end() - 1)
            found['.'.join(stack)] = {'info': entry.get('info', ''), 'revisions': entry.get('revisions', '')}
    return found


def html_counts(html):
    """Number of <tag ...> openings of the tags the documents use."""
    return {t: len(re.findall(rf'<{t}\b', html)) for t in ('h4', 'p', 'ul', 'li', 'a', 'b', 'code')}


# what the notebook and the refresh script ask omc for each class: the three Documentation strings (written to files, so omc's escaping does not matter), the class comment, the names inside the annotation
DOC_FILES = ('info.html', 'rev.html', 'hdr.html')
DOC_CLASSES = (('DocRoom', 'DocRoom'), ('DocPkg', 'DocPkg'), ('DocPkg', 'DocPkg.UsersGuide'), ('DocPkg', 'DocPkg.UsersGuide.Overview'), ('DocPkg', 'DocPkg.UsersGuide.ReleaseNotes'),
               ('DocPkg', 'DocPkg.Room'), ('AnnotPlain', 'AnnotPlain'), ('DocPkg', 'DocPkg.Nope'))        # AnnotPlain has no Documentation, DocPkg.Nope is not a class


def doc_statements(cls, extra=()):
    """omc statements (without the final semicolon) for one class; `query_language_model` returns their printed values in this order, then those of `extra`."""
    return [f'doc := getDocumentationAnnotation({cls})', 'writeFile("info.html", doc[1])', 'writeFile("rev.html", doc[2])', 'writeFile("hdr.html", doc[3])',
            f'getClassComment({cls})', f'getAnnotationNamedModifiers({cls}, "Documentation")', *extra]
