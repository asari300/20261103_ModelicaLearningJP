#!/usr/bin/env python3
"""Rankine cycle energy balance with GIVEN specific enthalpies, stdlib only.

The enthalpies below are values chosen for the exercise, not values read from a steam
table.  No property library is used (book/chapters/14-clara.md says so).  The module
closes the energy balance of a four-state cycle and of the same cycle with one steam
extraction that feeds a heat exchanger (a building heat supply).
"""
import csv
from pathlib import Path

import svgplot

TOPIC = 'rankine-balance'
CHAPTERS = ('book/chapters/14-clara.md', 'book/exercises/14-clara.md')

# given specific enthalpies [kJ/kg] and mass flow [kg/s]
M = 2.0
H1 = 200.0        # condenser outlet (pump inlet)
W_PUMP = 10.0     # pump work per kg, so h2 = h1 + W_PUMP
H3 = 3300.0       # boiler outlet (turbine inlet)
H4 = 2300.0       # turbine outlet (condenser inlet)
# extraction: steam taken from the turbine at H_EXT, condensate returns to the feed water at H_RET
H_EXT = 2700.0
H_RET = 300.0
M_EXT = 0.5
# exercise: isentropic expansion end state and turbine isentropic efficiency
H4S = 2200.0
ETA_T = 0.85
# exercise: a poorer turbine outlet and a larger extraction
H4_ALT = 2400.0
M_EXT_ALT = 1.0
# first exercise: the 200 kW of the old chapter
SIMPLE_M = 2.0
SIMPLE_DH = 100.0


def cycle(m=None, m_ext=0.0):
    """Powers in kW for mass flow m [kg/s] with m_ext [kg/s] extracted at H_EXT."""
    m = M if m is None else m
    h2 = H1 + W_PUMP
    turbine = m * (H3 - H_EXT) + (m - m_ext) * (H_EXT - H4)
    pump = (m - m_ext) * W_PUMP
    building = m_ext * (H_EXT - H_RET)
    boiler = m * H3 - ((m - m_ext) * h2 + m_ext * H_RET)
    condenser = (m - m_ext) * (H4 - H1)
    residual = boiler - (turbine - pump + building + condenser)
    return {'boiler': boiler, 'turbine': turbine, 'pump': pump, 'building': building,
            'condenser': condenser, 'net': turbine - pump, 'residual': residual}


def efficiency(w_turbine=None):
    w_turbine = H3 - H4 if w_turbine is None else w_turbine
    return (w_turbine - W_PUMP) / (H3 - (H1 + W_PUMP))


def build(out):
    out = Path(out)
    base = cycle()
    ext = cycle(m_ext=M_EXT)
    h2 = H1 + W_PUMP
    with (out / 'energy_balance.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(('quantity', 'value_kw'))
        for key in ('boiler', 'turbine', 'pump', 'condenser', 'net'):
            writer.writerow((key, f'{base[key]:.1f}'))
        writer.writerow(('residual', f'{base["residual"]:.1f}'))
    flows = [0.1 * i for i in range(0, int(round(M * 10)) + 1)]
    rows = [cycle(m_ext=f) for f in flows]
    with (out / 'extraction.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(('extraction_kg_s', 'turbine_kw', 'pump_kw', 'building_kw', 'condenser_kw', 'boiler_kw', 'residual_kw'))
        for f, r in zip(flows, rows):
            writer.writerow((f'{f:.1f}', f'{r["turbine"]:.1f}', f'{r["pump"]:.1f}', f'{r["building"]:.1f}',
                             f'{r["condenser"]:.1f}', f'{r["boiler"]:.1f}', f'{r["residual"]:.1f}'))

    svgplot.bar_chart(
        out / 'energy_balance.svg',
        ['Boiler heat', 'Turbine', 'Pump', 'Condenser heat', 'Net power'],
        [base['boiler'], base['turbine'], base['pump'], base['condenser'], base['net']],
        title='Rankine cycle energy balance (given enthalpies)',
        desc='Powers in kW for 2 kg/s: boiler heat 6180 equals net power 1980 plus condenser heat 4200; turbine 2000 minus pump 20 is the net power.',
        y_label='power (kW)', y_min=0.0, y_max=7000.0)
    svgplot.line_chart(
        out / 'extraction.svg',
        [
            {'name': 'turbine output', 'x': flows, 'y': [r['turbine'] for r in rows]},
            {'name': 'heat to building', 'x': flows, 'y': [r['building'] for r in rows]},
            {'name': 'boiler heat', 'x': flows, 'y': [r['boiler'] for r in rows]},
            {'name': 'example 0.5 kg/s', 'x': [M_EXT, M_EXT], 'y': [0.0, 7000.0]},
        ],
        title='Steam extraction: turbine output and heat to a building',
        desc='With 2 kg/s of steam, extracting more steam lowers the turbine output and raises the heat delivered to a building; the vertical line marks 0.5 kg/s.',
        x_label='extraction flow (kg/s)', y_label='power (kW)', y_min=0.0, y_max=7000.0)

    wt = H3 - H4
    qin = H3 - h2
    alt = cycle(m_ext=M_EXT_ALT)
    wt_alt = H3 - H4_ALT
    wt_real = ETA_T * (H3 - H4S)
    return {
        'turbine_kw': f'{base["turbine"]:.0f}',
        'pump_kw': f'{base["pump"]:.0f}',
        'boiler_kw': f'{base["boiler"]:.0f}',
        'condenser_kw': f'{base["condenser"]:.0f}',
        'net_kw': f'{base["net"]:.0f}',
        'w_turbine': f'{wt:.0f}',
        'q_in': f'{qin:.0f}',
        'q_out': f'{H4 - H1:.0f}',
        'w_net': f'{wt - W_PUMP:.0f}',
        'eta_pct': f'{efficiency() * 100:.2f}',
        'eta_no_pump_pct': f'{wt / qin * 100:.2f}',
        'back_work_pct': f'{W_PUMP / wt * 100:.0f}',
        'simple_kw': f'{SIMPLE_M * SIMPLE_DH:.0f}',
        'ext_turbine_kw': f'{ext["turbine"]:.0f}',
        'ext_pump_kw': f'{ext["pump"]:.0f}',
        'ext_building_kw': f'{ext["building"]:.0f}',
        'ext_boiler_kw': f'{ext["boiler"]:.0f}',
        'ext_condenser_kw': f'{ext["condenser"]:.0f}',
        'ext_net_kw': f'{ext["net"]:.0f}',
        'ext_drop_kw': f'{base["turbine"] - ext["turbine"]:.0f}',
        'ext_ratio': f'{ext["building"] / (base["turbine"] - ext["turbine"]):.0f}',
        'residual_kw': f'{base["residual"]:.0f}',
        'h4_real': f'{H3 - wt_real:.0f}',
        'w_turbine_real': f'{wt_real:.0f}',
        'eta_real_pct': f'{(wt_real - W_PUMP) / qin * 100:.2f}',
        'alt_turbine_kw': f'{M * wt_alt:.0f}',
        'alt_net_kw': f'{M * (wt_alt - W_PUMP):.0f}',
        'alt_condenser_kw': f'{M * (H4_ALT - H1):.0f}',
        'alt_eta_pct': f'{efficiency(wt_alt) * 100:.2f}',
        'ext1_turbine_kw': f'{alt["turbine"]:.0f}',
        'ext1_building_kw': f'{alt["building"]:.0f}',
        'ext1_boiler_kw': f'{alt["boiler"]:.0f}',
        'ext1_condenser_kw': f'{alt["condenser"]:.0f}',
        'ext1_net_kw': f'{alt["net"]:.0f}',
        'wrong_sum_kw': f'{base["turbine"] + base["condenser"]:.0f}',
        'right_sum_kw': f'{base["boiler"] + base["pump"]:.0f}',
        'scaled_turbine_kw': f'{cycle(m=3.0)["turbine"]:.0f}',
        'scaled_boiler_kw': f'{cycle(m=3.0)["boiler"]:.0f}',
    }


def CLAIMS(values):
    return [
        values['turbine_kw'], values['pump_kw'], values['boiler_kw'], values['condenser_kw'], values['net_kw'],
        values['w_turbine'], values['q_in'], values['q_out'], values['w_net'],
        values['eta_pct'], values['eta_no_pump_pct'], values['back_work_pct'], values['simple_kw'],
        values['ext_turbine_kw'], values['ext_pump_kw'], values['ext_building_kw'], values['ext_boiler_kw'],
        values['ext_condenser_kw'], values['ext_net_kw'], values['ext_drop_kw'], values['ext_ratio'],
        values['h4_real'], values['w_turbine_real'], values['eta_real_pct'],
        values['alt_turbine_kw'], values['alt_net_kw'], values['alt_condenser_kw'], values['alt_eta_pct'],
        values['ext1_turbine_kw'], values['ext1_building_kw'], values['ext1_boiler_kw'],
        values['ext1_condenser_kw'], values['ext1_net_kw'], values['wrong_sum_kw'], values['right_sum_kw'],
        values['scaled_turbine_kw'], values['scaled_boiler_kw'], '2400',
        '200', '210', '3300', '2300', '2700', '300', '2200', '0.85', '0.5',
    ]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
