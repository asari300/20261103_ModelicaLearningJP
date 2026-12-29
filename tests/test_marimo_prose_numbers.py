"""src/marimo/ のノートの文に直に書いた数字が、ページ・CSV・許可表のどれかに無ければ落とす（S183）。marimo を import しない。

背景: ノートの文（`mo.md` の文、表の見出し、ラベル、`# no-mo:` の行）は、ページを写して書いた。ページを直しても写しは古いまま残り、
S167（「4 時間」が 4.5 h）・S178（CVode の回数の説明）・S183（13 章の「0.01 %」がページでは 0.1 %）が、そうして見つかった。
f 文字列の `{...}` の中はその場の計算値なので見ない。文に直に書いた数字だけを、`ast` で文字列から取り出して照合する。

- 見る数字: 有効数字 3 桁以上、指数つき（1e-8）、単位・数え方つき（4 倍、3 s、20 ms、95 %、127 回）、版（1.27.2）。
- 照合先: (i) ノートが本文リンクで挙げたページ、(ii) ノートが挙げた `data/` の CSV、(iii) ALLOW の 1 行（数字 → 根拠の計算、または根拠のファイル）。
  単位つきは、ページに「同じ数 + 同じ種類の単位」があるか（時間は s・ms・min・h・秒・時間・日を、電力は W・kW を換算する）。
  CSV は単位を持たないので、有効数字 3 桁以上の数字だけに使う（小さな整数は、どの CSV にもあるので根拠にならない）。
- 範囲: 掘り下げ資料のノート 45 本と共有の部品 6 本は必須（`REQUIRED`）。章のノート 36 本は同じ照合を、章の本文・演習・CSV に対して回す。
- 理由・因果の文は機械では守れない。ページが消した古い言い方がノートに残っていないことは、STALE の表で見る（今日 S172・S178 が直したページの文）。
"""
import ast
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARIMO = ROOT / 'src/marimo'
NOTEBOOKS = sorted(MARIMO.glob('*.py'))
REQUIRED = [p for p in NOTEBOOKS if p.name.startswith(('dd_', '_dd_'))]

CJK = re.compile(r'[\u3040-\u30ff\u4e00-\u9fff]')
NUM = re.compile(r'(?<![A-Za-z_0-9.])(\d+(?:\.\d+)*(?:[eE][+-]?\d+)?)')
DATE = re.compile(r'\d{4}-\d{2}-\d{2}')
# 単位・数え方 → (種類, 換算の係数)。時間は秒、電力は W に直す
UNITS = {
    's': ('t', 1), '秒': ('t', 1), 'ms': ('t', 1e-3), 'min': ('t', 60), 'h': ('t', 3600), '時間': ('t', 3600), '日': ('t', 86400),
    'W': ('P', 1), 'kW': ('P', 1000), 'kWh': ('E', 1), 'K': ('K', 1), 'J': ('J', 1), 'm': ('m', 1), 'kg': ('kg', 1),
    '%': ('%', 1), '％': ('%', 1), '倍': ('倍', 1), '回': ('回', 1), '分の': ('分の', 1), '個': ('個', 1), '点': ('点', 1),
    '歩': ('歩', 1), '桁': ('桁', 1), '次': ('次', 1), 'ビット': ('bit', 1), 'MB': ('MB', 1), 'GB': ('GB', 1),
}
UNIT = re.compile(r'\s?(分の|ビット|時間|kWh|min|ms|kW|kg|MB|GB|倍|回|％|%|秒|日|歩|個|点|桁|次|s|h|K|W|J|m)(?![A-Za-z])(?!元|目)')
# 手元の実行時間の目安（「1.4 秒ほど」「（2〜3 秒）」）は、機械で変わる値でページにも無い。数字を見ない
RUNTIME = re.compile(r'(?:[（(]|約\s?)?[\d.]+(?:〜[\d.]+)?\s?秒(?:ほど|かかる|以上|[）)])')
POW10 = re.compile(r'(\d+(?:\.\d+)?)\s*[×x*]\s*10\s*(?:\^\s*\{?\s*([+-−]?\d+)\s*\}?|([⁻⁺]?[⁰¹²³⁴⁵⁶⁷⁸⁹]+))')
SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺', '0123456789-+')
PAGE_LINK = re.compile(r'(?:\.\./)*(book/[\w\-/]+\.md)')
CSV_REF = re.compile(r'(?<![\w.-])((?:[\w\-]+/)*[\w\-]+\.csv)')

# ノート → {数字 + 単位 → 根拠}。根拠は、数式（有効数字の桁で丸めて一致すればよい）か、'file:パス:針'（そのファイルに針の文字列がある）。
# どれも、ページにも CSV にも写せない数字（算術の導出、コードの定数、ページの数式の中の値）。1 行 1 数字。
ALLOW = {
    'ch09_pipe_flow.py': {
        '0.1%': '1e-3*100',  # ノートの STRICT の基準 `_rel <= 1e-3`
    },
    'ch14_rankine_balance.py': {
        '1.27.2': 'file:.github/workflows/ci.yml',  # CI の OpenModelica の版
        '1.9.0': 'file:src/Modelica/external/README.md',  # 手元で足した TILMedia ClaRa の版
    },
    'ch15_heat_pump_cop.py': {
        '1.27.2': 'file:.github/workflows/ci.yml',
    },
    'ch25_cosim_step.py': {
        '6回': 'file:src/marimo/ch25_cosim_step.py:loop_iterate(_rs, 1.0, 6)',  # 表の行数
    },
    # S245: 地の文の主張の監査（tests/test_marimo_dd_hvac_claims.py）で足した数字。根拠は監査の一覧 data/marimo-hvac-claims-2026-12/claims.csv の確かめ方の欄
    'dd_hvac_envelope.py': {
        '2.5%': 'file:data/marimo-hvac-claims-2026-12/claims.csv:室温は 5 K で 2.5 %',
    },
    'dd_hvac_hx.py': {
        '0.5倍': 'file:data/marimo-hvac-claims-2026-12/claims.csv:0.5〜0.61 倍',
        '0.6倍': 'file:data/marimo-hvac-claims-2026-12/claims.csv:0.5〜0.61 倍',
        '10000W': 'file:data/marimo-hvac-claims-2026-12/claims.csv:10000 W/K で最大 0.04 %',
        '0.04%': 'file:data/marimo-hvac-claims-2026-12/claims.csv:10000 W/K で最大 0.04 %',
        '1.6%': 'file:data/marimo-hvac-claims-2026-12/claims.csv:40000 W/K で最大 1.6 %',
    },
    'dd_hvac_vent.py': {
        '86%': 'file:data/marimo-hvac-claims-2026-12/claims.csv:0.13・0.21・0.43・0.86',
    },
    'dd_optimization_constrained.py': {
        '10倍': 'file:src/Python/optimization/kkt.py:mu=10.0',  # 拡大ラグランジュ法の既定の μ と、罰則法の μ の等比
    },
    'dd_optimization_events.py': {
        '8回': '8',  # N = 8 個の入力 → 前向きの実行は N 回
    },
    'dd_optimization_experiment_design.py': {
        '22%': '100/sqrt(2*10)',  # 1/√(2 × 組数) で 組数 = 10
    },
    'dd_optimization_feasible_integer.py': {
        '1.414': 'sqrt(2)',
        '10倍': '10',  # μ = 10〜1e5 の等比（ページの表）
        '30回': 'file:src/Python/optimization/constraints.py:max_rounds=30',
        '16777216': '2**24',  # 全探索の通り数（ページの表は 16,777,216）
    },
    'dd_optimization_identify.py': {
        '95%': 'file:src/Python/optimization/validate.py:95 %',  # 正規の 1.96 による区間
    },
    'dd_optimization_mpc.py': {
        '65536回': '2**16',
    },
    'dd_optimization_robust.py': {
        '158': '157+1',  # 試験の標本の種は SEED + 1（robust.py）
    },
    'dd_optimization_search.py': {
        '328': '129+199',  # 種 129 から 200 個
    },
    'dd_optimization_sensitivity.py': {
        '192回': 'file:book/deep-dive/optimization/l2-3-adjoint.md:| 1 | 192 | 192 | 192 |',
    },
    'dd_optimization_sweep.py': {
        '326': '127+199',  # 種 127 から 200 個
    },
    'dd_solver_dense_output.py': {
        '4分の': '2**2',  # h を半分にして 2 次の誤差
    },
    'dd_solver_stability.py': {
        '0.0029s': '2.9/1000',  # λ·dt = 2.9、λ = 1000
    },
    'dd_solver_step_control.py': {
        '0.2倍': 'file:book/deep-dive/solvers/l2-2-dormand-prince.md:max(0.2,',
        '1000倍': '1e-3/1e-6',  # ページの表の rtol 1e-3 と 1e-6
    },
    'dd_solver_stiff_methods.py': {
        '1.41倍': 'sqrt(2)',  # 倍々の半分の刻み
    },    # S275: analysis のノート（omc の呼び出しは 10 回。数は tests/test_language_analysis.py が数える）
    'dd_language_analysis.py': {
        '10回': 'file:tests/test_language_analysis.py:self.assertEqual(len(calls), 10)',
    },
    # S257: names のノート（時定数が 2 倍、許容が Tolerance の 1000 倍、名前の探索の 12 個）
    'dd_language_names.py': {
        '2倍': '1/0.5',  # 時定数 C / (k G) は k = 0.5 で 1 / 0.5 倍
        '1000倍': '1e-7/1e-10',  # 許容 1e-7 と Tolerance 1e-10（_dd_language.TOL と同じ）
        '12個': 'file:src/Python/language/names.py:NameLab.Examples.QualifiedBeatsUnqualified',  # LOOKUP の 12 個の表（個数は tests/test_language_names.py が数える）
    },
}

# ページが直して消した古い言い方（断片）→ 消えたページと、いつの直しか。どのノートにも無いこと。直すたびに、消えた文の断片をここへ足す。
STALE = {
    '再初期化の欠如で 68 回と 106 回だった': 'solvers/l3-6（106 回の原因は未確認）',
    '切って確かめてはいません': 'optimization/l2-2・l2-7（bound_relax_factor を 0 にして確かめた）',
    '16 刻みで戻る原因は切り分けていません': 'optimization/l1-9（先読みが 1 日の終わりを越える）',
    '分位点の精度への効きはこの教材では測っていません': 'optimization/l1-8（500 回で測った）',
    '分けて決まると考えられます（切り分けていません）': 'optimization/l2-10（感度の二乗和で再計算した）',
    '平らな領域に入ったためと考えられますが': 'optimization/l2-6（単体が立方体の外へ出た）',
    'どちらが連続の真の値に近いかは調べていません': 'optimization/l3-4（np=3）',
    '式は記憶による': 'solvers/l2-11（係数を Julia の実装と照合した）',
    '一覧に見つけていません': 'solvers/l2-11（1.27.2 の -gbm は実行で確かめた）',
    '微分が効くかは【未確認】': 'solvers/l3-7（fmi2DoStep が 1 階の微分で外挿する）',
    '勾配の丸め誤差が、スケールした 1e-6 より大きくなったためと考えられます': 'optimization/l1-12（直線探索が動けない）',
    'のスニペットは未実行': 'chapters/06（2026-12-23 に手元の omc 1.27.2 で実行した）',
    '仕様の注釈の章は読んでおらず': 'chapters/03（2026-12-23）',
    '`fixed` の既定は確かめておらず': 'chapters/03（2026-12-23）',
    '積分器を初期化し直していないためと推定': 'chapters/32（1.27.2 は入力の変化で CVODE を初期化し直さない）',
    '手元に Rumoca は無く': 'chapters/27（手元の実行は L3-4）',
    '指定して v12.1.0 と一致させた': 'chapters/11（要求は 4.0.0、読み込まれたのは 4.1.0）',
    'PID の出力が 99.02 W だから': 'chapters/36（条件つき積分が積分を止めるから）',
    # S184（ページ側の 2 回目のまとめ直し。ノートには写っていなかったが、ページが消した言い方の戻りを見張る）
    '`d` の差は 252 W': 'optimization/l2-13（窓 6 点の 24 点目の 30 通りの最大で 254 W）',
    '特異値 0.06 で割ると': 'optimization/l2-1（0.0613。σ は 0.1155）',
    'この `LPSolve` が受ける範囲': 'optimization/l3-10（L2-12 の緩和は凸な二次計画）',
    '世代ごとの置き換えは、即時の置き換えより、少し性能を落とします': 'optimization/l3-9（1 問・1 予算の結果。評価 60 回では順が入れ替わる）',
    '連続の値に近いのは np=3': 'optimization/l3-4（連続の真の値は解析で求めていない）',
    '`f` の桁に機械イプシロンを掛けて `h` で割った大きさ': 'optimization/l1-5（目的関数の丸めの揺れ 3e-15 を 2h で割る）',
    # S189（章の本文の直し。ノートに写っていた古い言い方の戻りを見張る）
    'ソルバ名と許容誤差は記録に無い': 'chapters/08（run 48304977822 のログに dassl・1e-6・500 区間）',
    ":.0f} s だけ（CI、run 42466555449）": 'chapters/16（記録のある t_run は 3 件。「だけ」は古い）',
    'は 12 s の 1 件だけで': 'chapters/16（記録のある t_run は 3 件）',
    '16 章の SimpleHouse の 12 s だけ': 'chapters/16（記録のある t_run は 3 件）',
    '手元ではコンパイルもしていない': 'chapters/23（手元の cargo でモック試験 7 件が通った）',
    'CI の記録は無い': 'chapters/23（fmi_shutdown.rs の 4 件は CI の rust ジョブ run 51244138043 で成功）',
    '倍で**見つからない**': 'chapters/33（1 % のずれの動きは雑音の 1.1 倍）',
    # S201（掘り下げ solvers L1 の本文の監査）
    '値が大きくなり、`rtol` の分だけ刻みが広が': 'solvers/l1-10（不安定のせいではなく、ティックの間の系の固有値が小さいから）',
}


def rd(path):
    return path.read_text(encoding='utf-8')


def sig_digits(tok):
    mant = re.split('[eE]', tok)[0]
    digits = mant.replace('.', '').lstrip('0')
    if '.' not in mant:
        digits = digits.rstrip('0')
    return max(len(digits), 1)


def is_docstring(node, parent):
    return (isinstance(parent, (ast.Module, ast.FunctionDef, ast.ClassDef)) and parent.body and parent.body[0] is node
            and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))


def prose_parts(tree):
    """(行, 文字列) の一覧。docstring と、f 文字列の `{...}` の中の式は除く（その場の計算値）。"""
    out = []

    def visit(node, parent):
        if is_docstring(node, parent):
            return
        if isinstance(node, ast.JoinedStr):
            for v in node.values:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    out.append((v.lineno, v.value))
                elif isinstance(v, ast.FormattedValue):
                    visit(v.value, node)
            return
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            out.append((node.lineno, node.value))
            return
        for child in ast.iter_child_nodes(node):
            visit(child, node)

    visit(tree, None)
    return out


def notebook_numbers(path):
    """[(行, 数字の文字列, 単位, 文脈)]。文に直に書いた数字のうち、見るもの。"""
    src = rd(path)
    texts = [(ln, t) for ln, t in prose_parts(ast.parse(src)) if CJK.search(t)]
    texts += [(i + 1, line) for i, line in enumerate(src.split('\n')) if line.lstrip().startswith('# no-mo:')]
    out = []
    for ln, text in texts:
        for i, line in enumerate(text.split('\n')):
            line = re.sub(r'(?<=\d),(?=\d{3})', '', line)
            blank = RUNTIME.sub(lambda m: ' ' * len(m.group()), DATE.sub(lambda m: ' ' * len(m.group()), line))
            for m in NUM.finditer(blank):
                tok = m.group(1)
                u = UNIT.match(blank[m.end():m.end() + 6])
                unit = u.group(1) if u else ''
                if tok.count('.') >= 2 or sig_digits(tok) >= 3 or re.search('[eE]', tok) or unit:
                    out.append((ln + i, tok, unit, line.strip()[:70]))
    return out


def doc_numbers(text):
    """(数の集合, {(種類, 換算した数)}, 版の文字列の集合)。ページ・CSV の本文から。"""
    text = re.sub(r'(?<=\d),(?=\d{3})', '', text)
    vals, pairs, raws = set(), set(), set()
    for m in POW10.finditer(text):
        e = (m.group(2) or m.group(3).translate(SUP)).replace('−', '-')
        vals.add(float(f'{m.group(1)}e{e}'))
    for m in NUM.finditer(text):
        tok = m.group(1)
        raws.add(tok)
        if tok.count('.') >= 2:
            continue
        v = float(tok)
        vals.add(v)
        u = UNIT.match(text[m.end():m.end() + 6])
        if u:
            kind, k = UNITS[u.group(1)]
            pairs.add((kind, v * k))
    return vals, pairs, raws


def rounds_to(v, n, pool):
    """pool の中に、有効数字 n 桁に丸めると v になる数があるか。"""
    return v in pool or any(float(f'{x:.{n}g}') == v for x in pool)


def referenced(path):
    """ノートの本文リンクのページと、挙げた CSV。共有の部品は、同じ系統のノートの全部。"""
    files = [path]
    if path.name.startswith('_dd_solver'):
        files += sorted(MARIMO.glob('dd_solver_*.py'))
    elif path.name.startswith('_dd_optimization'):
        files += sorted(MARIMO.glob('dd_optimization_*.py'))
    elif path.name.startswith('_dd_hvac'):
        files += sorted(MARIMO.glob('dd_hvac_*.py'))
    elif path.name.startswith('_dd_language'):
        files += sorted(MARIMO.glob('dd_language_*.py'))
    pages, csvs = set(), set()
    for f in files:
        s = rd(f)
        pages |= {ROOT / m for m in PAGE_LINK.findall(s) if (ROOT / m).is_file()}
        for ref in CSV_REF.findall(s):
            ref = ref[5:] if ref.startswith('data/') else ref
            if (ROOT / 'data' / ref).is_file():
                csvs.add(ROOT / 'data' / ref)
            elif '/' not in ref:
                csvs |= set((ROOT / 'data').glob(f'*/{ref}'))
    return pages, csvs


UNITS_KEY = {'％': '%'}
CODE_REF = re.compile(r'(src/[\w\-/]+\.py)')


def code_numbers(path):
    """ノートと共有の部品のコード、ノートが名を挙げた src/ の .py の、数の定数。既定の値を写した文（G = 100 W/K など）の根拠。"""
    files = {path}
    if not path.name.startswith('_'):
        shared = '_dd_solver' if path.name.startswith('dd_solver') else '_dd_hvac' if path.name.startswith('dd_hvac') else '_dd_language' if path.name.startswith('dd_language') else '_dd_optimization'
        files |= {p for p in MARIMO.glob('_dd_*.py') if p.name.startswith(shared)}
    for f in list(files):
        files |= {ROOT / m for m in CODE_REF.findall(rd(f)) if (ROOT / m).is_file()}
    out = set()
    for f in files:
        for node in ast.walk(ast.parse(rd(f))):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                out.add(float(node.value))
    return out


_cache = {}


def cached_numbers(p):
    if p not in _cache:
        _cache[p] = doc_numbers(p.read_text(encoding='utf-8', errors='replace'))
    return _cache[p]


def allowed(name, key):
    """ALLOW の 1 行（key = 数字 + 単位）が数字を支えているか。支えていれば None、無ければ 'no'、支えていない行は説明を返す。"""
    basis = ALLOW.get(name, {}).get(key)
    if basis is None:
        return 'no'
    tok = re.match(r'[\d.]+(?:[eE][+-]?\d+)?', key).group()
    if basis.startswith('file:'):
        path, _, needle = basis[5:].partition(':')
        return None if (needle or tok) in rd(ROOT / path) else f'{path} に {needle or tok} が無い'
    value = eval(basis, {'__builtins__': {}}, {'sqrt': math.sqrt, 'log10': math.log10, 'exp': math.exp, 'pi': math.pi})
    return None if float(f'{value:.{sig_digits(tok)}g}') == float(tok) else f'{basis} = {value:g} は {tok} と合わない'


def unsupported(path):
    """照合先のどこにも無い数字: [(行, 数字, 単位, 文脈)]。"""
    pages, csvs = referenced(path)
    pv, pp, praw = set(), set(), set()
    for p in pages:
        a, b, c = cached_numbers(p)
        pv |= a
        pp |= b
        praw |= c
    cv = set()
    for p in csvs:
        a, _, c = cached_numbers(p)
        cv |= a
        praw |= c
    code = code_numbers(path)
    out = []
    for ln, tok, unit, ctx in notebook_numbers(path):
        if allowed(path.name, tok + (UNITS_KEY.get(unit, unit))) is None:
            continue
        if tok.count('.') >= 2:
            ok = tok in praw
        else:
            v, n = float(tok), sig_digits(tok)
            exact = bool(re.search('[eE]', tok)) or n >= 3
            k = UNITS[unit][1] if unit else 1
            if unit:
                ok = rounds_to(v * k, n, {x for kd, x in pp if kd == UNITS[unit][0]}) or (n >= 3 and rounds_to(v, n, cv))
            else:
                ok = exact and (rounds_to(v, n, pv) or rounds_to(v, n, cv))
            # 比・回数・割合は、コードの定数と同じ数でも根拠にならない（0.01 % と R = 0.01 を取り違える）
            if unit not in ('%', '％', '倍', '回', '分の'):
                ok = ok or rounds_to(v, n, code) or rounds_to(v * k, n, code)
        if not ok:
            out.append((ln, tok, unit, ctx))
    return out


class ProseNumbers(unittest.TestCase):
    def test_the_notebooks_are_found(self):
        self.assertEqual(len([p for p in NOTEBOOKS if not p.name.startswith('_')]), 84)
        self.assertEqual(len([p for p in REQUIRED if not p.name.startswith('_')]), 48)
        self.assertEqual(len([p for p in REQUIRED if p.name.startswith('_')]), 6)

    def test_every_notebook_names_a_page(self):
        for path in NOTEBOOKS:
            if path.name.startswith('_'):
                continue
            with self.subTest(path.name):
                self.assertTrue(referenced(path)[0], '本文リンクのページが無い')

    def test_hard_written_numbers_are_in_the_page_or_csv_or_allow_table(self):
        for path in NOTEBOOKS:
            if path.name == '_common.py':
                continue
            with self.subTest(path.name):
                bad = unsupported(path)
                self.assertFalse(bad, '文に直に書いた数字が、ページにも CSV にも ALLOW にも無い:\n' + '\n'.join(
                    f'  {path.name}:{ln} {tok}{unit} 「{ctx}」' for ln, tok, unit, ctx in bad))

    def test_the_checker_catches_the_s183_discrepancy(self):
        """直す前の 13 章のノートの文（0.01 %。ページは 0.1 %）が落ち、直した文が通ること。"""
        import tempfile
        template = 'mo.md("[13](../../book/chapters/13-aixlib.md) 収支は流れた量の {} % 以内で閉じ")\n'
        with tempfile.TemporaryDirectory() as tmp:
            for number, bad in (('0.01', True), ('0.1', False)):
                path = Path(tmp) / 'ch13_x.py'
                path.write_text(template.format(number), encoding='utf-8')
                self.assertEqual(bool(unsupported(path)), bad, number)

    def test_allow_table_rows_are_still_supported(self):
        for name, rows in ALLOW.items():
            for key in rows:
                with self.subTest(f'{name} {key}'):
                    self.assertTrue((MARIMO / name).is_file(), name)
                    self.assertTrue(any(t + UNITS_KEY.get(u, u) == key for _, t, u, _ in notebook_numbers(MARIMO / name)), '文に無い数字の行は消す')
                    self.assertIsNone(allowed(name, key))

    def test_stale_phrases_are_gone(self):
        for phrase, gone_from in STALE.items():
            for path in NOTEBOOKS:
                with self.subTest(f'{path.name}: {phrase}（{gone_from}）'):
                    self.assertNotIn(phrase, rd(path))


if __name__ == '__main__':
    unittest.main()
