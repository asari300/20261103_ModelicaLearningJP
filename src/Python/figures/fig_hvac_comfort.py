#!/usr/bin/env python3
"""HVAC deep dive, comfort (L2-18 thermal comfort), S231.

The computations are in src/Python/hvac/comfort.py (standard library only; it reads envelope.py and vent.py).  This module writes data/hvac-comfort/ (CSV and SVG) and says
which numbers the page must contain.  Nothing here calls omc, FMPy or the network.  There is no PMV or PPD in this module on purpose (paid standards, not read).
The room, the window, the person and every temperature are an assumption or a synthetic case.  L3-12 (the reading guide of the domestic codes) has no experiment.

    python3 src/Python/figures/fig_hvac_comfort.py --rows    # print the table rows that the page contains verbatim
"""
import csv
import sys
from pathlib import Path

import svgplot

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
import comfort as K  # noqa: E402

TOPIC = 'hvac-comfort'
PAGES = {'l2-18': 'book/deep-dive/hvac/l2-18-thermal-comfort.md'}
CHAPTERS = tuple(PAGES.values())
DISTANCES = (0.5, 1.0, 2.0, 3.0, 4.0)
WIDTHS = (2.0, 4.0, 8.0)
HCS = (1.5, 3.0, 5.0, 10.0)
SPEEDS = (0.05, 0.1, 0.2, 0.5)
NS = (0.2, 0.5, 1.0, 2.0)


def write_csv(path, header, rows):
    with Path(path).open('w', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def cells(row):
    return '| ' + ' | '.join(str(c) for c in row) + ' |'


def f1(v):
    return f'{v:.1f}'


def f2(v):
    return f'{v:.2f}'


def f3(v):
    return f'{v:.3f}'


def pct(v):
    return f'{v * 100:+.1f}'


def rows_distance():
    rows, csv_rows = [], []
    for d in DISTANCES:
        s = K.person_case(d, 'single')
        u = K.person_case(d, 'u2')
        rows.append((f'{d:g}', f1(s['f_window'] * 100), f1(s['a_window'] * 100), f1(s['mrt_view']), f1(s['top_view']), f1(s['top_area']), f1(u['top_view'])))
        csv_rows.append((d, s['f_window'], s['a_window'], s['t_window'], s['mrt_view'], s['mrt_view4'], s['mrt_area'], s['top_view'], s['top_area'], u['t_window'], u['mrt_view'], u['top_view'], u['top_area']))
    return rows, csv_rows


def rows_width():
    rows, csv_rows = [], []
    for wd in WIDTHS:
        a = K.areas(wd)['window']
        cols, rec = [f'{a:g}'], [wd, a]
        for d in (1.0, 4.0):
            s = K.person_case(d, 'single', wd)
            cols += [f1(s['top_view']), f1(s['top_area'])]
            rec += [s['top_view'], s['top_area']]
        rows.append(tuple(cols))
        csv_rows.append(tuple(rec))
    return rows, csv_rows


def rows_weight():
    rows, csv_rows = [], []
    for hc in HCS:
        w = K.air_weight(hc)
        to = K.operative(22.0 + K.T0, 18.0 + K.T0, hc) - K.T0
        rows.append((f'{hc:g}', f1(w * 100), f2(to), f2(to - 20.0)))
        csv_rows.append((hc, w, to, to - 20.0))
    return rows, csv_rows


def rows_speed():
    rows, csv_rows = [], []
    for v in SPEEDS:
        w = K.air_weight_velocity(v)
        hc = K.h_c_from_velocity(v)
        to = 18.0 + 4.0 * w
        rows.append((f'{v:g}', f1(w * 100), f1(hc), f2(to)))
        csv_rows.append((v, w, hc, to))
    return rows, csv_rows


def rows_heat():
    rows, csv_rows = [], []
    for n in NS:
        a, b = K.two_node(20.0, 0.0, 0.0, n), K.two_node(20.0, 0.0, 1.0, n)
        rows.append((f'{n:g}', f1(K.g_vent(n)), f1(a['t_air']), f'{a["q"]:.0f}', f1(b['t_air']), f1(b['t_surface']), f'{b["q"]:.0f}', pct(b['q'] / a['q'] - 1)))
        csv_rows.append((n, K.g_vent(n), a['t_air'], a['t_surface'], a['q'], a['q_vent'], a['q_env'], b['t_air'], b['t_surface'], b['q'], b['q_vent'], b['q_env'], b['q'] / a['q'] - 1))
    return rows, csv_rows


def values():
    dist, dist_csv = rows_distance()
    width, width_csv = rows_width()
    weight, weight_csv = rows_weight()
    speed, speed_csv = rows_speed()
    heat, heat_csv = rows_heat()
    return {'dist': dist, 'dist_csv': dist_csv, 'width': width, 'width_csv': width_csv, 'weight': weight, 'weight_csv': weight_csv, 'speed': speed, 'speed_csv': speed_csv,
            'heat': heat, 'heat_csv': heat_csv}


def extra():
    f = K.view_factors(4.0, 0.5)
    fn = K.view_factors(4.0, 0.5, numeric=True)
    maxdiff = 0.0
    sums = []
    for px, py in ((4.0, 0.5), (4.0, 2.0), (1.0, 4.0), (6.5, 1.2)):
        a, b = K.view_factors(px, py), K.view_factors(px, py, numeric=True)
        sums.append(sum(a.values()))
        maxdiff = max(maxdiff, max(abs(a[k] - b[k]) for k in a))
    lin4 = max(abs(K.person_case(d, w)['mrt_view'] - K.person_case(d, w)['mrt_view4']) for d in DISTANCES for w in ('single', 'u2'))
    s05, u05 = K.person_case(0.5, 'single'), K.person_case(0.5, 'u2')
    gv_star = K.g_so() * 3.0 / K.h_r()
    return {'f_sum': sum(f.values()), 'numeric_diff': maxdiff, 'sums': sums, 'lin4': lin4, 'hr': K.h_r(), 'w3': K.air_weight(3.0), 'g_so': K.g_so(), 'gv_star': gv_star,
            'n_star': K.breakeven_ach(1.0), 'n_star_hc': {hc: K.breakeven_ach(1.0, hc_body=hc) for hc in (1.5, 3.0, 5.0, 10.0)},
            'air_single': K.air_for_operative(0.5, 20.0, 'single'), 'air_u2': K.air_for_operative(0.5, 20.0, 'u2'), 'air_single4': K.air_for_operative(4.0, 20.0, 'single'),
            't_win_single': s05['t_window'], 't_win_u2': u05['t_window'], 'cross': K.crossing_distance(4.0), 'a_box': K.A_BOX, 'g_env': K.G_ENV, 'g_v1': K.g_vent(1.0),
            't_wall': K.surface_temps(22.0 + K.T0, K.T0)['wall_rest'] - K.T0, 'drop05': 22.0 - s05['top_view'], 'drop05_area': 22.0 - s05['top_area'], 'n_f1_a': K.two_node(20.0, 0.0, 1.0, 1.0)['t_air']}


def figure_distance(out):
    ds = [0.3 + 0.1 * i for i in range(0, 38)]
    series = []
    for label, window, kind, color, dash in (('single, view factors', 'single', 'top_view', '#c1121f', ''), ('single, area weights', 'single', 'top_area', '#c1121f', '7 4'),
                                             ('U 2.0, view factors', 'u2', 'top_view', '#1f6fb2', ''), ('U 2.0, area weights', 'u2', 'top_area', '#1f6fb2', '7 4')):
        item = {'name': label, 'x': ds, 'y': [K.person_case(d, window)[kind] for d in ds], 'color': color}
        if dash:
            item['dash'] = dash
        series.append(item)
    svgplot.line_chart(out / 'distance.svg', series, title='Operative temperature of a person near a window, room air 22 degC, outdoor 0 degC',
                       desc='Operative temperature of a person (a small sphere, 1.1 m high, mid-width of the window wall) against the distance from the window wall, for a 4 m by 2 m window of single 6 mm glass and for an assumed U 2.0 window, with the mean radiant temperature taken from view factors (solid lines) and from surface-area weights (dashed lines). All other surfaces are at the air temperature. Synthetic room.',
                       x_label='distance from the window wall (m)', y_label='operative temperature (degC)', x_min=0.3, x_max=4.0)


def figure_heat(out):
    ns = [0.1 + 0.05 * i for i in range(0, 58)]
    ys = [(K.two_node(20.0, 0.0, 1.0, n)['q'] / K.two_node(20.0, 0.0, 0.0, n)['q'] - 1) * 100 for n in ns]
    series = [{'name': 'surface heating (share 1) vs air heating', 'x': ns, 'y': ys, 'color': '#c1121f'},
              {'name': 'zero', 'x': [ns[0], ns[-1]], 'y': [0.0, 0.0], 'color': '#555555', 'dash': '2 3'}]
    svgplot.line_chart(out / 'heat.svg', series, title='Heating power for the same operative temperature (20 degC, outdoor 0 degC): surface heating relative to air heating',
                       desc='Change of the steady heating power of the two-node synthetic room when all the heat goes to the inner surfaces instead of the air, for the same operative temperature of 20 degC, against the air change rate. It is positive for small rates and negative above about 1.6 per hour; the crossing is where the ventilation conductance equals the envelope conductance times hc over hr.',
                       x_label='air change rate (1/h)', y_label='change of heating power (percent)', x_min=0.1, x_max=3.0)


def build(out):
    out = Path(out)
    v = values()
    write_csv(out / 'distance.csv', ('distance_m', 'f_window', 'area_share', 't_window_single_c', 'mrt_view_single_c', 'mrt_view_t4_single_c', 'mrt_area_single_c', 'top_view_single_c', 'top_area_single_c',
                                      't_window_u2_c', 'mrt_view_u2_c', 'top_view_u2_c', 'top_area_u2_c'), v['dist_csv'])
    write_csv(out / 'width.csv', ('window_width_m', 'window_area_m2', 'top_view_d1_c', 'top_area_d1_c', 'top_view_d4_c', 'top_area_d4_c'), v['width_csv'])
    write_csv(out / 'weight.csv', ('hc_w_m2k', 'air_weight', 'top_c', 'minus_simple_mean_k'), v['weight_csv'])
    write_csv(out / 'speed.csv', ('speed_m_s', 'air_weight', 'implied_hc_w_m2k', 'top_c'), v['speed_csv'])
    write_csv(out / 'heating.csv', ('air_changes_per_h', 'g_vent_w_k', 'air_heating_t_air_c', 'air_heating_t_surface_c', 'air_heating_q_w', 'air_heating_q_vent_w', 'air_heating_q_env_w',
                                     'surface_heating_t_air_c', 'surface_heating_t_surface_c', 'surface_heating_q_w', 'surface_heating_q_vent_w', 'surface_heating_q_env_w', 'q_change'), v['heat_csv'])
    figure_distance(out)
    figure_heat(out)
    (out / 'README.md').write_text('\n'.join([
        '# data/hvac-comfort', '',
        'Mean radiant temperature, operative temperature and heating by air or surfaces for the HVAC deep dive (L2-18).', '',
        '- Python (standard library only): src/Python/hvac/comfort.py, written by src/Python/figures/fig_hvac_comfort.py.',
        '- There is NO PMV or PPD here: ISO 7730 and ASHRAE 55 are paid standards that this repository has not read.',
        '- The room, the window, the person (a small sphere) and every temperature are an ASSUMPTION or a SYNTHETIC case (no measurement, no value of a standard).', ''
    ]), encoding='utf-8')
    return {'v': v, 'e': extra()}


def all_rows(values_=None):
    v = values_['v'] if values_ else values()
    return {'dist': [cells(r) for r in v['dist']], 'width': [cells(r) for r in v['width']], 'weight': [cells(r) for r in v['weight']], 'speed': [cells(r) for r in v['speed']],
            'heat': [cells(r) for r in v['heat']]}


def facts(e):
    """Numbers that the page writes in a sentence (name -> the string the page contains)."""
    return {'hr': f2(e['hr']), 'w3': f1(e['w3'] * 100), 'g_so': f1(e['g_so']), 'gv_star': f1(e['gv_star']), 'n_star': f2(e['n_star']),
            'n_star_15': f2(e['n_star_hc'][1.5]), 'n_star_5': f2(e['n_star_hc'][5.0]), 'n_star_10': f2(e['n_star_hc'][10.0]),
            'air_single': f1(e['air_single']), 'air_u2': f1(e['air_u2']), 'air_single4': f1(e['air_single4']), 't_win_single': f1(e['t_win_single']), 't_win_u2': f1(e['t_win_u2']), 't_wall': f1(e['t_wall']),
            'cross': f1(e['cross']), 'drop05': f1(e['drop05']), 'drop05_area': f1(e['drop05_area']), 'lin4': f2(e['lin4']), 'a_box': f'{e["a_box"]:.0f}', 'g_v1': f1(e['g_v1']),
            'numeric_diff': f'{e["numeric_diff"] * 1e6:.1f}e-6'}


def CLAIMS(values_):
    claims = [line for lines in all_rows(values_).values() for line in lines]
    claims.extend(dict.fromkeys(facts(values_['e']).values()))
    return claims


if __name__ == '__main__':
    if '--rows' in sys.argv:
        val = {'v': values(), 'e': extra()}
        for name, lines in all_rows(val).items():
            print(f'## {name}')
            print('\n'.join(lines))
            print()
        import pprint
        pprint.pprint(facts(val['e']))
        pprint.pprint(val['e'])
    else:
        target = ROOT / 'data' / TOPIC
        target.mkdir(parents=True, exist_ok=True)
        build(target)
