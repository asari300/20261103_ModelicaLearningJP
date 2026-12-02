# 出典と調査地図

2026-11-05 UTC に各出典本文または提供 API を取得した。参照番号 [1]〜[22] は担当固有の [sources-research.json](../doc/research/sources-research.json) に対応し、他担当の番号とは独立。章を組み直した本編の出典は [38]〜[67] と [80]〜[86] で、下の「本編の章で足した出典」に載せ、取得の方法と確認日は [sources-book.json](../doc/research/sources-book.json) にある。検索スニペットのみの内容は確定事実に使わない。開発ブランチの README と package.mo は変更されるため、使用時にはタグとコミットを固定して再確認する。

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

## 本編の章で足した出典

第 1b 波（01・05・08・09・10・14・15・28・32・33・36 章）の「制約と出典」が引く番号。章の本文の [n] はこの番号に合わせてある。[1]〜[22] のうち章が引くもの（[1] [4] [5] [9] [14] [15] [22]）は上の表のまま。取得の方法は、本文を取得したもの、要約モデル経由の要旨だけのもの、ローカルのファイルで確かめたもの、取得できず【未確認】のものに分かれる。Wikipedia は一般的な定義の確認で、一次の教科書ではない。

[38] https://en.wikipedia.org/wiki/Proportional%E2%80%93integral%E2%80%93derivative_controller — PID controller（Wikipedia）（28 章）
[39] https://en.wikipedia.org/wiki/Integral_windup — Integral windup（Wikipedia）（28 章）
[40] https://en.wikipedia.org/wiki/Model_predictive_control — Model predictive control（Wikipedia）（28 章）
[41] https://physics.nist.gov/cuu/Uncertainty/combination.html — Combining uncertainty components（NIST）（33 章）
[42] https://physics.nist.gov/cuu/Uncertainty/typeb.html — Type B evaluation（NIST）（33 章）
[43] https://docs.python.org/3/library/random.html — random — Notes on Reproducibility（Python 3 文書）（33 章）
[44] https://en.wikipedia.org/wiki/Euler_method — Euler method（Wikipedia）（05・08 章）
[45] https://en.wikipedia.org/wiki/Stiff_equation — Stiff equation（Wikipedia）（05 章）
[46] https://en.wikipedia.org/wiki/Differential-algebraic_system_of_equations — Differential-algebraic system of equations（Wikipedia）（05 章）
[47] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html — Simulation（OpenModelica 利用者の手引き）（05 章）
[48] https://en.wikipedia.org/wiki/Harmonic_oscillator — Harmonic oscillator（Wikipedia）（08 章）
[49] https://en.wikipedia.org/wiki/Lumped-element_model — Lumped-element model（Wikipedia）（08 章）
[50] https://en.wikipedia.org/wiki/Mechanical%E2%80%93electrical_analogies — Mechanical–electrical analogies（Wikipedia）（08 章）
[51] https://specification.modelica.org/maint/3.6/ — Modelica Language Specification 3.6（01・05・08・10 章）
[52] https://docs.marimo.io/guides/apps/ — Apps（marimo 文書）（01 章）
[53] https://doc.modelica.org/Modelica%204.0.0/Resources/helpDymola/Modelica_Fluid_UsersGuide.html — Modelica.Fluid Users Guide（09 章）
[54] https://doi.org/10.1680/ijoti.1939.13150 — Colebrook 1939（乱流の摩擦係数）（09 章）
[55] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Media/Water/package.mo — MSL 4.0.0 Media/Water（09 章）
[56] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Pipes.mo — MSL 4.0.0 Fluid/Pipes（09 章）
[57] https://github.com/ClaRaLibrary/ClaRa — ClaRaLibrary/ClaRa（GitHub）（14 章）
[58] https://www.claralib.com — ClaRa の配布元（14 章）
[59] https://en.wikipedia.org/wiki/Rankine_cycle — Rankine cycle（Wikipedia）（14 章）
[60] https://en.wikipedia.org/wiki/Coefficient_of_performance — Coefficient of performance（Wikipedia）（15 章）
[61] https://github.com/RWTH-EBC/X-HD — RWTH-EBC/X-HD（GitHub）（15 章）
[62] https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_2_co-simulation_api.adoc — FMI 2.0.5 Co-Simulation API（fmi2DoStep）（32 章）
[63] https://docs.python.org/3/library/time.html — time — Time access and conversions（Python 3 文書）（32 章）

取得したが本文を読めなかったもの（番号なし。本文の根拠にしていない）:

- https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-pid_28Sep12.pdf — Åström・Murray, Feedback Systems（PID の章の PDF）（28 章）
- https://www.bipm.org/documents/20126/2071204/JCGM_100_2008_E.pdf — JCGM 100:2008（GUM）（33 章）

## 第 2 波の章で足した出典

S070 で、29 章と 11 章の番号が [38]〜[63] と衝突していたのを振り直した。[68]〜[79] は 12 章（[70]〜[79]）、[87]〜[99] は 30 章（[90]〜[99]）のために空けてある。取得の方法と確認日は [sources-book.json](../doc/research/sources-book.json) にある。

[64] https://www.modbus.org/file/secure/modbusprotocolspecification.pdf — Modbus Application Protocol Specification V1.1b3（2012-04-26）（29 章）
[65] https://www.modbus.org/file/secure/messagingimplementationguide.pdf — Modbus Messaging on TCP/IP Implementation Guide V1.0b（29 章）
[66] https://www.modbus.org/file/secure/modbusoverserial.pdf — Modbus Serial Line Protocol and Implementation Guide V1.02（29 章）
[67] https://en.wikipedia.org/wiki/Single-precision_floating-point_format — Single-precision floating-point format（Wikipedia）（29 章）
[80] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/package.mo — Buildings v12.1.0 package.mo（11 章）
[81] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Examples/SimpleHouse.mo — Buildings v12.1.0 SimpleHouse.mo（11 章）
[82] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/README.md — Buildings v12.1.0 README（11 章）
[83] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/FixedResistances/PlugFlowPipe.mo — Buildings v12.1.0 PlugFlowPipe.mo（11 章）
[84] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Media/Water.mo — Buildings v12.1.0 Media/Water.mo（11 章）
[85] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Media/Water/package.mo — MSL 4.0.0 Media/Water（11 章。ローカルの MSL 4.0.0 で確認、URL の本文は未取得【未確認】）
[86] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Pipes.mo — MSL 4.0.0 Fluid/Pipes（11 章。同上）
