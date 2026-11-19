"""Restricted Foundation ASCII scalar-field exchange; trusted, quiescent case only.

The only CFD <-> 0D exchange in this repository, with one convention:
- wallHeatFlux is read as Foundation 12 writes it: positive = heat INTO the CFD solid.
- power_w is the heat flowing into the 0D (external) lump: -sum(q_f * A_f).
  external_energy_j = power_w * dt_s and cfd_energy_j = -external_energy_j.
- time_s is the END time of the step: the field files live in the directory named
  time_s and time_s == (step + 1) * dt_s. The result carries step + 1.
"""
import math
import os
from pathlib import Path
import re
import tempfile

TOKEN = re.compile(r'//[^\n]*|/\*[\s\S]*?\*/|\s+|"[^"\n]*"|[{}();\[\]]|[^\s{}();\[\]"/]+')
WORD = re.compile(r'[A-Za-z_][A-Za-z0-9_]*\Z')
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z')


def parse(text):
    tokens = []
    pos = 0
    for match in TOKEN.finditer(text):
        if match.start() != pos:
            raise ValueError('unsupported syntax')
        pos = match.end()
        s = match.group()
        if not (s.isspace() or s.startswith('//') or s.startswith('/*')):
            if s.startswith('#') or '$' in s:
                raise ValueError('directives and substitutions unsupported')
            tokens.append((s, match.start(), match.end()))
    if pos != len(text):
        raise ValueError('unsupported syntax or unterminated comment')
    i = 0
    def dictionary(nested=False):
        nonlocal i
        result = {}
        while i < len(tokens) and tokens[i][0] != '}':
            key = tokens[i][0]; i += 1
            if not WORD.fullmatch(key) or key in result or i == len(tokens):
                raise ValueError('invalid or duplicate key')
            if tokens[i][0] == '{':
                i += 1
                result[key] = dictionary(True)
            else:
                value = []
                stack = []
                while i < len(tokens) and not (tokens[i][0] == ';' and not stack):
                    tok = tokens[i][0]
                    if tok in ('(', '['): stack.append(tok)
                    elif tok in (')', ']'):
                        if not stack or stack.pop() != {')':'(', ']':'['}[tok]: raise ValueError('unbalanced list')
                    elif tok in ('{', '}', ';'): raise ValueError('invalid field value')
                    value.append(tokens[i]); i += 1
                if i == len(tokens) or stack or not value: raise ValueError('missing semicolon')
                i += 1
                result[key] = value
        if nested:
            if i == len(tokens): raise ValueError('missing brace')
            i += 1
        elif i != len(tokens): raise ValueError('unexpected brace')
        return result
    return dictionary()


def values(obj, key):
    v = obj.get(key)
    if not isinstance(v, list): raise ValueError('missing field: ' + key)
    return [x[0] for x in v]


def number(s):
    if not NUMBER.fullmatch(s): raise ValueError('invalid scalar')
    v = float(s)
    if not math.isfinite(v): raise ValueError('nonfinite scalar')
    return v


def numbers(tokens):
    """['uniform', '5'] や ['nonuniform', 'List<scalar>', '3', '(', 'a', 'b', 'c', ')'] から数を取り出す。nan・inf は ValueError。"""
    if tokens[0] == 'uniform':
        return [number(tokens[1])]
    if tokens[0] == 'nonuniform':
        return [number(v) for v in tokens[4:-1]]
    raise ValueError(f'unsupported field value: {tokens[:3]}')


def checked_field(text, name, dimension, patch, time_s):
    root = parse(text)
    header = root.get('FoamFile')
    boundary = root.get('boundaryField')
    if not isinstance(header, dict) or not isinstance(boundary, dict): raise ValueError('missing dictionary')
    if values(header, 'format') != ['ascii'] or values(header, 'class') != ['volScalarField'] or values(header, 'object') != [name] or values(root, 'dimensions') != ['['] + dimension + [']']:
        raise ValueError('field type or units mismatch')
    if 'location' in header:
        loc = values(header, 'location')
        if len(loc) != 1 or not math.isclose(number(loc[0].strip('"')), time_s, rel_tol=1e-10, abs_tol=1e-12): raise ValueError('header time mismatch')
    p = boundary.get(patch)
    if not isinstance(p, dict): raise ValueError('patch missing')
    return p


def safe_path(root, path):
    if not isinstance(path, str) or not path or Path(path).is_absolute() or '..' in Path(path).parts: raise ValueError('unsafe path')
    root = Path(root).resolve(strict=True)
    p = (root / path).resolve(strict=True)
    if not p.is_relative_to(root) or p == root or not p.is_file(): raise ValueError('unsafe path')
    return p


def exchange(root, flux_file, temperature_file, *, patch, areas, area_unit, step, time_s, dt_s, temperature_k, capacity_j_k):
    if not isinstance(patch, str) or not WORD.fullmatch(patch): raise ValueError('one literal patch required')
    args = (time_s, dt_s, temperature_k, capacity_j_k)
    if type(step) is not int or step < 0 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in args) or min(dt_s, temperature_k, capacity_j_k) <= 0 or time_s <= 0 or not math.isclose(time_s, (step + 1)*dt_s, rel_tol=1e-10, abs_tol=1e-12): raise ValueError('invalid step or time')
    if area_unit != 'm2' or not isinstance(areas, (tuple, list)) or not areas or any(isinstance(a, bool) or not isinstance(a, (int, float)) or not math.isfinite(a) or a <= 0 for a in areas): raise ValueError('invalid areas or units')
    flux_path, temp_path = safe_path(root, flux_file), safe_path(root, temperature_file)
    if flux_path == temp_path or flux_path.parent != temp_path.parent or not NUMBER.fullmatch(flux_path.parent.name) or not math.isclose(number(flux_path.parent.name), time_s, rel_tol=1e-10, abs_tol=1e-12): raise ValueError('field time mismatch')
    flux_text = flux_path.read_text(encoding='ascii'); temp_text = temp_path.read_text(encoding='ascii')
    f = checked_field(flux_text, 'wallHeatFlux', ['1','0','-3','0','0','0','0'], patch, time_s)
    t = checked_field(temp_text, 'T', ['0','0','0','1','0','0','0'], patch, time_s)
    raw = values(f, 'value')
    if len(raw) == 2 and raw[0] == 'uniform':
        fluxes = [number(raw[1])] * len(areas)
    elif len(raw) >= 6 and raw[:2] == ['nonuniform','List<scalar>'] and raw[2].isdigit() and raw[3] == '(' and raw[-1] == ')' and int(raw[2]) == len(areas) == len(raw[4:-1]):
        fluxes = list(map(number, raw[4:-1]))
    else: raise ValueError('invalid scalar patch value')
    tv = values(t, 'value')
    if values(t, 'type') != ['fixedValue'] or len(tv) != 2 or tv[0] != 'uniform' or not math.isclose(number(tv[1]), temperature_k, rel_tol=1e-10, abs_tol=1e-10): raise ValueError('T patch must match held 0D temperature')
    # Foundation 12 wallHeatFlux = -ttm.q(): positive is into solid.
    power = -math.fsum(q*a for q, a in zip(fluxes, areas))
    energy = power*dt_s
    new_t = temperature_k + energy/capacity_j_k
    if not all(map(math.isfinite, (power, energy, new_t))) or new_t <= 0: raise ValueError('invalid result')
    start, end = t['value'][1][1:]
    new_text = temp_text[:start] + format(new_t, '.17g') + temp_text[end:]
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='ascii', dir=temp_path.parent, delete=False) as out:
            tmp = out.name; out.write(new_text); out.flush(); os.fsync(out.fileno())
        os.chmod(tmp, temp_path.stat().st_mode & 0o777)
        os.replace(tmp, temp_path)
    finally:
        if tmp and os.path.exists(tmp): os.unlink(tmp)
    return {'step': step + 1, 'time_s': time_s, 'power_w': power, 'temperature_k': new_t, 'external_energy_j': energy, 'cfd_energy_j': -energy}
