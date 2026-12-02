#!/usr/bin/env python3
"""package.mo が名前で引く Modelica Standard Library（MSL）のクラスを数える（S082、標準ライブラリのみ）。

使い方: python3 src/Modelica/msl_usage.py [package.mo]

数えるもの: model の本体にある `Modelica.…` で始まる名前（部品の宣言、`replaceable package` の媒体、`inner` の System）。
同じクラスを 2 回宣言すれば「使用」は 2、「異なるクラス」は 1。最上位のパッケージは名前の 2 つ目（`Modelica.Fluid` の Fluid）。
shortcut: 字面で拾うだけ。`extends` の先、`import`、コメントの名前は区別しない（package.mo の model には無い）。そういう model が増えたら作り直す。
"""
import re
import sys
from collections import Counter
from pathlib import Path

import model_counts as mc

NAME = re.compile(r'\bModelica(?:\.\w+)+')

# 配布元（modelica/ModelicaStandardLibrary）の Modelica/package.order、v4.0.0 と v4.1.0 で同じ 17 件（確認日 2026-12-02）
TOP_LEVEL = ('UsersGuide', 'Blocks', 'ComplexBlocks', 'Clocked', 'StateGraph', 'Electrical', 'Magnetic', 'Mechanics', 'Fluid',
             'Media', 'Thermal', 'Math', 'ComplexMath', 'Utilities', 'Constants', 'Icons', 'Units')


def uses(path=mc.PACKAGE):
    """{model: [使った MSL のクラスの完全な名前（順序どおり、重複あり）]}。MSL を使わない model は空のリスト。"""
    text = Path(path).read_text(encoding='utf-8')
    return {name: NAME.findall(re.sub(r'//[^\n]*', '', mc.strip_annotation(body))) for name, body in mc.models(text).items()}


def summary(path=mc.PACKAGE):
    """異なるクラス、使用の数、最上位のパッケージごとの異なるクラスの数、クラスを使う model。"""
    per_model = uses(path)
    classes = sorted({c for names in per_model.values() for c in names})
    return {
        'classes': classes,
        'uses': sum(len(names) for names in per_model.values()),
        'by_top': Counter(c.split('.')[1] for c in classes),
        'by_sub': Counter(c.rsplit('.', 1)[0] for c in classes),
        'models': {c: [m for m, names in per_model.items() if c in names] for c in classes},
    }


if __name__ == '__main__':
    s = summary(sys.argv[1] if len(sys.argv) > 1 else mc.PACKAGE)
    print(f"classes {len(s['classes'])} / uses {s['uses']}")
    print('by top-level package: ' + ', '.join(f'{k} {v}' for k, v in s['by_top'].most_common()))
    for c in s['classes']:
        print(f"{c} | {', '.join(s['models'][c])}")
