#!/usr/bin/env python3
"""手元の omc で Documentation 注釈の例を動かし、記録を data/language-annot/ に書く（S273、language L3-4）。

使い方（リポジトリ直下）: python3 src/Modelica/language-experiments/annot/refresh_language_annot_doc.py
- omc を呼ぶのは omc_run の run_language_model（実行）と query_language_model（API の呼び出し）だけ。呼ぶ前に idle CPU 40 %・利用可能メモリ 2000 MB・omc が動いていないことを待つ（最大 15 回）
- 書くのは doc_runs.csv（実行の結果。AnnotPlain との差）・doc.csv（API が返した info・revisions と、.mo に書いた文字列との一致、タグの数）・doc_api.json（API の戻りの文面）・
  doc_diag.json（壊した例の診断）・doc_provenance.json。試験は書いた記録を読むだけで、omc を呼ばない
- 戻りの文字列は writeFile で書いたファイルから読む（omc の印字の escape に依らない）。印字した形は doc_api.json に残す
"""
import csv
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'src/Python/language'))
sys.path.insert(0, str(ROOT / 'src/Modelica/language-experiments/arrays'))
sys.path.insert(0, str(HERE))
import annot as A  # noqa: E402
import omc_run as O  # noqa: E402
import refresh_language_arrays as R  # noqa: E402
import refresh_language_annot as RA  # noqa: E402

OUT = ROOT / 'data/language-annot'
SHARE = 'annot'
RUNS = ('AnnotPlain', 'DocRoom', 'DocPkg.Room', 'BrokenDoc')
MSL_USERS_GUIDE = 'Modelica' + '.UsersGuide'          # .mo には書かない（07 章の見張り）。Python の記録の取り出しだけ


def g(x):
    return f'{x:.9g}'


def write_csv(name, columns, rows):
    with (OUT / name).open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(columns)
        w.writerows(rows)


def run(model):
    R.guard(model)
    return O.run_language_model(SHARE, model, stop_time=A.STOP, tolerance=A.TOLERANCE, intervals=int(A.STOP / A.INTERVAL), method='dassl')


def query(first, cls, extra=()):
    R.guard(cls)
    return O.query_language_model(SHARE, first, A.doc_statements(cls, extra), files=A.DOC_FILES)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    runs = {m: run(m) for m in RUNS}
    base = runs['AnnotPlain']['result']
    rows = []
    for m in RUNS:
        r = runs[m]
        res = r['result']
        c = r['check']
        rows.append([m, c['equations'] if c['equations'] is not None else '', c['variables'] if c['variables'] is not None else '', r['ok'], res is not None,
                     ' '.join(res) if res else '', g(A.room_error(res)) if res else '', g(A.max_difference(base, res)) if res and m != 'AnnotPlain' else '',
                     g(A.max_difference(base, res, 'Qloss')) if res and m != 'AnnotPlain' else ''])
    write_csv('doc_runs.csv', ['model', 'equations', 'variables', 'ok', 'has_result', 'columns', 'max_T_error_all_rows', 'max_T_difference_vs_AnnotPlain', 'max_Qloss_difference_vs_AnnotPlain'], rows)

    sources = {**A.documentation_sources('DocRoom'), **A.documentation_sources('DocPkg')}
    doc_rows, api = [], {}
    for first, cls in A.DOC_CLASSES:
        flat = ['flat := instantiateModel(' + cls + ')'] if cls in ('DocRoom', 'DocPkg.Room', 'AnnotPlain') else []
        q = query(first, cls, [*flat, f'list({cls})'])
        files = q['files']
        info, rev, hdr = files['info.html'] or '', files['rev.html'] or '', files['hdr.html'] or ''
        src = sources.get(cls, {'info': '', 'revisions': ''})
        counts = A.html_counts(info)
        doc_rows.append([cls, len(src['info']), len(info), info == src['info'], len(src['revisions']), len(rev), rev == src['revisions'], len(hdr),
                         counts['h4'], counts['p'], counts['ul'], counts['li'], counts['a'], info.count('"'), q['outputs'][4].strip().strip('"'),
                         ' '.join(re.findall(r'"(\w+)"', q['outputs'][5]))])
        api[cls] = {'omc': q['omc'], 'printed_documentation': q['outputs'][0], 'class_comment': q['outputs'][4], 'modifier_names': q['outputs'][5],
                    'list_has_documentation': bool(re.search(r'Documentation\s*\(', q['outputs'][-1])), 'list_has_documentation_class': 'DocumentationClass = true' in q['outputs'][-1],
                    'flat_has_documentation': bool(re.search(r'Documentation\s*\(', q['outputs'][6])) if flat else None, 'load_error': q['load_error']}
    write_csv('doc.csv', ['class', 'source_info_chars', 'api_info_chars', 'info_equal', 'source_revisions_chars', 'api_revisions_chars', 'revisions_equal', 'header_chars',
                          'h4', 'p', 'ul', 'li', 'a', 'quotes_in_info', 'class_comment', 'modifier_names'], doc_rows)

    # MSL の UsersGuide: 読むだけ。入れ子の順と info の大きさ
    R.guard('MSL UsersGuide')
    msl = O.query_language_model(SHARE, 'DocRoom', [f'loadModel(Modelica, {{"{O.MSL}"}})', f'doc := getDocumentationAnnotation({MSL_USERS_GUIDE})', 'writeFile("info.html", doc[1])',
                                                       f'getClassNames({MSL_USERS_GUIDE})'], files=('info.html',))
    info = msl['files']['info.html'] or ''
    api['MSL UsersGuide'] = {'omc': msl['omc'], 'class_names': msl['outputs'][3], 'info_chars': len(info), 'info_has_html_tag': info.lstrip().startswith('<html>'),
                             'counts': A.html_counts(info)}
    (OUT / 'doc_api.json').write_text(json.dumps(api, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

    broken = runs['BrokenDoc']
    (OUT / 'doc_diag.json').write_text(json.dumps({'BrokenDoc': {'omc': broken['omc'], 'ok': broken['ok'], 'produced_result': broken['result'] is not None,
                                                                  'diag': RA.clean(broken['diag']), 'stages': {k: RA.clean(v) for k, v in broken['stages'].items()}}}, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (OUT / 'doc_provenance.json').write_text(json.dumps({
        'omc': runs['AnnotPlain']['omc'], 'msl': O.MSL, 'date': datetime.date.today().isoformat(),
        'command': 'python3 src/Modelica/language-experiments/annot/refresh_language_annot_doc.py',
        'models': 'src/Modelica/language-experiments/annot/{DocRoom,DocPkg,BrokenDoc}.mo',
        'api': 'getDocumentationAnnotation, getClassComment, getAnnotationNamedModifiers, instantiateModel, list (omc_run.query_language_model); the strings are read from files written by writeFile',
        'not_run_with': 'omc 1.27.2 (the version the book and CI pin). The API results are recorded only, not required, until a CI run shows them',
    }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print('written', OUT)


if __name__ == '__main__':
    main()
