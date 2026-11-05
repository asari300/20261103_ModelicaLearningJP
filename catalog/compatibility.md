# 互換性：宣言と実測を分ける

表中の版はソースで確認した宣言であり、この環境での実行結果ではない。FMI出力は個別のツール・モデル・外部関数に依存する。

| 名前 | MSL宣言 | ツール | 依存 | FMI根拠 |
|---|---|---|---|---|
| Buildings | 4.1.0（開発版15.0.0宣言） | 未確認 | 未確認 | 未確認 |
| IBPSA | 4.1.0（開発版宣言） | 未確認 | 未確認 | 未確認 |
| AixLib | 4.0.0（開発版宣言） | 未確認 | SDF 0.4.4, Modelica_DeviceDrivers 2.1.1 | 未確認 |
| ClaRa | 未確認 | 未確認 | 未確認 | 未確認 |
| VCLib（X-HD） | 未確認 | 未確認 | 未確認 | 未確認 |
| VCLibPy | 未確認 | 未確認 | CoolProp または REFPROP（任意） | 未確認 |
| Chemical（Mateják） | 4.0（README記載） | 未確認 | 未確認 | 未確認 |
| OMChemSim | 未確認 | 未確認 | 未確認 | 未確認 |
| Modelica Standard Library | 未確認 | 未確認 | 未確認 | 未確認 |
| PowerSystems | 4.0.0（2.0.0宣言） | 未確認 | 未確認 | 未確認 |
| VirtualFCS | 4.1.0（開発README） | OpenModelica 1.20–1.27（READMEの記載、1.24 win64を常用テスト） | 未確認 | 未確認 |
| AircraftDynamics | 未確認 | 未確認 | PropulsionSystem, FluidSystemComponents | 未確認 |
| VDCWorkbench | 未確認 | Dymola 2026x Refresh 1, OpenModelica 1.27.0 64-bit（開発者報告） | Credibility, PlanarMechanics, SMArtInt, VehicleInterfaces | 未確認 |
| ModelicaGym | 未確認 | 未確認 | 未確認 | READMEはCo-Simulation FMUのみと明記、FMI版未確認 |
| CEA HTSE | 未確認 | 未確認 | 未確認 | 未確認 |
