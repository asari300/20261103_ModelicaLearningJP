"""熱流体・設備の物理の掘り下げ資料（hvac）のチラー・冷却塔・氷蓄熱と熱源プラントのページ L3-9・L3-8 の実験の性質と、ページの数字の一致（S238）。標準ライブラリだけ、通信しない。

実験は src/Python/hvac/plant.py、図と表は src/Python/figures/fig_hvac_plant.py。omc は呼ばない:
omc の結果は data/hvac-plant-omc/ の CSV（src/Modelica/hvac-experiments/plant/refresh_hvac_plant.py が手元の omc 1.28.0-dev.beta.2、Buildings 12.1.2 で書いた。
1.27.2 と Buildings v12.1.0 では未実行）を読み、Python の計算と突き合わせる。確かめる問い（book/deep-dive/hvac/exercises/plant.md）の解答の数字も、ここで計算し直して照合する。
`python3 tests/test_hvac_plant.py --dump` は、各問いの値を表示する。
"""
import atexit
import csv
import importlib.util
import json
import math
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src/Python/hvac'))
sys.path.insert(0, str(ROOT / 'src/Python/figures'))

import fig_hvac_plant as fig  # noqa: E402
import plant as PL  # noqa: E402

DEEP = ROOT / 'book/deep-dive/hvac'
OMC = ROOT / 'data/hvac-plant-omc'
PAGES = ('l3-9-chiller-cooling-tower.md', 'l3-8-plant-assembly.md')
T0 = PL.T0


def read(path):
    return Path(path).read_text(encoding='utf-8')


def omc(tag):
    with (OMC / f'{tag}.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    return {k: [float(r[k]) for r in rows] for k in rows[0]}


def cases():
    return fig.cases()


class Chiller(unittest.TestCase):
    def test_the_nominal_cop_is_not_the_record_cop(self):
        cop = PL.eir_nominal_cop()
        self.assertAlmostEqual(cop, 5.8591, delta=2e-3)
        self.assertNotAlmostEqual(cop, 5.89, delta=0.02)

    def test_the_part_load_curve_peaks_where_the_quadratic_says(self):
        a0, a1, a2 = PL.EIR['EIRFunPLR']
        peak = math.sqrt(a0 / a2)
        self.assertAlmostEqual(peak, 0.7543, places=3)
        self.assertAlmostEqual(a0 + a1 + a2, 1.0, places=3)
        cop = lambda x: x / (a0 + a1 * x + a2 * x * x)
        for dx in (-0.1, 0.1):
            self.assertLess(cop(peak + dx), cop(peak))

    def test_the_cop_falls_at_low_load_for_the_eir_and_not_for_the_carnot_form(self):
        eir = [PL.eir_point(26.67, 8.89, f * PL.EIR['m_eva_nom'])['COP'] for f in (1.0, 0.7, 0.4, 0.2, 0.1, 0.05)]
        car = [PL.carnot_point(26.67, 8.89, f * PL.EIR['m_eva_nom'])['COP'] for f in (1.0, 0.7, 0.4, 0.2, 0.1, 0.05)]
        self.assertTrue(all(b > a for a, b in zip(car, car[1:])))
        self.assertGreater(eir[1], eir[0])
        self.assertTrue(all(b < a for a, b in zip(eir[1:], eir[2:])))
        self.assertLess(eir[-1], 2.0)

    def test_the_sign_of_the_evaporator_temperature_effect_flips_with_the_load(self):
        gains = []
        for f in (1.0, 0.5, 0.3):
            m = f * PL.EIR['m_eva_nom']
            gains.append(PL.eir_point(24.0, 9.89, m)['COP'] / PL.eir_point(24.0, 8.89, m)['COP'] - 1.0)
        self.assertGreater(gains[0], 0.0)
        self.assertLess(gains[1], 0.0)
        self.assertLess(gains[2], gains[1])
        for f in (1.0, 0.5, 0.3):
            m = f * PL.EIR['m_eva_nom']
            self.assertGreater(PL.carnot_point(24.0, 9.89, m)['COP'], PL.carnot_point(24.0, 8.89, m)['COP'])

    def test_outside_the_record_the_cop_rises_again_with_the_condenser_temperature(self):
        m = 0.4 * PL.EIR['m_eva_nom']
        inside = [PL.eir_point(t, 8.89, m)['COP'] for t in (14.0, 18.0, 22.0, 23.0)]
        self.assertTrue(all(b < a for a, b in zip(inside, inside[1:])))
        outside = [PL.eir_point(t, 8.89, m)['COP'] for t in (24.0, 27.0, 30.0, 32.0)]
        self.assertTrue(all(b > a for a, b in zip(outside, outside[1:])))
        self.assertGreater(PL.EIR['TConEnt_max_c'], 26.0)
        self.assertLess(PL.EIR['TConEnt_max_c'], 27.0)

    def test_two_chillers_never_beat_one_in_the_range(self):
        for tc in (13.0, 18.0, 24.0, 26.67):
            for kw in range(20, 700, 20):
                o = PL.staging(kw * 1000.0, tc, pumps=True)
                if o[1] is not None and o[2] is not None:
                    self.assertGreaterEqual(o[2], o[1], (tc, kw))


class Tower(unittest.TestCase):
    def test_the_york_design_point_gives_the_nominal_approach(self):
        fr0 = PL.york_design()
        self.assertAlmostEqual(fr0, 0.885, delta=1e-3)
        out = PL.york_leaving(33.52, 22.0, 1.0)
        self.assertAlmostEqual(out['T_out'] - 22.0, 4.67, places=3)
        self.assertAlmostEqual(out['P_fan'], 8000.0)
        self.assertAlmostEqual(PL.york_leaving(33.52, 22.0, 0.5)['P_fan'], 1000.0, delta=60.0)

    def test_the_merkel_integral_reproduces_its_design_point_and_is_monotone(self):
        me = PL.merkel_number(33.52, 26.67, 22.0, 1.2)
        self.assertAlmostEqual(PL.merkel_two(33.52, 22.0, me, 1.2), 26.67, places=3)
        outs = [PL.merkel_two(33.52, wb, me, 1.2) for wb in (5.0, 10.0, 15.0, 20.0, 25.0)]
        self.assertTrue(all(b > a for a, b in zip(outs, outs[1:])))
        for wb, t in zip((5.0, 10.0, 15.0, 20.0, 25.0), outs):
            self.assertGreater(t, wb)

    def test_the_fixed_approach_overstates_the_rejection_at_a_low_wet_bulb(self):
        york = PL.york_leaving(33.52, 5.0, 1.0)['T_out']
        fixed = 5.0 + 4.67
        ratio = (33.52 - fixed) / (33.52 - york)
        self.assertGreater(ratio, 1.7)
        self.assertLess(ratio, 1.9)

    def test_the_correlation_has_no_negative_approach_inside_its_bounds(self):
        for wb in range(-34, 27, 4):
            for r in (1.1, 5.0, 10.0, 22.2):
                for fw in (0.75, 1.0, 1.25):
                    for fa in (0.3, 1.0):
                        if fw / fa <= 8.0:
                            self.assertGreaterEqual(PL.york_app(r, float(wb), fw, fa), 0.0, (wb, r, fw, fa))
        self.assertLess(PL.york_app(0.0, 17.45, 1e-9, 0.5), 0.0)


class Ice(unittest.TestCase):
    def test_the_stored_energy_and_the_per_kg_comparison(self):
        self.assertAlmostEqual(PL.ICE['Hf'] * 1000.0 / 3.6e6, 92.65, places=1)
        s, lat, ratio = PL.storage_per_kg(6.0)
        self.assertAlmostEqual(lat / s, ratio)
        self.assertAlmostEqual(ratio, 13.3, delta=0.05)
        self.assertAlmostEqual(PL.storage_per_kg(40.0)[2], 2.0, delta=0.05)
        self.assertAlmostEqual(38900.0 / (1341.0 * 4.0), 7.25, delta=0.01)

    def test_the_charge_curve_vanishes_at_a_full_tank_and_the_heat_limit_binds_first(self):
        self.assertEqual(PL.ice_q(0.0, 10.0, 10.0, 1.0, 1000.0), -0.0)
        q = PL.ice_q(0.05, -5.0, 20.0, 1.0, 1000.0)
        self.assertAlmostEqual(q, 3900.0 * 5.0, delta=1.0)


class Plant(unittest.TestCase):
    def test_the_python_day_is_within_a_few_percent_of_omc(self):
        py = PL.plant_day(22.0, 8.89, False, steps_per_hour=2)
        b = cases()['base']
        self.assertAlmostEqual(py['Q_load'], b['ELoad_kWh'], delta=0.5)
        self.assertLess(abs(py['P_chi'] / b['EChi_kWh'] - 1.0), 0.02)
        self.assertLess(abs(py['P_fan'] / b['EFan_kWh'] - 1.0), 0.04)
        self.assertLess(abs(py['P_chw'] / b['EChw_kWh'] - 1.0), 0.01)
        self.assertLess(abs(py['P_cw'] / b['ECw_kWh'] - 1.0), 0.01)

    def test_the_pump_power_matches_omc(self):
        day = omc('plant_day')
        p_chw = PL.pump_power(PL.EIR['m_eva_nom'], PL.EIR['m_eva_nom'], PL.DP_CHW)
        p_cw = PL.pump_power(PL.EIR['m_con_nom'], PL.EIR['m_con_nom'], PL.DP_CW)
        self.assertLess(abs(p_chw / day['pumChw.P'][0] - 1.0), 0.01)
        self.assertLess(abs(p_cw / day['pumCw.P'][0] - 1.0), 0.01)

    def test_the_variable_flow_pump_follows_a_cube_law(self):
        c = cases()
        ratio = c['varchw']['EChw_kWh'] / c['base']['EChw_kWh']
        self.assertAlmostEqual(ratio, 0.108, delta=0.003)
        self.assertAlmostEqual(PL.plant_day(22.0, 8.89, True, steps_per_hour=2)['P_chw'], c['varchw']['EChw_kWh'], delta=0.1)


class OmcRecords(unittest.TestCase):
    def test_provenance(self):
        prov = json.loads(read(OMC / 'provenance.json'))
        self.assertIn('1.28.0-dev', prov['omc'])
        self.assertEqual(prov['buildings'], '12.1.2')
        self.assertIn('1.27.2', prov['not_run_with'])
        self.assertIn('v12.1.0', prov['not_run_with'])
        self.assertGreaterEqual(len(prov['cases']), 20)
        runs = [line for line in prov['cases'] if 'overrides' in line]
        self.assertGreaterEqual(len(runs), 20)
        for line in runs:
            self.assertTrue(line.endswith('finished True'), line)
        self.assertNotIn('/home', json.dumps(prov))
        self.assertNotIn('dassl', json.dumps(prov).lower())
        self.assertIn("'Plant': 'cvode'", prov['solver'])

    def test_no_machine_or_user_name_in_the_records(self):
        for path in list(OMC.iterdir()) + list((ROOT / 'data/hvac-plant').iterdir()):
            text = path.read_text(encoding='utf-8')
            self.assertNotIn('/home/', text, path.name)
            self.assertNotIn('/tmp/', text, path.name)

    def test_the_python_copies_match_omc(self):
        _, values = built()
        self.assertLess(float(values['eirchk_max']), 1e-4)
        self.assertLess(float(values['carchk_max']), 1e-8)
        self.assertLess(float(values['york_chk_K']), 1e-6)
        self.assertLess(float(values['merkel_wb_max']), 0.2)
        self.assertLess(float(values['merkel_tin_max']), 0.1)
        # S242: the ice curve is compared on every 60 s row of the audit record (the hourly rows here were a stride); only the switching instant differs
        with (ROOT / 'data/hvac-bodies-audit-2026-12-h9/ice_checks.csv').open(newline='') as fh:
            ice = {r['quantity']: r['value'] for r in csv.DictReader(fh)}
        self.assertLess(float(ice['ice_curve_max_relative_difference_without_the_switching_instant']), 1e-12)

    def test_the_energy_closes_and_the_pump_heat_enters_the_water(self):
        for tag, c in cases().items():
            self.assertAlmostEqual(c['ELoad_kWh'] + c['EChi_kWh'] + c['EChw_kWh'] + c['ECw_kWh'], c['ETow_kWh'], delta=2e-3, msg=tag)
            self.assertAlmostEqual(c['EEva_kWh'] - c['ELoad_kWh'], c['EChw_kWh'], delta=2e-3, msg=tag)
            self.assertLess(abs(c['dEstore_kWh']), 5e-3, tag)

    def test_the_condenser_set_point_sweep(self):
        c = cases()
        tot = lambda k: c[k]['EChi_kWh'] + c[k]['EChw_kWh'] + c[k]['ECw_kWh'] + c[k]['EFan_kWh']
        inside = [tot(k) for k in ('tcon18', 'tcon20', 'base', 'tcon23', 'tcon24', 'tcon25', 'tcon26')]
        self.assertTrue(all(b < a for a, b in zip(inside, inside[1:])))
        self.assertLess(c['tcon26']['TConMax_degC'], 26.67)
        self.assertGreater(c['tcon27']['TConMax_degC'], 26.67)
        allp = {k: tot(k) for k in c if k.startswith('tcon') or k == 'base'}
        self.assertEqual(min(allp, key=allp.get), 'tcon30')
        self.assertGreater(c['tcon30']['TConMax_degC'], 30.0)
        self.assertGreater(tot('tcon32'), tot('tcon30'))
        chi = {k: c[k]['EChi_kWh'] for k in ('tcon18', 'tcon20', 'base', 'tcon23', 'tcon24', 'tcon25', 'tcon26')}
        self.assertEqual(max(chi, key=chi.get), 'tcon23')
        # S242: the plant COP has the load as its numerator (the evaporator cooling would count the chilled-water pump heat as useful); 3.76 was the evaporator-cooling value
        self.assertAlmostEqual(c['base']['ELoad_kWh'] / tot('base'), 3.73, delta=0.005)
        self.assertAlmostEqual(c['base']['EEva_kWh'] / tot('base'), 3.76, delta=0.005)
        self.assertAlmostEqual(c['base']['EEva_kWh'] / c['base']['EChi_kWh'], 4.66, delta=0.005)

    def test_the_chilled_water_set_point_is_not_monotone(self):
        c = cases()
        chi = [c[k]['EChi_kWh'] for k in ('tchw722', 'tchw8', 'base', 'tchw10', 'tchw115', 'tchw1278')]
        self.assertGreater(chi[3], chi[2])
        self.assertLess(chi[4], chi[3])
        self.assertLess(chi[5], chi[0])

    def test_the_ice_tank_does_not_charge_from_an_empty_start(self):
        z = omc('ice_cycle_soc0')
        self.assertLess(max(z['tan.SOC']), 1e-9)
        d = omc('ice_cycle')
        self.assertGreater(max(d['tan.SOC']), 0.94)
        self.assertLess(min(d['tan.Q_flow']), -26000.0)

    def test_the_run_assertions_are_recorded_as_they_came_out(self):
        text = read(OMC / 'messages.txt')
        self.assertIn('tow.TAppCor', text)
        self.assertIn('-0.593942', text)
        self.assertIn('initial conditions are not fully specified', text)
        self.assertIn('tow.FRWat', text)


class Pages(unittest.TestCase):
    def test_the_pages_state_the_run_class_and_the_versions(self):
        for name in PAGES:
            text = read(DEEP / name)
            for word in ('1.28.0-dev.beta.2', 'Buildings 12.1.2', '1.27.2', 'v12.1.0', '未実行', '一般則'):
                self.assertIn(word, text, (name, word))
            self.assertNotIn('1.28.0 で確かめた', text)
            self.assertNotIn('dassl', text)
        l39 = read(DEEP / PAGES[0])
        for word in ('実装の照合', '独立の検証', '外挿', '読んだだけ', '動かしていません'):
            self.assertIn(word, l39)
        l38 = read(DEEP / PAGES[1])
        for word in ('Python だけ', '組んでいません', '記録の範囲の外', 'l3-7-ahu-vav-assembly.md'):
            self.assertIn(word, l38)
        self.assertNotIn('準備中', l38)

    def test_the_cited_sources_are_listed_in_the_ledger(self):
        ledger = json.loads(read(ROOT / 'doc/research/sources-book.json'))
        ids = [s['id'] for s in ledger['sources']]
        for n in range(1135, 1151):
            self.assertIn(n, ids)
        self.assertEqual(ids.count(1135), 1)
        refs = read(ROOT / 'book/references.md')
        for n in range(1135, 1151):
            self.assertRegex(refs, re.compile(rf'^\[{n}\] https://raw\.githubusercontent\.com/lbl-srg/modelica-buildings/v12\.1\.2/', re.M))
            self.assertIn(f'[{n}]', read(DEEP / PAGES[0]) + read(DEEP / PAGES[1]))


_BUILT = {}


def built():
    """One build of the figure module per test run: (folder, values)."""
    if not _BUILT:
        folder = tempfile.mkdtemp(prefix='hvac_plant_test_')
        atexit.register(shutil.rmtree, folder, True)
        _BUILT['folder'], _BUILT['values'] = Path(folder), fig.build(folder)
    return _BUILT['folder'], _BUILT['values']


class Figures(unittest.TestCase):
    def test_build_matches_the_committed_data(self):
        a, _ = built()
        names = sorted(p.name for p in a.iterdir())
        for name in names:
            self.assertEqual((a / name).read_bytes(), (ROOT / 'data/hvac-plant' / name).read_bytes(), f'{name}: data/hvac-plant が最新でない')
            if name.endswith('.svg'):
                self.assertLess(len((a / name).read_bytes()), 40000)
        self.assertEqual(sorted(p.name for p in (ROOT / 'data/hvac-plant').iterdir()), names)

    def test_every_claim_is_in_the_pages(self):
        spec = importlib.util.spec_from_file_location('build_figures', ROOT / 'scripts/build_figures.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        values = built()[1]
        self.assertEqual(module.claim_errors(fig, values), [])
        self.assertEqual(module.contract_errors(fig), [])
        self.assertGreater(len(fig.CLAIMS(values)), 60)


# --- 確かめる問い -----------------------------------------------------------------------------------------------------

EXERCISES = DEEP / 'exercises/plant.md'
KINDS = {'手計算', '実行', '解釈', '誤り'}
CHECKS = {}


def check(pid):
    def reg(fn):
        CHECKS[pid] = fn
        return fn
    return reg


@check('L3-9-1')
def _():
    a0, a1, a2 = PL.EIR['EIRFunPLR']
    peak = math.sqrt(a0 / a2)
    cop = lambda x: 5.89 * x / (a0 + a1 * x + a2 * x * x)
    return [peak, cop(peak), cop(1.0), cop(0.5), cop(0.1), 100.0 * (cop(peak) / cop(1.0) - 1.0)]


@check('L3-9-2')
def _():
    out = []
    for f in (1.0, 0.5, 0.3):
        m = f * PL.EIR['m_eva_nom']
        out.append(100.0 * (PL.eir_point(24.0, 9.89, m)['COP'] / PL.eir_point(24.0, 8.89, m)['COP'] - 1.0))
    for f in (1.0, 0.5, 0.3):
        m = f * PL.EIR['m_eva_nom']
        out.append(100.0 * (PL.carnot_point(24.0, 9.89, m)['COP'] / PL.carnot_point(24.0, 8.89, m)['COP'] - 1.0))
    return out


@check('L3-9-3')
def _():
    york = PL.york_leaving(33.52, 5.0, 1.0)['T_out']
    fixed = 5.0 + 4.67
    q = lambda t: PL.EIR['m_con_nom'] * PL.CP_W * (33.52 - t) / 1000.0
    return [york, fixed, q(york), q(fixed), q(fixed) / q(york)]


@check('L3-8-1')
def _():
    m = 471.2e3 / (PL.CP_W * 10.89)
    p1 = PL.pump_power(PL.EIR['m_eva_nom'], PL.EIR['m_eva_nom'], PL.DP_CHW)
    p2 = PL.pump_power(PL.EIR['m_con_nom'], PL.EIR['m_con_nom'], PL.DP_CW)
    # 995.586 is the constant density of Buildings.Media.Water, 0.7 is the default hydraulic and motor efficiency (their product is the 0.49 of the Python copy)
    return [m, PL.DP_CHW / 1000.0, PL.DP_CW / 1000.0, p1, p2, p1 * 24.0 / 1000.0, p2 * 24.0 / 1000.0, 995.586, 100.0 * (1.0 - 995.586 / PL.RHO_W), math.sqrt(PL.PUMP_ETA)]


@check('L3-8-2')
def _():
    d = PL.plant_day(22.0, 8.89, False, steps_per_hour=2)
    cop_chi = d['Q_load'] / d['P_chi']
    cop_plant = d['Q_load'] / (d['P_chi'] + d['P_fan'] + d['P_chw'] + d['P_cw'])
    b = cases()['base']
    omc_plant = b['ELoad_kWh'] / (b['EChi_kWh'] + b['EChw_kWh'] + b['ECw_kWh'] + b['EFan_kWh'])
    return [d['Q_load'], d['P_chi'], d['P_fan'], d['P_chw'], d['P_cw'], cop_chi, cop_plant, 100.0 * (1.0 - cop_plant / cop_chi), 100.0 * (cop_plant / omc_plant - 1.0), b['EEva_kWh'] - b['ELoad_kWh']]


@check('L3-8-3')
def _():
    c = cases()
    tot = lambda k: c[k]['EChi_kWh'] + c[k]['EChw_kWh'] + c[k]['ECw_kWh'] + c[k]['EFan_kWh']
    return [tot('tcon26'), c['tcon26']['TConMax_degC'], tot('tcon30'), c['tcon30']['TConMax_degC'], tot('tcon32'), tot('tcon26') - tot('tcon30')]


NUM = re.compile(r'(?<![\w.^/])[-−]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w])')


def tokens(text):
    """数字のトークン。ID・リンクの行き先・コードブロック・ファイル名の中の数字は除く。"""
    text = re.sub(r'```.*?```', '', text, flags=re.S)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'`[^`]*\.(?:py|md|csv)`', '', text)
    text = re.sub(r'\bL[123]-\d+(?:-\d+)?', '', text)
    return [t.replace('−', '-') for t in NUM.findall(text)]


def significant(token):
    body = token.lstrip('-')
    return '.' in body or 'e' in body or int(body) >= 10


def matches(token, value):
    body = token.lstrip('-')
    digits = re.split('e', body)[0].replace('.', '').lstrip('0')
    want = float(token)
    if not token.startswith('-'):
        value = abs(value)
    low = len(digits.rstrip('0')) or 1
    for sig in range(low, max(low, len(digits)) + 1):
        if float(f'{value:.{sig}g}') == want:
            return True
    return float(f'{value:.1g}') == want and len(digits) <= 1


def parse():
    text = read(EXERCISES)
    body, _, answers = text.partition('\n## 解答\n')
    problems = {m.group(1): (m.group(2), m.group(3)) for m in
                re.finditer(r'^### 問 (L\d-\d+-\d+)（([^）]+)）\n(.*?)(?=^### |^## |\Z)', body, re.M | re.S)}
    ans = {m.group(1): m.group(2) for m in re.finditer(r'^### 答 (L\d-\d+-\d+)\n(.*?)(?=^### |^## |\Z)', answers, re.M | re.S)}
    return text, problems, ans


class Exercises(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text, cls.problems, cls.answers = parse()

    def test_shape(self):
        self.assertTrue(self.text.startswith('# 確かめる問い（熱流体・設備の物理の掘り下げ資料）plant'))
        self.assertIn('数値の出どころ', self.text)
        self.assertEqual(set(self.problems), set(self.answers))
        self.assertEqual(len(self.problems), 6)
        for page in ('L3-9', 'L3-8'):
            n = sum(1 for p in self.problems if p.startswith(page + '-'))
            self.assertTrue(2 <= n <= 3, page)
        for pid, (kinds, body) in self.problems.items():
            ks = set(kinds.split('・'))
            self.assertTrue(ks and ks <= KINDS, pid)
            self.assertGreater(len(body.strip()), 40, pid)
            if '実行' in ks:
                self.assertRegex(body, r'[a-z_]+\.[a-z_]+\(', f'{pid}: 実行の問いに関数の呼び方が無い')
        self.assertEqual(set(CHECKS), set(self.problems))

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for pid, (kinds, body) in self.problems.items():
            given = {t.lstrip('-') for t in tokens(body)}
            got = [t for t in tokens(self.answers[pid]) if significant(t) and t.lstrip('-') not in given]
            values = CHECKS[pid]()
            for t in got:
                self.assertTrue(any(matches(t, v) for v in values), f'{pid}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
            for v in values:
                self.assertTrue(any(matches(t, v) for t in tokens(self.answers[pid])), f'{pid}: 計算した値 {v!r} が解答に書かれていない')
            verified += len(set(got))
        self.assertGreater(verified, 20)

    def test_the_entry_lists_the_file_with_the_count(self):
        index = read(DEEP / 'index.md')
        row = re.search(r'\[exercises/plant\.md\]\(exercises/plant\.md\)[^|]*\|[^|]*\| (\d+) \|', index)
        self.assertTrue(row, '入口の「確かめる問い」の表に plant.md の行が無い')
        self.assertEqual(int(row.group(1)), len(self.problems))
        for target in re.findall(r'\]\((\.\./l[123]-[^)#]+\.md)', self.text):
            self.assertTrue((EXERCISES.parent / target).resolve().is_file(), target)


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for pid, fn in CHECKS.items():
            print(pid, [round(v, 6) for v in fn()])
    else:
        unittest.main()
