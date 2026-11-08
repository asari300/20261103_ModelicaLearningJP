"""Fixture-oriented file exchange; not an OpenFOAM solver or native field parser."""
import json
import math
import os
from pathlib import Path
import tempfile


def _path(root, name):
    if not isinstance(name, str) or not name or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError('unsafe path')
    root = Path(root).resolve(strict=True)
    path = (root / name).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError('unsafe path')
    return path


def _finite(value):
    return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value)


def exchange(root, input_file, output_file, *, step, time_s, dt_s, temperature_k, capacity_j_k):
    """One explicit Euler step: flux outward from CFD enters the lump, in SI units.

    Caller owns monotonic step/time and ensures a trusted, non-concurrently-modified
    directory; this helper rejects mismatches but does not persist anti-replay state.
    """
    source, target = _path(root, input_file), _path(root, output_file)
    if source == target: raise ValueError('input and output must differ')
    if type(step) is not int or step < 0 or not all(_finite(v) for v in (time_s, dt_s, temperature_k, capacity_j_k)) or time_s < 0 or dt_s <= 0 or temperature_k <= 0 or capacity_j_k <= 0:
        raise ValueError('invalid state or time')
    with source.open(encoding='utf-8') as stream:
        sample = json.load(stream)
    if type(sample.get('step')) is not int or sample['step'] != step or not _finite(sample.get('time_s')) or sample['time_s'] != time_s:
        raise ValueError('stale step or time')
    if sample.get('flux_unit') != 'W/m2' or sample.get('area_unit') != 'm2':
        raise ValueError('invalid units')
    faces = sample.get('faces')
    if not isinstance(faces, list) or not faces or any(not isinstance(f, list) or len(f) != 2 or not all(_finite(v) for v in f) or f[1] <= 0 for f in faces):
        raise ValueError('invalid face data')
    power = math.fsum(f * a for f, a in faces)
    energy = power * dt_s
    result_temp = temperature_k + energy / capacity_j_k
    if not all(_finite(v) for v in (power, energy, result_temp)) or result_temp <= 0:
        raise ValueError('nonfinite or nonphysical result')
    result = {'step': step + 1, 'time_s': time_s + dt_s, 'temperature_k': result_temp, 'temperature_unit': 'K', 'external_energy_j': energy, 'cfd_energy_j': -energy}
    if not _finite(result['time_s']): raise ValueError('nonfinite time')
    # Atomic replacement prevents consumers observing a partially written boundary.
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=target.parent, delete=False) as stream:
            tmp = stream.name
            json.dump(result, stream, allow_nan=False)
        os.replace(tmp, target)
    finally:
        if tmp and os.path.exists(tmp): os.unlink(tmp)
    return result
