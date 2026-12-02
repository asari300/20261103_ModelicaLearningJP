#!/usr/bin/env python3
"""Heat pump COP: definition, Carnot limit and the fixed COP = 3, stdlib only.

No refrigerant property is used (book/chapters/15-vclib.md says so; no property library is
a dependency).  The Carnot COP needs only temperatures.  The 'assumed' practical COP is
ETA_II times the Carnot COP, with ETA_II a value chosen for the exercise, not a measurement.
src/Python/examples/hvac_capstone.py uses the fixed COP = 3 (read only).
"""
import csv
from pathlib import Path

import svgplot

TOPIC = 'heat-pump-cop'
CHAPTERS = ('book/chapters/15-vclib.md', 'book/exercises/15-vclib.md')

K0 = 273.15            # K at 0 degC
T_ROOM_C = 21.0        # indoor setpoint [degC] (same as hvac_capstone.SETPOINT)
T_OUT_C = 5.0          # outdoor air [degC] (the mean of hvac_capstone's outdoor sine)
APPROACH_K = 0.0       # heat exchanger temperature difference on each side [K]
Q_HOT = 6.0            # heat delivered [kW] (hvac_capstone.MAX_HEAT)
W_COMP = 2.0           # compressor electric power [kW]
W_AUX = 0.5            # auxiliaries (fans, pumps, controls) [kW]
COP_FIXED = 3.0        # hvac_capstone.COP
COP_LOW = 2.0          # a lower COP for the sensitivity of the electricity
ETA_II = 0.4           # assumed ratio of the real COP to the Carnot COP (exercise value)
CASES = (0.0, 5.0, 10.0)   # approach temperature differences [K]
SWEEP = [10 + 2 * i for i in range(26)]    # temperature lift [K], 10 .. 60
EX_OUT_C = -5.0        # exercise: a colder day


def carnot_heating(t_hot, t_cold):
    """Maximum heating COP T_h/(T_h - T_c); temperatures in kelvin."""
    if t_hot <= t_cold:
        raise ValueError('T_h must be higher than T_c')
    return t_hot / (t_hot - t_cold)


def case(approach, out_c=None):
    out_c = T_OUT_C if out_c is None else out_c
    t_hot = T_ROOM_C + K0 + approach
    t_cold = out_c + K0 - approach
    cop = carnot_heating(t_hot, t_cold)
    return {'approach': approach, 't_hot': t_hot, 't_cold': t_cold, 'lift': t_hot - t_cold,
            'carnot': cop, 'share': COP_FIXED / cop * 100.0, 'assumed': ETA_II * cop}


def build(out):
    out = Path(out)
    cop_h = Q_HOT / W_COMP
    q_cold = Q_HOT - W_COMP
    cop_c = q_cold / W_COMP
    sys_cop = Q_HOT / (W_COMP + W_AUX)
    base = case(APPROACH_K)
    cases = [case(a) for a in CASES]
    cold = case(0.0, EX_OUT_C)
    t_room = T_ROOM_C + K0
    cross = ETA_II * t_room / COP_FIXED

    with (out / 'heat_balance.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(('quantity', 'value_kw'))
        for key, value in (('q_hot', Q_HOT), ('q_cold', q_cold), ('w_comp', W_COMP),
                           ('w_aux', W_AUX), ('w_total', W_COMP + W_AUX)):
            writer.writerow((key, f'{value:.1f}'))
        writer.writerow(('residual', f'{Q_HOT - (q_cold + W_COMP):.1f}'))
    with (out / 'cop_vs_lift.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(('lift_k', 'carnot_cop', 'assumed_cop', 'fixed_cop'))
        for lift in SWEEP:
            carnot = t_room / lift
            writer.writerow((f'{lift:.0f}', f'{carnot:.2f}', f'{ETA_II * carnot:.2f}', f'{COP_FIXED:.2f}'))
    with (out / 'cop_cases.csv').open('w', newline='', encoding='utf-8') as fh:
        writer = csv.writer(fh)
        writer.writerow(('approach_k', 't_hot_k', 't_cold_k', 'lift_k', 'carnot_cop', 'fixed_share_pct', 'assumed_cop'))
        for c in cases:
            writer.writerow((f'{c["approach"]:.0f}', f'{c["t_hot"]:.2f}', f'{c["t_cold"]:.2f}', f'{c["lift"]:.0f}',
                             f'{c["carnot"]:.2f}', f'{c["share"]:.2f}', f'{c["assumed"]:.2f}'))

    svgplot.bar_chart(
        out / 'heat_balance.svg',
        ['Q_hot', 'Q_cold', 'W_comp', 'W_aux', 'W_total'],
        [Q_HOT, q_cold, W_COMP, W_AUX, W_COMP + W_AUX],
        title='Heat pump balance with the auxiliary power',
        desc='Heat delivered 6 kW equals heat taken from the cold side 4 kW plus compressor power 2 kW; with 0.5 kW of auxiliaries the electric input is 2.5 kW.',
        y_label='power (kW)', y_min=0.0, y_max=7.0)
    svgplot.line_chart(
        out / 'cop_vs_lift.svg',
        [
            {'name': 'Carnot COP', 'x': SWEEP, 'y': [t_room / s for s in SWEEP]},
            {'name': 'assumed 0.4 x Carnot', 'x': SWEEP, 'y': [ETA_II * t_room / s for s in SWEEP]},
            {'name': 'fixed COP 3', 'x': [SWEEP[0], SWEEP[-1]], 'y': [COP_FIXED, COP_FIXED]},
            {'name': 'example lift 16 K', 'x': [base['lift'], base['lift']], 'y': [0.0, 30.0]},
        ],
        title='Heating COP against the temperature lift',
        desc='The Carnot heating COP for a 294.15 K hot side falls from about 29 at a 10 K lift to about 5 at 60 K; 0.4 times Carnot crosses the fixed COP 3 near a 39 K lift.',
        x_label='temperature lift T_h - T_c (K)', y_label='heating COP (-)', y_min=0.0, y_max=30.0)

    base_elec = Q_HOT / COP_FIXED
    low_elec = Q_HOT / COP_LOW
    c10 = cases[-1]
    return {
        'q_hot': f'{Q_HOT:.0f}', 'w_comp': f'{W_COMP:.0f}', 'w_aux': f'{W_AUX}',
        'cop_h': f'{cop_h:.0f}', 'q_cold': f'{q_cold:.0f}', 'cop_c': f'{cop_c:.0f}',
        'sys_cop': f'{sys_cop:.1f}', 'aux_drop_pct': f'{(1 - sys_cop / cop_h) * 100:.0f}', 'w_total': f'{W_COMP + W_AUX}',
        't_room_k': f'{t_room:.2f}', 't_out_k': f'{T_OUT_C + K0:.2f}', 'lift': f'{base["lift"]:.0f}',
        'carnot': f'{base["carnot"]:.2f}', 'carnot_c': f'{base["carnot"] - 1:.2f}',
        'share': f'{base["share"]:.2f}',
        'wrong_celsius': f'{T_ROOM_C / (T_ROOM_C - T_OUT_C):.2f}',
        'lift5': f'{cases[1]["lift"]:.0f}', 'carnot5': f'{cases[1]["carnot"]:.2f}', 'share5': f'{cases[1]["share"]:.2f}',
        'lift10': f'{c10["lift"]:.0f}', 'carnot10': f'{c10["carnot"]:.2f}', 'share10': f'{c10["share"]:.2f}',
        'assumed10': f'{c10["assumed"]:.2f}', 'elec10': f'{Q_HOT / c10["assumed"]:.2f}',
        'cross_lift': f'{cross:.1f}',
        'elec_fixed': f'{base_elec:.1f}', 'elec_low': f'{low_elec:.1f}', 'elec_up_pct': f'{(low_elec / base_elec - 1) * 100:.0f}',
        'cold_lift': f'{cold["lift"]:.0f}', 'cold_carnot': f'{cold["carnot"]:.2f}', 'cold_share': f'{cold["share"]:.2f}',
        'carnot_mismatch': f'{(base["carnot"] / COP_FIXED):.1f}',
        'residual': f'{Q_HOT - (q_cold + W_COMP):.0f}',
    }


def CLAIMS(values):
    return [
        values['cop_h'], values['q_cold'], values['cop_c'], values['sys_cop'], values['aux_drop_pct'], values['w_total'],
        values['t_room_k'], values['t_out_k'], values['lift'], values['carnot'], values['carnot_c'],
        values['share'], values['wrong_celsius'], values['lift5'], values['carnot5'], values['share5'],
        values['lift10'], values['carnot10'], values['share10'], values['assumed10'], values['elec10'],
        values['cross_lift'], values['elec_fixed'], values['elec_low'], values['elec_up_pct'],
        values['cold_lift'], values['cold_carnot'], values['cold_share'],
        values['carnot_mismatch'], '294.15', '0.4', '0.5', '6 kW', '2 kW',
    ]


if __name__ == '__main__':
    svgplot.main(build, TOPIC)
