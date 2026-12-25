#!/usr/bin/env python3
"""Refrigeration cycle of R134a for the HVAC deep dive (L1-5, L2-8, L3-4), S221.  Standard library only.

There is NO property formula of the refrigerant in this file.  Every enthalpy, entropy, density, temperature and pressure of R134a comes from
data/hvac-refcycle-omc/, the table written by src/Modelica/hvac-experiments/refcycle/refresh_hvac_refcycle.py from Modelica.Media.R134a.R134a_ph of MSL 4.1.0
(a local run of omc 1.28.0-dev.beta.2; 1.27.2 not run).  What is computed here is the balance of the cycle: heats, work, COPs, the Carnot COP for the same
two temperatures, the effect of the compressor efficiency, superheat and subcooling, and the size of the error of MSL's isentropicEnthalpy.
All quantities are SI (K, Pa, J/kg, J/(kg K), kg/m3); the pages show degC and kJ/kg.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OMC = ROOT / 'data' / 'hvac-refcycle-omc'
T0 = 273.15


def read(name):
    """Rows of a CSV in data/hvac-refcycle-omc/ as dicts of floats; the prefixes 'cs.' and 'c.' of the omc names are dropped."""
    with (OMC / name).open(newline='') as f:
        return [{k.split('.')[-1]: float(v) for k, v in r.items()} for r in csv.DictReader(f)]


def cases():
    return read('cases.csv')


def group(rows, g, **where):
    """Rows of group g whose columns equal the given values (floats compare with a small tolerance)."""
    return [r for r in rows if r['g'] == g and all(abs(r[k] - v) < 1e-6 for k, v in where.items())]


def one(rows, g, **where):
    found = group(rows, g, **where)
    if len(found) != 1:
        raise LookupError(f'group {g} {where}: {len(found)} rows')
    return found[0]


# ---- the balance of one cycle ------------------------------------------------------------------------------------------------

def balance(c, h2s='h2s'):
    """Heats and COPs of a cycle row.  h2s is the column of the isentropic enthalpy to use ('h2s' = bisection on specificEntropy, the default; 'h2s_msl' = isentropicEnthalpy)."""
    h2 = c['h1'] + (c[h2s] - c['h1']) / c['eta']
    q_e = c['h1'] - c['h4']                  # cooling effect per kg of refrigerant
    w = h2 - c['h1']                         # compressor work per kg (enthalpy rise)
    q_c = h2 - c['h3']                       # heat given off per kg
    return {'h2': h2, 'q_e': q_e, 'w': w, 'q_c': q_c, 'cop_c': q_e / w, 'cop_h': q_c / w, 'closure': q_c - (q_e + w), 'vol': q_e * c['d1']}


def carnot_cool(Te, Tc):
    """COP of a reversible refrigerator between Te and Tc: Q_e/T_e = Q_c/T_c gives Te/(Tc - Te)."""
    return Te / (Tc - Te)


def carnot_heat(Te, Tc):
    return Tc / (Tc - Te)


def useless_superheat_cop(base, sh):
    """Cooling COP when the superheat of row `sh` is picked up on the way (suction line) and is NOT counted in the cooling effect: q_e stays that of `base`, the work is that of `sh`."""
    return (base['h1'] - base['h4']) / (balance(sh)['h2'] - sh['h1'])


# ---- tables from the saturation sweep -----------------------------------------------------------------------------------------

def saturation():
    return read('saturation.csv')


def sat_at(T):
    rows = [r for r in saturation() if abs(r['T'] - T) < 1e-6]
    if len(rows) != 1:
        raise LookupError(f'no saturation row at {T} K')
    return rows[0]


def expander_cop(c, Te, Tc):
    """COP of the ideal cycle when the expansion valve is replaced by an isentropic expander whose work is credited to the compressor.
    Uses only table values: h and s of the saturated liquid at Tc (state 3) and the dome at Te (state 4s)."""
    lc, le = sat_at(Tc), sat_at(Te)
    x = (lc['s_l'] - le['s_l']) / (le['s_v'] - le['s_l'])        # quality at the end of the isentropic expansion
    h4s = le['h_l'] + x * (le['h_v'] - le['h_l'])
    b = balance(c)
    q_e = c['h1'] - h4s
    w = b['w'] - (c['h3'] - h4s)
    return q_e / w, x, h4s


# ---- the error of MSL's isentropicEnthalpy ------------------------------------------------------------------------------------

def isentropic_stats(rows):
    bad = [r for r in rows if abs(r['ds_msl']) > 0.5]
    return {'n': len(rows), 'n_bad': len(bad), 'max_ds_msl': max(abs(r['ds_msl']) for r in rows), 'max_ds_bis': max(abs(r['ds_bis']) for r in rows),
            'max_ds_tight': max(abs(r['ds_tight']) for r in rows), 'max_dh': max(abs(r['h2s_msl'] - r['h2s']) for r in rows),
            'max_tight_vs_bis': max(abs(r['h2s_tight'] - r['h2s']) for r in rows),
            'max_cop_over': max((balance(r, 'h2s_msl')['cop_c'] / balance(r)['cop_c'] - 1) for r in rows)}


# ---- checks against the NIST table -------------------------------------------------------------------------------------------

def nist_comparison():
    """MSL values at the pressures of the 8 NIST rows against the NIST values.  Returns rows (T_nist, dT, dh_l, dh_v, ds_l, ds_v) in K, kJ/kg, kJ/(kg K)."""
    with (OMC / 'nist_rows.csv').open(newline='') as f:
        nist = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
    msl = read('nist_check.csv')
    out = []
    for n, m in zip(nist, msl):
        out.append((n['T_K'], m['Tsat'] - n['T_K'], m['h_l'] / 1e3 - n['h_l_kJ_per_kg'], m['h_v'] / 1e3 - n['h_v_kJ_per_kg'],
                    m['s_l'] / 1e3 - n['s_l_kJ_per_kgK'], m['s_v'] / 1e3 - n['s_v_kJ_per_kgK']))
    return out


def reference_state():
    """MSL's zero of enthalpy and entropy, read from the saturated liquid at 0 and -40 degC (kJ/kg, J/(kg K))."""
    a, b = sat_at(273.15), sat_at(233.15)
    return {'h_l_0': a['h_l'], 's_l_0': a['s_l'], 'h_l_m40': b['h_l'], 's_l_m40': b['s_l']}
