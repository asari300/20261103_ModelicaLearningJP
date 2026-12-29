"""Library conventions and OMEdit (language L3-5 and L3-7, S282): what is counted in the standard library, and what this book's own library keeps of it.

Standard library only; omc and OMEdit are not run.  Two kinds of record under data/language-tools/:
- msl_counts.csv, conversion.csv, msl_lines.csv: counted by `refresh()` in a local copy of Modelica 4.1.0 (the OpenModelica library folder `Modelica 4.1.0+maint.om`).
  Tests do not read the library (CI has no copy); they check the page against these records.  `msl_lines.csv` keeps the line number and the text that must be on it.
- own_library.csv: computed from this repository's own files (`own_rows()`), so tests recompute it.
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / 'data/language-tools'
PKG = ROOT / 'src/Modelica/ModelicaLearningJP'
PLANT = ROOT / 'src/Modelica/ThermalPlant/ThermalPlant.mo'
MSL_FOLDER = 'Modelica 4.1.0+maint.om'
CONVERSION = 'Resources/Scripts/Conversion/ConvertModelica_from_3.2.3_to_4.0.0.mos'

# file (under the library folder), line, text that must be on that line.  Checked by refresh(); the page cites these as path:line of the local copy.
ANCHORS = [
    ('naming_class_upper', 'UsersGuide/Conventions.mo', 884, 'Class names'),
    ('naming_function_lower', 'UsersGuide/Conventions.mo', 885, 'exception of functions'),
    ('naming_instance_lower', 'UsersGuide/Conventions.mo', 887, 'Instance names'),
    ('naming_constant_upper', 'UsersGuide/Conventions.mo', 893, 'Constant names'),
    ('naming_connector_pair', 'UsersGuide/Conventions.mo', 898, 'two <strong>connectors'),
    ('naming_connector_suffix', 'UsersGuide/Conventions.mo', 899, '_a</code>, <code>'),
    ('format_comment_capital', 'UsersGuide/Conventions.mo', 746, 'start with a capital letter'),
    ('format_indent', 'UsersGuide/Conventions.mo', 833, 'steps of two spaces'),
    ('format_blank_line', 'UsersGuide/Conventions.mo', 843, 'separated by an empty line'),
    ('defaults_start', 'UsersGuide/Conventions.mo', 1130, 'start = 1e5'),
    ('defaults_warning', 'UsersGuide/Conventions.mo', 1144, 'trigger a warning message'),
    ('msl_version', 'package.mo', 7, 'version="4.1.0"'),
    ('msl_version_date', 'package.mo', 8, 'versionDate="2025-05-23"'),
    ('msl_uses', 'package.mo', 11, 'uses(Complex'),
    ('msl_conversion', 'package.mo', 12, 'conversion('),
    ('msl_none_from', 'package.mo', 13, 'noneFromVersion="4.0.0"'),
    ('msl_from_script', 'package.mo', 14, 'from(version='),
    ('connectors_interfaces', 'UsersGuide/Connectors.mo', 30, 'Analog.Interfaces'),
    ('notes_semver', 'UsersGuide/ReleaseNotes.mo', 15, 'semantic versioning'),
    ('notes_major_minor_bugfix', 'UsersGuide/ReleaseNotes.mo', 18, 'MAJOR.MINOR.BUGFIX'),
    ('notes_no_new_name', 'UsersGuide/ReleaseNotes.mo', 117, 'Introducing a new name in the public'),
    ('notes_410_compatible', 'UsersGuide/ReleaseNotes.mo', 133, 'backward compatible to version 4.0.0'),
    ('notes_410_changes', 'UsersGuide/ReleaseNotes.mo', 138, '18 potentially non-backwards-compatible'),
    ('notes_400_structure', 'UsersGuide/ReleaseNotes.mo', 612, 'package structuring'),
    ('notes_400_not_compatible', 'UsersGuide/ReleaseNotes.mo', 600, 'not</strong> backward compatible'),
    ('script_parameter_defaults', CONVERSION, 4, 'ParameterDefaults'),
    ('script_combitable', CONVERSION, 30, 'CombiTable1D'),
    ('script_clock', CONVERSION, 56, 'Sources.Clock'),
    ('script_modifier_pin', CONVERSION, 263, 'LeakageWithCoefficient'),
    ('script_modifier_value', CONVERSION, 265, 'c_usefulFlux=0.7'),
    ('script_basecl', CONVERSION, 273, 'BaseClasses.TwoPort'),
    ('script_message', CONVERSION, 344, 'convertMessage'),
    ('script_siunits', CONVERSION, 1890, 'Modelica.SIunits'),
    ('script_element', CONVERSION, 1950, '"R", "R_s"'),
]
NAMED_PACKAGES = ('Interfaces', 'Examples', 'BaseClasses', 'UsersGuide', 'Types', 'Icons', 'Sources', 'Sensors', 'Components', 'Utilities')
CLASS = re.compile(r'^\s*(?:encapsulated\s+)?(?:partial\s+)?(?:(?:pure|impure)\s+)?(?:(?:operator|expandable)\s+)?(function|model|block|connector|record|type|package|class)\s+(\w+)', re.M)


def read_rows(name):
    with (DATA / name).open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def value(name, key):
    """A number from msl_counts.csv or conversion.csv."""
    return int({r['key']: r['value'] for r in read_rows(name)}[key])


# --- counting in the standard library (refresh only) -----------------------------------------------------------------------------------

def msl_counts(msl):
    orders = sorted(msl.rglob('package.order'))
    package_dirs = sorted(p.parent for p in msl.rglob('package.mo'))
    listed = guide_lists = guide_first = 0
    for o in orders:
        names = [l.strip() for l in o.read_text(encoding='utf-8').splitlines() if l.strip()]
        children = {p.name for p in o.parent.iterdir() if p.is_dir() and (p / 'package.mo').exists()} | {p.stem for p in o.parent.glob('*.mo') if p.name != 'package.mo'}
        listed += children <= set(names)
        if 'UsersGuide' in names:
            guide_lists += 1
            guide_first += names[0] == 'UsersGuide'
    kinds = {}
    for p in msl.rglob('*.mo'):
        if p.name != 'package.mo':
            kind, name = CLASS.search(p.read_text(encoding='utf-8', errors='replace')).groups()
            assert name == p.stem, p
            key = ('function' if kind == 'function' else 'other', name[0].isupper())
            kinds[key] = kinds.get(key, 0) + 1
            if kind == 'type' and name[0].islower():
                kinds['lower_type'] = kinds.get('lower_type', 0) + 1
    out = [('order_files', len(orders), 'package.order の数'),
           ('package_mo_dirs', len(package_dirs), 'package.mo を持つフォルダの数'),
           ('order_dirs_equal', int({o.parent for o in orders} == set(package_dirs)), '1 なら、2 つの集合が同じ'),
           ('order_lists_all_children', listed, 'package.order が、そのフォルダの全部の子（フォルダと .mo）を載せている数'),
           ('mo_files', len(list(msl.rglob('*.mo'))), '全部の .mo'),
           ('guide_lists', guide_lists, 'package.order に UsersGuide が載っている数'),
           ('guide_first', guide_first, 'そのうち、先頭の行が UsersGuide の数'),
           ('function_files', kinds[('function', False)] + kinds[('function', True)], '最初のクラスが function の個別ファイル'),
           ('function_lower', kinds[('function', False)], 'そのうち小文字始まり'),
           ('other_files', kinds[('other', False)] + kinds[('other', True)], 'function 以外の個別ファイル'),
           ('other_upper', kinds[('other', True)], 'そのうち大文字始まり'),
           ('other_lower_type', kinds['lower_type'], '小文字始まりの function 以外は、type がいくつか')]
    for name in NAMED_PACKAGES:
        out.append((f'dir_{name}', sum(1 for d in package_dirs if d.name == name), f'{name} という名前のパッケージのフォルダ'))
    return out


def conversion_counts(msl):
    text = (msl / CONVERSION).read_text(encoding='utf-8')
    calls = {f: len(re.findall(rf'^{f}\(', text, re.M)) for f in ('convertClass', 'convertElement', 'convertModifiers', 'convertMessage')}
    pkg = (msl / 'package.mo').read_text(encoding='utf-8')
    versions = re.search(r'from\(version=\{([^}]*)\}', pkg).group(1).split(',')
    return [('script_lines', len(text.splitlines()), '変換スクリプトの行数'),
            *((k, v, f'行頭の {k}( の数') for k, v in calls.items()),
            ('calls_total', sum(calls.values()), '4 つの合計'),
            ('from_versions', len(versions), 'package.mo の conversion(from(version={...})) に並ぶ版の数'),
            ('none_from_versions', len(re.findall(r'noneFromVersion=', pkg)), 'noneFromVersion の数')]


def check_anchors(msl):
    bad = []
    for key, rel, line, expect in ANCHORS:
        lines = (msl / rel).read_text(encoding='utf-8').splitlines()
        if expect not in lines[line - 1]:
            bad.append((key, rel, line, expect))
    return bad


# --- this repository's own library ---------------------------------------------------------------------------------------------------

def own_rows():
    """[(id, convention, ours, status)]. status is 守る / 守らない / 該当せず. Computed from the files, never typed."""
    pkg = (PKG / 'package.mo').read_text(encoding='utf-8')
    plant = PLANT.read_text(encoding='utf-8')
    order = [l.strip() for l in (PKG / 'package.order').read_text(encoding='utf-8').splitlines() if l.strip()]
    classes = re.findall(r'^  model (\w+)', pkg, re.M)
    lines = pkg.splitlines()
    described = 0
    for i, l in enumerate(lines):
        m = re.match(r'^  model (\w+)(.*)$', l)
        if m and ((m.group(2).strip().startswith('"')) or (i + 1 < len(lines) and lines[i + 1].strip().startswith('"'))):
            described += 1
    ends = [i for i, l in enumerate(lines) if re.match(r'^  end \w+;$', l)]
    gaps = [lines[i + 1] == '' for i in ends[:-1]]
    params = re.findall(r'^\s*parameter\s+\w+\s+\w+(?:\([^)]*\))?\s*(=)?', pkg + '\n' + plant, re.M)
    plant_notes = re.findall(r'"([^"]+)"', re.sub(r'\([^)]*\)', '', plant))      # the description strings (the strings in modifier lists are cut first)
    top = [re.sub(r'uses\(Modelica\(version="[^"]*"\)\)', '', t) for t in (pkg, plant)]
    has_version = [bool(re.search(r'\bversion(Date)?\s*=', t)) for t in top]
    ok, ng, na = '守る', '守らない', '該当せず'
    voltage = re.search(r'^\s*parameter Real V\(unit="V"\)', pkg, re.M) is not None
    return [
        ('order_file', 'package.order を置く（仕様 13.4.1）', 'ModelicaLearningJP に有る。ThermalPlant は 1 ファイル 1 クラスで要らない', ok if (PKG / 'package.order').is_file() else ng),
        ('order_matches', 'package.order の行は package.mo のクラスと同じ順（13.4.1）', f'{len(order)} 行と {len(classes)} クラス、順序は同じ', ok if order == classes else ng),
        ('single_file', '1 ファイルは 1 クラスで、名前はファイル名（13.4.2）', 'ThermalPlant.mo は ThermalPlant 1 つ', ok if re.findall(r'^model (\w+)', plant, re.M) == ['ThermalPlant'] else ng),
        ('class_upper', 'クラス名は大文字始まり（Conventions.mo:884）', f'{len(classes) + 1} 個のうち {sum(c[0].isupper() for c in classes) + 1} 個', ok if all(c[0].isupper() for c in classes) else ng),
        ('symbol_v', '記号の表: V は体積、v は電圧', 'RC の V が電圧', ng if voltage else ok),
        ('version', '`version` と `versionDate`（仕様 18.8.4）', f'{sum(has_version)} / 2 個のトップクラスが持つ', ok if all(has_version) else ng),
        ('uses', '`uses`（仕様 18.8.2）', 'ModelicaLearningJP が Modelica 4.1.0 を宣言。ThermalPlant は MSL を使わない', ok if 'uses(Modelica(version="4.1.0"))' in pkg else ng),
        ('conversion', '`conversion`（仕様 18.8.2）', '公開した旧い版が無い', na if 'conversion' not in pkg + plant else ok),
        ('guide_examples', '`UsersGuide`・`Examples` のパッケージ', '無い。8 つのモデルが 1 つの package.mo に並ぶ', ng if 'package UsersGuide' not in pkg and 'package Examples' not in pkg else ok),
        ('descriptions', 'クラスの説明の文字列', f'package.mo のモデル {described} / {len(classes)}。ThermalPlant は 0 / 1', ng if described < len(classes) else ok),
        ('defaults', 'パラメータは `start` だけにして、既定値を持たせない（ParameterDefaults）', f'{len(params)} 個のうち {sum(bool(p) for p in params)} 個が宣言式（`= 値`）で既定値を持つ', ng if all(params) else ok),
        ('blank_lines', 'クラスの定義の間は空行（Conventions.mo:843）', f'{len(gaps)} 個の継ぎ目のうち {sum(gaps)} 個', ok if all(gaps) else ng),
        ('capital_comment', '説明の文字列は大文字で始める（Conventions.mo:746）', f'ThermalPlant の説明 {len(plant_notes)} 個のうち、小文字始まり {sum(n[0].islower() for n in plant_notes)} 個', ok if not any(n[0].islower() for n in plant_notes) else ng),
        ('diagram', '図の注記（`Placement`・接続の `Line`。仕様 18.6.2・18.6.4）', f'`connect` {len(re.findall(r"connect[(]", pkg))} 個、`Placement` {pkg.count("Placement")} 個、`Line` {pkg.count("Line(")} 個', na),
    ]


# --- small demonstrations (the notebook; no omc) -----------------------------------------------------------------------------------

# the capitalised symbols of the variable-name table (Conventions.mo, Naming): an instance name may begin with these
TABLE_SYMBOLS = {'A', 'C', 'E', 'G', 'H', 'HFlow', 'J', 'L', 'M', 'P', 'Q', 'Qflow', 'R', 'T', 'U', 'V', 'X', 'Z'}
FIRST_LETTER = {'クラス': 'upper', '関数': 'lower', 'コンポーネント・変数': 'lower', 'constant': 'upper'}      # Conventions.mo:884-893


def name_verdict(kind, name):
    """How a name stands against the first-letter rule of Conventions.mo (884-893).  Returns (ok, reason)."""
    want = FIRST_LETTER[kind]
    if name[0].isupper() == (want == 'upper'):
        return True, '約束どおり'
    if kind == 'コンポーネント・変数' and name in TABLE_SYMBOLS:
        return True, '表の記号なので、大文字始まりが許される'
    return False, ('大文字' if want == 'upper' else '小文字') + 'で始めるのが約束（変数名の例外は慣用しだいで、表に無い記号は例外と言えない）'


def order_verdict(order, classes):
    """What the specification says about a package.order against the classes of the package (13.4.1)."""
    missing, extra = set(classes) - set(order), set(order) - set(classes)
    if missing or extra:
        return '載せ方が合わない（順序は道具ごと。警告が出てよい）'
    return '同じ順（定まる）' if list(order) == list(classes) else '集合は同じで順序が違う（定まるが、package.mo の相対順と違う）'


def apply_rule(kind, text, *args):
    """A one-rule rewrite in the spirit of the conversion functions (18.8.2.1).  Not an omc conversion: strings only.

    convertClass(old, new); convertElement(cls, old, new) renames a modifier of components of cls;
    convertModifiers(cls, 'name=value') adds it to every component of cls that does not set it (an existing modifier wins).
    """
    if kind == 'convertClass':
        old, new = args
        return re.sub(rf'(?<![\w.]){re.escape(old)}(?![\w])', new, text)
    if kind == 'convertElement':
        cls, old, new = args
        return re.sub(rf'({re.escape(cls)}\s+\w+\s*\([^)]*?)\b{re.escape(old)}\b(\s*=)', rf'\g<1>{new}\2', text)
    if kind == 'convertModifiers':
        cls, mod = args
        name = mod.split('=')[0]

        def add(m):
            mods = m.group(3)
            if mods is not None and re.search(rf'\b{name}\s*=', mods):
                return m.group(0)
            return f'{m.group(1)} {m.group(2)}({mod if mods is None else mods + ", " + mod});'
        return re.sub(rf'({re.escape(cls)})\s+(\w+)\s*(?:\(([^)]*)\))?;', add, text)
    raise ValueError(kind)


def refresh(msl, out=DATA):
    """Write the records.  `msl` is the library folder (Modelica 4.1.0+maint.om)."""
    bad = check_anchors(msl)
    assert not bad, bad
    out.mkdir(parents=True, exist_ok=True)

    def write(name, header, rows):
        with (out / name).open('w', newline='', encoding='utf-8') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(header)
            w.writerows(rows)
    write('msl_counts.csv', ['key', 'value', 'note'], msl_counts(msl))
    write('conversion.csv', ['key', 'value', 'note'], conversion_counts(msl))
    write('msl_lines.csv', ['key', 'file', 'line', 'text'], ANCHORS)
    write('own_library.csv', ['id', 'convention', 'ours', 'status'], own_rows())
    (out / 'provenance.json').write_text(json.dumps({
        'library': MSL_FOLDER, 'date': '2026-12-29',
        'command': 'python3 src/Python/language/tools.py <the library folder>',
        'note': 'Counted in a local copy. msl_lines.csv holds the line and the text that was on it. The copy equals the v4.1.0 tag (diff, 2026-12-29) for UsersGuide/ReleaseNotes.mo and the conversion script, and (S273) for UsersGuide/Conventions.mo; package.mo differs in one line (revisionId, filled in by git archive). omedit_counts.csv is not written by refresh(): it was counted by hand in the OMEdit chapter of the OpenModelica Users Guide 1.27 fetched on 2026-12-29 (headings and list items). OMEdit and omc are not run.',
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


if __name__ == '__main__':
    import sys
    refresh(Path(sys.argv[1]) / MSL_FOLDER if len(sys.argv) > 1 and not sys.argv[1].endswith('.om') else Path(sys.argv[1]))
