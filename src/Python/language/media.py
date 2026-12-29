#!/usr/bin/env python3
"""Media (language L2-6, S288): what the omc runs of MediaLab.mo (src/Modelica/language-experiments/names/) are checked against.  Standard library only; omc is not called here.

Four media of Modelica.Media (MSL 4.1.0) are put in the same small model: 1 kg heated at the constant pressure p0 = 3 MPa by Q = 1000 W (m der(h) = Q), and three probes that read
h, d and cp at (3 MPa, 300 K), (80 MPa, 300 K) and (3 MPa, T2).  A medium has no exact solution, so each value is compared with something that does not depend on the omc version:

- ConstantPropertyLiquidWater: the constants cp_const, d_const and T0 of the library (h = cp_const (T - T0)); the temperature of the heated mass T(t) = 300 + Q t / (m cp_const)
- StandardWater (IF97): the test values that IAPWS publishes for computer-program verification of the basic equation of region 1 (Table 5 of the Revised Release, August 2007)
- DryAirNasa: d = p / (R_s T) with R_s = 8.314510 / MM, cp from the NASA coefficients, h(T2) - h(T1) = the integral of cp (the constants of h cancel)
- Glycol47: the tables are NOT passed through exactly: TableBased fits a polynomial of degree 2 to each table (npol = 2), so the value at a node differs from the table.
  The reference is the same least-squares polynomial (normal equations here, LAPACK in the library); the distance of the polynomial from the table nodes is recorded as well.

`ANCHORS` are the lines of the local copy of the library that the page cites (file, line, text that must be on it); `refresh_msl()` checks them and counts what the page counts.
Tests do not read the library (CI has no copy); they read the records in data/language-names/media/.
"""
import csv
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'data/language-names/media'
MSL_FOLDER = 'Modelica 4.1.0+maint.om'

SHARE = 'names'
TOLERANCE = 1e-10          # the Tolerance of the experiment annotations of MediaLab.mo
STOP = 100.0               # s, StopTime of the Heated models
INTERVALS = 100
M, Q, P0, T0 = 1.0, 1000.0, 3e6, 300.0
POINTS = {'a': (3e6, 300.0), 'b': (80e6, 300.0)}       # point c is (3e6, T2 of the model)
T2 = {'WaterConstant': 350.0, 'GlycolTable': 350.0, 'AirIdeal': 350.0, 'WaterIF97': 500.0}
MODELS = {'WaterConstant': 'MediaLab.Examples.WaterConstant', 'GlycolTable': 'MediaLab.Examples.GlycolTable',
          'AirIdeal': 'MediaLab.Examples.AirIdeal', 'WaterIF97': 'MediaLab.Examples.WaterIF97'}
FN_MODEL = 'MediaLab.Examples.WaterConstantFn'
BROKEN = {'NoRedeclare': 'MediaLab.Broken.NoRedeclare', 'WrongXSize': 'MediaLab.Broken.WrongXSize', 'OutOfRange': 'MediaLab.Broken.OutOfRange'}
QUANTITIES = ('h', 'd', 'cp')

# Tolerances.  Relative to the value.  The probes' values are read as the integral over the 100 s run divided by 100 (a linear function of time: exact for the integrator).
RTOL_CONSTANT = 1e-9       # constants and a closed formula evaluated in double precision: far below, 1e-9 only leaves room for the integral state
RTOL_PUBLISHED = 1e-8      # IAPWS prints 9 significant digits, so one unit of the last digit is 1e-8 of a value that starts with 1 (half a unit, 5e-9, is the rounding of the printed value); the tolerance is one unit
RTOL_IF97_CP = 1e-4       # StandardWater gives cp from (p, h) through the backward equation T(p, h), which IAPWS allows to differ from the basic equation by 25 mK (Eq. 12)
RTOL_FIT = 1e-9            # the library's least-squares fit (LAPACK) against the normal equations here
STATE_RTOL = 1000 * TOLERANCE       # the heated state h(t) = h0 + Q t / m, relative to its largest value: 1000 times the Tolerance of the experiment annotation

# --- the lines of the local copy that the page cites ------------------------------------------------------------------------------------
# key, file (under the library folder), line, text that must be on that line
ANCHORS = [
    ('partial_medium', 'Media/package.mo', 3944, 'partial package PartialMedium'),
    ('thermo_states', 'Media/package.mo', 3951, 'ThermoStates "Enumeration type'),
    ('medium_name', 'Media/package.mo', 3952, 'constant String mediumName='),
    ('single_state', 'Media/package.mo', 3957, 'constant Boolean singleState'),
    ('nx', 'Media/package.mo', 3984, 'constant Integer nX=nS'),
    ('thermodynamic_state', 'Media/package.mo', 3996, 'replaceable record ThermodynamicState'),
    ('base_properties', 'Media/package.mo', 4001, 'replaceable partial model BaseProperties'),
    ('base_p_input', 'Media/package.mo', 4003, 'InputAbsolutePressure p'),
    ('base_h_input', 'Media/package.mo', 4006, 'InputSpecificEnthalpy h'),
    ('base_state', 'Media/package.mo', 4014, 'ThermodynamicState state'),
    ('preferred_states', 'Media/package.mo', 4016, 'parameter Boolean preferredMediumStates=false'),
    ('base_xi_equation', 'Media/package.mo', 4038, 'Xi = X[1:nXi];'),
    ('base_doc_variables', 'Media/package.mo', 4073, '7+nXi variables'),
    ('base_doc_equations', 'Media/package.mo', 4108, '5 equations'),
    ('base_doc_inputs', 'Media/package.mo', 4115, '2 + nXi'),
    ('set_state_ptx', 'Media/package.mo', 4128, 'replaceable partial function setState_pTX'),
    ('set_state_phx', 'Media/package.mo', 4137, 'replaceable partial function setState_phX'),
    ('dynamic_viscosity', 'Media/package.mo', 4237, 'replaceable partial function dynamicViscosity'),
    ('density', 'Media/package.mo', 4271, 'replaceable partial function density'),
    ('specific_enthalpy', 'Media/package.mo', 4277, 'replaceable partial function specificEnthalpy'),
    ('specific_cp', 'Media/package.mo', 4310, 'replaceable partial function specificHeatCapacityCp'),
    ('simple_medium', 'Media/package.mo', 5895, 'partial package PartialSimpleMedium'),
    ('simple_states', 'Media/package.mo', 5898, 'IndependentVariables.pT'),
    ('simple_h', 'Media/package.mo', 6049, 'h := cp_const*(state.T - T0);'),
    ('simple_set_state', 'Media/package.mo', 5954, 'redeclare function setState_pTX'),
    ('gas_reference', 'Media/IdealGases/Common/Functions.mo', 8, 'ReferenceEnthalpy.ZeroAt0K'),
    ('const_water', 'Media/Water/package.mo', 34, 'package ConstantPropertyLiquidWater'),
    ('const_cp', 'Media/Water/package.mo', 50, 'cp_const=4184'),
    ('const_d', 'Media/Water/package.mo', 52, 'd_const=995.586'),
    ('const_t0', 'Media/Water/package.mo', 58, 'T0=273.15'),
    ('standard_water', 'Media/Water/package.mo', 67, 'package StandardWater = WaterIF97_ph'),
    ('if97_ph', 'Media/Water/package.mo', 97, 'package WaterIF97_ph'),
    ('if97_ph_states', 'Media/Water/package.mo', 99, 'IndependentVariables.ph'),
    ('if97_single_state', 'Media/Water/package.mo', 116, 'singleState=false'),
    ('if97_state_record', 'Media/Water/package.mo', 136, 'redeclare record extends ThermodynamicState'),
    ('if97_density', 'Media/Water/package.mo', 470, 'redeclare function extends density'),
    ('if97_cp', 'Media/Water/package.mo', 523, 'redeclare function extends specificHeatCapacityCp'),
    ('if97_cp_ph', 'Media/Water/package.mo', 532, 'IF97_Utilities.cp_ph'),
    ('if97_set_state_ptx', 'Media/Water/package.mo', 827, 'redeclare function extends setState_pTX'),
    ('if97_g5_range', 'Media/Water/IF97_Utilities.mo', 2353, 'T <= 2273.15'),
    ('if97_tph1', 'Media/Water/IF97_Utilities.mo', 6596, 'aux.T := BaseIF97.Basic.tph1(aux.p, aux.h);'),
    ('glycol', 'Media/Incompressible.mo', 11, 'package Glycol47'),
    ('glycol_density', 'Media/Incompressible.mo', 16, 'tableDensity='),
    ('glycol_density_rows', 'Media/Incompressible.mo', 17, '-30, 1066; -20, 1062; -10, 1058; 0, 1054;'),
    ('glycol_density_rows2', 'Media/Incompressible.mo', 18, '20, 1044; 40, 1030; 60, 1015; 80, 999; 100, 984'),
    ('glycol_cp', 'Media/Incompressible.mo', 19, 'tableHeatCapacity='),
    ('glycol_cp_rows', 'Media/Incompressible.mo', 20, '-30, 3450; -20, 3490; -10, 3520; 0, 3560;'),
    ('glycol_cp_rows2', 'Media/Incompressible.mo', 21, '20, 3620; 40, 3690; 60, 3760; 80, 3820; 100, 3890'),
    ('table_states', 'Media/Incompressible.mo', 126, 'ThermoStates = if enthalpyOfT'),
    ('table_single_state', 'Media/Incompressible.mo', 132, 'singleState=true'),
    ('table_enthalpy_of_t', 'Media/Incompressible.mo', 136, 'constant Boolean enthalpyOfT=true'),
    ('table_npol', 'Media/Incompressible.mo', 148, 'constant Integer npol=2'),
    ('table_poly_rho', 'Media/Incompressible.mo', 178, 'poly_rho'),
    ('table_h_t', 'Media/Incompressible.mo', 398, 'h :=h0 + Polynomials.integralValue(poly_Cp'),
    ('dry_air', 'Media/Air/DryAirNasa.mo', 2, 'package DryAirNasa'),
    ('single_gas_nasa', 'Media/IdealGases/Common/package.mo', 45, 'partial package SingleGasNasa'),
    ('gas_states', 'Media/IdealGases/Common/package.mo', 49, 'IndependentVariables.pT'),
    ('gas_single_state', 'Media/IdealGases/Common/package.mo', 54, 'singleState=false'),
    ('gas_density', 'Media/IdealGases/Common/package.mo', 171, 'd := state.p/(data.R_s*state.T);'),
    ('gas_set_state_ptx', 'Media/IdealGases/Common/package.mo', 101, 'redeclare function setState_pTX'),
    ('nasa_r', 'Media/IdealGases/Common/SingleGasesData.mo', 5, 'R_NASA_2002'),
    ('nasa_air', 'Media/IdealGases/Common/SingleGasesData.mo', 47, 'constant IdealGases.Common.DataRecord Air('),
    ('nasa_cp', 'Media/IdealGases/Common/Functions.mo', 14, 'function cp_T'),
    ('mixture_set_state_ptx', 'Media/IdealGases/Common/package.mo', 637, 'redeclare function setState_pTX'),
    ('mixture_x_cat', 'Media/IdealGases/Common/package.mo', 646, 'cat(1,X,{1-sum(X)})'),
    ('combustion_air', 'Media/IdealGases/MixtureGases.mo', 5, 'package CombustionAir'),
]

# --- the values the omc runs are compared with -------------------------------------------------------------------------------------------

CONST = {'cp': 4184.0, 'd': 995.586, 'T0': 273.15}       # Water/package.mo:50, :52, :58


def const_water(p, T):
    return {'h': CONST['cp'] * (T - CONST['T0']), 'd': CONST['d'], 'cp': CONST['cp']}


# IAPWS-IF97 Revised Release (August 2007), Table 5: v / (m3 kg-1), h / (kJ kg-1), cp / (kJ kg-1 K-1) of Eq. (7) (region 1).  Printed with 9 significant digits.
IAPWS_TABLE5 = {(3e6, 300.0): (0.100215168e-2, 0.115331273e3, 0.417301218e1),
                (80e6, 300.0): (0.971180894e-3, 0.184142828e3, 0.401008987e1),
                (3e6, 500.0): (0.120241800e-2, 0.975542239e3, 0.465580682e1)}


def if97(p, T):
    v, h, cp = IAPWS_TABLE5[(p, T)]
    return {'h': h * 1e3, 'd': 1.0 / v, 'cp': cp * 1e3}


R_NASA = 8.314510                                  # SingleGasesData.mo:5, J/(mol.K)
AIR = {'MM': 0.0289651159, 'Tlimit': 1000.0,
       'alow': [10099.5016, -196.827561, 5.00915511, -0.00576101373, 1.06685993e-005, -7.94029797e-009, 2.18523191e-012]}     # SingleGasesData.mo:47
R_S = R_NASA / AIR['MM']


def air_cp(T):
    """cp of Air below Tlimit (1000 K): R_s (a1/T^2 + a2/T + a3 + a4 T + a5 T^2 + a6 T^3 + a7 T^4), Functions.mo:14 (the low-temperature set)."""
    assert T < AIR['Tlimit']
    a = AIR['alow']
    return R_S * (a[0] / T**2 + a[1] / T + a[2] + a[3] * T + a[4] * T**2 + a[5] * T**3 + a[6] * T**4)


def air_dh(T1, T2):
    """h(T2) - h(T1) = integral of cp: the antiderivative of the low-temperature set (the constants b1 and H0, Hf of h cancel)."""
    a = AIR['alow']

    def F(T):
        return R_S * (-a[0] / T + a[1] * math.log(T) + a[2] * T + a[3] * T**2 / 2 + a[4] * T**3 / 3 + a[5] * T**4 / 4 + a[6] * T**5 / 5)
    return F(T2) - F(T1)


def air(p, T):
    return {'d': p / (R_S * T), 'cp': air_cp(T)}


# Glycol47 (Incompressible.mo:16-21), temperatures in degC (TinK = false)
GLYCOL_T = [-30, -20, -10, 0, 20, 40, 60, 80, 100]
GLYCOL_RHO = [1066, 1062, 1058, 1054, 1044, 1030, 1015, 999, 984]
GLYCOL_CP = [3450, 3490, 3520, 3560, 3620, 3690, 3760, 3820, 3890]
NPOL = 2


def fit(xs, ys, n=NPOL):
    """Least-squares polynomial of degree n, coefficients from the highest power (the order of Modelica.Math.Polynomials), by the normal equations."""
    m = n + 1
    A = [[sum(x ** (2 * n - i - j) for x in xs) for j in range(m)] for i in range(m)]
    b = [sum(y * x ** (n - i) for x, y in zip(xs, ys)) for i in range(m)]
    for i in range(m):                      # Gaussian elimination with partial pivoting
        piv = max(range(i, m), key=lambda r: abs(A[r][i]))
        A[i], A[piv], b[i], b[piv] = A[piv], A[i], b[piv], b[i]
        for r in range(i + 1, m):
            f = A[r][i] / A[i][i]
            A[r] = [x - f * y for x, y in zip(A[r], A[i])]
            b[r] -= f * b[i]
    c = [0.0] * m
    for i in reversed(range(m)):
        c[i] = (b[i] - sum(A[i][j] * c[j] for j in range(i + 1, m))) / A[i][i]
    return c


def poly(c, x):
    v = 0.0
    for k in c:
        v = v * x + k
    return v


def poly_integral(c, x):
    """integral of the polynomial from 0 to x."""
    n = len(c)
    return sum(k * x ** (n - i) / (n - i) for i, k in enumerate(c))


POLY_RHO, POLY_CP = fit(GLYCOL_T, GLYCOL_RHO), fit(GLYCOL_T, GLYCOL_CP)
T_ZERO = 273.15                                    # T0 of Glycol47 (the enthalpy is zero at 0 degC)


def glycol(p, T):
    t = T - T_ZERO
    return {'h': poly_integral(POLY_CP, t), 'd': poly(POLY_RHO, t), 'cp': poly(POLY_CP, t)}


def glycol_node_gap():
    """How far the fitted polynomials are from the table nodes: (max |rho fit - table|, max |cp fit - table|) over the 9 nodes."""
    return (max(abs(poly(POLY_RHO, t) - y) for t, y in zip(GLYCOL_T, GLYCOL_RHO)), max(abs(poly(POLY_CP, t) - y) for t, y in zip(GLYCOL_T, GLYCOL_CP)))


def expected_point(model, p, T):
    """{'h': , 'd': , 'cp': } (h only as a difference for the air) that the medium of `model` must give at (p, T), from the sources above."""
    if model == 'WaterConstant':
        return const_water(p, T)
    if model == 'WaterIF97':
        return if97(p, T)
    if model == 'GlycolTable':
        return glycol(p, T)
    if model == 'AirIdeal':
        return air(p, T)
    raise KeyError(model)


def rtol_of(model, quantity):
    if model == 'WaterIF97':
        return RTOL_IF97_CP if quantity == 'cp' else RTOL_PUBLISHED
    if model == 'GlycolTable':
        return RTOL_FIT
    return RTOL_CONSTANT


def point_of(model, name):
    """(p, T) of the probe a, b or c of `model`."""
    return (3e6, T2[model]) if name == 'c' else POINTS[name]


# --- reading an omc result ---------------------------------------------------------------------------------------------------------------

def read_points(res, prefix=''):
    """{probe: {quantity: value}} from the result of a Heated model: the integral over the run divided by the stop time (Ih, Id, Icp of each probe)."""
    t_end = res['time'][-1]
    return {pt: {q: res[f'{pt}.I{q}'][-1] / t_end for q in QUANTITIES} for pt in 'abc' if f'{pt}.Ih' in res}


def heat_errors(model, res, state_h='medium.h', state_t='medium.T'):
    """Largest |h - (h0 + Q t / m)| over every row (h0 = the h of probe a, which is read at the same point), and for the constant water the largest |T - exact| over every row."""
    h0 = read_points(res)['a']['h']
    out = {'h0': h0, 'h_error': max(abs(h - (h0 + Q * t / M)) for t, h in zip(res['time'], res[state_h]))}
    if model.startswith('WaterConstant'):
        out['T_error'] = max(abs(T - (T0 + Q * t / (M * CONST['cp']))) for t, T in zip(res['time'], res[state_t]))
    return out


def h_scale(model):
    """Largest |h| of the heated state, used to turn STATE_RTOL into an absolute number."""
    h0 = expected_point(model, P0, T0).get('h')
    return abs(h0 if h0 is not None else 0.0) + Q * STOP / M


# --- counting in the local copy of the library (refresh only) ---------------------------------------------------------------------------

def check_anchors(msl):
    bad = []
    for key, rel, line, expect in ANCHORS:
        lines = (msl / rel).read_text(encoding='utf-8').splitlines()
        if expect not in lines[line - 1]:
            bad.append((key, rel, line, expect))
    return bad


def msl_counts(msl):
    """What the page counts, found in Media/package.mo between 'partial package PartialMedium' and 'end PartialMedium;'."""
    lines = (msl / 'Media/package.mo').read_text(encoding='utf-8').splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip() == 'partial package PartialMedium')
    end = next(i for i, l in enumerate(lines) if i > start and l.strip() == 'end PartialMedium;')
    body = lines[start:end + 1]
    bp0 = next(i for i, l in enumerate(body) if 'replaceable partial model BaseProperties' in l)
    bp1 = next(i for i, l in enumerate(body) if i > bp0 and l.strip() == 'equation')
    bp = '\n'.join(body[bp0 + 1:bp1])
    bp = re.sub(r'//[^\n]*', '', re.sub(r'"[^"]*"', '', bp))            # description strings and comments
    decl = [d for d in bp.split(';') if d.strip() and not re.match(r'\s*connector\b', d)]       # the three local connector definitions are not components
    params = [d for d in decl if re.search(r'\bparameter\b', d)]
    constants = [l for l in body[:bp0 - 1] if re.match(r'^    constant\b', l)]
    partial_functions = [l for l in body if re.match(r'^    replaceable partial function \w+', l)]
    return [('partial_medium_lines', end - start + 1, 'lines from partial package PartialMedium to end PartialMedium'),
            ('constants', len(constants), 'lines that start a constant declaration before BaseProperties (a declaration may continue on the next line)'),
            ('base_components', len(decl) - len(params), 'declarations of BaseProperties in PartialMedium that are not parameters (p, Xi, h, d, T, X, u, R_s, MM, state, T_degC, p_bar)'),
            ('base_parameters', len(params), 'parameters of BaseProperties (preferredMediumStates, standardOrderComponents)'),
            ('partial_functions', len(partial_functions), 'replaceable partial functions of PartialMedium (the functions that a medium must give)')]


def refresh_msl(msl, out=DATA):
    """Write msl_counts.csv and msl_lines.csv.  `msl` is the library folder (Modelica 4.1.0+maint.om)."""
    bad = check_anchors(msl)
    assert not bad, bad
    out.mkdir(parents=True, exist_ok=True)
    for name, header, rows in (('msl_counts.csv', ['key', 'value', 'note'], msl_counts(msl)), ('msl_lines.csv', ['key', 'file', 'line', 'text'], ANCHORS)):
        with (out / name).open('w', newline='', encoding='utf-8') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(header)
            w.writerows(rows)


def read_rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


if __name__ == '__main__':
    import sys
    refresh_msl(Path(sys.argv[1]) / MSL_FOLDER if not sys.argv[1].endswith('.om') else Path(sys.argv[1]))
