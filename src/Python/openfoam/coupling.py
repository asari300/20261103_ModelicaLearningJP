"""Explicit two-lump file exchange surrogate, not an OpenFOAM solver adapter."""
import json
import math
from pathlib import Path

def exchange(directory, step, ta, tb, ca, cb, h, area, dt):
    """K, J/K, W/(m² K), m², s; positive q flows A -> B."""
    if (not all(math.isfinite(v) for v in (ta, tb, ca, cb, h, area, dt))
        or min(ca, cb, dt) <= 0 or min(h, area) < 0 or step < 0):
        raise ValueError('invalid physical parameters')
    directory = Path(directory)
    request = {'step': step, 'temperature_A_K': ta, 'temperature_B_K': tb,
               'area_m2': area, 'h_W_m2K': h, 'dt_s': dt}
    (directory / 'request.json').write_text(json.dumps(request), encoding='utf-8')
    data = json.loads((directory / 'request.json').read_text(encoding='utf-8'))
    q = data['h_W_m2K'] * data['area_m2'] * (data['temperature_A_K'] - data['temperature_B_K'])
    (directory / 'response.json').write_text(json.dumps({'step': step, 'q_A_to_B_W': q}), encoding='utf-8')
    response = json.loads((directory / 'response.json').read_text(encoding='utf-8'))
    if response['step'] != step: raise ValueError('stale response')
    q = response['q_A_to_B_W']
    return ta - dt*q/ca, tb + dt*q/cb, q
