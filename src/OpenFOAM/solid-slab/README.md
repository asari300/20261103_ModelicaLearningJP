# Foundation 12 単一固体スラブ（CI で実行、2026-11-08）

`solid` solver moduleで1 m×1 m×1 mのアルミニウム相当単一領域を扱う。20×1×1格子、T初期300 K、x=0は310 K、x=1は300 K、他の4面は断熱。k=200 W/(m K)、密度2700 kg/m³、比熱900 J/(kg K)。定常の解析温度はT(x)=310−10x K、+x向きの流量はQ=k A ΔT/L=2000 W（A=1 m²）。100秒では必ずしも定常ではない。

Foundation 12を別途用意・環境設定した後、このディレクトリの複製で `blockMesh`、`foamRun` を順に実行する。試験前に別ディレクトリにコピーし結果を分離する。

**実行の記録（S011）**: GitHub Actions の `openfoam` ジョブが `openfoam12=20250206`（Foundation の apt、ubuntu-24.04）でこのケースを解き、[check.py](check.py) で比べている。2026-11-08 の run 42458286935 では、ケースのまま 100 秒で解析解（級数）との差が最大 0.1124 K、同じ離散化の独立した 1 次元モデルとの差が 4.9e-4 K だった。終了時刻を 20000 秒・刻み 10 秒にした複製では、定常の T = 310 − 10x との差が最大 0.001 K（書き出しの有効数字 6 桁の丸め）。100 秒の 0.11 K は 20 セル・刻み 1 秒の離散化の誤差で、格子と刻みを変えた収束の確認はまだしていない。手元の機械には OpenFOAM を入れていない。

境界データはこのケース単体では固定。`src/Python/openfoam/` の `field_adapter.py` と `run_field.py` はcold壁を外部0D熱容量へ交換するための実装であるが、Foundation 12実行とface orderingは未検証。別コピーへの実行手順と符号・制限は[専用検証記録](../../../doc/reports/openfoam-field-validation.md)。`coupling.py`は2つの集中熱容量の別物である。

Foundation公式 `heatedDuct` の物性・スキーム・ソルバ設定を変更して使用。元の著作権およびGPL-3.0-or-laterに関する原文は [OPENFOAM-COPYING](OPENFOAM-COPYING)、詳細は [検証記録](../../../doc/reports/controls-cfd-validation.md) を参照。
