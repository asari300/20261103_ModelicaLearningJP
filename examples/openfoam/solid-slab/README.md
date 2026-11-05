# Foundation 12 単一固体スラブ（未実行）

`solid` solver moduleで1 m×1 m×1 mのアルミニウム相当単一領域を扱う。20×1×1格子、T初期300 K、x=0は310 K、x=1は300 K、他の4面は断熱。k=200 W/(m K)、密度2700 kg/m³、比熱900 J/(kg K)。定常の解析温度はT(x)=310−10x K、+x向きの流量はQ=k A ΔT/L=2000 W（A=1 m²）。100秒では必ずしも定常ではない。

Foundation 12を別途用意・環境設定した後、このディレクトリで `blockMesh`、`foamRun` を順に実行する。ツールはこの環境に無く、正しい完走やcase互換性は未確認。格子と時間刻みを変えて検証する前にモデルの妥当性を断言しない。試験前に別ディレクトリにコピーし結果を分離する。

境界データは本ケース内で固定であり外部連成していない。外部面流束の積分は隣の `boundary.py` が受け付けるが、実CFDの面出力の抽出・並び・面積・値の同期・温度境界の更新は別途実装と検証が必要。`coupling.py`は2つの集中熱容量の別物である。

Foundation公式 `heatedDuct` の物性・スキーム・ソルバ設定を変更して使用。元の著作権およびGPL-3.0-or-laterに関する原文は [OPENFOAM-COPYING](OPENFOAM-COPYING)、詳細は [検証記録](../../../reports/controls-cfd-validation.md) を参照。
