# 制御・CFD 検証記録

2026-11-05 UTC、Python 3.12.3、作業先 `.git-worktree/rebuild-terra`。Terra、effort値未確認。

## 実行済み

- `python3 examples/controls/modbus_loopback.py` → `loopback FC03 register 0: 21.5 °C`。実TCP通信だが自作loopback同士のFC03の一部のみ。実機・他社機器との相互接続ではない。write機能なし。
- `python3 -m unittest discover -s tests -p test_modbus_loopback.py -v` → 2件成功。毎回新規TCP接続する再接続と非loopback拒否を確認。故障復帰・timeout動作の通信実試験は未実施。
- `python3 -m unittest discover -s tests -p test_openfoam_boundary.py -v` → 2件成功。人工面fluxの積分と反対符号、古いstepと面数不一致の拒否。CFD出力の読取、双方向連成は行っていない。
- `python3 -m unittest discover -s tests -p test_controls_learning.py -v` → 2件成功。優先度配列と安全範囲はメモリ内mock、時計は注入した模擬時計を使用。FMUでも実protocolでもない。
- 各新機能は実装前に対応テストを実行しファイル不存在で失敗、実装後に成功。clockテストの初期値がelapsedの意味と不整合で失敗したため入力を修正して再実行。
- `REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv-integration/bin/python -m unittest discover -s tests -v` → 最終36件成功、skipなし。既存FMPy runnerから未指定入力5件の警告あり。
- `.venv-integration/bin/python examples/controls/fmu_bridge.py data/cache/fmi-ssp/Feedthrough.fmu` → `FMU=18.0 C output=1.0 mock_plant=19.0 C`。実FMUの入出力をPIDとMockPlantに接続した一歩のみ。Feedthroughは設備FMUでない。

## OpenFOAM ソースと配布上の注意

Foundation 12公式 [`tutorials/multiRegion/CHT/heatedDuct`](https://github.com/OpenFOAM/OpenFOAM-12/tree/master/tutorials/multiRegion/CHT/heatedDuct) の `constant/metal/physicalProperties`, `system/metal/fvSchemes`, `system/metal/fvSolution` をコピーし、locationを単一領域用に変更した。元のFoundationヘッダを保持。公式の[ COPYING ](https://github.com/OpenFOAM/OpenFOAM-12/blob/master/COPYING)は「OpenFOAM is Copyright (C) 2011-2017 OpenFOAM Foundation」、GPL version 3 **or any later version** と記載する。その全文を `examples/openfoam/solid-slab/OPENFOAM-COPYING` に同梱。上記3ファイルの変更を明示し、再配布時のGPL条件に注意する。これはリポジトリ全体にライセンスを選定するものではない。公開前に所有者は関連する通知・対応ソースの提供方法を確認する。

## 未実施・制約

`blockMesh`, `foamRun`, `omc` はPATH上に存在せず、Foundation 12ケースの実行、熱FMU生成、実FMU+controller統合は未検証。`solid-slab` は上記公式物性と数値スキームを基に作成した実行候補であり、現時点で正常終了やCFD連成を保証しない。`boundary.py` は受け取った面fluxを計算するだけでOpenFOAMファイルから抽出する実行adapterではない。`coupling.py` は2lump surrogate。BACnet/KNXは通信実装ではない。実設備は禁止。wallclock関数は厳密なリアルタイム性を保証しない。