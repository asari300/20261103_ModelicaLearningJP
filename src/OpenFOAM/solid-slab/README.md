# Foundation 12 単一固体スラブ（未実行）

`solid` solver moduleで1 m×1 m×1 mのアルミニウム相当単一領域を扱う。20×1×1格子、T初期300 K、x=0は310 K、x=1は300 K、他の4面は断熱。k=200 W/(m K)、密度2700 kg/m³、比熱900 J/(kg K)。定常の解析温度はT(x)=310−10x K、+x向きの流量はQ=k A ΔT/L=2000 W（A=1 m²）。100秒では必ずしも定常ではない。

Foundation 12を別途用意・環境設定した後、このディレクトリで `blockMesh`、`foamRun` を順に実行する。ツールはこの環境に無く、正しい完走やcase互換性は未確認。格子と時間刻みを変えて検証する前にモデルの妥当性を断言しない。試験前に別ディレクトリにコピーし結果を分離する。

境界データはこのケース単体では固定。`src/Python/openfoam/` の `field_adapter.py` と `run_field.py` はcold壁を外部0D熱容量へ交換するための実装であるが、Foundation 12実行とface orderingは未検証。別コピーへの実行手順と符号・制限は[専用検証記録](../../../doc/reports/openfoam-field-validation.md)。`coupling.py`は2つの集中熱容量の別物である。

Foundation公式 `heatedDuct` の物性・スキーム・ソルバ設定を変更して使用。元の著作権およびGPL-3.0-or-laterに関する原文は [OPENFOAM-COPYING](OPENFOAM-COPYING)、詳細は [検証記録](../../../doc/reports/controls-cfd-validation.md) を参照。
