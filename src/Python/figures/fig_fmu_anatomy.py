#!/usr/bin/env python3
"""Chapter 20: read the FMI 2 description of the C thermal FMU (stdlib only).

The input is the real file src/C/thermal-fmu/modelDescription.xml and the real list of ZIP entries that
src/C/thermal-fmu/build.py writes.  Nothing is built or run here: no FMU is created, no shared library is loaded.
The module only parses the XML and the build script as text, counts what they declare, checks the units of the
thermal equation with the BaseUnit exponents of the XML, and draws two SVGs:

    fmu_zip_tree.svg   the 8 top-level entries of the FMI 2.0.5 ZIP layout and the 3 this FMU stores
    call_order.svg     the calls one step needs, Model Exchange against Co-Simulation (FMI 2.0.5 pseudocode)

The spec lists below (ZIP entries, Co-Simulation capability flags, call sequences) are transcribed from the FMI 2.0.5
documents named in the chapter and are not read from the network.  An FMU built by OpenModelica is not read here: its
modelDescription.xml is made in CI and is not in the repository.
"""
import csv
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

import svgplot

TOPIC = 'fmu-anatomy'
CHAPTERS = ('book/chapters/20-fmi.md', 'book/exercises/20-fmi.md')
# copied from CI records; the strings must appear in the record file
RECORDED = (
    ('t=1 output=2', 'doc/reports/STATUS.md', 'S009 (local run)'),
    ('FMI 9', 'doc/plan/rebuild.md', 'run 42457703276'),
    ('42459071712', 'doc/reports/STATUS.md', 'run 42459071712'),
    ('No problems found', 'doc/reports/thermal-closed-loop-validation.md', 'S009'),
)

ROOT = svgplot.ROOT
XML = ROOT / 'src/C/thermal-fmu/modelDescription.xml'
BUILD = ROOT / 'src/C/thermal-fmu/build.py'

# FMI 2.0.5, 2_3_fmu_distribution.adoc: the top-level entries of the ZIP file (name, required)
ZIP_ENTRIES = (
    ('modelDescription.xml', True), ('model.png', False), ('documentation/', False), ('sources/', False),
    ('binaries/', False), ('resources/', False), ('extra/', False), ('terminalsAndIcons/', False),
)
# FMI 2.0.5, 4_3_co-simulation_schema.adoc: optional attributes of the CoSimulation element (modelIdentifier is required)
CS_FLAGS = (
    'needsExecutionTool', 'canHandleVariableCommunicationStepSize', 'canInterpolateInputs', 'maxOutputDerivativeOrder',
    'canRunAsynchronuously', 'canBeInstantiatedOnlyOncePerProcess', 'canNotUseMemoryManagementFunctions',
    'canGetAndSetFMUstate', 'canSerializeFMUstate', 'providesDirectionalDerivative',
)
# FMI 2.0.5 pseudocode, 3_2_model_exchange_api.adoc (forward Euler, no event): the calls of one integrator step
ME_STEP = (
    'fmi2GetDerivatives', 'fmi2SetTime', 'fmi2SetReal', 'fmi2SetContinuousStates', 'fmi2GetEventIndicators',
    'fmi2CompletedIntegratorStep', 'fmi2GetReal',
)
# FMI 2.0.5 pseudocode, 4_2_co-simulation_api.adoc: the calls one slave needs per communication step
CS_STEP = ('fmi2GetReal', 'fmi2SetReal', 'fmi2DoStep')
DIMS = ('kg', 'm', 's', 'A', 'K', 'mol', 'cd', 'rad')


def parse():
    root = ET.parse(XML).getroot()
    cs = root.find('CoSimulation')
    units = {u.get('name'): {d: int(u.find('BaseUnit').get(d, 0)) for d in DIMS} for u in root.iter('Unit')}
    variables = []
    for v in root.find('ModelVariables'):
        real = v.find('Real')
        variables.append({
            'name': v.get('name'), 'vr': int(v.get('valueReference')), 'causality': v.get('causality'),
            'variability': v.get('variability'), 'initial': v.get('initial') or '', 'unit': real.get('unit'),
            'start': float(real.get('start')), 'min': float(real.get('min')), 'max': float(real.get('max')),
        })
    outputs = [(int(u.get('index')), u.get('dependencies')) for u in root.find('ModelStructure/Outputs')]
    zip_files = re.findall(r"z\.write\([^,]+,\s*'([^']+)'\)", BUILD.read_text(encoding='utf-8'))
    return root, cs, units, variables, outputs, zip_files


def add(*vectors):
    return {d: sum(v[d] for v in vectors) for d in DIMS}


def neg(vector):
    return {d: -vector[d] for d in DIMS}


def fmt(x):
    return f'{x:g}'


def zip_tree_svg(path, zip_files):
    present = {top for top in (f.split('/')[0] + ('/' if '/' in f else '') for f in zip_files)}
    children = {}
    for f in zip_files:
        if '/' in f:
            children.setdefault(f.split('/')[0] + '/', []).append(f.split('/', 1)[1])
    width, row, top = 720, 34, 90
    height = top + row * (len(ZIP_ENTRIES) + sum(len(c) for c in children.values())) + 24
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
        '<title>ZIP entries of the C thermal FMU against the FMI 2.0.5 layout</title>',
        '<desc>Eight top-level entries of the FMI 2.0.5 ZIP layout. A filled square marks an entry the C thermal FMU stores '
        '(modelDescription.xml, binaries, documentation); a hollow square marks an entry it does not store.</desc>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
        f'<text x="24" y="30" font-size="15" font-weight="700" fill="#162236" {svgplot.FONT}>ThermalNative.fmu: {len(zip_files)} files, '
        f'{len(present)} of {len(ZIP_ENTRIES)} top-level entries</text>',
        f'<text x="24" y="50" font-size="12" fill="#33475b" {svgplot.FONT}>filled = stored by build.py, hollow = not stored; R = required, O = optional</text>',
    ]
    y = top
    for name, required in ZIP_ENTRIES:
        on = name in present
        parts.append(f'<rect x="28" y="{y - 12}" width="14" height="14" fill="{"#1f6fb2" if on else "#ffffff"}" stroke="#1f6fb2" stroke-width="2"/>')
        parts.append(f'<text x="54" y="{y}" font-size="14" fill="#162236" {svgplot.FONT}>{escape(name)}</text>')
        parts.append(f'<text x="330" y="{y}" font-size="12" fill="#33475b" {svgplot.FONT}>{"R" if required else "O"}  {"stored" if on else "not stored"}</text>')
        y += row
        for child in children.get(name, []):
            parts.append(f'<line x1="35" y1="{y - row + 4}" x2="35" y2="{y - 10}" stroke="#33475b" stroke-width="1.5"/>')
            parts.append(f'<line x1="35" y1="{y - 10}" x2="62" y2="{y - 10}" stroke="#33475b" stroke-width="1.5"/>')
            parts.append(f'<text x="70" y="{y - 6}" font-size="13" fill="#33475b" {svgplot.FONT}>{escape(child)}</text>')
            y += row
    parts.append(f'<text x="24" y="{height - 16}" font-size="12" fill="#33475b" {svgplot.FONT}>linux64 is the FMI 2.0 name; FMI 3.0 calls it x86_64-linux</text>')
    parts.append('</svg>')
    svgplot.Path(path).write_bytes(('\n'.join(parts) + '\n').encode('utf-8'))


def call_order_svg(path):
    width, row, top = 720, 32, 86
    height = top + row * (len(ME_STEP) + 1) + 16
    cols = ((24, 'Model Exchange', 'importer integrates', ME_STEP, 'importer: x = x + h * der'),
            (384, 'Co-Simulation', 'FMU integrates', CS_STEP, 'FMU: integrates t to t + h inside'))
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">',
        '<title>Calls of one step: Model Exchange against Co-Simulation</title>',
        f'<desc>Model Exchange needs {len(ME_STEP)} FMI calls per forward Euler step because the importer integrates; '
        f'Co-Simulation needs {len(CS_STEP)} calls per communication step for one slave because fmi2DoStep integrates inside the FMU.</desc>',
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]
    for x0, head, who, calls, inner in cols:
        parts.append(f'<text x="{x0}" y="30" font-size="15" font-weight="700" fill="#162236" {svgplot.FONT}>{head}</text>')
        parts.append(f'<text x="{x0}" y="50" font-size="12" fill="#33475b" {svgplot.FONT}>{who}: {len(calls)} calls per step</text>')
        y = top
        for i, call in enumerate(calls, 1):
            parts.append(f'<rect x="{x0}" y="{y - 20}" width="310" height="26" fill="#ffffff" stroke="#1f6fb2" stroke-width="1.5"/>')
            parts.append(f'<text x="{x0 + 10}" y="{y - 2}" font-size="13" fill="#162236" {svgplot.FONT}>{i}. {escape(call)}</text>')
            y += row
            if call == calls[0] and calls is ME_STEP:
                parts.append(f'<rect x="{x0}" y="{y - 20}" width="310" height="26" fill="#ffffff" stroke="#c1121f" stroke-width="1.5" stroke-dasharray="7 4"/>')
                parts.append(f'<text x="{x0 + 10}" y="{y - 2}" font-size="13" fill="#c1121f" {svgplot.FONT}>{escape(inner)}</text>')
                y += row
            if calls is CS_STEP and call == 'fmi2DoStep':
                parts.append(f'<rect x="{x0}" y="{y - 20}" width="310" height="26" fill="#ffffff" stroke="#c1121f" stroke-width="1.5" stroke-dasharray="7 4"/>')
                parts.append(f'<text x="{x0 + 10}" y="{y - 2}" font-size="13" fill="#c1121f" {svgplot.FONT}>{escape(inner)}</text>')
                y += row
    parts.append(f'<text x="24" y="{height - 16}" font-size="12" fill="#33475b" {svgplot.FONT}>solid = FMI call, dashed = work done without a call; forward Euler, no event, FMI 2.0.5 pseudocode</text>')
    parts.append('</svg>')
    svgplot.Path(path).write_bytes(('\n'.join(parts) + '\n').encode('utf-8'))


def build(out_dir):
    out_dir = Path(out_dir)
    root, cs, units, variables, outputs, zip_files = parse()
    assert root.get('fmiVersion') == '2.0' and cs is not None
    # every variable has a start inside [min, max]; value references are 0..n-1 in order
    assert all(v['min'] <= v['start'] <= v['max'] for v in variables)
    assert [v['vr'] for v in variables] == list(range(len(variables)))
    names = [v['name'] for v in variables]
    kinds = {}
    for v in variables:
        kinds[v['causality']] = kinds.get(v['causality'], 0) + 1
    by = {v['name']: v for v in variables}
    # the one output has an empty dependencies list, so it does not depend on an input at a communication point
    (index, deps), = outputs
    assert names[index - 1] == 'T' and deps == '' and by['T']['causality'] == 'output'
    # C dT/dt = G (TEnv - T) + Q: every term is a power (W)
    per_s = {d: (-1 if d == 's' else 0) for d in DIMS}
    watt = units['W']
    assert add(units['J/K'], units['K'], per_s) == watt
    assert add(units['W/K'], units['K']) == watt
    assert units['W'] == watt and by['Q']['unit'] == 'W'
    tau_dim = add(units['J/K'], neg(units['W/K']))
    assert tau_dim == {d: (1 if d == 's' else 0) for d in DIMS}
    tau = by['C']['start'] / by['G']['start']
    declared = [a for a in cs.attrib if a in CS_FLAGS]
    # S099: chapter 20 says this FMU declares one capability only; canGetAndSetFMUstate stays false, so chapter 25's step retry is not possible
    assert declared == ['canHandleVariableCommunicationStepSize'] and cs.attrib[declared[0]] == 'true', declared
    # chapter 20: start is min or above, max or below; Q starts at its min (0)
    assert [v['name'] for v in variables if v['start'] == v['min']] == ['Q']
    assert set(cs.attrib) - set(CS_FLAGS) == {'modelIdentifier'} and len(CS_FLAGS) == 10
    assert zip_files == ['modelDescription.xml', 'binaries/linux64/ThermalNative.so', 'documentation/fmi2Functions.h']
    present = {f.split('/')[0] + ('/' if '/' in f else '') for f in zip_files}
    assert present <= {n for n, _ in ZIP_ENTRIES}

    columns = ('name', 'valueReference', 'causality', 'variability', 'initial', 'unit', 'start', 'min', 'max')
    with (out_dir / 'variables.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh, lineterminator='\n')
        writer.writerow(columns)
        for v in variables:
            writer.writerow([v['name'], v['vr'], v['causality'], v['variability'], v['initial'], v['unit'],
                             fmt(v['start']), fmt(v['min']), fmt(v['max'])])
    zip_tree_svg(out_dir / 'fmu_zip_tree.svg', zip_files)
    call_order_svg(out_dir / 'call_order.svg')
    return {
        'fmi_version': root.get('fmiVersion'), 'n_variables': str(len(variables)), 'n_input': str(kinds['input']),
        'n_output': str(kinds['output']), 'n_parameter': str(kinds['parameter']), 'n_units': str(len(units)),
        'tau_s': fmt(tau), 'flags_total': str(len(CS_FLAGS)), 'flags_declared': str(len(declared)),
        'flags_default': str(len(CS_FLAGS) - len(declared)), 'zip_files': str(len(zip_files)),
        'zip_present': str(len(present)), 'zip_total': str(len(ZIP_ENTRIES)),
        'zip_required': str(sum(1 for _, r in ZIP_ENTRIES if r)), 'me_calls': str(len(ME_STEP)),
        'cs_calls': str(len(CS_STEP)), 't_start': fmt(by['T']['start']), 'c_start': fmt(by['C']['start']),
        'g_start': fmt(by['G']['start']), 'event_indicators': root.get('numberOfEventIndicators'),
    }


def CLAIMS(values):
    return [
        values['fmi_version'], values['n_variables'], values['n_input'], values['n_output'], values['n_parameter'],
        values['n_units'], values['tau_s'], values['flags_declared'], values['flags_default'],
        values['zip_present'], values['zip_total'], values['me_calls'], values['cs_calls'],
        values['t_start'], values['c_start'], values['g_start'],
        # S099: 文ごとに守る。宣言は 1 つ、残りは既定のまま（`maxOutputDerivativeOrder` は 0、ほかは false）
        f"宣言があるのは `canHandleVariableCommunicationStepSize=\"true\"` の {values['flags_declared']} つで、残る {values['flags_default']} 個は既定のまま（`maxOutputDerivativeOrder` は整数で 0、ほか 8 個は false）",
        'start は min と max の間（`Q` は min と同じ 0）',
    ]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
