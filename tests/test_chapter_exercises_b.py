"""13〜24 章の演習（book/exercises/13-*.md〜24-*.md、S187 の監査）の解答の数字の検査。標準ライブラリだけ、通信しない、omc・FMPy を呼ばない。

章の演習の解答の数字は、掘り下げ資料の問いと違い、これまで試験が 1 問ずつ照合していなかった（test_book_figures の CLAIMS は「同じ文字列が章か演習のどこかにある」を見るだけ）。
ここでは問いごとに（番号つきの解答の項目ごとに）、解答に書いた数字（小数点・指数を含むもの、10 以上の整数。問題文に書いて与えた数字は除く）を、
(a) 図のモジュール・CSV・XML・Rust や Python のソースの読み取り、(b) 手計算の式、のどちらかで計算し直した値と有効数字の桁まで合わせる（CHECKS）。
逆向きも見る（計算した値が解答に書かれていること）。数字を拾う仕組みは opt_ex_common（S174）のものをそのまま使う。
`python3 tests/test_chapter_exercises_b.py --dump` は、各問いの値と、まだ照合していない数字を表示する。
"""
import math
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from opt_ex_common import ROOT, csv_value, matches, significant, tokens

sys.path.insert(0, str(ROOT / 'src/Python/ssp'))
EX = ROOT / 'book/exercises'
FILES = {n: next(EX.glob(f'{n}-*.md')) for n in range(13, 25)}
CHECKS, FACTS = {}, {}


def check(key):
    def reg(fn):
        CHECKS[key] = fn
        return fn
    return reg


def fact(key):
    def reg(fn):
        FACTS[key] = fn
        return fn
    return reg


# --- 読み込み（章の演習の見出しの型に合わせた薄い部分） -------------------------------------------------------------

STRIP = [
    (re.compile(r'run \d{8,}'), ''),                      # CI の run の ID
    (re.compile(r'\d{4}-\d{2}-\d{2}'), ''),               # 日付
    (re.compile(r'\b[Sv]\d+\b'), ''),                      # S009、v0.0.42
    (re.compile(r'\d+(?:\.\d+){2,}'), ''),                 # 版（1.27.2、2.0.5、4.0.0）
    (re.compile(r'(?:FMI|SSP|MSL|Modelica|OpenModelica|Rumoca) ?\d+(?:\.\d+)?'), ''),
    (re.compile(r'\d+ 章'), ''),                          # 25 章
    (re.compile(r'\d+(?:・\d+)* 章'), ''),
    (re.compile(r'\[\d+\]'), ''),
]


def clean(text):
    for pattern, repl in STRIP:
        text = pattern.sub(repl, text)
    return text


ADV_ANSWER_ONLY = {13, 14, 15, 16, 17, 18}     # この型では「### 解答と評価基準」が発展問題だけの解答。19〜24 は全問の解答


def parse(n):
    """(問題 {'1'..|'adv': 本文}, 解答 {'1'..|'adv-1'..|'adv': 本文}, 評価基準の本文)。"""
    problems, answers, rubric = {}, {}, []
    mode, key, buf, adv_region = None, None, [], False

    def flush():
        nonlocal key, buf
        if key is not None:
            (problems if mode == 'q' else answers)[key] = '\n'.join(buf).strip()
        key, buf = None, []

    for line in FILES[n].read_text(encoding='utf-8').splitlines():
        if line.startswith('#'):
            flush()
            head = line.lstrip('#').strip()
            if head.startswith('問題'):
                mode, key = 'q', head.split()[0].replace('問題', '')
            elif head.startswith('発展問題'):
                mode, key = 'q', 'adv'
            elif head == '解答例':
                mode, adv_region = 'a', False
            elif head.startswith('解答と評価基準'):
                mode, adv_region = 'a', n in ADV_ANSWER_ONLY
            else:
                mode = None
            continue
        if mode == 'q':
            if key is not None:
                buf.append(line)
        elif mode == 'a':
            m = re.match(r'^(\d+)\. ', line)
            if m:
                flush(); key = ('adv-' if adv_region else '') + m.group(1); buf = [line[len(m.group(0)):]]
            elif line.startswith('評価基準'):
                flush(); rubric.append(line)
            elif re.match(r'^発展(の解答|\.)', line):
                flush(); key = 'adv'; buf = [line]
            elif adv_region and key is None and line.strip():
                key = 'adv'; buf = [line]
            elif key is not None:
                buf.append(line)
    flush()
    return problems, answers, '\n'.join(rubric)


def problem_of(key):
    return 'adv' if key.startswith('adv') else key


def intro(n):
    return FILES[n].read_text(encoding='utf-8').split('\n## ', 1)[0]


def given_tokens(text):
    return {t.lstrip('-') for t in tokens(clean(text))}


def answer_tokens(text):
    return tokens(clean(text))


def todo(n, key, problems, answers):
    given = given_tokens(problems.get(problem_of(key), '') + intro(n))
    return [t for t in answer_tokens(answers[key]) if significant(t) and t.lstrip('-') not in given]


# --- 計算し直す部分 --------------------------------------------------------------------------------------------------

import contextlib  # noqa: E402
import io  # noqa: E402
import tempfile  # noqa: E402
import zipfile  # noqa: E402

import build_ssp  # noqa: E402
import fig_catalog_matrix as cm  # noqa: E402
import fig_fmu_anatomy as fa  # noqa: E402
import fig_fmu_io as fio  # noqa: E402
import fig_fossee_map as fm  # noqa: E402
import fig_heat_pump_cop as hp  # noqa: E402
import fig_pipe_heat_transport as pipe  # noqa: E402
import fig_rankine_balance as rk  # noqa: E402
import fig_thermal_plant_euler as tp  # noqa: E402
import fig_timeline as tl  # noqa: E402

# 数字として拾うが、計算の対象でないもの（理由）: 版・年・単位・他の資料の値
IGNORE = {
    '18-1': {'2020'},                       # Copyright 2020 FOSSEE（License 頁の表示）
    '20-6': {'3.0'},                        # FMI 3.0 の名前の話
    '21-5': {'1.28'},                       # OpenModelica 1.28（取り直していない版）
    '21-adv': {'1e-6'},                     # 書き出し時の許容誤差（章 21 の記録）
    '24-1': {'256'},                        # SHA-256
}
RUST = (ROOT / 'src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs').read_text(encoding='utf-8').splitlines()
SSP_PY = (ROOT / 'src/Python/ssp/build_ssp.py').read_text(encoding='utf-8').splitlines()
MD = ET.parse(ROOT / 'src/C/thermal-fmu/modelDescription.xml').getroot()
GROUP_B = [r for r in cm.records() if r['id'] not in cm.GROUP_A]


def line_of(lines, pattern):
    """pattern に当たる最初の行の番号（1 始まり）。無ければ落ちる。"""
    for i, line in enumerate(lines, 1):
        if re.search(pattern, line):
            return i
    raise AssertionError(pattern)


def rust_line(pattern):
    return line_of(RUST, pattern)


def ssp_line(pattern):
    return line_of(SSP_PY, pattern)


ROW = {(r[0], r[1]): r[2] for r in tl.ROWS}
RAN = {(r[0], r[1]): r[4] for r in tl.ROWS}

# 13 ----------------------------------------------------------------------------------------------------------------


@check('13-3')
def _():
    return [pipe.heat_flow(1.0, 10.0) / 1000, pipe.delay(1.0), pipe.heat_flow(0.1, 10.0) / 1000, pipe.delay(0.1),
            pipe.CP_SIZING, (1 - pipe.CP / pipe.CP_SIZING) * 100]


@check('13-4')
def _():
    g, c = 100.0, 1e6
    return [1 / g, c / g]


# 14 ----------------------------------------------------------------------------------------------------------------

@check('14-1')
def _():
    return [rk.SIMPLE_M * rk.SIMPLE_DH, 1000.0]


@check('14-2')
def _():
    wt = rk.H3 - rk.H4_ALT
    return [rk.M * wt, rk.M * (wt - rk.W_PUMP), rk.M * (rk.H4_ALT - rk.H1), rk.efficiency(wt) * 100, wt, rk.W_PUMP, rk.cycle()['boiler']]


@check('14-3')
def _():
    c = rk.cycle(m=3.0)
    return [3.0 / rk.M, c['turbine'], c['boiler'], rk.efficiency() * 100, c['residual']]


@check('14-4')
def _():
    base, c, half = rk.cycle(), rk.cycle(m_ext=rk.M_EXT_ALT), rk.cycle(m_ext=rk.M_EXT)
    return [c['turbine'], c['building'], c['boiler'], c['condenser'], c['net'], c['pump'], base['turbine'] - c['turbine'],
            c['building'] / (base['turbine'] - c['turbine']), half['building'] / (base['turbine'] - half['turbine'])]


@check('14-5')
def _():
    b = rk.cycle()
    return [b['pump'], b['turbine'], b['condenser'], b['boiler'] + b['pump'], rk.M * rk.SIMPLE_DH]


@check('14-adv')
def _():
    wt = rk.ETA_T * (rk.H3 - rk.H4S)
    return [wt, rk.H3 - wt, (wt - rk.W_PUMP) / (rk.H3 - (rk.H1 + rk.W_PUMP)) * 100, rk.W_PUMP]


# 15 ----------------------------------------------------------------------------------------------------------------

@check('15-1')
def _():
    return [hp.Q_HOT - hp.W_COMP, hp.Q_HOT / hp.W_COMP, (hp.Q_HOT - hp.W_COMP) / hp.W_COMP]


@check('15-2')
def _():
    sys_cop = hp.Q_HOT / (hp.W_COMP + hp.W_AUX)
    return [sys_cop, hp.W_COMP + hp.W_AUX, (1 - sys_cop / (hp.Q_HOT / hp.W_COMP)) * 100]


@check('15-3')
def _():
    b, cold = hp.case(0.0), hp.case(0.0, hp.EX_OUT_C)
    return [b['t_hot'], b['t_cold'], b['lift'], b['carnot'], b['carnot'] - 1, b['share'], cold['lift'], cold['carnot'], cold['share']]


@check('15-4')
def _():
    b = hp.case(0.0)
    return [b['t_hot'], b['carnot']]


@check('15-adv-1')
def _():
    return [hp.ETA_II * (hp.T_ROOM_C + hp.K0) / hp.COP_FIXED]


@check('15-adv-2')
def _():
    c = hp.case(10.0)
    return [c['lift'], c['carnot'], c['assumed'], hp.Q_HOT / c['assumed'], hp.Q_HOT / hp.COP_FIXED]


@check('15-adv-3')
def _():
    low = hp.Q_HOT / hp.COP_LOW
    return [low, (low / (hp.Q_HOT / hp.COP_FIXED) - 1) * 100]


# 16 ----------------------------------------------------------------------------------------------------------------

@check('16-1')
def _():
    c = cm.counts(cm.records())
    n = c['total']
    return [c['license'], n - c['license'], c['msl_version'], n - c['msl_version'], c['ci'], n - c['ci']]


@check('16-3')
def _():
    t = cm.T_RUN['buildings']
    v = cm.budget_values()   # S191: 12.12 s・5.14 s は CI のログ（data/simplehouse-run-time-2026-12/）。残りは、そのログの real と omc の欄からの引き算
    return [cm.total_s(cm.EX_N, t), cm.total_s(cm.EX_N, t) / 60, cm.n_max(cm.EX_BUDGET, t), cm.T_COMPILE + cm.T_INTEGRATE, float(v['omc_other']), float(v['outside'])]


@fact('16-2')
def _():
    by = {r['id']: r for r in cm.records()}
    return all(by[i]['license'] is None for i in ('msl', 'omchemsim')) and all(by['omchemsim'][f] is None for f in cm.FIELDS)


@fact('16-4')
def _():
    ci = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
    by = {r['id']: r for r in cm.records()}
    return by['buildings']['version_checked'].startswith('14.0.0') and 'BUILDINGS_TAG: v12.1.0' in ci


@fact('16-5')
def _():
    by = {r['id']: r for r in cm.records()}
    a = [by[i] for i in cm.GROUP_A]
    return (all(r['supported_tools'] is None for r in a)
            and all(by[i]['license'] is None and by[i]['msl_version'] is None for i in ('clara', 'vclib'))
            and by['vclibpy']['msl_version'] is None and by['vclibpy']['license'] is not None)


@fact('16-adv')
def _():
    ids = [r['id'] for r in cm.records()]
    return tuple(ids[:6]) == cm.GROUP_A and len(ids) == 15


# 17 ----------------------------------------------------------------------------------------------------------------

def words(rec):
    return rec['category'].split()


@check('17-1')
def _():
    has = {w: [r['id'] for r in GROUP_B if w in words(r)] for w in cm.AXIS}
    anyw = [r for r in GROUP_B if set(words(r)) & set(cm.AXIS)]
    return [len(anyw), len(has['熱']), len(has['流体']), len(has['制御']), sum(len(v) for v in has.values())]


@check('17-2')
def _():
    filled = lambda r: cm.filled_of(r)  # noqa: E731
    total = len(GROUP_B) * len(cm.FIELDS)
    got = sum(filled(r) for r in GROUP_B)
    axis = [r for r in GROUP_B if set(words(r)) & set(cm.AXIS)]
    rest = [r for r in GROUP_B if r not in axis]
    return [total, got, total - got, sum(1 for r in GROUP_B if filled(r) == 0), sum(filled(r) for r in axis), sum(filled(r) for r in rest)]


@fact('17-2')
def _():
    axis = [r for r in GROUP_B if set(words(r)) & set(cm.AXIS)]
    return (len(axis) * 5, (len(GROUP_B) - len(axis)) * 5) == (20, 25) and sorted(r['id'] for r in GROUP_B if cm.filled_of(r) == 0) == ['htse', 'msl', 'omchemsim']


@fact('17-3')
def _():
    return not (set(cm.T_RUN) & {r['id'] for r in GROUP_B})


@check('17-adv')
def _():
    rows = cm.domain_rows(GROUP_B)
    return [len(rows), sum(sum(r['fields']) for r in rows) * 0 + sum(cm.filled_of(r) for r in GROUP_B)]


@fact('17-adv')
def _():
    fake = dict(GROUP_B[0], id='geo', category='地熱')
    try:
        cm.domain_rows(GROUP_B + [fake])
    except AssertionError:
        return True
    return False


# 18 ----------------------------------------------------------------------------------------------------------------

def book6_year():
    """Sl No 6 の頁が出版年とする年（図のモジュールの説明文に記録された値）。"""
    return int(re.search(r'publication year as (\d{4})', (ROOT / 'src/Python/figures/fig_fossee_map.py').read_text(encoding='utf-8')).group(1))


def titles_with(word):
    return {b[0] for b in fm.BOOKS if word in b[2].lower()}


@check('18-2')
def _():
    years = [b[3] for b in fm.BOOKS]
    per = [years.count(y) for y in (2017, 2018, 2019, 2020, 2021)]
    return per + [2017, 2018, 2019, 2020, 2021, years.count(2019) / len(years) * 100, len(years), book6_year()]


@fact('18-2')
def _():
    book6 = next(b for b in fm.BOOKS if b[0] == 6)
    return book6[3] == 2017 and re.search(r'publication year as 2010', (ROOT / 'src/Python/figures/fig_fossee_map.py').read_text(encoding='utf-8'))


@check('18-3')
def _():
    h, f, t = (titles_with(w) for w in ('heat transfer', 'fluid', 'thermodynamics'))
    return [len(h) + len(f) + len(t), len(h | f | t)]


@fact('18-3')
def _():
    h, f, t = (titles_with(w) for w in ('heat transfer', 'fluid', 'thermodynamics'))
    t18 = next(b[2] for b in fm.BOOKS if b[0] == 18).lower()
    return (h & f, h & t, f & t) == ({10}, set(), set()) and 'heat transfer' not in t18 and 'heat and mass transfer' in t18


@check('18-4')
def _():
    m1, w1, m2, w2 = 1.0, 0.2, 3.0, 0.4
    return [m1 + m2, m1 * w1 + m2 * w2, (m1 * w1 + m2 * w2) / (m1 + m2) * 100, m2 * w2]


@check('18-adv')
def _():
    return [book6_year()]


# 19 ----------------------------------------------------------------------------------------------------------------

@check('19-1')
def _():
    a, b = ROW['Modelica', '3.6'], ROW['Modelica', '3.7']
    c, d = ROW['SSP', '2.0'], ROW['SSP', '2.0.1']
    return [tl.months_between(a, b), tl.months_between(c, d), int(a[:4]), int(b[:4]), int(c[:4]), int(d[:4]), int(a[5:])]


@check('19-2')
def _():
    a, b = ROW['Modelica', '3.3'], ROW['Modelica', '3.4']
    lo, hi = tl.month_range(a, b)
    return [tl.years_between(a, b), lo, hi, 12]


@fact('19-3')
def _():
    return (RAN['FMI', '3.0'] == 'read' and RAN['OpenModelica', '1.27.2'] == 'ci' and RAN['Tool', 'Rumoca v0.11.0'] == 'read'
            and RAN['SSP', '2.0.1'] == 'read' and ROW['FMI', '3.0'] == '2022-05' and ROW['Tool', 'Rumoca v0.11.0'] == '2026-11'
            and 'Only version 1.0 & 2.0 are supported' in (ROOT / 'data/optimization-extra-b/omc_fmi3_export.csv').read_text(encoding='utf-8'))


@check('19-4')
def _():
    return [int(ROW['Tool', 'Modelon Impact'][:4])]


# 20 ----------------------------------------------------------------------------------------------------------------

def variables():
    return list(MD.iter('ScalarVariable'))


@check('20-1')
def _():
    v = variables()
    by = lambda c: sum(1 for x in v if x.get('causality') == c)  # noqa: E731
    return [len(v), by('input'), by('output'), by('parameter')]


@fact('20-1')
def _():
    return [x.get('name') for x in variables() if x.get('initial') == 'exact'] == ['T', 'C', 'G'] and all(x.get('initial') is None for x in variables() if x.get('causality') == 'input')


@check('20-2')
def _():
    start = {x.get('name'): float(x.find('Real').get('start')) for x in variables()}
    return [start['C'], start['G'], start['C'] / start['G']]


@check('20-3')
def _():
    cs = MD.find('CoSimulation')
    declared = [a for a in cs.attrib if a in fa.CS_FLAGS]
    return [len(fa.CS_FLAGS), len(declared), len(fa.CS_FLAGS) - len(declared)]


@fact('20-3')
def _():
    return [a for a in MD.find('CoSimulation').attrib if a in fa.CS_FLAGS] == ['canHandleVariableCommunicationStepSize']


@check('20-4')
def _():
    return [len(fa.ME_STEP), len(fa.CS_STEP)]


@fact('20-adv')
def _():
    names = [x.get('name') for x in variables()]
    unknown = MD.find('ModelStructure/Outputs/Unknown')
    return (names.index('TEnv') + 1, names.index('Q') + 1) == (1, 2) and int(unknown.get('index')) == names.index('T') + 1 and unknown.get('dependencies') == ''


# 21 ----------------------------------------------------------------------------------------------------------------

@check('21-1')
def _():
    return [tp.T_ENV + 100.0 / tp.G, tp.TAU]


@check('21-2')
def _():
    euler1 = tp.T0 + 10.0 * tp.Q / tp.C
    return [euler1, tp.T_EQ, tp.T_EQ - tp.T0, -10.0 / tp.TAU, tp.analytic(10.0), euler1 - tp.analytic(10.0)]


@check('21-3')
def _():
    e2, t2 = tp.euler_error(2.0)
    e10 = tp.euler_error(10.0)[0]
    orders = [csv_value('thermal-plant-euler/euler_error_vs_dt.csv', {'dt_s': d}, 'observed_order') for d in ('5', '2', '1', '0.5')]
    return [e2, t2, e10, e10 / e2] + orders


@fact('21-4')
def _():
    return f'{tp.euler_error(10.0)[0]:.3g}' == '0.96' and f'{tp.euler_error(1.0)[0]:.3g}' == '0.0924'


@check('21-6')
def _():
    t_eq = 300.0 + 50.0 / tp.G
    value = t_eq + (tp.T0 - t_eq) * math.exp(-1)
    return [value, math.exp(-1)]


@fact('21-6')
def _():
    return abs(305 - 11.85 * math.exp(-1) - 300.6406286221184) < 1e-9


@check('21-adv')
def _():
    e1 = tp.euler_error(1.0)[0]
    return [1.0 * 0.1 / e1, tp.tolerance_step(), float(tp.RECORDED[3][0])]


# 22 ----------------------------------------------------------------------------------------------------------------

def feedthrough():
    import csv
    with (ROOT / 'data/fmi/feedthrough_result.csv').open(newline='', encoding='utf-8') as f:
        return [(float(t), float(y)) for t, y in list(csv.reader(f))[1:]]


@check('22-1')
def _():
    rows = feedthrough()
    y = {round(t, 3): v for t, v in rows}
    return [len(rows), len(rows) - 1, y[0.012], y[0.004], rows[-1][1], rows[-1][0] - rows[-1][1]]


@check('22-2')
def _():
    start = {x.get('name'): float(x.find('Real').get('start')) for x in variables()}
    low = start['TEnv'] + start['Q'] / start['G']
    return [low, start['TEnv'] + 100.0 / start['G'], 100.0 / start['G']]


@check('22-3')
def _():
    zero = (fio.G * 0.0 + fio.K_HEATER * fio.T_SET) / (fio.G + fio.K_HEATER)
    full = (fio.G * fio.T_ENV + fio.K_HEATER * fio.T_SET) / (fio.G + fio.K_HEATER)
    return [zero, full, full - zero]


@fact('22-4')
def _():
    text = (ROOT / 'src/Python/controls/thermal_closed_loop.py').read_text(encoding='utf-8')
    order = [text.index(s) for s in ('.instantiate()', 'self.vr[\'C\']', '.setupExperiment(', '.enterInitializationMode(', '.exitInitializationMode(', '.doStep(', '.terminate()', '.freeInstance()')]
    return order == sorted(order)


@fact('22-5')
def _():
    text = (ROOT / 'src/Python/examples/fmu_run.py').read_text(encoding='utf-8')
    return text.index('raise ValueError("input time must') < text.index('simulate_fmu(a.fmu') and 'np.diff(signals["time"]) <= 0' in text


@check('22-7')
def _():
    return [tp.euler_error(10.0)[0]]


@check('22-adv')
def _():
    text = (ROOT / 'src/Python/controls/extended.py').read_text(encoding='utf-8')
    return [-50.0, 100.0] if '-50 <= measured <= 100' in text else []


# 23 ----------------------------------------------------------------------------------------------------------------

@check('23-2')
def _():
    return [rust_line(r'impl Drop for Instance'), rust_line(r'drop\(instance\)'), rust_line(r'37B954F1'), rust_line(r'set\(c,&7'), rust_line(r'get\(c,&8')]


@check('23-3')
def _():
    return [rust_line(r'let _=terminate\(c\)'), rust_line(r'status\("terminate"'), rust_line(r'drop\(instance\)'), 8]


@fact('23-3')
def _():
    after = RUST[rust_line(r'let instance=Instance') :rust_line(r'drop\(instance\)')]
    returns = sum(l.count(')?;') for l in after) + sum(1 for l in after if 'return Err' in l)
    return returns == 8


@check('23-4')
def _():
    src = '\n'.join(RUST)
    ext = [RUST[i] for i in (3, 4)]
    exp = RUST[rust_line(r'^    unsafe \{') - 1:rust_line(r'drop\(instance\)') - 1]
    names = [n for n in ('setup', 'enter', 'exit', 'set', 'step', 'get', 'terminate') if any(f'{n}(c' in l for l in exp)]
    return [len(re.findall(r'sym!\("fmi2', src)), len(names), len(re.findall(r'\bfn \w+\(', ext[0] + ext[1])), len(re.findall(r'\bfn \w+\(', ext[0])),
            len(re.findall(r'unsafe \{', src)), sum(1 for l in RUST if 'impl Drop' in l and 'unsafe {' in l), rust_line(r'instantiate\(c"rust')]


@check('23-1')
def _():
    return [rust_line(r'dlopen\(libpath'), 5]


@fact('23-1')
def _():
    # dlopen は Library を作る行（Library の寿命の始まり）より前にある。dlclose は Library の Drop の中
    return rust_line(r'dlopen\(libpath') < rust_line(r'let lib=Library') < rust_line(r'instantiate\(c"rust') < rust_line(r'drop\(instance\)')


# 24 ----------------------------------------------------------------------------------------------------------------

@check('24-2')
def _():
    ns = '{http://ssp-standard.org/SSP1/SystemStructureDescription}'
    ssd = ET.parse(ROOT / 'src/Python/ssp/SystemStructure.ssd').getroot()
    lines = (ROOT / 'src/Python/ssp/SystemStructure.ssd').read_text(encoding='utf-8').splitlines()
    n = lambda tag: len(list(ssd.iter(ns + tag)))  # noqa: E731
    return [n('Component'), n('Connector'), n('Connection'), n('ParameterBinding'), line_of(lines, r'<ssd:Component name="first"'), line_of(lines, r'<ssd:ParameterBinding ')]


@check('24-4')
def _():
    return [ssp_line(r"connector does not match FMU'"), ssp_line(r'invalid connection endpoint'), ssp_line(r'expected two unique components'), ssp_line(r'missing FMU reference')]


@check('24-5')
def _():
    return [ssp_line(r'if xsd:')]


MOCK_FMU = ('<fmiModelDescription fmiVersion="2.0" modelName="Mock" guid="{0}"><CoSimulation modelIdentifier="Mock"/><ModelVariables>'
            '<ScalarVariable name="Float64_continuous_input" valueReference="7" causality="input" variability="continuous"><Real start="0"/></ScalarVariable>'
            '<ScalarVariable name="Float64_continuous_output" valueReference="8" causality="output" variability="continuous"><Real/></ScalarVariable>'
            '<ScalarVariable name="Float64_fixed_parameter" valueReference="9" causality="parameter" variability="fixed" initial="exact"><Real start="1"/></ScalarVariable>'
            '</ModelVariables></fmiModelDescription>')


def ssp_error(edit=None):
    """合成 fixture（FMU は modelDescription.xml だけの模造）の .ssp を validate() に通し、ValueError の文（通れば None）を返す。"""
    here = ROOT / 'src/Python/ssp'
    ssd = (here / 'SystemStructure.ssd').read_text(encoding='utf-8')
    if edit:
        ssd = edit(ssd)
    fmu = io.BytesIO()
    with zipfile.ZipFile(fmu, 'w') as z:
        z.writestr('modelDescription.xml', MOCK_FMU)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'mock.ssp'
        with zipfile.ZipFile(path, 'w') as z:
            z.writestr('SystemStructure.ssd', ssd)
            z.writestr('resources/Feedthrough.fmu', fmu.getvalue())
            z.writestr('resources/parameters.ssv', (here / 'resources/parameters.ssv').read_bytes())
            z.writestr('resources/mapping.ssm', (here / 'resources/mapping.ssm').read_bytes())
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                build_ssp.validate(path)
        except ValueError as e:
            return str(e)
    return None


@fact('24-4')
def _():
    swap = lambda s: s.replace('startElement="first" startConnector="Float64_continuous_output" endElement="second" endConnector="Float64_continuous_input"',
                               'startElement="second" startConnector="Float64_continuous_input" endElement="first" endConnector="Float64_continuous_output"')  # noqa: E731
    third = lambda s: s.replace('</ssd:Elements>', '<ssd:Component name="third" source="resources/Feedthrough.fmu"/></ssd:Elements>')  # noqa: E731
    return [ssp_error(), ssp_error(lambda s: s.replace('<ssc:Real/>', '<ssc:Integer/>', 1)), ssp_error(swap), ssp_error(third),
            ssp_error(lambda s: s.replace('name="first" source="resources/Feedthrough.fmu"', 'name="first" source="res/Feedthrough.fmu"'))] == [
        None, 'connector does not match FMU', 'invalid connection endpoint', 'expected two unique components', 'missing FMU reference']


@fact('24-adv')
def _():
    return "('start', 'output'), ('end', 'input')" in SSP_PY[ssp_line(r"\('start', 'output'\)") - 1]


# --- 試験 ---------------------------------------------------------------------------------------------------------------

class ChapterExercisesB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parsed = {n: parse(n) for n in FILES}

    def test_shape(self):
        for n, (problems, answers, rubric) in self.parsed.items():
            main = {k for k in problems if k != 'adv'}
            self.assertEqual({k for k in answers if not k.startswith('adv')}, main, f'{n}: 問いと答えの番号が合わない')
            self.assertIn('adv', problems, n)
            self.assertTrue(any(k.startswith('adv') for k in answers), n)

    def test_answer_numbers_are_recomputed(self):
        verified = skipped = 0
        for n, (problems, answers, rubric) in self.parsed.items():
            union = []
            for key, body in answers.items():
                full = f'{n}-{key}'
                values = CHECKS[full]() if full in CHECKS else []
                union += values
                got = [t for t in todo(n, key, problems, answers) if t not in IGNORE.get(full, set())]
                for t in got:
                    self.assertTrue(any(matches(t, v) for v in values), f'{full}: 解答の数字 {t} に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
                for v in values:
                    self.assertTrue(any(matches(t, v) for t in answer_tokens(body)), f'{full}: 計算した値 {v!r} が解答に書かれていない')
                if full in FACTS:
                    self.assertTrue(FACTS[full](), full)
                verified += len(set(got))
            given = given_tokens(intro(n) + ''.join(problems.values()))
            for t in answer_tokens(rubric):
                if significant(t) and t.lstrip('-') not in given:
                    self.assertTrue(any(matches(t, v) for v in union), f'{n}: 評価基準の数字 {t} に対応する計算が無い')
        self.assertGreater(verified, 100)

    def test_audit_fixes_s187(self):
        """S187 の監査で直した記述（再現の方法は doc/audit/2026-12-23-chapter-exercises-b.md）。"""
        P = {n: v[0] for n, v in self.parsed.items()}
        A = {n: v[1] for n, v in self.parsed.items()}
        for n in (16, 17):   # 外部ライブラリの例は手元と CI で実行されている（src/Modelica/external/README.md）のに、見出しが「実行は手元でしていない」と言っていた
            self.assertNotIn('取得と実行は手元でしていない', intro(n), n)
        self.assertIn('VCLibPy は MSL', A[16]['5'])            # 表 1 で MSL が空欄なのは ClaRa・VCLib・VCLibPy（カタログ）
        self.assertIn('物性', A[15]['5'])                       # (b) の根拠は VCLibPy の物性の行。VCLib の物性は README に記載なし
        self.assertIn('重ならない', P[18]['3'])                 # 和集合 27 は、ほかの 2 組が重ならないことに依る
        self.assertNotIn('dlclose 以外はどれも', A[23]['1'])    # dlopen は Library を作る前
        self.assertIn('何行目', P[24]['2'])
        self.assertIn('build_ssp.py:%d' % ssp_line(r"\('start', 'output'\)"), P[24]['adv'])   # start・end を固定するのは 58 行（62 行は拒否の raise）
        self.assertIn('1 回ずつ数える', P[20]['4'])             # 呼び出しの数え方
        self.assertIn('omc_fmi3_export', A[19]['3'])            # FMI 3 は「未実行」ではなく、書き出しを試して失敗した記録がある

    def test_every_check_has_an_answer(self):
        keys = {f'{n}-{k}' for n, (_, answers, _) in self.parsed.items() for k in answers}
        self.assertTrue(set(CHECKS) <= keys and set(FACTS) <= keys, sorted((set(CHECKS) | set(FACTS)) - keys))

    def test_referenced_paths_exist(self):
        for n in FILES:
            text = FILES[n].read_text(encoding='utf-8')
            for rel in set(re.findall(r'`((?:src|data|scripts|tests)/[A-Za-z0-9_./-]+\.(?:py|rs|csv|xml|ssd))`', text)):
                self.assertTrue((ROOT / rel).is_file(), f'{n}: {rel}')


def dump():
    for n in FILES:
        problems, answers, rubric = parse(n)
        print(f'== {n}: 問 {sorted(problems)} 答 {sorted(answers)}')
        for key in answers:
            full = f'{n}-{key}'
            values = CHECKS[full]() if full in CHECKS else None
            print(f'  {full}', 'values', None if values is None else [float(f'{v:.5g}') for v in values],
                  'TODO', [t for t in todo(n, key, problems, answers) if t not in IGNORE.get(full, set()) and (values is None or not any(matches(t, v) for v in values))])


if __name__ == '__main__':
    if '--dump' in sys.argv:
        dump()
    else:
        unittest.main()
