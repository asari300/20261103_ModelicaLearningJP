#!/usr/bin/env python3
"""Build deterministic catalog tables and search the source records."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'catalog' / 'libraries.json'


def value(x):
    if x is None:
        return '未確認'
    if isinstance(x, list):
        return ', '.join(map(str, x)) if x else 'なし（宣言）'
    return str(x).replace('|', '\\|').replace('\n', ' ')


def tables(records):
    a = ['# ライブラリ比較', '', '一次資料の調査地図であり網羅一覧でも動作保証でもない。未確認は未確認。確認日は各レコード参照。', '', '| 名前 | 分野 | 言語 | 用途 | ライセンス | 確認版 |', '|---|---|---|---|---|---|']
    b = ['# 互換性：宣言と実測を分ける', '', '表中の版はソースで確認した宣言であり、この環境での実行結果ではない。FMI出力は個別のツール・モデル・外部関数に依存する。', '', '| 名前 | MSL宣言 | ツール | 依存 | FMI根拠 |', '|---|---|---|---|---|']
    for r in records:
        a.append('| ' + ' | '.join(value(x) for x in [r['name'], r['category'], r['implementation_language'], r['purpose'], r['license'], r['version_checked']]) + ' |')
        b.append('| ' + ' | '.join(value(x) for x in [r['name'], r['msl_version'], r['supported_tools'], r['dependencies'], r['fmi_support_evidence']]) + ' |')
    return {'libraries.md': '\n'.join(a) + '\n', 'compatibility.md': '\n'.join(b) + '\n'}


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    build = sub.add_parser('build')
    build.add_argument('--check', action='store_true')
    search = sub.add_parser('search')
    search.add_argument('query')
    args = parser.parse_args()
    records = json.loads(DATA.read_text(encoding='utf-8'))
    if args.action == 'search':
        result = [r for r in records if args.query.casefold() in json.dumps(r, ensure_ascii=False).casefold()]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result else 1
    failed = False
    for name, content in tables(records).items():
        path = DATA.parent / name
        if args.check:
            if not path.exists() or path.read_text(encoding='utf-8') != content:
                print(f'out of date: {path}', file=sys.stderr)
                failed = True
        else:
            path.write_text(content, encoding='utf-8')
            print(path.relative_to(ROOT))
    return int(failed)


if __name__ == '__main__':
    sys.exit(main())
