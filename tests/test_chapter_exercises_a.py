"""章 01〜12 の演習（book/exercises/01.md〜10.md・11-buildings.md・12-ibpsa.md）の解答の数字の検査（S186）。標準ライブラリだけ、通信しない。

仕組みは S173・S174 の「確かめる問い」の試験と同じ（数字を拾う tokens・significant・matches は opt_ex_common から import）。
解答に書いた小数・指数・10 以上の整数のうち、冒頭の条件・問題の文・ヒントに無いものは、ここで式・CSV・既存の関数から計算し直した値のどれかと、有効数字の桁まで合う
（CHECKS）。逆向きも見る（計算した値が解答に書かれている）。FACTS は、解答の理由の事実（最大の時刻、境界の挙動など）の検査。
`python3 tests/test_chapter_exercises_a.py --dump` は、合わない数字を問いごとに表示する。
"""
import csv
import math
import re
import sys
import unittest

from opt_ex_common import ROOT, matches, significant, tokens

for sub in ('src/Python/examples', 'src/Python/figures'):
    sys.path.insert(0, str(ROOT / sub))

import basics  # noqa: E402
import env_inventory as inv  # noqa: E402
import fig_numerics as fn  # noqa: E402
import fig_pipe_flow as pf  # noqa: E402

EX = ROOT / 'book/exercises'
FILES = {'01': '01.md', '02': '02.md', '03': '03.md', '04': '04.md', '05': '05.md', '06': '06.md', '07': '07.md', '08': '08.md',
         '09': '09.md', '10': '10.md', '11': '11-buildings.md', '12': '12-ibpsa.md'}
CHECKS, FACTS = {}, {}


def check(ch, key):
    def reg(f):
        CHECKS[(ch, key)] = f
        return f
    return reg


def fact(ch, key):
    def reg(f):
        FACTS[(ch, key)] = f
        return f
    return reg


def clean(text):
    """日付・run の番号・版の 3 つ組・ADR の番号など、計算の対象でない数字を落とす。"""
    text = re.sub(r'\d{4}-\d{2}-\d{2}', '', text)
    text = re.sub(r'run \d+', '', text)
    text = re.sub(r'v?\d+\.\d+\.\d+(?:-\d+)?', '', text)
    text = re.sub(r'\[\d+\]|\d+ 章', '', text)
    return re.sub(r'ADR-[\d・]+', '', text)


def parse(ch):
    """(冒頭, {問題番号: 問題の文}, ヒント, {問題番号 または 'adv': 解答}, 発展の問題の文)。"""
    text = (EX / FILES[ch]).read_text(encoding='utf-8')
    intro = text.split('\n## ', 1)[0]
    problems = {int(m.group(1)): m.group(2) for m in re.finditer(r'^## 問題(\d+)[^\n]*\n(.*?)(?=^## |\Z)', text, re.M | re.S)}
    adv_q = ''.join(m.group(0) for m in re.finditer(r'^## 発展問題.*?(?=^### |\Z)', text, re.M | re.S))
    block = re.search(r'^#{2,3} ヒント\n(.*?)(?=^#{2,3} |\Z)', text, re.M | re.S)
    hint = {'*': block.group(1) if block else ''}
    for line in hint['*'].splitlines():
        m = re.match(r'^(\d+|発展)[:：] ?(.*)', line)
        if m:
            hint[m.group(1)] = m.group(2)
    region = re.search(r'^(?:### 解答と評価基準|## 解答例)\n(.*?)(?=^## 発展問題|\Z)', text, re.M | re.S)
    main, _, adv = (region.group(1) if region else '').partition('以下は発展問題の解答')
    answers = {int(m.group(1)): m.group(2) for m in re.finditer(r'^(\d+)\. (.*?)(?=^\d+\. |\Z)', main, re.M | re.S)}
    if not adv and '## 解答例' in text:
        m = re.search(r'^## 発展問題.*?^### 解答と評価基準\n(.*)', text, re.M | re.S)
        adv = m.group(1) if m else ''
    for k in [k for k in answers if k not in problems]:     # 04 は発展の解答を「5.」と番号づけている
        adv += answers.pop(k)
    answers['adv'] = adv.split('\n仕組みの図解')[0].split('[本文に戻る]')[0]
    return intro, problems, hint, answers, adv_q


def given_tokens(ch, key, intro, problems, hint, adv_q):
    if key == 'adv':
        src = intro + adv_q + hint.get('発展', '')
    else:
        src = intro + problems.get(key, '') + hint.get(str(key), '')
    if ch in ('09', '10', '11', '12'):
        src += hint['*']
    return {t.lstrip('-') for t in tokens(clean(src))}


def csv_rows(rel):
    with (ROOT / 'data' / rel).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def chapter_text(name):
    return (ROOT / 'book/chapters' / name).read_text(encoding='utf-8')


# --- 01 --------------------------------------------------------------------------------------------------------------

RC = basics.simulate()                                   # dt = 0.02 s、0〜5 s
RC_ERR = max(abs(a - b) for _, a, b in RC)


@check('01', 1)
def _():
    return [40 + 1 * 100, 220 - 1 * 180, RC_ERR * 180]


@check('01', 2)
def _():
    return [RC[1][1], RC[2][1], 1 - math.exp(-0.04), RC[2][1] - (1 - math.exp(-0.04)), 1 - 0.02]


@check('01', 'adv')
def _():
    return [1 - math.exp(-1), RC[50][1], RC[50][2], RC[50][1] - RC[50][2]]


@fact('01', 'adv')
def _():
    errs = [abs(a - b) for _, a, b in RC]
    return errs.index(max(errs)) == 50 and RC[50][0] == 1.0     # 最大誤差の行は t = 1 s


# --- 02 --------------------------------------------------------------------------------------------------------------

@check('02', 1)
def _():
    return [len(inv.lock_entries())]


@check('02', 'adv')
def _():
    return [len(inv.tasks())]


# --- 03 --------------------------------------------------------------------------------------------------------------

@check('03', 2)
def _():
    return [0.1]


@check('03', 5)
def _():
    return [10, 293.15]


# --- 04 --------------------------------------------------------------------------------------------------------------

def counts(model):
    for r in csv_rows('modelica-results/counts.csv'):
        if r['model'] == model:
            return int(r['equations'])


@check('04', 2)
def _():
    q = 10 * (293.15 - 283.15)
    return [q, -q, q / 1000]


@check('04', 3)
def _():
    return [counts('RCComponents'), counts('RCComponents') - 2, 16 - 1, 21]


@check('04', 'adv')
def _():
    return [counts('SpringMassComponents'), counts('SpringMassComponents') - 6]


# --- 05 --------------------------------------------------------------------------------------------------------------

def euler_err(dt):
    return max(abs(a - b) for _, a, b in basics.simulate(dt=dt))


def euler_rows(dt):
    return len(basics.simulate(dt=dt))


@check('05', 1)
def _():
    v1 = 0.1 * (1 - 0)
    v2 = v1 + 0.1 * (1 - v1)
    v3 = v2 + 0.1 * (1 - v2)
    return [v1, v2, v3, 1 - 0.9 ** 10, 1 - math.exp(-1), (1 - math.exp(-1)) - (1 - 0.9 ** 10), euler_err(0.1)]


@check('05', 2)
def _():
    a, b = euler_err(0.02), euler_err(0.01)
    return [a, euler_rows(0.02), b, euler_rows(0.01), a / b]


@check('05', 3)
def _():
    csv_err = float(next(r['max_error_v'] for r in csv_rows('numerics/euler_error_vs_dt.csv') if r['dt_s'] == '0.05'))
    return [0.05 / (2 * math.e), csv_err]


@check('05', 4)
def _():
    return [1 - 1000 * 0.0015, 0.5 ** 20, 0.002, 2 ** 10, 1 - 1000 * 0.002, round(0.03 / 0.0015), round(0.03 / 0.003)]


@check('05', 5)
def _():
    return [1 - 1000 * 0.02, 1 / (1 + 1000 * 0.02), 0.002, 2500, math.floor(5 / 0.002) + 1, round(5 / 0.02)]


@check('05', 6)
def _():
    return [0.001, 0.002, 1e-6, 2.72e-6, euler_err(0.002)]


@check('05', 'adv')
def _():
    return [1, 0.5, 0.5, 2 / 2, 1.0]


@fact('05', 5)
def _():
    # 陽 Euler は dt = 0.02 s で発散し、dt = 0.0019 s までは減る。陰 Euler は 0.02 s でも減る
    x = 1.0
    for _ in range(round(5 / 0.02)):
        x *= 1 - 1000 * 0.02
    stable = [abs(1 - 1000 * dt) < 1 for dt in (0.0019, 0.002, 0.0021)]
    return abs(x) > 1e100 and stable == [True, False, False]


# --- 06 --------------------------------------------------------------------------------------------------------------

@check('06', 3)
def _():
    text = chapter_text('06-design.md')
    return [float(x) for x in re.findall(r'parameter Real power\(unit="W"\)=(\d+);', text)]


# --- 07 --------------------------------------------------------------------------------------------------------------

@check('07', 6)
def _():
    # Oscillator: c = 10000 N/m、m = 1 kg、sine の f = 15.9155 Hz。減衰つきの質点の共鳴の振幅は F/(d*w) = 1/(10*100)
    c, m, d, f = 10000, 1, 10, 15.9155
    w = math.sqrt(c / m)
    return [f, w, c, d, 1 / (d * w) * 1000]


@fact('07', 6)
def _():
    w = math.sqrt(10000 / 1)
    return abs(2 * math.pi * 15.9155 - w) < 1e-3 and abs(1.0 / (2 * 1 * w) - 0.005) < 1e-12   # 共鳴で 1 s 後の振幅 t/(2*m*w) = 5 mm


@check('07', 'adv')
def _():
    pkg = (ROOT / 'src/Modelica/ModelicaLearningJP/package.mo').read_text(encoding='utf-8')
    return [float(re.search(r'setpoint\(unit="K"\)=([\d.]+)', pkg).group(1)), 0.5, 1.0]


# --- 08 --------------------------------------------------------------------------------------------------------------

def exact_heat(t):
    return 293.15 - 10 * math.exp(-t / 100)


@check('08', 1)
def _():
    return [1000 / 10, 100, 1 / 10]


@check('08', 2)
def _():
    first = 283.15 + 50 * 10 * 10 / 1000
    return [exact_heat(300), first, exact_heat(50), first - exact_heat(50)]


@check('08', 3)
def _():
    return [0.5]


@check('08', 4)
def _():
    w = math.sqrt(1 - 0.05 ** 2)
    return [0.1 / 2, w, 2 * math.pi / w, math.exp(-1), 1 / 0.05]


@check('08', 5)
def _():
    e1, e2 = basics.energy_balance_errors(0.01), basics.energy_balance_errors(0.002)
    r = e1['spring'] / e2['spring']
    err_ratio = basics.compare_spring_and_heat(0.01)['spring'] / basics.compare_spring_and_heat(0.002)['spring']
    return [e1['spring'], e2['spring'], r, math.log(r) / math.log(5), e2['heat'], err_ratio]


@check('08', 6)
def _():
    h = basics.compare_spring_and_heat(0.002)['heat']
    return [h, 0.02, 1e-3, fn.spring_energy_end(0.1), 0.5, 600 / 0.002, 500, 1e-6]


@check('08', 'adv')
def _():
    return [0.1, fn.spring_energy_end(0.05), fn.spring_energy_end(0.1), fn.spring_energy_end(0.2), 0.5, 2 * 1000 / 10, 1 - 250 * 10 / 1000]


@fact('08', 6)
def _():
    return fn.spring_energy_end(0.02) < 0.5 < fn.spring_energy_end(0.2) and abs(fn.spring_energy_end(0.1) - 0.5) < 0.05


# --- 09 --------------------------------------------------------------------------------------------------------------

def pipe_solution(d=0.05, dp=100000.0):
    """(流量, Re, f)。fig_pipe_flow の関数を、内径と圧力差を替えて呼ぶ（呼んだあと元に戻す）。"""
    old = pf.D, pf.AREA
    pf.D, pf.AREA = d, math.pi * d * d / 4
    try:
        m = pf.solve(dp)
        loss, re, _ = pf.pressure_drop(m)
        return m, re, pf.friction(re)
    finally:
        pf.D, pf.AREA = old


@check('09', 2)
def _():
    m, re, _ = pipe_solution()
    v = 14.62 / (pf.RHO * pf.AREA)
    return [pf.AREA, v, pf.RHO * v * pf.D / pf.MU, re, m]


@check('09', 3)
def _():
    m, re, f = pipe_solution()
    return [m, f, 100000, 14.6235, abs(14.6235 - m) / m * 100, 0.01]


@check('09', 4)
def _():
    m0 = pipe_solution()[0]
    m1, _, f1 = pipe_solution(0.04)
    return [(0.04 / 0.05) ** 2.5, m0 * (0.04 / 0.05) ** 2.5, f1, m1]


@check('09', 5)
def _():
    m0 = pipe_solution()[0]
    m, re, f = pipe_solution(dp=100.0)
    f0 = pipe_solution()[2]
    return [1000, 1000 ** -0.5, m0 * 1000 ** -0.5, re, f0, f, m, m / m0, 101325]


@check('09', 'adv')
def _():
    return [pipe_solution()[0]]


@fact('09', 5)
def _():
    m0 = pipe_solution()[0]
    m, _, _ = pipe_solution(dp=100.0)
    return m < m0 * 1000 ** -0.5          # f が上がるので、f 一定の見積もりより少ない


# --- 10 --------------------------------------------------------------------------------------------------------------

C10, G10, T0, QON, SET, BAND = 1e6, 100.0, 278.15, 3000.0, 293.15, 0.5
TAU10 = C10 / G10


def room(tout=T0, q=QON, end=86400.0):
    """帯の上下端の間で暖房が入り切りする室温の厳密解。(切替回数, オンの秒数, 室温が帯の上端に届かず止まったか)。"""
    t, temp, on, switches, on_s = 0.0, 290.15, True, 0, 0.0
    lo, hi = SET - BAND, SET + BAND
    while True:
        tss = tout + (q / G10 if on else 0.0)
        target = hi if on else lo
        if (on and tss <= hi) or (not on and tss >= lo):
            return switches, on_s + (end - t if on else 0.0), True
        dt = TAU10 * math.log((tss - temp) / (tss - target))
        if t + dt > end:
            return switches, on_s + (end - t if on else 0.0), False
        t, temp, on, switches, on_s = t + dt, target, not on, switches + 1, on_s + (dt if on else 0.0)


@check('10', 1)
def _():
    return [TAU10, T0 + QON / G10]


@check('10', 2)
def _():
    return [T0]


@check('10', 3)
def _():
    return [TAU10 * math.log((308.15 - 290.15) / (308.15 - 293.65)), TAU10, 308.15, 293.65]


@check('10', 4)
def _():
    sw, on_s, _ = room()
    return [TAU10 * math.log(15.5 / 14.5), sw, on_s * QON / 3.6e6, TAU10, 15.5, 86400]


@check('10', 5)
def _():
    return [1e6, 1000 * 1e3, 3 * 1e3, 1000 / 100, 3 / 100]


@check('10', 'adv')
def _():
    return [268.15, (293.650 - 268.15) * 100, 268.15 + QON / G10, (292.650 - 268.15) * 100, 293.650, 292.650]


@fact('10', 'adv')
def _():
    # 2550 W ちょうどでは上端に届かず、2551 W なら届いて暖房が切れる。2450〜2550 W は帯に入るが切れない。2450 W 以下は帯に入らない
    stuck = {q: room(268.15, q)[2] for q in (2450, 2500, 2550, 2551, 3000)}
    return stuck == {2450: True, 2500: True, 2550: True, 2551: False, 3000: False}


# --- 11 --------------------------------------------------------------------------------------------------------------

CP, CP_SIZING, M_HOUSE = 4184.0, 4200.0, 700 / 10 / 4200
PIPE_MASS = pf.RHO * pf.AREA * 10.0
M_POINT = pipe_solution()[0]


def mixed(n, t=1.0):
    x = n * t
    return 1 - math.exp(-x) * sum(x ** k / math.factorial(k) for k in range(n))


def gamma_median(n):
    lo, hi = 0.0, 3.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if mixed(n, mid) < 0.5 else (lo, mid)
    return lo


@check('11', 1)
def _():
    return [14.62 * CP / 1e3, 14.62 * CP * 10 / 1e3, M_POINT * CP * 10 / 1e3, M_POINT]


@check('11', 2)
def _():
    return [M_HOUSE, M_HOUSE * CP * 10, 700 / (M_HOUSE * CP), (CP_SIZING - CP) / CP_SIZING * 100]


@check('11', 3)
def _():
    return [pf.AREA, PIPE_MASS, PIPE_MASS / 14.62, PIPE_MASS / 1, PIPE_MASS / 0.1, PIPE_MASS / 0.01667, PIPE_MASS / 0.01667 / 60]


@check('11', 4)
def _():
    tau = PIPE_MASS / 14.62
    return [mixed(1), tau * math.log(10), mixed(5)]


@check('11', 6)
def _():
    heater, rad = 5.17e7 / 86400, 5.10e7 / 86400
    return [heater, rad, heater / 700, abs(heater / 700 - 0.85) * 100, 700 * 0.85, 1.403e7 / 5e7]


@check('11', 'adv')
def _():
    return [mixed(20), gamma_median(1), gamma_median(5), gamma_median(20), 0.5]


@fact('11', 'adv')
def _():
    # 中央値は平均 1 より小さく、n が増えるほど 1 に近い。左右対称なら（一様分布 [0, 2] でも）t = 平均 での割合は 0.5
    med = [gamma_median(n) for n in (1, 5, 20)]
    return med == sorted(med) and med[-1] < 1 and abs(1.0 / 2.0 - 0.5) < 1e-12


# --- 12 --------------------------------------------------------------------------------------------------------------

@check('12', 3)
def _():
    q84, q00 = 14.62 * 4184 * 10 / 1e3, 14.62 * 4200 * 10 / 1e3
    return [q84, q00, (q00 - q84) / q84 * 100, 0.1, 1]


@check('12', 4)
def _():
    gap = mixed(1) - mixed(5)
    return [mixed(1), mixed(5), 0.632 - 0.560, gap * 10, 0.05, 0.1]      # 差は本文の丸めた 0.632 と 0.560 の引き算（正確には 0.0726）


@check('12', 6)
def _():
    return [0.38, 0.632 - 0.560]


# --- 検査 ------------------------------------------------------------------------------------------------------------

def load(ch):
    return parse(ch)


def unmatched(ch, key):
    intro, problems, hint, answers, adv_q = load(ch)
    given = given_tokens(ch, key, intro, problems, hint, adv_q)
    ans = clean(answers[key])
    values = CHECKS[(ch, key)]() if (ch, key) in CHECKS else []
    got = [t for t in tokens(ans) if significant(t) and t.lstrip('-') not in given]
    bad = sorted({t for t in got if not any(matches(t, v) for v in values)})
    unused = [v for v in values if not any(matches(t, v) for t in tokens(ans))]
    return bad, unused, len(set(got))


ALL_KEYS = [(ch, k) for ch in FILES for k in list(range(1, 8)) + ['adv']]


class ChapterExercisesA(unittest.TestCase):
    def test_every_exercise_file_parses(self):
        for ch in FILES:
            intro, problems, hint, answers, adv_q = load(ch)
            self.assertTrue(len(problems) >= 4, ch)
            self.assertEqual(set(problems), {k for k in answers if k != 'adv'}, f'{ch}: 問題と解答の番号が合わない')
            self.assertTrue(answers['adv'].strip(), f'{ch}: 発展問題の解答が無い')

    def test_answer_numbers_are_recomputed(self):
        verified = 0
        for ch in FILES:
            answers = load(ch)[3]
            for key in answers:
                bad, unused, n = unmatched(ch, key)
                self.assertEqual(bad, [], f'{ch} 問{key}: 解答の数字に対応する計算が無い（CHECKS に足すか、問題文に書いて与える）')
                self.assertEqual(unused, [], f'{ch} 問{key}: 計算した値が解答に書かれていない')
                verified += n
        self.assertGreater(verified, 150)

    def test_facts_behind_the_reasons(self):
        for key, fn_ in FACTS.items():
            self.assertTrue(fn_(), key)

    def test_checks_and_facts_belong_to_a_problem(self):
        for ch, key in list(CHECKS) + list(FACTS):
            self.assertIn(key, load(ch)[3], (ch, key))


if __name__ == '__main__':
    if '--dump' in sys.argv:
        for ch in FILES:
            for key in load(ch)[3]:
                bad, unused, n = unmatched(ch, key)
                if bad or unused:
                    print(ch, key, 'unmatched:', bad, 'unused values:', [float(f'{v:.5g}') for v in unused])
    else:
        unittest.main()
