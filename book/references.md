# 出典と調査地図

2026-11-05 UTC に各出典本文または提供 API を取得した。参照番号は担当固有の [sources-research.json](../doc/research/sources-research.json) に対応し、他担当の番号とは独立。検索スニペットのみの内容は確定事実に使わない。開発ブランチの README と package.mo は変更されるため、使用時にはタグとコミットを固定して再確認する。

## 分野と調査の空白

| 分野 | 現在の入口・調査状況 |
|---|---|
| 建築、HVAC、地域熱 | Buildings、IBPSA、AixLib。共有コードとロード依存を区別 [1][2][3] |
| 発電プラント | ClaRa [4] |
| 冷凍、熱ポンプ、物性 | VCLib、VCLibPy、物性パッケージは別条件 [5][22] |
| 化学、蓄電池 | Chemical、OMChemSim [6][7] |
| 電気、機械、制御、熱 | Modelica Standard Library [10] |
| 電力、水素、車両、航空、最適化 | 個別候補・適合版未確認。公式一覧を入口とする [12] |

選定時は [構造化カタログ](../catalog/libraries.json)、[比較表](../catalog/libraries.md)、[互換性表](../catalog/compatibility.md) を使う。未確認を不対応と解釈しない。実行試験の状況は [調査検証報告](../doc/research/research-validation.md)。

## Sources

[1] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md — Buildings
[2] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/README.md — IBPSA
[3] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/README.md — AixLib
[4] https://api.github.com/repos/ClaRaLibrary/ClaRa — ClaRa
[5] https://raw.githubusercontent.com/RWTH-EBC/vclibpy/main/README.md — VCLibPy
[6] https://raw.githubusercontent.com/modelica-3rdparty/Chemical/master/README.md — Chemical
[7] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md — OMChemSim
[8] https://raw.githubusercontent.com/CogniPilot/rumoca/main/README.md — Rumoca
[9] https://raw.githubusercontent.com/ibpsa/project1-boptest/master/README.md — BOPTEST
[10] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md — MSL
[11] https://fmi-standard.org — FMI
[12] https://modelica.org/libraries — Modelica libraries
[13] https://www.ltt.rwth-aachen.de/cms/ltt/forschung/publikationen/~ivor/details?file=848010&lidx=1 — VCLib author bibliography
[14] https://api.crossref.org/works/10.1002/cae.22540 — VCLib DOI metadata
[15] https://www.energy.gov/cmei/buildings/articles/spawn-energyplus-spawn — Spawn DOE
[16] https://patents.google.com/patent/CN113591280A/en — CN113591280A patent mirror
[17] https://modelica.org/events/modelica2018japan — Japanese Modelica Conference
[18] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/package.mo — Buildings package
[19] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/package.mo — AixLib package
[20] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/IBPSA/package.mo — IBPSA package
[21] https://omchemsim.readthedocs.io/en/latest — OMChemSim docs
[22] https://raw.githubusercontent.com/RWTH-EBC/X-HD/main/README.md — RWTH X-HD: VCLib
