# 出典と調査地図

## 取得状態（どこまで読んだか）

各出典の末尾の〔区分、確認日〕は、その出典をこの教材の書き手がどこまで読んだかを示す。区分は `本文`・`一部`・`要旨`・`未取得`・`不明` の 5 つで、確認日はその区分になった最後の取得（アクセス）の日である。**`要旨`・`未取得`・`不明` の出典に支えられた本文の主張は、読者が自分で一次情報に当たって確かめること。** 同じ文書を章ごとに違う深さで読んでいるときは、いちばん浅い区分を付け、深く読んだ章を「；」のあとに書いた。

| 区分 | 意味 | 件数 | うち主軸の章が引く |
|---|---|---:|---:|
| `本文` | 配布元の該当のページ・ファイルの本文を取得して読んだ（raw のソース、API の応答、HTML の全文、PDF から抽出した全文） | 430 | 21 |
| `一部` | 本文の一部だけ読んだ（図表を見ていない PDF の文字抽出、表の該当行だけ、リリースのページだけ、など） | 158 | 4 |
| `要旨` | 要約を経由して読んだ、または要旨・目次・書誌だけを読んだ。本文の該当箇所を自分の目では確かめていない | 207 | 1 |
| `未取得` | 取得できなかった（403・404、PDF の本文を抽出できない、など）。本文の該当の主張は【未確認】 | 3 | 1 |
| `不明` | 取得したかもしれないが、取得の方法の記録が無い。`要旨` より弱く扱う | 4 | 0 |
| 合計 | | 802 | 27 |

主軸の章は 05・08・09・10・28・33・36 章。件数は番号のある出典 770 件と、番号なしの 2 件（28・33 章の PDF）の合計。区分の付け方と、章の「制約と出典」との食い違いは [source-status-2026-12-03.md](../doc/research/source-status-2026-12-03.md)、項ごとの欄は [sources-book.json](../doc/research/sources-book.json) の `read_level`・`checked_on`。

旧い番号 [1]〜[37] は 2026-11-05 UTC にアクセスした記録がある（`sources-research.json`。取得の方法の記録が無いものがある）。参照番号 [1]〜[22] は担当固有の [sources-research.json](../doc/research/sources-research.json) に対応し、他担当の番号とは独立。章を組み直した本編の出典は [38]〜[67]・[70]〜[77]・[80]〜[86]・[90]〜[95]・[100]〜[104]・[110]〜[123]・[130]〜[134]・[140]〜[142]・[150]〜[154]・[160]〜[164]・[170]〜[177]・[180]〜[183]・[190]〜[198]・[200]〜[203]・[210]〜[219]・[220]〜[223] と、第 3 波の [230]〜[235]・[240]〜[242]・[250]〜[253]・[260]・[270]〜[275]・[280]〜[287]・[300]〜[308]（旧番号の [30]〜[37] も）と、掘り下げ資料（`book/deep-dive/`）の [309]〜[326]・[328]・[330]〜[342]・[359]〜[377]・[380]〜[395]・[400]〜[407]・[420]〜[427]・[440]〜[478]・[500]〜[505]・[540]〜[559]・[570]〜[584]・[600]〜[605]・[625]〜[643]・[660]〜[676]、21・27 章の [350]〜[353]、入口のページ（`book/start/browser.md`）の [354]〜[358] で、下の「本編の章で足した出典」「第 2 波の章で足した出典」「第 3 波の章で足した出典」「掘り下げ資料で足した出典」「21・27 章の【未確認】を解いた出典」「入口のページ（ブラウザで動かす、S126）」に載せ、取得の方法と確認日は [sources-book.json](../doc/research/sources-book.json) にある。検索スニペットのみの内容は確定事実に使わない。開発ブランチの README と package.mo は変更されるため、使用時にはタグとコミットを固定して再確認する。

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

[1] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/README.md — Buildings 〔本文、2026-12-03；S109 で取得〕
[2] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/README.md — IBPSA 〔要旨、2026-12-02〕
[3] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/README.md — AixLib（[110] と同じ文書。[74] にも含まれる） 〔要旨、2026-12-02〕
[4] https://api.github.com/repos/ClaRaLibrary/ClaRa — ClaRa 〔不明（取得の方法の記録なし）、2026-11-05〕
[5] https://raw.githubusercontent.com/RWTH-EBC/vclibpy/main/README.md — VCLibPy 〔要旨、2026-12-02〕
[6] https://raw.githubusercontent.com/modelica-3rdparty/Chemical/master/README.md — Chemical 〔要旨、2026-11-05〕
[7] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md — OMChemSim（[121] と同じ文書。16・17・18 章） 〔要旨、2026-12-02；18 章は本文〕
[8] https://raw.githubusercontent.com/CogniPilot/rumoca/main/README.md — Rumoca（27 章） 〔本文、2026-12-03〕
[9] https://raw.githubusercontent.com/ibpsa/project1-boptest/master/README.md — BOPTEST 〔本文、2026-12-03；S109 で取得〕
[10] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md — MSL（[120] と同じ文書） 〔要旨、2026-12-02；07 章は本文〕
[11] https://fmi-standard.org — FMI 〔不明（取得の方法の記録なし）、2026-11-05〕
[12] https://modelica.org/libraries — Modelica libraries 〔不明（取得の方法の記録なし）、2026-11-05〕
[13] https://www.ltt.rwth-aachen.de/cms/ltt/forschung/publikationen/~ivor/details?file=848010&lidx=1 — VCLib author bibliography 〔不明（取得の方法の記録なし）、2026-11-05〕
[14] https://api.crossref.org/works/10.1002/cae.22540 — VCLib DOI metadata 〔要旨、2026-12-02〕
[15] https://www.energy.gov/cmei/buildings/articles/spawn-energyplus-spawn — Spawn DOE 〔本文、2026-12-03；S109 で取得〕
[16] https://patents.google.com/patent/CN113591280A/en — CN113591280A patent mirror 〔本文、2026-12-03〕
[17] https://modelica.org/events/modelica2018japan — Japanese Modelica Conference 〔本文、2026-12-03〕
[18] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/package.mo — Buildings package（[73] に含まれる） 〔要旨、2026-12-02〕
[19] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/package.mo — AixLib package（[111] と同じ文書。[74] にも含まれる） 〔要旨、2026-12-02〕
[20] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/IBPSA/package.mo — IBPSA package 〔要旨、2026-12-02〕
[21] https://omchemsim.readthedocs.io/en/latest — OMChemSim docs 〔本文、2026-12-03〕
[22] https://raw.githubusercontent.com/RWTH-EBC/X-HD/main/README.md — RWTH X-HD: VCLib 〔要旨、2026-12-02〕

## 本編の章で足した出典

第 1b 波（01・05・08・09・10・14・15・28・32・33・36 章）の「制約と出典」が引く番号。章の本文の [n] はこの番号に合わせてある。[1]〜[22] のうち章が引くもの（[1] [4] [5] [9] [14] [15] [22]）は上の表のまま。取得の状態は、各項の末尾の〔区分、確認日〕（`本文`・`一部`・`要旨`・`未取得`・`不明`。意味は冒頭の表）に従う。Wikipedia は一般的な定義の確認で、一次の教科書ではない。

[38] https://en.wikipedia.org/wiki/Proportional%E2%80%93integral%E2%80%93derivative_controller — PID controller（Wikipedia）（28 章） 〔本文、2026-12-03；S109 で取得〕
[39] https://en.wikipedia.org/wiki/Integral_windup — Integral windup（Wikipedia）（28 章） 〔本文、2026-12-03；S109 で取得〕
[40] https://en.wikipedia.org/wiki/Model_predictive_control — Model predictive control（Wikipedia）（28 章） 〔本文、2026-12-03；S109 で取得〕
[41] https://physics.nist.gov/cuu/Uncertainty/combination.html — Combining uncertainty components（NIST）（33 章） 〔一部（式 (6) は画像で見ていない）、2026-12-03；S109 で取得〕
[42] https://physics.nist.gov/cuu/Uncertainty/typeb.html — Type B evaluation（NIST）（33 章） 〔本文、2026-12-03；S109 で取得〕
[43] https://docs.python.org/3/library/random.html — random — Notes on Reproducibility（Python 3 文書）（33 章） 〔本文、2026-12-03；S109 で取得〕
[44] https://en.wikipedia.org/wiki/Euler_method — Euler method（Wikipedia）（05・08 章） 〔本文、2026-12-03；S109 で取得〕
[45] https://en.wikipedia.org/wiki/Stiff_equation — Stiff equation（Wikipedia）（05 章） 〔本文、2026-12-03；S109 で取得〕
[46] https://en.wikipedia.org/wiki/Differential-algebraic_system_of_equations — Differential-algebraic system of equations（Wikipedia）（05 章） 〔本文、2026-12-03；S109 で取得〕
[47] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html — Simulation（OpenModelica 利用者の手引き、latest = 開発版 v2.0.0-dev）（05 章） 〔本文、2026-12-16；S109 で取得、S130 で再取得〕
[48] https://en.wikipedia.org/wiki/Harmonic_oscillator — Harmonic oscillator（Wikipedia）（08 章） 〔本文、2026-12-03；S109 で取得〕
[49] https://en.wikipedia.org/wiki/Lumped-element_model — Lumped-element model（Wikipedia）（08 章） 〔本文、2026-12-03；S109 で取得〕
[50] https://en.wikipedia.org/wiki/Mechanical%E2%80%93electrical_analogies — Mechanical–electrical analogies（Wikipedia）（08 章） 〔本文、2026-12-03；S109 で取得〕
[51] https://specification.modelica.org/maint/3.6/ — Modelica Language Specification 3.6（01・03・04・06・10 章） 〔要旨、2026-12-03；S106 で取得。5・8 章の「式と方程式の定義」は [181] に付け替えた（S113）〕
[52] https://docs.marimo.io/guides/apps/ — Apps（marimo 文書）（01 章） 〔要旨、2026-12-02〕
[53] https://doc.modelica.org/Modelica%204.0.0/Resources/helpDymola/Modelica_Fluid_UsersGuide.html — Modelica.Fluid Users Guide（09 章） 〔一部（概要とリリースノートのみ。Re の境界と摩擦の式は載っていない）、2026-12-03；S109 で取得〕
[54] https://doi.org/10.1680/ijoti.1939.13150 — Colebrook 1939（乱流の摩擦係数）（09 章） 〔未取得（403。S109 の再取得も同じ）、2026-12-03〕
[55] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Media/Water/package.mo — MSL 4.0.0 Media/Water（09 章。[85] と同じ文書） 〔本文、2026-12-03；S106 で取得〕
[56] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Pipes.mo — MSL 4.0.0 Fluid/Pipes（09 章。[86] と同じ文書） 〔本文、2026-12-03；S106 で取得〕
[57] https://github.com/ClaRaLibrary/ClaRa — ClaRaLibrary/ClaRa（GitHub）（14 章） 〔要旨、2026-12-02〕
[58] https://www.claralib.com — ClaRa の配布元（14 章） 〔要旨、2026-12-02〕
[59] https://en.wikipedia.org/wiki/Rankine_cycle — Rankine cycle（Wikipedia）（14 章） 〔要旨、2026-12-02〕
[60] https://en.wikipedia.org/wiki/Coefficient_of_performance — Coefficient of performance（Wikipedia）（15 章） 〔要旨、2026-12-02〕
[61] https://github.com/RWTH-EBC/X-HD — RWTH-EBC/X-HD（GitHub）（15 章） 〔要旨、2026-12-02〕
[62] https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_2_co-simulation_api.adoc — FMI 2.0.5 Co-Simulation API（fmi2DoStep）（20・21・22・25・32 章。23 章は 22 章の取得を引く） 〔要旨、2026-12-02；20・22・23・25・32 章は本文〕
[63] https://docs.python.org/3/library/time.html — time — Time access and conversions（Python 3 文書）（32 章） 〔要旨、2026-12-02〕

取得したが本文を読めなかったもの（番号なし。本文の根拠にしていない）:

- https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-pid_28Sep12.pdf — Åström・Murray, Feedback Systems（PID の章の PDF）（28 章） 〔一部（PDF の文字抽出。図表は見ていない）、2026-12-03；S109 で取得〕
- https://www.bipm.org/documents/20126/2071204/JCGM_100_2008_E.pdf — JCGM 100:2008（GUM）（33 章） 〔一部（PDF の文字抽出。図表は見ていない）、2026-12-03；S109 で取得〕

## 第 2 波の章で足した出典

S070 で、29 章と 11 章の番号が [38]〜[63] と衝突していたのを振り直した。S086（第 2 波の統合）で、残りの章（12・30・31・13・16・21・25・17・22・20・03・04・06・07・02 章）が本文で使っている番号を、振り直さずにそのまま登録した。取得の方法と確認日は [sources-book.json](../doc/research/sources-book.json) にある。

- 空き番号（欠番。本文では使われていない）: [68]〜[69]、[78]〜[79]、[87]〜[89]、[96]〜[99]、[105]〜[109]、[119]、[124]〜[129]、[135]〜[139]、[143]〜[149]、[155]〜[159]、[163]（22 章が FMPy の公式文書の入口のページを取得したが引かなかったので欠番）、[165]〜[169]、[178]〜[179]、[184]〜[189]、[195]〜[199]、[204]〜[209]、[224] 以降。
- 同じ URL・同じ文書を別の番号で引いているもの（本文の番号は変えていない。各項に「同じ文書」と注記した）: [3]＝[110]、[19]＝[111]、[7]＝[121]、[10]＝[120]、[27]＝[122]、[28]＝[123]、[55]＝[85]、[56]＝[86]、[130]＝[170]、[131]＝[171]、[132]＝[173]＝[140]、[160]＝[172]、[164]＝[177]、[180]＝[201]、[182]＝[190]、[153]＝[194]。
- 1 つの番号に複数の URL を載せたもの: [73]（[80]・[82]・[83]・[18] と重なる）、[74]（[3]・[19] と重なる）、[75]、[76]、[112]、[113]、[114]、[115]、[117]、[118]、[203]。[192]・[193] はディレクトリ単位で、[151]・[150] の 1 ファイルを含む。
- 同じ [62]（FMI 2.0.5 の Co-Simulation API。`blob` と `raw` の綴りの違い）は 20・21・22・25・32 章が引く。

[64] https://www.modbus.org/file/secure/modbusprotocolspecification.pdf — Modbus Application Protocol Specification V1.1b3（2012-04-26）（29 章） 〔一部（PDF の文字抽出。図表は見ていない）、2026-12-02〕
[65] https://www.modbus.org/file/secure/messagingimplementationguide.pdf — Modbus Messaging on TCP/IP Implementation Guide V1.0b（29 章） 〔一部（PDF の文字抽出。図表は見ていない）、2026-12-02〕
[66] https://www.modbus.org/file/secure/modbusoverserial.pdf — Modbus Serial Line Protocol and Implementation Guide V1.02（29 章） 〔一部（PDF の文字抽出。図表は見ていない）、2026-12-02〕
[67] https://en.wikipedia.org/wiki/Single-precision_floating-point_format — Single-precision floating-point format（Wikipedia）（29 章） 〔要旨、2026-12-02〕
[80] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/package.mo — Buildings v12.1.0 package.mo（11 章。[73] に含まれる） 〔要旨、2026-12-02〕
[81] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Examples/SimpleHouse.mo — Buildings v12.1.0 SimpleHouse.mo（11 章） 〔要旨、2026-12-02〕
[82] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/README.md — Buildings v12.1.0 README（11 章。[73] に含まれる） 〔要旨、2026-12-02〕
[83] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/FixedResistances/PlugFlowPipe.mo — Buildings v12.1.0 PlugFlowPipe.mo（11 章。[73] に含まれる） 〔要旨、2026-12-02〕
[84] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Media/Water.mo — Buildings v12.1.0 Media/Water.mo（11 章） 〔要旨、2026-12-02〕
[85] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Media/Water/package.mo — MSL 4.0.0 Media/Water（11 章。ローカルの MSL 4.0.0 で確認、URL の本文は S106 で取得。[55] と同じ文書） 〔本文、2026-12-03；S106 で取得〕
[86] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Pipes.mo — MSL 4.0.0 Fluid/Pipes（11 章。同上。[56] と同じ文書） 〔本文、2026-12-03；S106 で取得〕

### 17 章が引く旧番号 [23]〜[27]

`sources-research.json` にあり、これまで本ファイルに無かった。同じ番号で載せる（確認日 2026-11-05、要旨のみ）。[28]〜[29] は本ファイルに載せていない（[28] は [123] と同じ文書で、[29] はどの章も引かない）。[30]〜[37] は 18・19・34 章が引くので、S093 が「第 3 波の章で足した出典」に同じ番号で載せた。

[23] https://raw.githubusercontent.com/modelica-3rdparty/PowerSystems/master/README.md — PowerSystems README（17 章） 〔要旨、2026-11-05〕
[24] https://raw.githubusercontent.com/DLR-VSDC/VDCWorkbench/main/README.md — VDCWorkbench README（17 章） 〔要旨、2026-11-05〕
[25] https://raw.githubusercontent.com/zeta-plusplus/AircraftDynamics/master/README.md — AircraftDynamics README（17 章） 〔要旨、2026-11-05〕
[26] https://raw.githubusercontent.com/Virtual-FCS/VirtualFCS/master/README.md — VirtualFCS README（17 章） 〔要旨、2026-11-05〕
[27] https://raw.githubusercontent.com/ucuapps/modelicagym/master/README.md — ModelicaGym README（17 章。[122] と同じ文書） 〔要旨、2026-12-02〕

### 12・13・16 章（建築設備のライブラリ）

[28] は `sources-research.json` の番号で、`references.md` には載せていない（[123] と同じ文書）。[29] はどの章も引かない。

[70] https://ibpsa.github.io/project1 — IBPSA Project 1（12 章） 〔要旨、2026-12-02〕
[71] https://github.com/ibpsa/modelica-ibpsa/wiki/Workflow-for-code-changes — IBPSA wiki: Workflow for code changes（12 章） 〔要旨、2026-12-02〕
[72] https://raw.githubusercontent.com/ibpsa/modelica-ibpsa/master/IBPSA/Fluid/FixedResistances/PlugFlowPipe.mo — IBPSA PlugFlowPipe.mo（12 章） 〔要旨、2026-12-02〕
[73] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/FixedResistances/PlugFlowPipe.mo ／ https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/package.mo ／ https://raw.githubusercontent.com/lbl-srg/modelica-buildings/master/Buildings/package.mo ／ https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/README.md — Buildings（v12.1.0 と master）の PlugFlowPipe.mo・package.mo・README（12 章。[83]・[80]・[18]・[82] と同じ文書） 〔要旨、2026-12-02〕
[74] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/Fluid/FixedResistances/PlugFlowPipe.mo ／ https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/package.mo ／ https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/README.md — AixLib（main）の PlugFlowPipe.mo・package.mo・README（12 章。[19]・[111]・[3]・[110] と同じ文書） 〔要旨、2026-12-02〕
[75] https://raw.githubusercontent.com/open-ideas/IDEAS/master/IDEAS/Fluid/FixedResistances/PlugFlowPipe.mo ／ https://raw.githubusercontent.com/open-ideas/IDEAS/master/IDEAS/package.mo ／ https://raw.githubusercontent.com/open-ideas/IDEAS/master/README.md — IDEAS（master）の PlugFlowPipe.mo・package.mo・README（12 章） 〔要旨、2026-12-02〕
[76] https://raw.githubusercontent.com/UdK-VPT/BuildingSystems/master/BuildingSystems/Fluid/FixedResistances/PlugFlowPipe.mo ／ https://raw.githubusercontent.com/UdK-VPT/BuildingSystems/master/BuildingSystems/package.mo — BuildingSystems（master）の PlugFlowPipe.mo・package.mo（12 章） 〔要旨、2026-12-02〕
[77] https://api.github.com/repos/ibpsa/modelica-ibpsa/releases/latest — IBPSA の最新リリース（GitHub API）（12 章） 〔要旨、2026-12-02〕
[110] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/README.md — AixLib README（main）（13 章。[3]・[74] と同じ文書） 〔要旨、2026-12-02〕
[111] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/package.mo — AixLib package.mo（main）（13 章。[19]・[74] と同じ文書） 〔要旨、2026-12-02〕
[112] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/UsersGuide/package.mo ／ https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/UsersGuide/License.mo — AixLib UsersGuide（package.mo・License.mo）（13 章） 〔要旨、2026-12-02〕
[113] https://api.github.com/repos/RWTH-EBC/AixLib ／ https://api.github.com/repos/RWTH-EBC/AixLib/releases/latest — AixLib のリポジトリとリリース（GitHub API）（13 章） 〔要旨、2026-12-02〕
[114] https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib ／ https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib/Fluid ／ https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib/Systems ／ https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib/ThermalZones ／ https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib/ThermalZones/HighOrder ／ https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib/ThermalZones/ReducedOrder/RC — AixLib のディレクトリの一覧（GitHub API）（13 章） 〔要旨、2026-12-02〕
[115] https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/ThermalZones/ReducedOrder/RC/package.mo ／ https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/ThermalZones/ReducedOrder/RC/OneElement.mo ／ https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/ThermalZones/ReducedOrder/RC/TwoElements.mo — AixLib ThermalZones/ReducedOrder/RC（package.mo・OneElement.mo・TwoElements.mo）（13 章） 〔要旨、2026-12-02〕
[116] https://libraries.openmodelica.org/branches/overview-combined.html — OpenModelica ライブラリ試験の一覧（AixLib の節）（13 章） 〔一部（表の該当行のみ）、2026-12-02〕
[117] https://api.github.com/repos/RWTH-EBC/AixLib/contents/AixLib/Fluid/DistrictHeatingCooling ／ https://raw.githubusercontent.com/RWTH-EBC/AixLib/main/AixLib/Fluid/DistrictHeatingCooling/package.mo — AixLib Fluid/DistrictHeatingCooling（13 章） 〔要旨、2026-12-02〕
[118] https://api.github.com/repos/ibpsa/modelica-ibpsa/contents/IBPSA ／ https://api.github.com/repos/lbl-srg/modelica-buildings/contents/Buildings/ThermalZones?ref=v12.1.0 — IBPSA・Buildings のディレクトリの一覧（GitHub API）（13 章） 〔要旨、2026-12-02〕
[120] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md — Modelica Standard Library README（master）（16 章。[10] と同じ文書） 〔要旨、2026-12-02〕
[121] https://raw.githubusercontent.com/FOSSEE/OMChemSim/master/README.md — OMChemSim README（16 章。[7] と同じ文書） 〔要旨、2026-12-02〕
[122] https://raw.githubusercontent.com/ucuapps/modelicagym/master/README.md — ModelicaGym README（16 章。[27] と同じ文書） 〔要旨、2026-12-02〕
[123] https://github.com/CEA-Liten/HTSE — CEA-Liten/HTSE（GitHub）（16 章。[28] と同じ文書） 〔要旨、2026-12-02〕

### 30・31 章（通信）

[90] https://bacnet.org/ — BACnet 公式サイト（30 章） 〔要旨、2026-12-02〕
[91] https://bacpypes3.readthedocs.io/en/latest/gettingstarted/running.html — BACpypes3 Getting Started: Running（30 章） 〔要旨、2026-12-02〕
[92] https://infosys.beckhoff.com/content/1033/tf8020_bacnetrev14/12319323787.html — Beckhoff TF8020 BACnet、Command prioritization（30 章） 〔要旨、2026-12-02〕
[93] https://store.chipkin.com/articles/bacnet-what-is-a-bacnet-priority-array — Chipkin、What is a BACnet priority array（30 章） 〔要旨、2026-12-02〕
[94] https://reference.opcfoundation.org/specs/OPC-30030/3.2.1 — OPC Foundation、OPC 30030（BACnet の統合）3.2.1 Command Prioritization（30 章） 〔要旨、2026-12-02〕
[95] https://en.wikipedia.org/wiki/BACnet — BACnet（Wikipedia）（30 章） 〔要旨、2026-12-02〕
[100] https://doc-snapshots.qt.io/qt5-5.15/qknxaddress.html — Qt QKnxAddress（31 章） 〔要旨、2026-12-02〕
[101] https://doc.qt.io/qt-5/qknx2bytefloat.html — Qt QKnx2ByteFloat（31 章） 〔要旨、2026-12-02〕
[102] https://github.com/XKNX/xknx/pull/1930 — XKNX PR #1930（31 章） 〔要旨、2026-12-02〕
[103] https://raw.githubusercontent.com/XKNX/xknx/main/xknx/dpt/dpt_9.py — XKNX xknx/dpt/dpt_9.py（31 章） 〔要旨、2026-12-02〕
[104] https://knx.readthedocs.io/en/latest/datapoint__types_8cpp_source.html — knx（C++）datapoint_types.cpp（31 章） 〔要旨、2026-12-02〕

### 20・21・22・25 章（FMI と連成）

[130] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/1___overview.adoc — FMI 2.0.5 概要（21 章。[170] と同じ文書） 〔本文、2026-12-03；S106 で取得〕
[131] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc — FMI 2.0.5 FMU の配布（21 章。[171]・[271] と同じ文書） 〔本文、2026-12-03；S106 で取得〕
[132] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_3_co-simulation_schema.adoc — FMI 2.0.5 Co-Simulation のスキーマ（21 章。[173]・[140] と同じ文書） 〔本文、2026-12-03；S106 で取得〕
[133] https://openmodelica.org/doc/OpenModelicaUsersGuide/v1.26.0/fmitlm.html — OpenModelica 利用者の手引き v1.26.0（FMI）（21 章） 〔要旨、2026-12-02〕
[134] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/fmitlm.html — OpenModelica 利用者の手引き（開発版、FMI）（21 章） 〔要旨、2026-12-02〕
[140] https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/4_3_co-simulation_schema.adoc — FMI 2.0.5 Co-Simulation のスキーマ（能力のフラグ）（25 章。[173]・[132] と同じ文書） 〔本文、2026-12-02〕
[141] https://precice.org/docs/configuration/basics/coupling/ — preCICE の結合の設定（25 章） 〔要旨、2026-12-02〕
[142] https://arxiv.org/abs/1702.00686 — Gomes ほか、Co-simulation: State of the Art（arXiv）（25 章） 〔要旨、2026-12-02〕
[160] https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/2_2_common_schema.adoc — FMI 2.0.5 共通スキーマ（22 章。[172] と同じ文書） 〔本文、2026-12-02〕
[161] https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/2_1_common_api.adoc — FMI 2.0.5 共通 API（22 章。[234] と同じ文書） 〔本文、2026-12-02〕
[162] https://github.com/CATIA-Systems/FMPy/blob/v0.3.26/src/fmpy/simulation.py — FMPy 0.3.26 simulation.py（22 章） 〔本文、2026-12-02〕
[164] https://github.com/modelica/Reference-FMUs/releases/tag/v0.0.42 — Reference FMUs v0.0.42（リリース）（22 章。[177] と同じ文書。[272] は同じリリースの API の JSON） 〔一部（頁の存在のみ。Feedthrough の記述は無い）、2026-12-02〕
[170] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/1___overview.adoc — FMI 2.0.5 概要（20 章。[130] と同じ文書） 〔本文、2026-12-02〕
[171] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc — FMI 2.0.5 FMU の配布（20 章。[131]・[271] と同じ文書） 〔本文、2026-12-02〕
[172] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_2_common_schema.adoc — FMI 2.0.5 共通スキーマ（20 章。[160] と同じ文書） 〔本文、2026-12-02〕
[173] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_3_co-simulation_schema.adoc — FMI 2.0.5 Co-Simulation のスキーマ（20 章。[132]・[140] と同じ文書） 〔本文、2026-12-02〕
[174] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_2_model_exchange_api.adoc — FMI 2.0.5 Model Exchange API（20 章） 〔本文、2026-12-02〕
[175] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_1_co-simulation_math.adoc — FMI 2.0.5 Co-Simulation の数式（20 章） 〔本文、2026-12-02〕
[176] https://fmi-standard.org/docs/3.0.2/ — FMI 3.0.2（20 章） 〔本文、2026-12-02〕
[177] https://github.com/modelica/Reference-FMUs/releases/tag/v0.0.42 — Reference FMUs v0.0.42（リリース）（20 章。[164] と同じ文書。[272] は同じリリースの API の JSON） 〔一部（リリースのページと README のみ。FMU 自体は未取得）、2026-12-02〕

### 03・04・06・07・02 章（言語入門と環境）と 17 章の MSL のファイル

[150] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Thermal/HeatTransfer/Interfaces/HeatPort.mo — MSL v4.0.0 Thermal/HeatTransfer/Interfaces/HeatPort.mo（17 章） 〔本文、2026-12-02〕
[151] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Electrical/Analog/Interfaces/Pin.mo — MSL v4.0.0 Electrical/Analog/Interfaces/Pin.mo（17 章） 〔本文、2026-12-02〕
[152] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Mechanics/Rotational/Interfaces/Flange_a.mo — MSL v4.0.0 Mechanics/Rotational/Interfaces/Flange_a.mo（17 章） 〔本文、2026-12-02〕
[153] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Fluid/Interfaces.mo — MSL v4.0.0 Fluid/Interfaces.mo（17 章。[194] と同じ文書） 〔本文、2026-12-02〕
[154] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Blocks/Interfaces.mo — MSL v4.0.0 Blocks/Interfaces.mo（17 章） 〔本文、2026-12-02〕
[180] https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html — Modelica 仕様 3.6: Classes, Predefined Types, and Declarations（03 章。[201] と同じ文書） 〔要旨、2026-12-02〕
[181] https://specification.modelica.org/maint/3.6/equations.html — Modelica 仕様 3.6: Equations（03・05・08 章） 〔本文、2026-12-09；S113 で取得〕
[182] https://specification.modelica.org/maint/3.6/connectors-and-connections.html — Modelica 仕様 3.6: Connectors and Connections（03 章。[190] と同じ文書） 〔要旨、2026-12-02〕
[183] https://specification.modelica.org/maint/3.6/statements-and-algorithm-sections.html — Modelica 仕様 3.6: Statements and Algorithm Sections（03 章） 〔要旨、2026-12-02〕
[190] https://specification.modelica.org/maint/3.6/connectors-and-connections.html — Modelica 仕様 3.6: Connectors and Connections（04 章の読み直し）（04 章。[182] と同じ文書） 〔本文、2026-12-02〕
[191] https://specification.modelica.org/maint/3.6/stream-connectors.html — Modelica 仕様 3.6: Stream Connectors（04 章） 〔本文、2026-12-02〕
[192] https://github.com/modelica/ModelicaStandardLibrary/tree/v4.0.0/Modelica/Electrical/Analog — MSL v4.0.0 Electrical/Analog（8 ファイル）（04 章） 〔本文、2026-12-02〕
[193] https://github.com/modelica/ModelicaStandardLibrary/tree/v4.0.0/Modelica/Thermal/HeatTransfer — MSL v4.0.0 Thermal/HeatTransfer（5 ファイル）（04 章） 〔本文、2026-12-02〕
[194] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.0.0/Modelica/Fluid/Interfaces.mo — MSL v4.0.0 Fluid/Interfaces.mo（04 章。[153] と同じ文書） 〔本文、2026-12-02〕
[195] https://specification.modelica.org/maint/3.6/introduction1.html — Modelica 仕様 3.6: Introduction（04 章。1.1 に acausal な接続） 〔本文、2026-12-09；S113 で取得〕
[196] http://cse.lab.imtlucca.it/~bemporad/teaching/ac/pdf/AC2-09-AntiWindup.pdf — Bemporad, Anti-windup techniques（Automatic Control 2 の講義資料）（28 章） 〔本文、2026-12-09；S113 で取得〕
[197] https://idus.us.es/bitstream/handle/11441/80174/IEEETIE_Vazquez_Franquelo_2017_model_postprint.pdf — Vazquez ほか, Model Predictive Control for Power Converters and Drives: Advances and Trends（査読後原稿。28 章） 〔本文、2026-12-09；S113 で取得〕
[198] https://arxiv.org/pdf/2005.07021 — Praks・Brkić, Review of new flow friction equations（09 章。Colebrook の式 (1)） 〔本文、2026-12-09；S113 で取得〕
[200] https://specification.modelica.org/maint/3.6/inheritance-modification-and-redeclaration.html — Modelica 仕様 3.6: Inheritance, Modification, and Redeclaration（06 章） 〔要旨、2026-12-02〕
[201] https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html — Modelica 仕様 3.6: Classes, Predefined Types, and Declarations（06 章の読み直し）（06 章。[180] と同じ文書） 〔要旨、2026-12-02〕
[202] https://specification.modelica.org/maint/3.6/packages.html — Modelica 仕様 3.6: Packages（06 章） 〔要旨、2026-12-02〕
[203] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Fluid/Interfaces.mo ／ https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Fluid/Pipes.mo ／ https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Blocks/Interfaces.mo ／ https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Blocks/Continuous.mo ／ https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Blocks/Icons.mo — MSL v4.0.0 の Fluid・Blocks のファイル（06 章） 〔要旨、2026-12-02〕
[210] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/package.order — MSL v4.1.0 Modelica/package.order（07 章） 〔本文、2026-12-02〕
[211] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Thermal/HeatTransfer/package.order — MSL v4.1.0 Thermal/HeatTransfer/package.order（07 章） 〔本文、2026-12-02〕
[212] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Electrical/Analog/package.order — MSL v4.1.0 Electrical/Analog/package.order（07 章） 〔本文、2026-12-02〕
[213] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Mechanics/Translational/package.order — MSL v4.1.0 Mechanics/Translational/package.order（07 章） 〔本文、2026-12-02〕
[214] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Fluid/package.order — MSL v4.1.0 Fluid/package.order（07 章） 〔本文、2026-12-02〕
[215] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Electrical/Analog/Interfaces/TwoPin.mo — MSL v4.1.0 Electrical/Analog/Interfaces/TwoPin.mo（07 章） 〔本文、2026-12-02〕
[216] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Mechanics/Translational/Interfaces/PartialTwoFlanges.mo — MSL v4.1.0 Mechanics/Translational/Interfaces/PartialTwoFlanges.mo（07 章） 〔本文、2026-12-02〕
[217] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Thermal/HeatTransfer/Interfaces/Element1D.mo — MSL v4.1.0 Thermal/HeatTransfer/Interfaces/Element1D.mo（07 章） 〔本文、2026-12-02〕
[218] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Fluid/Sources.mo — MSL v4.1.0 Fluid/Sources.mo（07 章） 〔本文、2026-12-02〕
[219] https://github.com/modelica/ModelicaStandardLibrary/blob/v4.1.0/Modelica/Blocks/Logical.mo — MSL v4.1.0 Blocks/Logical.mo（07 章） 〔本文、2026-12-02〕
[220] https://mise.jdx.dev/dev-tools/mise-lock.html — mise: mise.lock（02 章） 〔要旨、2026-12-02〕
[221] https://mise.jdx.dev/tasks/ — mise: tasks（02 章） 〔要旨、2026-12-02〕
[222] https://openmodelica.org/download/download-linux/ — OpenModelica: Linux（02・19 章） 〔要旨、2026-12-02；19 章は本文〕
[223] https://docs.marimo.io/getting_started/installation/ — marimo: Installation（02 章） 〔要旨、2026-12-02〕

## 第 3 波の章で足した出典

S093（第 3 波の統合）で、18・19・23・24・26・27・34・35 章が本文で使っている番号を、振り直さずにそのまま登録した。取得の方法と確認日は [sources-book.json](../doc/research/sources-book.json) にある。取得の方法は各章の「制約と出典」と `doc/plan/book-handoff/P13*.md`・`P14*.md` の記述を写したもので、S093 が確かめたのは URL に GET して返った HTTP の状態だけ（`reachability_s093`。Spoken Tutorial の検索 [303] は 403）。

- 空き番号（欠番。本文では使われていない）: [224]〜[229]、[236]〜[239]、[243]〜[249]、[254]〜[259]、[261]〜[269]、[276]〜[279]、[288]〜[299]、[327]・[329]・[343]〜[349]・[378]・[379]・[396]〜[399]・[408]〜[419]・[428]〜[439]・[479]〜[499]・[506]〜[519]・[534]〜[539]・[560]〜[569]・[585]〜[599]・[606]〜[624]・[644]〜[659]・[677]〜[709]・[760] 以降。34 章は [320]〜[339] を予約したが使わなかった。
- 同じ URL・同じ文書を別の番号で引いているもの（本文の番号は変えていない。各項に「同じ文書」と注記した）: [234]＝[161]、[271]＝[131]＝[171]。[272] は [164]＝[177] と同じリリースで、URL は API の JSON で別。
- 番号が既存の出典を第 3 波の章が引くもの: [7]（18 章）、[8]（27 章）、[15]〜[17]（34 章）、[62]（23 章）、[222]（19 章）、[260]（19・27 章）。

### 23・24・26・27 章（Rust・SSP・OpenFOAM・Rumoca）

[230] https://doc.rust-lang.org/book/ch04-01-what-is-ownership.html — The Rust Programming Language: What is Ownership?（23 章） 〔本文、2026-12-02〕
[231] https://doc.rust-lang.org/book/ch15-03-drop.html — The Rust Programming Language: Drop（23 章） 〔本文、2026-12-02〕
[232] https://doc.rust-lang.org/book/ch20-01-unsafe-rust.html — The Rust Programming Language: Unsafe Rust（23 章） 〔本文、2026-12-02〕
[233] https://doc.rust-lang.org/reference/destructors.html — The Rust Reference: Destructors（23 章） 〔本文、2026-12-02〕
[234] https://github.com/modelica/fmi-standard/blob/v2.0.5/docs/2_1_common_api.adoc — FMI 2.0.5 共通 API（2_1_common_api.adoc）（23 章。[161] と同じ文書） 〔本文、2026-12-02〕
[235] https://man7.org/linux/man-pages/man3/dlclose.3.html — dlclose(3)（Linux man-pages）（23 章。要旨のみ） 〔要旨、2026-12-02〕
[240] https://openfoam.org/release/12/ — OpenFOAM Foundation: OpenFOAM v12 リリース（26 章。要旨のみ） 〔要旨、2026-12-02〕
[241] https://doc.cfd.direct/openfoam/user-guide-v12/case-file-structure — OpenFOAM v12 User Guide: Case file structure（26 章。要旨のみ） 〔要旨、2026-12-02〕
[242] https://github.com/precice/openfoam-adapter/releases/tag/v1.4.0 — preCICE openfoam-adapter v1.4.0 リリース（26 章） 〔本文、2026-12-02〕
[250] https://github.com/modelica/ssp-standard/blob/v2.0/docs/3___packaging.adoc — SSP 2.0: Packaging（3___packaging.adoc）（24 章） 〔本文、2026-12-02〕
[251] https://github.com/modelica/ssp-standard/blob/v2.0/docs/5___ssd.adoc — SSP 2.0: System Structure Description（5___ssd.adoc）（24 章） 〔本文、2026-12-02〕
[252] https://github.com/modelica/ssp-standard/blob/v2.0/docs/7___ssm.adoc — SSP 2.0: System Structure Parameter Mapping（7___ssm.adoc）（24 章） 〔本文、2026-12-02〕
[253] https://github.com/modelica/ssp-standard/blob/v2.0/docs/1___overview.adoc — SSP 2.0: Overview（1___overview.adoc）（24 章） 〔本文、2026-12-02〕

### 35・19・18 章（配布・版の年表・FOSSEE）

[260] https://github.com/CogniPilot/rumoca/releases — Rumoca のリリース（CogniPilot/rumoca）（19・27 章） 〔本文、2026-12-16〕
[270] https://csrc.nist.gov/pubs/fips/180-4/upd1/final — NIST FIPS 180-4（Secure Hash Standard）（35 章。要旨のみ） 〔要旨、2026-12-03〕
[271] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_3_fmu_distribution.adoc — FMI 2.0.5 FMU の配布（2_3_fmu_distribution.adoc）（35 章。[131]・[171] と同じ文書） 〔本文、2026-12-03〕
[272] https://api.github.com/repos/modelica/Reference-FMUs/releases/tags/v0.0.42 — Reference-FMUs v0.0.42 のリリース（GitHub API）（35 章。[164]・[177] と同じリリース（URL は API の JSON で別）） 〔本文、2026-12-03〕
[273] https://docs.python.org/3/library/zipfile.html — Python: zipfile（35 章） 〔本文、2026-12-03〕
[274] https://docs.github.com/en/actions/reference/security/secure-use — GitHub Docs: Secure use reference（35 章） 〔本文、2026-12-03〕
[275] https://openmodelica.org/news/january-27-2026-new-gpg-key/ — OpenModelica: New GPG key（2026-01-27）（35 章） 〔本文、2026-12-03〕
[280] https://specification.modelica.org/ — Modelica Specification（版の一覧）（19 章） 〔本文、2026-12-03〕
[281] https://github.com/modelica/ModelicaSpecification/releases — ModelicaSpecification のリリース（19 章） 〔本文、2026-12-03〕
[282] https://github.com/modelica/ModelicaStandardLibrary/releases — ModelicaStandardLibrary のリリース（19 章） 〔本文、2026-12-03〕
[283] https://fmi-standard.org/news/ — FMI standard: News（19 章） 〔本文、2026-12-03〕
[284] https://ssp-standard.org/news/ — SSP standard: News（19 章） 〔本文、2026-12-03〕
[285] https://github.com/OpenModelica/OpenModelica/releases — OpenModelica のリリース（GitHub）（19 章） 〔本文、2026-12-03〕
[286] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/omedit.html — OpenModelica User’s Guide: OMEdit（19 章） 〔本文、2026-12-03〕
[287] https://modelica.org/tools/ — Modelica Association: Tools（19 章） 〔本文、2026-12-03〕
[300] https://fossee.in/ — FOSSEE（18 章） 〔本文、2026-12-03〕
[301] https://om.fossee.in/ — FOSSEE OpenModelica（18 章） 〔本文、2026-12-03〕
[302] https://om.fossee.in/spoken-tutorial — FOSSEE OpenModelica: Spoken Tutorial（18 章） 〔本文、2026-12-03〕
[303] https://spoken-tutorial.org/tutorial-search/?search_foss=OpenModelica&search_language=English — Spoken Tutorial: OpenModelica の検索結果（18 章。要旨のみ（`curl` は 403）） 〔要旨、2026-12-03〕
[304] https://om.fossee.in/chemical/flowsheeting-project — FOSSEE OpenModelica: Flowsheeting Project（18 章） 〔本文、2026-12-03〕
[305] https://omchemsim.readthedocs.io/en/latest/license.html — OMChemSim docs: License（18 章） 〔本文、2026-12-03〕
[306] https://om.fossee.in/textbook-companion/textbook-run/5 — FOSSEE Textbook Companion: textbook-run 5（18 章） 〔本文、2026-12-03〕
[307] https://specification.modelica.org/maint/3.6/annotations.html — Modelica 仕様 3.6: Annotations（03 章。18.4 experiment、18.8 uses） 〔本文、2026-12-09；S115 で取得〕
[308] https://specification.modelica.org/maint/3.6/scoping-name-lookup-and-flattening.html — Modelica 仕様 3.6: Scoping, Name Lookup, and Flattening（06 章。5.4 inner・outer） 〔本文、2026-12-09；S115 で取得〕

### 掘り下げ資料で足した出典（ソルバー L1、S123）

`book/deep-dive/solvers/` のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。調査（`doc/research/solvers-2026-12-16*.md`）で原文と照合したものは `本文`、要約や書誌だけのものは `要旨`。

[309] https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/ivp.py — SciPy `solve_ivp` の実装（`method` の説明。掘り下げ L1-3・L1-5） 〔本文、2026-12-17；S136 で再取得〕
[310] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html — OpenModelica 利用者の手引き 1.27: Simulation Flags（`-s` の説明。掘り下げ L1-3。language L1-3 は `-lv=LOG_STATS`・`-mei`・`-noEventEmit` の説明、L3-2・L2-9 は `-lv` の水準の一覧と `-w`） 〔本文、2026-12-29〕
[311] https://www.netlib.org/ode/ddassl.f — netlib `ddassl.f`（DDASSL の冒頭の説明。掘り下げ L1-3） 〔本文、2026-12-17；S136 で再取得〕
[312] https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods — Runge–Kutta methods（Wikipedia。二次情報。掘り下げ L1-4） 〔要旨、2026-12-16〕
[313] https://doi.org/10.1007/978-3-540-78862-1 — Hairer・Nørsett・Wanner『Solving Ordinary Differential Equations I: Nonstiff Problems』（書誌のみ。掘り下げ L1-4） 〔要旨、2026-12-16〕
[314] https://doi.org/10.1007/978-3-642-05221-7 — Hairer・Wanner『Solving Ordinary Differential Equations II: Stiff and Differential-Algebraic Problems』（書誌のみ。掘り下げ L1-5） 〔要旨、2026-12-16〕

### 掘り下げ資料で足した出典（ソルバー L1・L2、S125）

`book/deep-dive/solvers/` の L1-1・L1-2・L2-1〜L2-3 が引く。[327]・[329] は空き。[328] は [312] と同じ URL で、S125 で本文を取得し直したもの（[312] は S123 の要約経由のまま）。

[315] https://specification.modelica.org/maint/3.6/modelica-dae-representation.html — Modelica 仕様 3.6: Appendix B Modelica DAE Representation（掘り下げ L1-2） 〔本文、2026-12-16；S125 で取得〕
[316] https://specification.modelica.org/maint/3.6/equations.html — Modelica 仕様 3.6: Chapter 8 Equations（掘り下げ L1-2。8.4 のマッチング、8.5 のイベント、8.6 の初期化。language L2-9 は 8.6 と 8.6.1 の初期条件の数） 〔本文、2026-12-16；S125 で取得〕
[317] https://en.wikipedia.org/wiki/Dormand%E2%80%93Prince_method — Dormand–Prince method（Wikipedia。二次情報。掘り下げ L2-2） 〔本文、2026-12-16；S125 で取得〕
[318] https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/rk.py — SciPy `rk.py`（RK45 の係数と刻み制御の規則。掘り下げ L2-2） 〔本文、2026-12-16；S125 で取得〕
[319] https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/common.py — SciPy `common.py`（RMS ノルム、最初の刻み。掘り下げ L2-2） 〔本文、2026-12-16；S125 で取得〕
[320] https://en.wikipedia.org/wiki/Stiff_equation — Stiff equation（Wikipedia。二次情報。掘り下げ L1-1・L2-3） 〔本文、2026-12-16；S125 で取得〕
[321] https://en.wikipedia.org/wiki/List_of_Runge%E2%80%93Kutta_methods — List of Runge–Kutta methods（Wikipedia。二次情報。掘り下げ L2-1） 〔本文、2026-12-16；S125 で取得〕
[322] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html — OpenModelica 利用者の手引き 1.27: Compiler Flags（掘り下げ L1-2。版なしの URL。language L3-2 は `-d` と `initialization` の旗） 〔本文、2026-12-16；S125 で取得〕
[323] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/solving.html — OpenModelica 利用者の手引き 1.27: Solving Modelica Models（掘り下げ L1-1・L1-2。版なしの URL） 〔本文、2026-12-17；S125 で取得、S136 で再取得〕
[324] https://doi.org/10.1016/0771-050X%2880%2990013-3 — Dormand・Prince「A family of embedded Runge-Kutta formulae」（書誌のみ。掘り下げ L2-2） 〔要旨、2026-12-16〕
[325] https://doi.org/10.1137/0909014 — Pantelides「The Consistent Initialization of Differential-Algebraic Systems」（書誌のみ。掘り下げ L1-2） 〔要旨、2026-12-16〕
[326] https://doi.org/10.1002/9781119121534 — Butcher『Numerical Methods for Ordinary Differential Equations』（書誌のみ。掘り下げ L2-1） 〔要旨、2026-12-16〕
[328] https://en.wikipedia.org/wiki/Runge%E2%80%93Kutta_methods — Runge–Kutta methods（Wikipedia。二次情報。[312] と同じ URL を S125 で本文取得。掘り下げ L2-1・L2-3） 〔本文、2026-12-16；S125 で取得〕


### 掘り下げ資料で足した出典（最適化 L1、S127）

`book/deep-dive/optimization/` のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の記述は `curl` で原文を取得したものを `本文`、GitHub の API の応答だけのものを `一部`、書誌だけのものを `要旨` とした。

[330] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c — OpenModelica v1.27.2 `simulation_options.c`（`-override`・`-overrideFile`。掘り下げ最適化 L1-1） 〔本文、2026-12-16〕
[331] https://raw.githubusercontent.com/OpenModelica/OpenModelica-doc/master/UsersGuide/source/parametersensitivity.rst — OpenModelica 利用者の手引き: Parameter Sensitivities（掘り下げ最適化 L1-2。旧い文書: リポジトリは archive 済みで最後の push は 2019-06-17。S138 で L1-2 は [500] に差し替えた） 〔本文、2026-12-16〕
[332] https://raw.githubusercontent.com/OpenModelica/OpenModelica-doc/master/UsersGuide/source/optimization.rst — OpenModelica 利用者の手引き: Optimization（掘り下げ最適化 L1-4。旧い文書: リポジトリは archive 済みで最後の push は 2019-06-17。S138 で L1-4・L1-5・L1-9 は [501] に差し替えた） 〔本文、2026-12-16〕
[333] https://raw.githubusercontent.com/OpenModelica/OMOptim/master/README.md — OMOptim README（保守終了。掘り下げ最適化の入口） 〔本文、2026-12-16〕
[334] https://raw.githubusercontent.com/OpenModelica/OMSysIdent/master/README.MD — OMSysIdent README（掘り下げ最適化の入口） 〔本文、2026-12-16〕
[335] https://github.com/sdu-cfei/modest-py — ModestPy（GitHub。掘り下げ最適化の入口） 〔本文、2026-12-16〕
[336] https://github.com/scikit-optimize/scikit-optimize — scikit-optimize（GitHub の API だけ。掘り下げ最適化の入口） 〔一部、2026-12-16〕
[337] https://github.com/lbl-srg/GenOpt — GenOpt（GitHub の API だけ。掘り下げ最適化の入口） 〔一部、2026-12-16〕
[338] https://doi.org/10.1080/00401706.1979.10489755 — McKay・Beckman・Conover（1979）ラテン超方格（書誌のみ。掘り下げ最適化 L1-1） 〔要旨、2026-12-16〕
[339] https://doi.org/10.1080/00401706.1991.10484804 — Morris（1991）Factorial Sampling Plans（書誌のみ。掘り下げ最適化 L1-2） 〔要旨、2026-12-16〕
[340] https://doi.org/10.1093/comjnl/7.4.308 — Nelder・Mead（1965）A Simplex Method for Function Minimization（書誌のみ。掘り下げ最適化 L1-4） 〔要旨、2026-12-16〕
[341] https://doi.org/10.1007/978-0-387-40065-5 — Nocedal・Wright『Numerical Optimization』（書誌のみ。掘り下げ最適化 L1-3・L1-4） 〔要旨、2026-12-16〕
[342] https://doi.org/10.1002/9780470725184 — Saltelli ほか『Global Sensitivity Analysis. The Primer』（書誌のみ。掘り下げ最適化 L1-2） 〔要旨、2026-12-16〕
### 掘り下げ資料で足した出典（ソルバー L1・L2、S128）

`book/deep-dive/solvers/` の L1-6・L1-7・L2-4・L2-5 が引く。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の記述は `curl -sL` で原文を取得して読んだ（`本文`）。Wikipedia は二次情報で、Wolfram の手引きは版が不明。


[359] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Mathematics.rst — SUNDIALS v7.9.0 CVODE Mathematics Considered（Mathematics.rst）（掘り下げ L1-6・L1-7・L2-4・L2-5） 〔本文、2026-12-17；S128 で取得、S136 で再取得〕
[360] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Mathematics.rst — SUNDIALS v7.9.0 IDA Mathematics Considered（Mathematics.rst）（掘り下げ L1-7・L2-4） 〔本文、2026-12-17；S128 で取得、S136 で再取得〕
[361] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Usage/index.rst — SUNDIALS v7.9.0 CVODE Usage（Usage/index.rst）（掘り下げ L1-6） 〔本文、2026-12-17；S128 で取得、S136 で再取得〕
[362] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/dassl.c — OpenModelica v1.27.2 dassl.c（掘り下げ L1-6・L1-7・L2-4） 〔本文、2026-12-16；S128 で取得〕
[363] https://en.wikipedia.org/wiki/Backward_differentiation_formula — Backward differentiation formula（Wikipedia）（掘り下げ L2-4。二次情報） 〔本文、2026-12-16；S128 で取得〕
[364] https://en.wikipedia.org/wiki/Linear_multistep_method — Linear multistep method（Wikipedia）（掘り下げ L2-4。二次情報） 〔本文、2026-12-16；S128 で取得〕
[365] https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/bdf.py — SciPy bdf.py（BDF）（掘り下げ L2-4・L2-5） 〔本文、2026-12-16；S128 で取得〕
[366] https://reference.wolfram.com/language/tutorial/NDSolveWhenEvents.html — Wolfram: Events and Discontinuities in Differential Equations（NDSolveWhenEvents）（掘り下げ L1-7） 〔本文、2026-12-16；S128 で取得〕
[367] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvode/guide/source/Introduction.rst — SUNDIALS v7.9.0 CVODE Introduction（Introduction.rst）（掘り下げ L2-10） 〔本文、2026-12-17；S128 で取得、S136 で再取得〕

### 掘り下げ資料で足した出典（ソルバー L3-1・L3-5、S131）

`book/deep-dive/solvers/` の L3-1・L3-5 が引く。章ではないので、件数の表の「主軸の章が引く」には数えない。すべて `curl -sL` で原文を取得して読んだ（`本文`）。FMI 2.0.5 の公式 HTML（fmi-standard.org/docs/2.0.5/）は 404 だったので、2.0.5 の節番号は adoc の見出しの並びから数えた。

[368] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/4_2_co-simulation_api.adoc — FMI 2.0.5 Co-Simulation API（4_2_co-simulation_api.adoc）（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕
[369] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc — FMI 3.0.2 Co-Simulation API（4_2_co-simulation_api.adoc）（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕
[370] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_4_co-simulation_schema.adoc — FMI 3.0.2 Co-Simulation スキーマ（4_4_co-simulation_schema.adoc）（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕
[371] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/cvode_solver.c — OpenModelica v1.27.2 cvode_solver.c（掘り下げ L3-1・L3-5） 〔本文、2026-12-16；S131 で取得〕
[372] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu2_model_interface.c — OpenModelica v1.27.2 fmu2_model_interface.c（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕
[373] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu_read_flags.c — OpenModelica v1.27.2 fmu_read_flags.c（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕
[374] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/LICENSE — SUNDIALS v7.9.0 LICENSE（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕
[375] https://raw.githubusercontent.com/LLNL/sundials/v5.4.0/LICENSE — SUNDIALS v5.4.0 LICENSE（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕
[376] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.22/simulationflags.html — OpenModelica 利用者の手引き 1.22 Simulation Flags（掘り下げ L3-1） 〔本文、2026-12-16；S131 で取得〕
[377] https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/simulation.py — FMPy v0.3.26 src/fmpy/simulation.py（掘り下げ L3-5） 〔本文、2026-12-16；S131 で取得〕

### 掘り下げ資料で足した出典（最適化 L1-5・L1-6・L1-8・L1-11、S129）

`book/deep-dive/optimization/` の L1-5・L1-6・L1-8・L1-11 が引く。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の文書（Python 3 の文書、Rastrigin 関数のページ）は HTML を `curl` で取得したものを `本文`、JCGM 101 は PDF から文字を抽出して読んだが図表を見ていないので `一部`、書誌だけのものを `要旨` とした。

[380] https://doi.org/10.1093/imamat/6.1.76 — Broyden（1970）The Convergence of a Class of Double-rank Minimization Algorithms 1（BFGS。書誌のみ。掘り下げ最適化 L1-5） 〔要旨、2026-12-16〕
[381] https://doi.org/10.1093/comjnl/13.3.317 — Fletcher（1970）A new approach to variable metric algorithms（BFGS。書誌のみ。掘り下げ最適化 L1-5） 〔要旨、2026-12-16〕
[382] https://doi.org/10.1090/S0025-5718-1970-0258249-6 — Goldfarb（1970）A family of variable-metric methods derived by variational means（BFGS。書誌のみ。掘り下げ最適化 L1-5） 〔要旨、2026-12-16〕
[383] https://doi.org/10.1090/S0025-5718-1970-0274029-X — Shanno（1970）Conditioning of quasi-Newton methods for function minimization（BFGS。書誌のみ。掘り下げ最適化 L1-5） 〔要旨、2026-12-16〕
[384] https://doi.org/10.1090/qam/10666 — Levenberg（1944）A method for the solution of certain non-linear problems in least squares（書誌のみ。掘り下げ最適化 L1-5） 〔要旨、2026-12-16〕
[385] https://doi.org/10.1137/0111030 — Marquardt（1963）An Algorithm for Least-Squares Estimation of Nonlinear Parameters（書誌のみ。掘り下げ最適化 L1-5） 〔要旨、2026-12-16〕
[386] https://doi.org/10.2140/pjm.1966.16.1 — Armijo（1966）Minimization of functions having Lipschitz continuous first partial derivatives（直線探索の条件。書誌のみ。掘り下げ最適化 L1-5） 〔要旨、2026-12-16〕
[387] https://doi.org/10.1023/A:1008202821328 — Storn・Price（1997）Differential Evolution（書誌のみ。掘り下げ最適化 L1-6） 〔要旨、2026-12-16〕
[388] https://doi.org/10.1126/science.220.4598.671 — Kirkpatrick・Gelatt・Vecchi（1983）Optimization by Simulated Annealing（書誌のみ。掘り下げ最適化 L1-6） 〔要旨、2026-12-16〕
[389] https://www.sfu.ca/~ssurjano/rastr.html — Rastrigin Function（Virtual Library of Simulation Experiments, SFU。掘り下げ最適化 L1-6） 〔本文、2026-12-16〕
[390] https://www.bipm.org/documents/20126/2071204/JCGM_101_2008_E.pdf — JCGM 101:2008 Propagation of distributions using a Monte Carlo method（PDF の文字抽出。図表は見ていない。掘り下げ最適化 L1-8） 〔一部、2026-12-16〕
[391] https://doi.org/10.1080/01621459.1949.10483310 — Metropolis・Ulam（1949）The Monte Carlo Method（書誌のみ。掘り下げ最適化 L1-8） 〔要旨、2026-12-16〕
[392] https://docs.python.org/3/using/cmdline.html — Python 3 文書: Command line and environment（`-R`・`PYTHONHASHSEED`。版なしの URL で最新版 3.15.3 の表示。掘り下げ最適化 L1-11） 〔本文、2026-12-16〕
[393] https://docs.python.org/3/library/math.html — Python 3 文書: math（`math.fsum`。版なしの URL。掘り下げ最適化 L1-11） 〔本文、2026-12-16〕
[394] https://docs.python.org/3/library/multiprocessing.html — Python 3 文書: multiprocessing（起動方式。版なしの URL。掘り下げ最適化 L1-11） 〔本文、2026-12-16〕
[395] https://doi.org/10.1371/journal.pcbi.1003285 — Sandve ほか（2013）Ten Simple Rules for Reproducible Computational Research（書誌のみ。掘り下げ最適化 L1-11） 〔要旨、2026-12-16〕

### 掘り下げ資料で足した出典（ソルバー L2-6・L2-7、S132）

`book/deep-dive/solvers/` の L2-6・L2-7 が引く。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の記述は `curl -sL` で原文を取得して読んだ（`本文`）。論文・教科書は書誌（と Crossref の要旨）だけで、本文は読んでいない（`要旨`）。

[400] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/solving.html — OpenModelica 利用者の手引き（latest）: Solving Modelica Models（掘り下げ L2-7。版なしの URL。v2.0.0-dev） 〔本文、2026-12-16；S132 で取得〕
[401] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/simulationflags.html — OpenModelica 利用者の手引き（latest）: Simulation Flags（掘り下げ L2-7。版なしの URL。v2.0.0-dev） 〔本文、2026-12-16；S132 で取得〕
[402] https://www.mathworks.com/help/simulink/ug/choose-a-solver.html — Simulink: Choose a Solver（掘り下げ L2-7。ページに R2026b の表示） 〔本文、2026-12-17；S132 で取得、S136 で再取得〕
[403] https://www.mathworks.com/help/matlab/math/choose-an-ode-solver.html — MATLAB: Choose an ODE Solver（掘り下げ L2-6・L2-7。ページに R2026b の表示） 〔本文、2026-12-17；S132 で取得、S136 で再取得〕
[404] https://doi.org/10.1137/0914043 — Mattsson・Söderlind: Index Reduction in Differential-Algebraic Equations Using Dummy Derivatives（SIAM J. Sci. Comput. 14(3), 1993）（書誌と要旨のみ。掘り下げ L2-6） 〔要旨、2026-12-16〕
[405] https://doi.org/10.1016/0045-7825%2872%2990018-7 — Baumgarte: Stabilization of constraints and integrals of motion in dynamical systems（Comput. Methods Appl. Mech. Eng. 1(1), 1972）（書誌のみ。掘り下げ L2-6） 〔要旨、2026-12-16〕
[406] https://doi.org/10.1137/1.9781611971224 — Brenan・Campbell・Petzold: Numerical Solution of Initial-Value Problems in Differential-Algebraic Equations（SIAM、1995）（書誌のみ。掘り下げ L2-6・L2-7） 〔要旨、2026-12-16〕
[407] https://www.mathworks.com/help/simulink/ug/fixed-step-solvers-in-simulink.html — Simulink: Fixed-Step Solvers in Simulink（掘り下げ L2-7。ページに R2026b の表示） 〔本文、2026-12-17；S132 で取得、S136 で再取得〕

### 掘り下げ資料で足した出典（最適化 L1-7・L1-9・L1-10、S133）

`book/deep-dive/optimization/` の L1-7・L1-9・L1-10 が引く（[332] は L1-4 で足した番号を L1-9 が再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。OpenModelica のソースは `curl` で原文を取得したものを `本文`、書誌だけのもの（Crossref の API で題名・著者・誌名・年を確かめた）を `要旨` とした。

[420] https://doi.org/10.1007/978-1-4615-5563-6 — Miettinen（1998）Nonlinear Multiobjective Optimization（パレート前線・重み付き和。書誌のみ。掘り下げ最適化 L1-7） 〔要旨、2026-12-16〕
[421] https://doi.org/10.1109/4235.996017 — Deb ほか（2002）A fast and elitist multiobjective genetic algorithm: NSGA-II（名前のみ。書誌のみ。掘り下げ最適化 L1-7） 〔要旨、2026-12-16〕
[422] https://doi.org/10.1016/S1474-6670%2817%2961205-9 — Bock・Plitt（1984）A Multiple Shooting Algorithm for Direct Solution of Optimal Control Problems（書誌のみ。掘り下げ最適化 L1-9） 〔要旨、2026-12-16〕
[423] https://doi.org/10.1016/j.automatica.2014.10.128 — Mayne（2014）Model predictive control: Recent developments and future promise（書誌のみ。掘り下げ最適化 L1-9） 〔要旨、2026-12-16〕
[424] https://doi.org/10.1137/080716542 — Beck・Teboulle（2009）A Fast Iterative Shrinkage-Thresholding Algorithm for Linear Inverse Problems（慣性つきの勾配法。書誌のみ。掘り下げ最適化 L1-9） 〔要旨、2026-12-16〕
[425] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/FrontEnd/ModelicaBuiltin.mo — OpenModelica v1.27.2 `ModelicaBuiltin.mo`（`optimize` の引数と既定値。掘り下げ最適化 L1-9） 〔本文、2026-12-16〕
[426] https://doi.org/10.1111/j.2517-6161.1951.tb00067.x — Box・Wilson（1951）On the Experimental Attainment of Optimum Conditions（応答曲面法。書誌のみ。掘り下げ最適化 L1-10） 〔要旨、2026-12-16〕
[427] https://doi.org/10.7551/mitpress/3206.001.0001 — Rasmussen・Williams（2006）Gaussian Processes for Machine Learning（名前のみ。書誌のみ。掘り下げ最適化 L1-10） 〔要旨、2026-12-16〕

### 掘り下げ資料で足した出典（最適化 L3-1・L3-3・L3-4、S137）

`book/deep-dive/optimization/` の L3-1・L3-3・L3-4 が引く（[310]・[330]・[331] は既存の番号を再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。手引きは 1.27 版（v1.27.2 documentation）を `curl -sL` で取得した本文、ソースは v1.27.2 の raw。書誌だけのものは Crossref の API で題名・著者・誌名・年を確かめた。

[500] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/parametersensitivity.html — OpenModelica 利用者の手引き 1.27: Parameter Sensitivities（`--calculateSensitivities`・`-idaSensitivity`。掘り下げ最適化 L1-2・L3-3） 〔本文、2026-12-16〕
[501] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/optimization.html — OpenModelica 利用者の手引き 1.27: Optimization（注釈の形・Optimica の形・Ipopt。掘り下げ最適化 L1-2・L1-4・L1-5・L1-9・L3-3・L3-4） 〔本文、2026-12-16〕
[502] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/simulation_input_xml.c — OpenModelica v1.27.2 `simulation_input_xml.c`（`-override` が変えられるものの判定。掘り下げ最適化 L3-1） 〔本文、2026-12-16〕
[503] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/optimization.html — OpenModelica 利用者の手引き（latest、v2.0.0-dev）: Optimization（開発版との差。掘り下げ最適化 L3-4） 〔本文、2026-12-16〕
[504] https://doi.org/10.1007/s10107-004-0559-y — Wächter・Biegler（2006）On the implementation of an interior-point filter line-search algorithm for large-scale nonlinear programming（Ipopt の原論文。書誌のみ。掘り下げ最適化 L3-4） 〔要旨、2026-12-16〕
[505] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/parametersensitivity.html — OpenModelica 利用者の手引き（latest、v2.0.0-dev）: Parameter Sensitivities（開発版との差。掘り下げ最適化 L3-3） 〔本文、2026-12-16〕

### 掘り下げ資料で足した出典（ソルバー L3-2・L3-3、S136）

`book/deep-dive/solvers/` の L3-2・L3-3 が引く（[309]・[311]・[323]・[359]〜[361]・[367]・[374]・[402]・[403]・[407] は既存の番号を再び引く。374 以外は S136 で取り直したので確認日を 2026-12-17 にした）。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の公開文書は `curl -sL` で原文を取得して読んだ（`本文`）。[460] は公式のドメインではない写しで、Dymola の名も版も書かず、出どころは不明（公式の文書と同列にしない）。[477]・[478] は Dymola の公式のドメイン（3ds.com）の PDF の文字抽出（`一部`）。[476] は 403 で取得できなかった（回避していない）。商用ツールは実行していない。

[460] https://catiahelp.azurewebsites.net/English/DbmUserMap/svecommon-c-DymosimIntegrators.htm — Dymosim Integrators（公式のドメインではない写し。出どころ・版は不明）（掘り下げ L3-2） 〔本文、2026-12-17；S136 で取得〕
[461] https://reference.wolfram.com/system-modeler/UserGuide/ExperimentSettings.html — Wolfram System Modeler: Experiment Settings（掘り下げ L3-2・L3-3） 〔本文、2026-12-17；S136 で取得〕
[462] https://reference.wolfram.com/language/ref/SystemModelSimulate.html — Wolfram: SystemModelSimulate（掘り下げ L3-2） 〔本文、2026-12-17；S136 で取得〕
[463] https://help.modelon.com/latest/articles/how_to_dynamic_settings/ — Modelon Impact: Dynamic settings（掘り下げ L3-2） 〔本文、2026-12-17；S136 で取得〕
[464] https://www.maplesoft.com/support/help/maple/view.aspx?path=tasks%2Fsimulating%2FsimulationSettings — MapleSim: Simulation Settings（掘り下げ L3-2） 〔本文、2026-12-17；S136 で取得〕
[465] https://www.mathworks.com/help/simulink/ug/compare-solvers.html — Simulink: Compare Solvers（掘り下げ L3-2） 〔本文、2026-12-17；S136 で取得〕
[466] https://www.mathworks.com/help/simulink/gui/solver.html — Simulink: Solver Pane（掘り下げ L3-2） 〔本文、2026-12-17；S136 で取得〕
[467] https://www.mathworks.com/help/physmod/simscape/ug/making-optimal-solver-choices-for-physical-simulation.html — Simscape: Making Optimal Solver Choices for Physical Simulation（掘り下げ L3-2） 〔本文、2026-12-17；S136 で取得〕
[468] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Introduction.rst — SUNDIALS v7.9.0: IDA Introduction（Introduction.rst）（掘り下げ L3-3） 〔本文、2026-12-17；S136 で取得〕
[469] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/arkode/guide/source/Introduction.rst — SUNDIALS v7.9.0: ARKODE Introduction（Introduction.rst）（掘り下げ L3-3） 〔本文、2026-12-17；S136 で取得〕
[470] https://pypi.org/pypi/scipy/json — PyPI: scipy の JSON（掘り下げ L3-3） 〔本文、2026-12-17；S136 で取得〕
[471] https://docs.sciml.ai/DiffEqDocs/stable/solvers/ode_solve/ — DifferentialEquations.jl: ODE Solvers（掘り下げ L3-3） 〔本文、2026-12-17；S136 で取得〕
[472] https://docs.sciml.ai/DiffEqDocs/stable/basics/common_solver_opts/ — DifferentialEquations.jl: Common Solver Options（掘り下げ L3-3） 〔本文、2026-12-17；S136 で取得〕
[473] https://computing.llnl.gov/projects/odepack — LLNL: ODEPACK（掘り下げ L3-3） 〔本文、2026-12-17；S136 で取得〕
[474] https://www.netlib.org/ode/ — netlib: ode/ の目録（掘り下げ L3-3） 〔本文、2026-12-17；S136 で取得〕
[475] https://raw.githubusercontent.com/modelon-community/Assimulo/master/README.md — Assimulo の README（掘り下げ L3-2・L3-3） 〔本文、2026-12-17；S136 で取得〕
[477] https://www.3ds.com/fileadmin/PRODUCTS/CATIA/DYMOLA/PDF/Dymola-analyzing-numeric-integration.pdf — Dymola: Analyzing numeric integration（3ds.com、Dymola 2018 向け。PDF の文字抽出、図は見ていない。掘り下げ L3-2） 〔一部、2026-12-17；S136 で取得〕
[478] https://www.3ds.com/fileadmin/PRODUCTS/CATIA/DYMOLA/PDF/Dymola-user-manual-volume-2.pdf — Dymola User Manual Volume 2（3ds.com、2020x。PDF の文字抽出、図は見ていない。掘り下げ L3-2） 〔一部、2026-12-17；S136 で取得〕
[476] https://www.unige.ch/~hairer/software.html — Hairer のソフトのページ（RADAU5・DOPRI5 などの原本。HTTP 403。掘り下げ L3-3） 〔未取得、2026-12-17；S136 で取得を試みた〕

### 旧番号 [30]〜[37]（18・19・34 章）

`sources-research.json` にあり、これまで本ファイルに無かった。同じ番号で載せる（取得の方法と確認日は 18・19・34 章が 2026-12-03 に取り直した記録で、`sources-book.json` の `existing_numbers_rechecked`）。

[30] https://ep.liu.se/en/conference-issue.aspx?issue=124&series=ecp — 2016 Japanese Modelica Conference の会議録（目次）（34 章） 〔要旨、2026-12-03〕
[31] https://elib.dlr.de/222189/ — DLR VDCWorkbench 2025 の論文（34 章） 〔要旨、2026-12-03〕
[32] https://ep.liu.se/en/conference-article.aspx?series=ecp&issue=124&Article_No=1 — EXEDY 2016 の論文（Yamakaji）（34 章） 〔要旨、2026-12-03〕
[33] https://www.modelon.com/open-source/ — Modelon open source（19 章） 〔本文、2026-12-03〕
[34] https://www.modelon.com/wp-content/uploads/2021/03/Modelon-2020Q4-year-end-report.pdf — Modelon 2020 年の報告（19 章） 〔本文、2026-12-03〕
[35] https://om.fossee.in/textbook-companion/completed-books — FOSSEE OpenModelica Completed Books（18 章） 〔本文、2026-12-03〕
[36] https://om.fossee.in/textbook-companion-project — FOSSEE Textbook Companion Project（18 章） 〔本文、2026-12-03〕
[37] https://om.fossee.in/resources — FOSSEE OpenModelica Resources（18 章） 〔本文、2026-12-03〕

### 21・27 章の【未確認】を解いた出典（S124）

[350] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/fmitlm.html — OpenModelica User's Guide 1.27（FMI）（21 章。版なしの URL が v1.27.2 の本文を返す） 〔本文、2026-12-16；S124 で取得〕
[351] https://raw.githubusercontent.com/CogniPilot/rumoca/main/docs/user-guide/src/simulation/solvers.md — Rumoca docs: Solvers and Accuracy（27 章。v0.10.4 と同一） 〔本文、2026-12-16；S124 で取得〕
[352] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver/src/solver.rs — Rumoca: SimOptions の既定（27 章） 〔本文、2026-12-16；S124 で取得〕
[353] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-sim/src/diffsol.rs — Rumoca: auto の選択（27 章） 〔本文、2026-12-16；S124 で取得〕

### 入口のページ（ブラウザで動かす、S126）

[354] https://playground.openmodelica.org/ — playground.openmodelica.org のルート（版ごとのディレクトリの一覧。入口のページ） 〔本文、2026-12-16；S126 で取得〕
[355] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/webbrowser.html — OpenModelica User's Guide: OpenModelica in the Web Browser（入口のページ） 〔本文、2026-12-16；S126 で取得〕
[356] https://playground.openmodelica.org/v1.28.0-dev.beta.1/simulator/index.html — Playground の Simulator のソース（`?config=`・`?id=`。入口のページ） 〔本文、2026-12-16；S126 で取得〕
[357] https://cognipilot.github.io/rumoca/ — Rumoca Playground（入口のページ。27 章の続き） 〔一部、2026-12-16；S126 で取得〕
[358] https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe — iframe 要素（MDN。入口のページ） 〔一部、2026-12-16；S126 で取得〕

### 掘り下げ資料で足した出典（ソルバー L3-4・L3-6、S135）

`book/deep-dive/solvers/` の L3-4・L3-6 が引く。章ではないので、件数の表の「主軸の章が引く」には数えない。Rumoca の文書とソースは v0.10.4 のタグ（CI の `rumoca` ジョブが固定する版）を `curl -sL` で取得して読んだ（`本文`）。v0.11.0 のリリースノートは GitHub の API の応答だけを読んだ（`一部`）。FMI 3.0.2 の Model Exchange のスキーマ（3_3_model_exchange_schema.adoc）は 404 だった。

[440] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/docs/user-guide/src/tools/cli.md — Rumoca v0.10.4 docs: CLI（cli.md）（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[441] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/docs/user-guide/src/language/support-status.md — Rumoca v0.10.4 docs: Support Status（support-status.md）（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[442] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-diffsol/src/me_integrator.rs — Rumoca v0.10.4 rumoca-solver-diffsol me_integrator.rs（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[443] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/vendor/diffsol/RUMOCA_PATCH.md — Rumoca v0.10.4 vendor/diffsol/RUMOCA_PATCH.md（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[444] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver/src/fmi_me/root.rs — Rumoca v0.10.4 rumoca-solver fmi_me/root.rs（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[445] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/spec/SPEC_0038_UNIFIED_FMI_EXECUTION.md — Rumoca v0.10.4 SPEC_0038 Unified FMI Execution（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[446] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-rk45/src/me_integrator.rs — Rumoca v0.10.4 rumoca-solver-rk45 me_integrator.rs（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[447] https://api.github.com/repos/CogniPilot/rumoca/releases/tags/v0.11.0 — Rumoca v0.11.0 リリースノート（GitHub の API）（掘り下げ L3-4） 〔一部、2026-12-16；S135 で取得〕
[448] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.11.1/crates/rumoca-solver/src/solver.rs — Rumoca v0.11.1 solver.rs（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[449] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.11.1/crates/rumoca-sim/src/diffsol.rs — Rumoca v0.11.1 rumoca-sim diffsol.rs（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕
[450] https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/3_1_model_exchange_math.adoc — FMI 2.0.5 Model Exchange の数式（3_1_model_exchange_math.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[451] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/3_2_model_exchange_api.adoc — FMI 3.0.2 Model Exchange の API（3_2_model_exchange_api.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[452] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/1___overview.adoc — FMI 3.0.2 概要（1___overview.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[453] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/3_1_model_exchange_math.adoc — FMI 3.0.2 Model Exchange の数式（3_1_model_exchange_math.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[454] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_1_scheduled_execution_math.adoc — FMI 3.0.2 Scheduled Execution の数式（5_1_scheduled_execution_math.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[455] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_2_scheduled_execution_api.adoc — FMI 3.0.2 Scheduled Execution の API（5_2_scheduled_execution_api.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[456] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/5_4_scheduled_execution_schema.adoc — FMI 3.0.2 Scheduled Execution のスキーマ（5_4_scheduled_execution_schema.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[457] https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/sundials/__init__.py — FMPy v0.3.26 src/fmpy/sundials/__init__.py（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[458] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_1_co-simulation_math.adoc — FMI 3.0.2 Co-Simulation の数式（4_1_co-simulation_math.adoc）（掘り下げ L3-6） 〔本文、2026-12-16；S135 で取得〕
[459] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/docs/user-guide/src/troubleshooting.md — Rumoca v0.10.4 docs: Troubleshooting（troubleshooting.md）（掘り下げ L3-4） 〔本文、2026-12-16；S135 で取得〕

### 掘り下げ資料で足した出典（最適化 L2-1・L2-2、S138）

`book/deep-dive/optimization/` の L2-1・L2-2 が引く（[341]・[504] は既存の番号を再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。Python の文書と Ipopt の文書は `curl -sL` で HTML を取得して読んだ（`本文`）。教科書・原論文は Crossref の API で題名・著者・誌名・年・ページを確かめた書誌だけで、本文は読んでいない（`要旨`）。

[520] https://doi.org/10.1137/1.9780898719574 — Trefethen・Bau（1997）Numerical Linear Algebra（SIAM。書誌のみ。掘り下げ最適化 L2-1） 〔要旨、2026-12-16〕
[521] https://doi.org/10.1137/1.9781611971484 — Björck（1996）Numerical Methods for Least Squares Problems（SIAM。書誌のみ。掘り下げ最適化 L2-1） 〔要旨、2026-12-16〕
[522] https://doi.org/10.1145/320941.320947 — Householder（1958）Unitary Triangularization of a Nonsymmetric Matrix（Journal of the ACM 5。書誌のみ。掘り下げ最適化 L2-1） 〔要旨、2026-12-16〕
[523] https://doi.org/10.1137/0106005 — Hestenes（1958）Inversion of Matrices by Biorthogonalization and Related Results（J. SIAM 6。書誌のみ。掘り下げ最適化 L2-1） 〔要旨、2026-12-16〕
[524] https://docs.python.org/3/library/decimal.html — Python 3 文書: decimal（Decimal fixed-point and floating-point arithmetic。掘り下げ最適化 L2-1） 〔本文、2026-12-16〕
[525] https://doi.org/10.1137/1.9780898719697 — Hansen（1998）Rank-Deficient and Discrete Ill-Posed Problems（SIAM。書誌のみ。掘り下げ最適化 L2-1） 〔要旨、2026-12-16〕
[526] https://doi.org/10.1017/CBO9780511804441 — Boyd・Vandenberghe（2004）Convex Optimization（Cambridge University Press。書誌のみ。掘り下げ最適化 L2-2） 〔要旨、2026-12-16〕
[527] https://doi.org/10.1525/9780520411586-036 — Kuhn・Tucker（1951）Nonlinear Programming（Proc. Second Berkeley Symposium。書誌のみ。掘り下げ最適化 L2-2） 〔要旨、2026-12-16〕
[528] https://doi.org/10.1137/1.9781611971316 — Fiacco・McCormick（1968; SIAM 版 1990）Nonlinear Programming: Sequential Unconstrained Minimization Techniques（書誌のみ。掘り下げ最適化 L2-2） 〔要旨、2026-12-16〕
[529] https://doi.org/10.1007/BF00927673 — Hestenes（1969）Multiplier and gradient methods（JOTA 4。書誌のみ。掘り下げ最適化 L2-2） 〔要旨、2026-12-16〕
[530] https://doi.org/10.1017/S0962492900002518 — Boggs・Tolle（1995）Sequential Quadratic Programming（Acta Numerica 4。書誌のみ。掘り下げ最適化 L2-2） 〔要旨、2026-12-16〕
[531] https://coin-or.github.io/Ipopt/OPTIONS.html — Ipopt 文書: Ipopt Options（`bound_relax_factor`・`mu_strategy`。掘り下げ最適化 L2-2） 〔本文、2026-12-16〕
[532] https://doi.org/10.1007/s101070100244 — Fletcher・Leyffer（2002）Nonlinear programming without a penalty function（Math. Programming 91。書誌のみ。掘り下げ最適化 L2-2） 〔要旨、2026-12-16〕
[533] https://doi.org/10.1137/S0036144504446096 — Gill・Murray・Saunders（2005）SNOPT: An SQP Algorithm for Large-Scale Constrained Optimization（SIAM Review 47。書誌のみ。掘り下げ最適化 L2-2） 〔要旨、2026-12-16〕

### 掘り下げ資料で足した出典（ソルバー L3-7・L3-8、S139）

`book/deep-dive/solvers/` の L3-7・L3-8 が引く（[132]・[175]・[368]・[369] は既存の番号を再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。文書・ソースは `curl -sL` で原文を取得して読んだ（`本文`）。総説と ngspice のマニュアルは PDF を文字に抽出して該当箇所だけ読み、図表を見ていないので `一部`。原典は Crossref の API で書誌だけ確かめた（`要旨`）。[541] は [141] と同じ文書。OMSimulator の文書は開発版（master、v3.0.0.post258-g26336ef）で、固定した版ではない。

[540] https://arxiv.org/pdf/1702.00686 — Gomes ほか, Co-simulation: State of the Art（arXiv 版 PDF）（掘り下げL3-7） 〔一部、2026-12-17〕
[541] https://precice.org/docs/configuration/basics/coupling/ — preCICE 文書: Coupling scheme configuration（141 番と同じ文書）（掘り下げL3-7） 〔本文、2026-12-17〕
[542] https://precice.org/docs/couple-your-code/step-by-step/implicit-coupling/ — preCICE 文書: Step 6 – Implicit coupling（掘り下げL3-7） 〔本文、2026-12-17〕
[543] https://precice.org/docs/configuration/basics/acceleration/ — preCICE 文書: Acceleration configuration（掘り下げL3-7） 〔本文、2026-12-17〕
[544] https://precice.org/docs/couple-your-code/advanced/waveform/ — preCICE 文書: Waveform iteration for time interpolation of coupling data（掘り下げL3-7） 〔本文、2026-12-17〕
[545] https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/src/fmpy/ssp/simulation.py — FMPy v0.3.26 src/fmpy/ssp/simulation.py（掘り下げL3-7） 〔本文、2026-12-17〕
[546] https://openmodelica.org/doc/OMSimulator/master/OMSimulator/UsersGuide/html/OMSimulator.html — OMSimulator 文書（master）: OMSimulator（コマンドラインのフラグ）（掘り下げL3-7） 〔本文、2026-12-17〕
[547] https://openmodelica.org/doc/OMSimulator/master/OMSimulator/UsersGuide/html/OMSimulatorLib.html — OMSimulator 文書（master）: OMSimulatorLib（API）（掘り下げL3-7） 〔本文、2026-12-17〕
[548] https://doc.cfd.direct/openfoam/user-guide-v12/fvschemes — OpenFOAM v12 ユーザーガイド: fvSchemes（掘り下げL3-8） 〔本文、2026-12-17〕
[549] https://doc.cfd.direct/openfoam/user-guide-v12/fvsolution — OpenFOAM v12 ユーザーガイド: fvSolution（掘り下げL3-8） 〔本文、2026-12-17〕
[550] https://doc.cfd.direct/openfoam/user-guide-v12/controldict — OpenFOAM v12 ユーザーガイド: controlDict（掘り下げL3-8） 〔本文、2026-12-17〕
[551] https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/Newmark.html — OpenSees 文書: Newmark Integrator（掘り下げL3-8） 〔本文、2026-12-17〕
[552] https://opensees.github.io/OpenSeesDocumentation/user/manual/analysis/integrator/CentralDifference.html — OpenSees 文書: CentralDifference Integrator（掘り下げL3-8） 〔本文、2026-12-17〕
[553] https://ngspice.sourceforge.io/docs/ngspice-manual.pdf — Ngspice User’s Manual（Version 47+ 開発版、2026-11-15）（掘り下げL3-8） 〔一部、2026-12-17〕
[554] https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/summary-of-time-marching-solution.html — EnergyPlus Engineering Reference 26.2: Summary of Time-marching Solution（公式のドメインではない独立のアーカイブ。EnergyPlus の README が Big Ladder の独立したアーカイブと書く。掘り下げL3-8） 〔本文、2026-12-17〕
[555] https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/conduction-through-the-walls.html — EnergyPlus Engineering Reference 26.2: Conduction Through The Walls（公式のドメインではない独立のアーカイブ。EnergyPlus の README が Big Ladder の独立したアーカイブと書く。掘り下げL3-8） 〔本文、2026-12-17〕
[556] https://bigladdersoftware.com/epx/docs/26-2/engineering-reference/conduction-finite-difference-solution.html — EnergyPlus Engineering Reference 26.2: Conduction Finite Difference Solution（公式のドメインではない独立のアーカイブ。EnergyPlus の README が Big Ladder の独立したアーカイブと書く。掘り下げL3-8） 〔本文、2026-12-17〕
[557] https://doi.org/10.1016/0021-9991%2886%2990099-9 — Issa（1986）Solution of the implicitly discretised fluid flow equations by operator-splitting（J. Comput. Phys. 62）（掘り下げL3-8） 〔要旨、2026-12-17〕
[558] https://doi.org/10.1109/tcs.1975.1084079 — Ho・Ruehli・Brennan（1975）The modified nodal approach to network analysis（IEEE Trans. Circuits Syst. 22）（掘り下げL3-8） 〔要旨、2026-12-17〕
[559] https://doi.org/10.1016/0017-9310%2872%2990054-3 — Patankar・Spalding（1972）A calculation procedure for heat, mass and momentum transfer in three-dimensional parabolic flows（Int. J. Heat Mass Transfer 15）（掘り下げL3-8） 〔要旨、2026-12-17〕
### 掘り下げ資料で足した出典（最適化 L2-3・L2-4・L2-7、S140）

`book/deep-dive/optimization/` の L2-3・L2-4・L2-7 が引く（[342]・[422]・[501] は既存の番号を再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。

[570] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/cvodes/guide/source/Mathematics.rst — SUNDIALS v7.9.0 CVODES Mathematics Considered（Mathematics.rst。前進感度・随伴感度・チェックポイント。冒頭と随伴感度の節を読んだ。掘り下げ最適化 L2-3） 〔一部、2026-12-17〕
[571] https://doi.org/10.1175/1520-0493%281997%29125%3C3373%3AFDOAOA%3E2.0.CO%3B2 — Sirkes・Tziperman（1997）Finite Difference of Adjoint or Adjoint of Finite Difference?（Monthly Weather Review 125。書誌のみ。掘り下げ最適化 L2-3） 〔要旨、2026-12-17〕
[572] https://doi.org/10.1137/1.9780898717761 — Griewank・Walther（2008）Evaluating Derivatives（SIAM、第 2 版。書誌のみ。掘り下げ最適化 L2-3） 〔要旨、2026-12-17〕
[573] https://arxiv.org/abs/1502.05767 — Baydin ほか（2018）Automatic differentiation in machine learning: a survey（JMLR 18。arXiv の要旨のページのみ。掘り下げ最適化 L2-3） 〔要旨、2026-12-17〕
[574] https://doi.org/10.1016/S0378-4754%2800%2900270-6 — Sobol'（2001）Global sensitivity indices for nonlinear mathematical models and their Monte Carlo estimates（Math. Comput. Simul. 55。書誌のみ。掘り下げ最適化 L2-4） 〔要旨、2026-12-17〕
[575] https://doi.org/10.1016/j.cpc.2009.09.018 — Saltelli ほか（2010）Variance based sensitivity analysis of model output. Design and estimator for the total sensitivity index（Comput. Phys. Commun. 181。書誌のみ。掘り下げ最適化 L2-4） 〔要旨、2026-12-17〕
[576] https://doi.org/10.1016/S0010-4655%2898%2900154-4 — Jansen（1999）Analysis of variance designs for model output（Comput. Phys. Commun. 117。書誌のみ。掘り下げ最適化 L2-4） 〔要旨、2026-12-17〕
[577] https://raw.githubusercontent.com/SALib/SALib/v1.5.2/src/SALib/analyze/sobol.py — SALib v1.5.2 `analyze/sobol.py`（1 次・全効果の推定式。掘り下げ最適化 L2-4） 〔本文、2026-12-17〕
[578] https://raw.githubusercontent.com/SALib/SALib/v1.5.2/src/SALib/sample/sobol.py — SALib v1.5.2 `sample/sobol.py`（標本の行数 N(D+2)。掘り下げ最適化 L2-4） 〔本文、2026-12-17〕
[579] https://raw.githubusercontent.com/SALib/SALib/v1.5.2/src/SALib/test_functions/Ishigami.py — SALib v1.5.2 `test_functions/Ishigami.py`（Ishigami 関数と 1 次指数の値。掘り下げ最適化 L2-4） 〔本文、2026-12-17〕
[580] https://doi.org/10.1137/1.9780898718577 — Betts（2010）Practical Methods for Optimal Control and Estimation Using Nonlinear Programming（SIAM、第 2 版。書誌のみ。掘り下げ最適化 L2-7） 〔要旨、2026-12-17〕
[581] https://doi.org/10.1137/1.9780898719383 — Biegler（2010）Nonlinear Programming: Concepts, Algorithms, and Applications to Chemical Processes（SIAM。書誌のみ。掘り下げ最適化 L2-7） 〔要旨、2026-12-17〕
[582] https://doi.org/10.2514/3.20223 — Hargraves・Paris（1987）Direct trajectory optimization using nonlinear programming and collocation（J. Guidance, Control, and Dynamics 10。書誌のみ。掘り下げ最適化 L2-7） 〔要旨、2026-12-17〕
[583] https://doi.org/10.1137/16M1062569 — Kelly（2017）An Introduction to Trajectory Optimization: How to Do Your Own Direct Collocation（SIAM Review 59。書誌のみ。掘り下げ最適化 L2-7） 〔要旨、2026-12-17〕
[584] https://doi.org/10.1137/1.9781611971231 — Ascher・Mattheij・Russell（1995）Numerical Solution of Boundary Value Problems for Ordinary Differential Equations（SIAM。書誌のみ。掘り下げ最適化 L2-7） 〔要旨、2026-12-17〕

### 掘り下げ資料で足した出典（ソルバー L3-9、S141）

`book/deep-dive/solvers/` の L3-9 が引く（[174]・[361]・[371]・[374]・[377]・[450]・[457]・[543]・[544] は既存の番号を再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。文書・ソースは `curl -sL` で原文を取得して読んだ（`本文`）。

[600] https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.32/src/fmpy/simulation.py — FMPy v0.3.32 src/fmpy/simulation.py（イベントのあと毎回 `solver.reset`）（掘り下げ L3-9） 〔本文、2026-12-17〕
[601] https://api.github.com/repos/CATIA-Systems/FMPy/releases/tags/v0.3.30 — FMPy v0.3.30 のリリース（GitHub API。「Always reset solver after event」）（掘り下げ L3-9） 〔本文、2026-12-17〕
[602] https://precice.org/docs/fundamentals/overview/ — preCICE 文書: The preCICE documentation（overview。最小侵襲、既存のソルバーを結ぶ、LGPL3）（掘り下げ L3-9） 〔本文、2026-12-17〕
[603] https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html — SciPy 1.18.0 `scipy.integrate.solve_ivp`（`events`、ヤコビアン、ODE の系）（掘り下げ L3-9） 〔本文、2026-12-17〕
[604] https://specification.modelica.org/maint/3.6/functions.html — Modelica 言語仕様 3.6: Functions（§12.9 外部関数、外部オブジェクト）（掘り下げ L3-9） 〔本文、2026-12-17〕
[605] https://raw.githubusercontent.com/CATIA-Systems/FMPy/v0.3.26/LICENSE.txt — FMPy v0.3.26 LICENSE.txt（2-Clause BSD）（掘り下げ L3-9） 〔本文、2026-12-17〕

### 掘り下げ資料で足した出典（最適化 L2-5・L2-6・L2-8、S142）

`book/deep-dive/optimization/` の L2-5・L2-6・L2-8 が引く（[336]・[421] は既存の番号を再び引く。[640] は L2-6 と L2-8 が引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。

[625] https://doi.org/10.1201/b16018 — Gelman・Carlin・Stern・Dunson（2013）Bayesian Data Analysis, 3rd ed.（Chapman and Hall/CRC）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[626] https://doi.org/10.1063/1.1699114 — Metropolis ほか（1953）Equation of State Calculations by Fast Computing Machines（J. Chem. Phys. 21）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[627] https://doi.org/10.1093/biomet/57.1.97 — Hastings（1970）Monte Carlo sampling methods using Markov chains and their applications（Biometrika 57）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[628] https://doi.org/10.1214/aoap/1034625254 — Roberts・Gelman・Gilks（1997）Weak convergence and optimal scaling of random walk Metropolis algorithms（Ann. Appl. Probab. 7）（書誌と要旨（Crossref の API の応答。次元が無限大の極限と最適な受理率 0.234 を述べる）。Project Euclid の本文は、ボット確認の応答で未取得。`2.38/√d` は数値実験で確かめた。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[629] https://doi.org/10.1214/ss/1177011136 — Gelman・Rubin（1992）Inference from Iterative Simulation Using Multiple Sequences（Statistical Science 7）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[630] https://doi.org/10.1214/ss/1177011137 — Geyer（1992）Practical Markov Chain Monte Carlo（Statistical Science 7）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[631] https://doi.org/10.18637/jss.v076.i01 — Carpenter ほか（2017）Stan: A Probabilistic Programming Language（J. Stat. Softw. 76）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[632] https://doi.org/10.7717/peerj-cs.55 — Salvatier・Wiecki・Fonnesbeck（2016）Probabilistic programming in Python using PyMC3（PeerJ Computer Science 2）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[633] https://doi.org/10.1007/b138659 — Kaipio・Somersalo（2005）Statistical and Computational Inverse Problems（Springer）（書誌のみ。掘り下げ最適化 L2-5） 〔要旨、2026-12-17〕
[634] https://gaussianprocess.org/gpml/ — Rasmussen・Williams（2006）Gaussian Processes for Machine Learning（MIT Press）（本のページの紹介文のみ。掘り下げ最適化 L2-6） 〔要旨、2026-12-17〕
[635] https://doi.org/10.1023/A:1008306431147 — Jones・Schonlau・Welch（1998）Efficient Global Optimization of Expensive Black-Box Functions（J. Global Optim. 13）（書誌のみ。掘り下げ最適化 L2-6） 〔要旨、2026-12-17〕
[636] https://arxiv.org/abs/0912.3995 — Srinivas・Krause・Kakade・Seeger（2010）Gaussian Process Optimization in the Bandit Setting: No Regret and Experimental Design（arXiv 0912.3995）（arXiv の要旨のページのみ。掘り下げ最適化 L2-6） 〔要旨、2026-12-17〕
[637] https://doi.org/10.1109/JPROC.2015.2494218 — Shahriari ほか（2016）Taking the Human Out of the Loop: A Review of Bayesian Optimization（Proc. IEEE 104）（書誌のみ。掘り下げ最適化 L2-6） 〔要旨、2026-12-17〕
[638] https://arxiv.org/abs/1301.1942 — Wang ほか（2013）Bayesian Optimization in High Dimensions via Random Embeddings（arXiv 1301.1942）（arXiv の要旨のページのみ。掘り下げ最適化 L2-6） 〔要旨、2026-12-17〕
[639] https://arxiv.org/abs/1807.02811 — Frazier（2018）A Tutorial on Bayesian Optimization（arXiv 1807.02811）（arXiv の要旨のページのみ。掘り下げ最適化 L2-6） 〔要旨、2026-12-17〕
[640] https://optuna.readthedocs.io/en/stable/reference/samplers/generated/optuna.samplers.NSGAIISampler.html — Optuna 5.1.0 documentation: optuna.samplers.NSGAIISampler（`NSGAIISampler` の既定値と、目次の `GPSampler`。掘り下げ最適化 L2-6・L2-8） 〔本文、2026-12-17〕
[641] https://doi.org/10.1109/4235.797969 — Zitzler・Thiele（1999）Multiobjective evolutionary algorithms: a comparative case study and the strength Pareto approach（IEEE Transactions on Evolutionary Computation 3）（書誌のみ。掘り下げ最適化 L2-8） 〔要旨、2026-12-17〕
[642] https://pymoo.org/algorithms/moo/nsga2.html — pymoo 0.6.2 documentation: NSGA-II: Non-dominated Sorting Genetic Algorithm（前線ごとの生き残り・混雑距離・トーナメント選択。掘り下げ最適化 L2-8） 〔本文、2026-12-17〕
[643] https://raw.githubusercontent.com/anyoptimization/pymoo/0.6.1.3/pymoo/algorithms/moo/nsga2.py — pymoo 0.6.1.3 `pymoo/algorithms/moo/nsga2.py`（GitHub）（`SBX(eta=15, prob=0.9)`・`PM(eta=20)`の既定。掘り下げ最適化 L2-8） 〔本文、2026-12-17〕

### 掘り下げ資料で足した出典（最適化 L3-2・L3-5・L3-8、S144）

`book/deep-dive/optimization/` のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。

[660] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_4_common_schema.adoc — FMI 3.0.2 共通スキーマ（2_4_common_schema.adoc。`canGetAndSetFMUState`・`providesDirectionalDerivatives`・`providesAdjointDerivatives`・`tunable`）（掘り下げ最適化 L3-2） 〔本文、2026-12-17〕
[661] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/2_2_common_mechanisms.adoc — FMI 3.0.2 共通の仕組み（2_2_common_mechanisms.adoc。FMU 状態、方向微分・随伴微分）（掘り下げ最適化 L3-2） 〔本文、2026-12-17〕
[662] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/Template/CodegenFMU2.tpl — OpenModelica v1.27.2 CodegenFMU2.tpl（FMI 2.0 CS のフラグ）（掘り下げ最適化 L3-2） 〔本文、2026-12-17〕
[663] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/Template/CodegenFMUCommon.tpl — OpenModelica v1.27.2 CodegenFMUCommon.tpl（ME のフラグ）（掘り下げ最適化 L3-2） 〔本文、2026-12-17〕
[664] https://raw.githubusercontent.com/OpenModelica/OMSens/master/README.md — OMSens README（GitHub）（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[665] https://raw.githubusercontent.com/OpenModelica/OMPython/master/README.md — OMPython README（GitHub）（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[666] https://raw.githubusercontent.com/OpenModelica/OMSens_Qt/master/README.md — OMSens_Qt README（GitHub）（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[667] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/systemidentification.html — OpenModelica 利用者の手引き 1.27: System Identification（OMSysIdent）（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[668] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/systemidentification.html — OpenModelica 利用者の手引き latest（v2.0.0-dev）: System Identification（OMSysIdent）（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[669] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/ompython.html — OpenModelica 利用者の手引き 1.27: OMPython（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[670] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/ompython.html — OpenModelica 利用者の手引き latest（v2.0.0-dev）: OMPython（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[671] https://api.github.com/repos/OpenModelica/OMSens — GitHub REST API: OpenModelica/OMSens（ほかの OpenModelica 組織のリポジトリも同じ形の URL）（掘り下げ最適化 L3-5） 〔本文、2026-12-17〕
[672] https://ibpsa.github.io/project1-boptest/ — BOPTEST の公式サイト（RTE・テストケース・KPI）（掘り下げ最適化 L3-8） 〔本文、2026-12-17〕
[673] https://ibpsa.github.io/project1-boptest/docs-design/core_kpi.html — BOPTEST 設計仕様: Core KPI Specification and Calculation（掘り下げ最適化 L3-8） 〔本文、2026-12-17〕
[674] https://api.github.com/repos/ibpsa/project1-boptest — GitHub REST API: ibpsa/project1-boptest（状態と `testcases/` の一覧）（掘り下げ最適化 L3-8） 〔本文、2026-12-17〕
[675] https://raw.githubusercontent.com/lbl-srg/GenOpt/master/README.md — GenOpt README（GitHub）（掘り下げ最適化 L3-8） 〔本文、2026-12-17〕
[676] https://raw.githubusercontent.com/lbl-srg/GenOpt/master/documentation/manual.pdf — GenOpt マニュアル 3.1.1（manual.pdf）（掘り下げ最適化 L3-8） 〔一部、2026-12-17〕

### 掘り下げ資料で足した出典（最適化 L3-6・L3-7、S146）

`book/deep-dive/optimization/` の L3-6・L3-7 が引く。[336]・[470]・[477]・[478]・[577]・[578]・[640]・[642]・[643] は既存の番号を再び引く。章ではないので、件数の表の「主軸の章が引く」には数えない。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [710]〜[759] は、すべて使った（[759] は S151 で足した）。
[710] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_minimize.py — SciPy v1.18.1 `optimize/_minimize.py`（`minimize` の method の一覧、method が None のときの選び方（制約があれば SLSQP、境界だけなら L-BFGS-B、どちらも無ければ BFGS）、`tol` が各 method の許容誤差に配られること。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[711] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_optimize.py — SciPy v1.18.1 `optimize/_optimize.py`（Nelder–Mead の既定（`xatol`・`fatol` 1e-4、`adaptive=False`、係数 1・2・0.5・0.5）、BFGS の既定（`gtol` 1e-5、無限大ノルム、強 Wolfe 条件の直線探索）、差分の刻み `_epsilon`。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[712] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_lsq/least_squares.py — SciPy v1.18.1 `optimize/_lsq/least_squares.py`（`least_squares` の既定（`method='trf'`、`ftol`・`xtol`・`gtol` 1e-8、`loss='linear'`、`jac='2-point'`）と method の説明。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[713] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_differentialevolution.py — SciPy v1.18.1 `optimize/_differentialevolution.py`（`differential_evolution` の既定（`best1bin`、`popsize` 15、`tol` 0.01、`mutation` (0.5, 1)、`recombination` 0.7、`init='latinhypercube'`、`polish=True`）と収束の判定。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[714] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_dual_annealing.py — SciPy v1.18.1 `optimize/_dual_annealing.py`（`dual_annealing` の既定（`maxiter` 1000、`initial_temp` 5230、`restart_temp_ratio` 2e-5、`visit` 2.62、`accept` -5.0）と、局所探索に L-BFGS-B を使うこと。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[715] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_shgo.py — SciPy v1.18.1 `optimize/_shgo.py`（`shgo` の既定（`n` 100、`iters` 1、`sampling_method='simplicial'`）と、標本の方法 `sobol`・`halton`。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[716] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/stats/_qmc.py — SciPy v1.18.1 `stats/_qmc.py`（`scipy.stats.qmc` の `Sobol`（`scramble=True` が既定、2 のべき乗の個数が望ましい）と `LatinHypercube`（`scramble=True`、`strength=1`、`optimization=None`）、`Halton`・`PoissonDisk`。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[717] https://api.github.com/repos/scipy/scipy — SciPy の保守の状態（GitHub の API）（`archived` と最後の push、最新のリリース。PyPI 側は [470]。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[718] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/README.rst — SALib v1.6.0 README（手法の一覧（Sobol・Morris・eFAST・RBD-FAST・Delta・DGSM・Shapley・HDMR・PAWN など）と、`saltelli.sample`・`sobol.analyze` の例。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[719] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/morris/morris.py — SALib v1.6.0 `sample/morris/morris.py`（Morris の標本（`num_levels` 4、`optimal_trajectories`、`local_optimization`）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[720] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/analyze/morris.py — SALib v1.6.0 `analyze/morris.py`（Morris の解析（`mu`・`mu_star`・`sigma`・`mu_star_conf`、`num_resamples` 100、`conf_level` 0.95、`num_levels` 4）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[721] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/util/__init__.py — SALib v1.6.0 `util/__init__.py`（`_compute_delta`（`num_levels / (2 (num_levels - 1))`）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[722] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/sobol.py — SALib v1.6.0 `sample/sobol.py`（Sobol 指数の標本（`calc_second_order` が既定で真、行数 `N(2D+2)` または `N(D+2)`、`scramble=True`、内部で `scipy.stats.qmc.Sobol`）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[723] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/analyze/sobol.py — SALib v1.6.0 `analyze/sobol.py`（1 次・全効果の推定式（`first_order`・`total_order`）、分散は `A` と `B` を合わせた `np.var`、`num_resamples` 100。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[724] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/saltelli.py — SALib v1.6.0 `sample/saltelli.py`（`saltelli.sample` が 1.4.6 から非推奨と書くこと。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[725] https://raw.githubusercontent.com/SALib/SALib/v1.6.0/src/SALib/sample/latin.py — SALib v1.6.0 `sample/latin.py`（ラテン超方格の標本（各軸を N 区間に切り、区間の中で一様に取り、軸ごとに並べ替える）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[726] https://pypi.org/pypi/SALib/json — SALib の保守の状態（PyPI の JSON と GitHub の API）（PyPI の最新 1.6.0（2026-09-19）、GitHub の最新リリース v1.5.2 との食い違い、`archived` と最後の push。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[727] https://raw.githubusercontent.com/pydoe/pydoe/v1.8.0/README.md — pyDOE v1.8.0 README（機能の一覧（`fullfact`・`lhs`・Sobol 列など）。GitHub の所在は pydoe/pydoe。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[728] https://raw.githubusercontent.com/pydoe/pydoe/v1.8.0/pydoe/space_filling/stochastic/lhs.py — pyDOE v1.8.0 `space_filling/stochastic/lhs.py`（`lhs(n, samples=None, criterion=None, iterations=None, ..., seed=None)` の引数の順と既定。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[729] https://raw.githubusercontent.com/pydoe/pydoe/v1.8.0/pydoe/factorial/factorial.py — pyDOE v1.8.0 `factorial/factorial.py`（`fullfact(levels)`（水準の数の配列から全組合せ）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[730] https://pypi.org/pypi/pyDOE/json — pyDOE の保守の状態（PyPI の JSON と GitHub の API）（pyDOE 1.8.0（2026-11-27）、GitHub の所在 pydoe/pydoe、最後の push。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[731] https://pypi.org/pypi/pyDOE2/json — pyDOE2 の保守の状態（PyPI の JSON と GitHub の API）（pyDOE2 1.3.0（2020-01-27）、GitHub clicumu/pyDOE2 の最後の push 2023-10-13、pydoe/pydoe の fork。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[732] https://pypi.org/pypi/pyDOE3/json — pyDOE3 の保守の状態（PyPI の JSON と GitHub の API）（pyDOE3 1.6.2（2026-01-12）、GitHub relf/pyDOE3 は archived。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[733] https://raw.githubusercontent.com/optuna/optuna/v5.1.0/README.md — Optuna v5.1.0 README（`objective(trial)`・`trial.suggest_float`・`study.optimize` の例。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[734] https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/__init__.py — Optuna v5.1.0 `samplers/__init__.py`（サンプラーの一覧（`TPESampler`・`CmaEsSampler`・`GPSampler`・`NSGAIISampler`・`NSGAIIISampler`・`QMCSampler`・`GridSampler`・`RandomSampler`・`BruteForceSampler` ほか）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[735] https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/study/study.py — Optuna v5.1.0 `study/study.py`（サンプラーを指定しないときの既定（`TPESampler`）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[736] https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_tpe/sampler.py — Optuna v5.1.0 `samplers/_tpe/sampler.py`（`TPESampler` の既定（`n_startup_trials` 10、`n_ei_candidates` 24、`seed` None、`multivariate`）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[737] https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/nsgaii/_sampler.py — Optuna v5.1.0 `samplers/nsgaii/_sampler.py`（`NSGAIISampler` の既定（`population_size` 50、`crossover_prob` 0.9、`swapping_prob` 0.5、交叉は一様交叉、突然変異は独立にサンプル）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[738] https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_gp/sampler.py — Optuna v5.1.0 `samplers/_gp/sampler.py`（`GPSampler` の既定（`n_startup_trials` 10、`deterministic_objective=False`）と、Matérn 2.5 の核・logEI・周辺対数尤度の最大化。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[739] https://raw.githubusercontent.com/optuna/optuna/v5.1.0/optuna/samplers/_qmc.py — Optuna v5.1.0 `samplers/_qmc.py`（`QMCSampler` の既定（`qmc_type="sobol"`、`scramble=False`）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[740] https://pypi.org/pypi/optuna/json — Optuna の保守の状態（PyPI の JSON と GitHub の API）（Optuna 5.1.0（2026-11-16）、MIT、`archived` と最後の push。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[741] https://raw.githubusercontent.com/anyoptimization/pymoo/0.6.2/pymoo/algorithms/moo/nsga2.py — pymoo 0.6.2 `pymoo/algorithms/moo/nsga2.py`（GitHub）（`NSGA2` の既定（`pop_size=100`、`SBX(eta=15, prob=0.9)`、`PM(eta=20)`）。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[742] https://pypi.org/pypi/pymoo/json — pymoo の保守の状態（PyPI の JSON と GitHub の API）（pymoo 0.6.2（2026-06-28）、Apache-2.0。GitHub の API は anyoptimization/pymoo を the-dual-space/pymoo に転送。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[743] https://pypi.org/pypi/scikit-optimize/json — scikit-optimize の保守の状態（PyPI の JSON と GitHub の API）（PyPI 0.10.2（2024-06-04）の project_urls は holgern/scikit-optimize を指す。scikit-optimize/scikit-optimize は archived。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[744] https://www.3ds.com/products/catia/dymola/model-design-tools — Dymola Model Design Tools（3ds.com の製品のページ）（Dymola の設計ツールの 3 つの節（Sweeping Parameters・Design Optimization・Model Calibration）の説明。製品紹介で、手引きではない。版は不明。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[745] https://help.modelon.com/latest/reference/oct/ — Modelon Help Center: OPTIMICA Compiler Toolkit（OCT の動的最適化（直接選点法と IPOPT、`n_e` 50・`n_cp` 3・`LGR`）と、導関数を使わない較正（Nelder–Mead 法）。Help Center v10.27.0。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[746] https://help.modelon.com/latest/library_documentation/users_guide/calibration/general_information/ — Modelon Help Center: Calibration（Modelon Impact のライブラリ）（Calibration ライブラリは Nelder–Mead 法だけ、beta 版、時間依存の較正は未対応。Help Center v10.27.0。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[747] https://help.modelon.com/latest/articles/how_to_parameter_sweep/ — Modelon Help Center: Parameter sweeps（パラメータ掃引の方法（Value・Range・Choices）と、全組合せを実行すること。Help Center v10.27.0。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[748] https://www.mathworks.com/help/sldo/getting-started-with-simulink-design-optimization.html — MathWorks: Get Started with Simulink Design Optimization（機能の一覧（パラメータ推定・応答の最適化・感度解析・Monte Carlo・実験計画）。R2026b の表示。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[749] https://www.mathworks.com/help/sldo/ug/how-the-optimization-algorithm-formulates-minimization-problems.html — MathWorks: How the Optimization Algorithm Formulates Minimization Problems（3 つの方法（Gradient Descent は fmincon、Simplex Search は fminsearch と fminbnd、Pattern Search は patternsearch）と、勾配を数値の摂動で作る式。R2026b の表示。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[750] https://www.mathworks.com/help/sldo/ref/sdo.optimizeoptions.html — MathWorks: sdo.OptimizeOptions（`Method` の選択肢（`fmincon` が最適化の既定、`lsqnonlin` がパラメータ推定の既定、`fminsearch`・`patternsearch`・`paretosearch`・`surrogateopt`）。R2026b の表示。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[751] https://www.mathworks.com/help/sldo/ref/sdo.sample.html — MathWorks: sdo.sample（標本の方法（格子の `exhaustive`、`lhs`）。R2026b の表示。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[752] https://www.mathworks.com/help/optim/ug/optimization-decision-table.html — MathWorks: Optimization Decision Table（Optimization Toolbox の解法の選び方の表（`fminsearch`・`fminunc`・`fmincon`・`lsqnonlin`・`lsqcurvefit`・`linprog`・`quadprog`）。R2026b の表示。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[753] https://www.mathworks.com/help/gads/table-for-choosing-a-solver.html — MathWorks: Table for Choosing a Solver（Global Optimization Toolbox）（問題の性質ごとの推奨（`GlobalSearch`・`MultiStart`・`patternsearch`・`surrogateopt`、そのほか `ga`・`particleswarm`）。R2026b の表示。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[754] https://www.mathworks.com/help/gads/gamultiobj.html — MathWorks: gamultiobj（多目的の遺伝的アルゴリズム（制御つきエリート戦略の GA、NSGA-II の変種）。R2026b の表示。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[755] https://reference.wolfram.com/language/ref/SystemModelParametricSimulate.html — Wolfram: SystemModelParametricSimulate（パラメータを引数にして、モデルをシミュレーションする関数。2018 年（11.3）導入、2022 年（13.2）更新。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[756] https://reference.wolfram.com/language/ref/SystemModelSimulateSensitivity.html — Wolfram: SystemModelSimulateSensitivity（パラメータへの感度のシミュレーションと、`Method -> {"Sensitivity" -> "WSM"}`（CVODES）。2018 年（11.3）導入。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[757] https://reference.wolfram.com/language/ref/NMinimize.html — Wolfram: NMinimize（大域的な数値最小化。Method の選択肢（`NelderMead`・`DifferentialEvolution`・`SimulatedAnnealing`・`RandomSearch`）。2003 年導入、2007 年更新。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[758] https://reference.wolfram.com/language/ref/FindFit.html — Wolfram: FindFit（当てはめ。Method の選択肢（`LevenbergMarquardt`・`Newton`・`QuasiNewton`・`ConjugateGradient`・`PrincipalAxis`・`NMinimize`）。2003 年導入、2007 年更新。掘り下げ最適化 L3-7） 〔本文、2026-12-17〕
[759] https://www.mathworks.com/help/sldo/ug/optimization-problem-formulation-for-parameter-estimation.html — MathWorks: How the Software Formulates Parameter Estimation as an Optimization Problem（パラメータ推定の最適化法 4 つ（Nonlinear Least Squares の `lsqnonlin`・Gradient Descent の `fmincon`・Simplex Search の `fminsearch`・Pattern Search の `patternsearch`）。R2026b。掘り下げ最適化 L3-7、S146 の宿題を S151 で取得） 〔本文、2026-12-17〕

### 掘り下げ資料で足した出典（ソルバー L1-9・L1-10・L2-9・L2-10・L3-10、S156）

`book/deep-dive/solvers/` の L1-9・L1-10・L2-9・L2-10・L3-10 が引く（[309]・[310]・[313]・[316]・[318]・[322]・[359]〜[361]・[367]・[407] は既存の番号を再び引く。台帳の確認日は S156 では更新していない）。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の文書・ソースは `curl -sL` で原文を取得して読んだ（`本文`）。Wikipedia は二次情報。論文・教科書は Crossref の API で題名・著者・誌名・年・ページを確かめた書誌だけで、本文は読んでいない（`要旨`）。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [780]〜[819] のうち、[792]〜[819] は S159 の節で使った。S156 の節の欠番はない。

[780] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/ida/guide/source/Usage/index.rst — IDA Usage（`IDAGetDky` の範囲、`IDACalcIC` の 2 つの方式（`IDA_YA_YDP_INIT`・`IDA_Y_INIT`）。掘り下げ L2-9・L1-9） 〔本文、2026-12-17〕
[781] https://specification.modelica.org/maint/3.6/synchronous-language-elements.html — Modelica 仕様 3.6: Synchronous Language Elements（`Clock` の構成子、`previous`・`sample`・`hold`、`SolverMethod` の標準名、クロックのティックは積分器が着く刻みでイベントではないこと。掘り下げ L1-10・L3-10） 〔本文、2026-12-17〕
[782] https://specification.modelica.org/maint/3.6/operators-and-expressions.html — Modelica 仕様 3.6: Operators and Expressions（`sample(start, interval)` が時間イベントを起こすこと、`homotopy(actual, simplified)`。掘り下げ L1-9・L1-10） 〔本文、2026-12-17〕
[783] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/shared/sunlinsol/SUNLinSol_KLU.rst — SUNLinSol_KLU（KLU の並べ替え（AMD・COLAMD・CHOLAMD・自然・利用者の順）、既定 COLAMD、記号的な分解と数値の分解、ピボットを使い回す再分解。掘り下げ L2-10） 〔本文、2026-12-17〕
[784] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/shared/sunlinsol/SUNLinSol_SPGMR.rst — SUNLinSol_SPGMR（スケール・前処理つき GMRES、基底の本数 `maxl`、再始動の回数、前処理の左・右・両側。掘り下げ L2-10） 〔本文、2026-12-17〕
[785] https://en.wikipedia.org/wiki/Hardware-in-the-loop_simulation — Hardware-in-the-loop simulation（Wikipedia）（HIL の定義、環境が決定論的でなければならないこと、OS の遅れ。二次情報。掘り下げ L3-10） 〔本文、2026-12-17〕
[786] https://doi.org/10.1090/S0025-5718-1986-0815836-3 — Shampine「Some practical Runge-Kutta formulas」（Math. Comp. 46(173)、1986。書誌のみ。掘り下げ L2-9） 〔要旨、2026-12-17〕
[787] https://doi.org/10.1137/0907058 — Saad・Schultz「GMRES: A Generalized Minimal Residual Algorithm for Solving Nonsymmetric Linear Systems」（SIAM J. Sci. Stat. Comput. 7(3)、1986。書誌のみ。掘り下げ L2-10） 〔要旨、2026-12-17〕
[788] https://doi.org/10.1137/1.9780898718003 — Saad『Iterative Methods for Sparse Linear Systems』（SIAM、2003。書誌のみ。掘り下げ L2-10） 〔要旨、2026-12-17〕
[789] https://doi.org/10.1145/1824801.1824814 — Davis・Palamadai Natarajan「Algorithm 907: KLU, A Direct Sparse Solver for Circuit Simulation Problems」（ACM TOMS 37(3)、2010。書誌のみ。掘り下げ L2-10） 〔要旨、2026-12-17〕
[790] https://doi.org/10.1145/800195.805928 — Cuthill・McKee「Reducing the bandwidth of sparse symmetric matrices」（Proc. 24th National Conference of the ACM、1969。書誌のみ。掘り下げ L2-10） 〔要旨、2026-12-17〕
[791] https://doi.org/10.1137/1.9780898718881 — Davis『Direct Methods for Sparse Linear Systems』（SIAM、2006。書誌のみ。掘り下げ L2-10） 〔要旨、2026-12-17〕

### 掘り下げ資料で足した出典（ソルバー L1-11・L2-11・L2-12・L3-11・L3-12、S159）

`book/deep-dive/solvers/` の L1-11・L2-11・L2-12・L3-11・L3-12 が引く（[33]・[309]・[310]・[314]・[322]・[323]・[367]・[469]・[475]・[570]・[756]・[782] は既存の番号を再び引く。台帳の確認日は S159 では更新していない）。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の文書・ソースは `curl -sL` で原文を取得して読んだ（`本文`。長い文書で該当の部分だけ読んだものは `一部`）。論文・教科書は Crossref の API で題名・著者・誌名・年・ページを確かめた書誌だけで、本文は読んでいない（`要旨`）。`jmodelica.org` と `www.simulationx.com` の入口は 403 で取得できず、番号を付けていない。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [792]〜[819] は、すべて使った。

[792] https://raw.githubusercontent.com/scipy/scipy/main/scipy/integrate/_ivp/radau.py — SciPy radau.py（`Radau`。main の版）（Radau IIA の 5 次、3 次の埋め込み式、係数 A の固有分解（実数 1 つと複素 1 つの LU）。掘り下げ L2-11） 〔一部、2026-12-17〕
[793] https://raw.githubusercontent.com/SciML/DiffEqDocs.jl/master/docs/src/solvers/sde_solve.md — SciML DiffEqDocs: SDE Solvers（sde_solve.md。master の版）（SDE ソルバーの一覧、`EM` は強い意味で 0.5 次。掘り下げ L1-11） 〔一部、2026-12-17〕
[794] https://raw.githubusercontent.com/SciML/DiffEqDocs.jl/master/docs/src/solvers/ode_solve.md — SciML DiffEqDocs: ODE Solvers（ode_solve.md。master の版）（RadauIIA・Rosenbrock・KenCarp の一覧と用途。掘り下げ L2-11） 〔一部、2026-12-17〕
[795] https://raw.githubusercontent.com/SciML/DiffEqDocs.jl/master/docs/src/solvers/dde_solve.md — SciML DiffEqDocs: DDE Solvers（dde_solve.md。master の版）（`MethodOfSteps` と内側の ODE 積分器の選び方。掘り下げ L1-11） 〔一部、2026-12-17〕
[796] https://doi.org/10.1093/comjnl/5.4.329 — Rosenbrock「Some general implicit processes for the numerical solution of differential equations」（The Computer Journal 5(4)、1963。書誌のみ）（掘り下げ L2-11） 〔要旨、2026-12-17〕
[797] https://doi.org/10.1137/S1064827597326651 — Verwer ほか「A Second-Order Rosenbrock Method Applied to Photochemical Dispersion Problems」（SIAM J. Sci. Comput. 20(4)、1999。書誌のみ）（掘り下げ L2-11） 〔要旨、2026-12-17〕
[798] https://doi.org/10.1016/S0168-9274%2897%2900056-1 — Ascher・Ruuth・Spiteri「Implicit-explicit Runge-Kutta methods for time-dependent partial differential equations」（Appl. Numer. Math. 25(2-3)、1997。書誌のみ）（掘り下げ L2-11） 〔要旨、2026-12-17〕
[799] https://doi.org/10.1137/S0036144500378302 — Higham「An Algorithmic Introduction to Numerical Simulation of Stochastic Differential Equations」（SIAM Review 43(3)、2001。書誌のみ）（掘り下げ L1-11） 〔要旨、2026-12-17〕
[800] https://doi.org/10.1007/978-3-662-12616-5 — Kloeden・Platen『Numerical Solution of Stochastic Differential Equations』（Springer、1992。書誌のみ）（掘り下げ L1-11） 〔要旨、2026-12-17〕
[801] https://doi.org/10.1093/acprof:oso/9780198506546.001.0001 — Bellen・Zennaro『Numerical Methods for Delay Differential Equations』（Oxford University Press、2003。書誌のみ）（掘り下げ L1-11） 〔要旨、2026-12-17〕
[802] https://doi.org/10.1007/978-3-662-09017-6 — Hundsdorfer・Verwer『Numerical Solution of Time-Dependent Advection-Diffusion-Reaction Equations』（Springer、2003。書誌のみ）（掘り下げ L1-11） 〔要旨、2026-12-17〕
[803] https://doi.org/10.1016/S0168-9274%2800%2900055-6 — Shampine・Thompson「Solving DDEs in Matlab」（Appl. Numer. Math. 37(4)、2001。書誌のみ）（掘り下げ L1-11） 〔要旨、2026-12-17〕
[804] https://doi.org/10.1137/S1064827501380630 — Cao・Li・Petzold・Serban「Adjoint Sensitivity Analysis for Differential-Algebraic Equations: The Adjoint DAE System and Its Numerical Solution」（SIAM J. Sci. Comput. 24(3)、2003。書誌のみ）（掘り下げ L2-12） 〔要旨、2026-12-17〕
[805] https://doi.org/10.1016/0168-9274%2895%2900117-4 — Maly・Petzold「Numerical methods and software for sensitivity analysis of differential-algebraic systems」（Appl. Numer. Math. 20(1-2)、1996。書誌のみ）（掘り下げ L2-12） 〔要旨、2026-12-17〕
[806] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/idas/guide/source/Mathematics.rst — SUNDIALS v7.9.0 IDAS Mathematics Considered（Mathematics.rst。前進感度の節の冒頭と、感度の右辺の評価の節）（掘り下げ L2-12） 〔一部、2026-12-17〕
[807] https://raw.githubusercontent.com/SciML/DiffEqGPU.jl/master/README.md — SciML DiffEqGPU.jl の README（master の版。GPU の 2 つの使い方、対応する GPU）（掘り下げ L3-11） 〔一部、2026-12-17〕
[808] https://doi.org/10.1145/1465482.1465560 — Amdahl「Validity of the single processor approach to achieving large scale computing capabilities」（AFIPS '67 Spring。書誌のみ）（掘り下げ L3-11） 〔要旨、2026-12-17〕
[809] https://doi.org/10.1016/S0764-4442%2800%2901793-6 — Lions・Maday・Turinici「Résolution d'EDP par un schéma en temps «pararéel »」（C. R. Acad. Sci. Paris, Sér. I 332(7)、2001。書誌のみ）（掘り下げ L3-11） 〔要旨、2026-12-17〕
[810] https://raw.githubusercontent.com/LLNL/sundials/v7.9.0/doc/shared/nvectors/NVector_CUDA.rst — SUNDIALS v7.9.0: NVECTOR_CUDA（NVector_CUDA.rst。冒頭の説明）（掘り下げ L3-11） 〔一部、2026-12-17〕
[811] https://help.scilab.org/docs/2027.0.0/en_US/Comparisons.html — Scilab ヘルプ 2027.0.0: Xcos の Comparisons（ソルバーの族の分類と助言）（掘り下げ L3-12） 〔本文、2026-12-17〕
[812] https://help.scilab.org/docs/6.1.1/en_US/scicos_params.html — Scilab ヘルプ 6.1.1: scicos_params（`tol` ベクトル）（掘り下げ L3-12） 〔本文、2026-12-17〕
[813] https://doc.simulationx.com/4.3/1033/Content/Simulation/SolverSettings.htm — SimulationX 4.3: Explanation of Solvers Settings（ESI ITI の公式文書）（掘り下げ L3-12） 〔本文、2026-12-17〕
[814] https://doc.simulationx.com/4.3/1033/Content/Simulation/TransientSimulationInTheTimeDomain.htm — SimulationX 4.3: Time Domain Simulation (Transient Simulation)（ESI ITI の公式文書）（掘り下げ L3-12） 〔本文、2026-12-17〕
[815] http://doc.simulationx.com/4.0/1033/Content/06_Computations/CVODE.htm — SimulationX 4.0: CVODE（ESI ITI の公式文書。版 4.0）（掘り下げ L3-12・L3-11） 〔本文、2026-12-17〕
[816] https://cache.industry.siemens.com/dl/files/061/109814061/att_1125959/v1/Manual_Amesim_VC_Example_V100.pdf — Siemens「Virtual Commissioning with Simcenter Amesim Models」（Entry-ID 109814061、V1.0、2023 年 1 月。PDF）（掘り下げ L3-12） 〔一部、2026-12-17〕
[817] https://api.github.com/repos/modelon-community/Assimulo/releases/latest — GitHub API: modelon-community/Assimulo の最新の release（Assimulo-3.9.0、2026-11-20）（掘り下げ L3-12） 〔本文、2026-12-17〕
[818] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Noise.mo — Modelica Standard Library 4.1.0: Modelica/Blocks/Noise.mo（`BandLimitedWhiteNoise` の `when sample(...)`）（掘り下げ L1-11） 〔一部、2026-12-17〕
[819] https://api.github.com/repos/modelon-community/PyFMI/releases/latest — GitHub API: modelon-community/PyFMI の最新の release（PyFMI-2.24.0、2026-11-23）（掘り下げ L3-12） 〔本文、2026-12-17〕

### 付録 A（Notebook）で足した出典（S162）

`book/appendix/notebooks/` の 4 ページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。公式の文書・API・ソースは `curl -sL` で原文を取得して読んだ（`本文`。[884]・[885] は S168 の監査で追加）。nbclient のページは目次と見出しだけ確かめた（`一部`）。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [870]〜[899] のうち、[884]・[885] は S168 の監査が足し、[886]〜[899] は使っていない。

[870] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/omnotebook.html — OpenModelica User's Guide: OMNotebook with DrModelica and DrControl（latest）（セルの種類、Shift+Enter で omc に送る、`.onb` は XML、Mathematica と非互換、DrControl の置き場。付録 A） 〔本文、2026-12-17〕
[871] https://api.github.com/repos/OpenModelica/OMNotebook — GitHub API: OpenModelica/OMNotebook（単独のリポジトリは archived、最後の push は 2019-03-20。付録 A） 〔本文、2026-12-17〕
[872] https://api.github.com/repos/OpenModelica/OpenModelica/commits?path=OMNotebook&since=2025-12-17T00:00:00Z&per_page=100 — GitHub API: OpenModelica/OpenModelica の `OMNotebook/` を触るコミット（過去 1 年に 99 件、最新は 2026-12-10。題に [OMNotebook] を持つ機能・修正が 2026-10 にある。付録 A） 〔本文、2026-12-17〕
[873] https://raw.githubusercontent.com/JuliaLang/IJulia.jl/master/README.md — IJulia.jl の README（master）（kernelspec の導入、Jupyter が無いとき Conda.jl で入れる。付録 A） 〔本文、2026-12-17〕
[874] https://api.github.com/repos/JuliaLang/IJulia.jl/releases/latest — GitHub API: JuliaLang/IJulia.jl の最新の release（v1.34.5、2026-12-03）（最新の版 v1.34.5（2026-12-03）。付録 A） 〔本文、2026-12-17〕
[875] https://ijulia.org/stable/manual/installation/ — IJulia のマニュアル: Installation（`JUPYTER_DATA_DIR`、`ENV["JUPYTER"]`、既定の kernelspec の `--project=@.`、`installkernel`。付録 A） 〔本文、2026-12-17〕
[876] https://nbformat.readthedocs.io/en/latest/format_description.html — nbformat: The Notebook file format（`execution_count`（整数か null）、4.5 以降のセルの `id`。付録 A） 〔本文、2026-12-17〕
[877] https://nbclient.readthedocs.io/en/latest/client.html — nbclient: Executing notebooks（ノートをコードから実行するライブラリ。目次と見出しだけ確認。付録 A） 〔一部、2026-12-17〕
[878] https://jupyter-client.readthedocs.io/en/latest/kernels.html — jupyter_client: Kernel specs（`kernel.json` と `argv`、`JUPYTER_PATH` からも探される。付録 A） 〔本文、2026-12-17〕
[879] https://pkgdocs.julialang.org/v1/toml-files/ — Pkg.jl: Project.toml and Manifest.toml（Manifest は同じ環境を作り直せる正確な記録。付録 A） 〔本文、2026-12-17〕
[880] https://pkgdocs.julialang.org/v1/environments/ — Pkg.jl: Working with Environments（`instantiate` は欠けたパッケージを入れて事前コンパイルする。付録 A） 〔本文、2026-12-17〕
[881] https://api.github.com/repos/JuliaLang/IJulia.jl — GitHub API: JuliaLang/IJulia.jl（ライセンス MIT、アーカイブされていない。付録 A） 〔本文、2026-12-17〕
[882] https://docs.marimo.io/ — marimo のドキュメント（入口）（リアクティブ、`.py` で保存、Git で扱いやすい。付録 A） 〔本文、2026-12-17〕
[883] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/ompython.html — OpenModelica User's Guide: OMPython（`omc --interactive=zmq`、ZeroMQ。付録 A） 〔本文、2026-12-17〕
[884] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMNotebook/OMNotebook/OMNotebookGUI/xmlparser.cpp — OpenModelica v1.27.2 `xmlparser.cpp`（GitHub）（`.onb` を読むパーサ。最初の `GroupCell` を外す、`InputCell` を `GraphCell` に読み替える。付録 A） 〔本文、2026-12-17〕
[885] https://raw.githubusercontent.com/JuliaLang/IJulia.jl/v1.34.5/deps/build.jl — IJulia.jl v1.34.5 `deps/build.jl`（GitHub）（kernelspec の導入と `JUPYTER` の扱い。Conda は build では入れない。付録 A） 〔本文、2026-12-17〕

### 掘り下げ資料で足した出典（最適化 L2-9〜L2-11・L1-12・L1-13・L3-9、S157）

`book/deep-dive/optimization/` の L2-9・L1-12・L1-13・L3-9・L2-10・L2-11 が引く（[394]・[531]・[341]・[711]・[713] は既存の番号を再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。SciPy のソースは v1.18.1 のタグを `curl -sL` で取得して読んだ（`本文`）。論文・教科書は Crossref の API で題名・著者・誌名・年・ページを確かめ、doi.org のハンドル API で解決を確かめた書誌だけで、本文は読んでいない（`要旨`）。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [820]〜[859] は、[820]〜[831] を S157 が、[832]〜[856] を S160 が使った（[857] は S165 が使った。[858]・[859] は使っていない）。
[820] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_slsqp_py.py — SciPy v1.18.1 `optimize/_slsqp_py.py`（GitHub）（SLSQP の `ftol`（既定 1e-6）が、ラグランジュ関数の勾配と違反の絶対和などの確認に使われるという記述。掘り下げ最適化 L2-9） 〔本文、2026-12-17〕
[821] https://doi.org/10.1093/biomet/37.3-4.409 — Durbin・Watson（1950）Testing for serial correlation in least squares regression. I（Biometrika 37。書誌のみ。掘り下げ最適化 L1-13） 〔要旨、2026-12-17〕
[822] https://doi.org/10.1093/biomet/65.2.297 — Ljung・Box（1978）On a measure of lack of fit in time series models（Biometrika 65。書誌のみ。掘り下げ最適化 L1-13） 〔要旨、2026-12-17〕
[823] https://doi.org/10.1016/j.ins.2011.12.028 — Bergmeir・Benítez（2012）On the use of cross-validation for time series predictor evaluation（Information Sciences 191。書誌のみ。掘り下げ最適化 L1-13） 〔要旨、2026-12-17〕
[824] https://doi.org/10.1016/j.csda.2017.11.003 — Bergmeir・Hyndman・Koo（2018）A note on the validity of cross-validation for evaluating autoregressive time series prediction（Computational Statistics & Data Analysis 120。書誌のみ。掘り下げ最適化 L1-13） 〔要旨、2026-12-17〕
[825] https://doi.org/10.1007/978-3-642-10701-6_6 — Ginsbourger・Le Riche・Carraro（2010）Kriging Is Well-Suited to Parallelize Optimization（Computational Intelligence in Expensive Optimization Problems、Springer。書誌のみ。掘り下げ最適化 L3-9） 〔要旨、2026-12-17〕
[826] https://doi.org/10.4153/CJM-1960-030-4 — Kiefer・Wolfowitz（1960）The Equivalence of Two Extremum Problems（Canadian Journal of Mathematics 12。書誌のみ。掘り下げ最適化 L2-10） 〔要旨、2026-12-17〕
[827] https://doi.org/10.1016/j.ces.2007.11.034 — Franceschini・Macchietto（2008）Model-based design of experiments for parameter precision: State of the art（Chemical Engineering Science 63。書誌のみ。掘り下げ最適化 L2-10） 〔要旨、2026-12-17〕
[828] https://doi.org/10.1137/1.9780898718751 — Shapiro・Dentcheva・Ruszczyński（2009）Lectures on Stochastic Programming: Modeling and Theory（SIAM。書誌のみ。掘り下げ最適化 L2-11） 〔要旨、2026-12-17〕
[829] https://doi.org/10.1287/moor.23.4.769 — Ben-Tal・Nemirovski（1998）Robust Convex Optimization（Mathematics of Operations Research 23。書誌のみ。掘り下げ最適化 L2-11） 〔要旨、2026-12-17〕
[830] https://doi.org/10.1287/opre.1030.0065 — Bertsimas・Sim（2004）The Price of Robustness（Operations Research 52。書誌のみ。掘り下げ最適化 L2-11） 〔要旨、2026-12-17〕
[831] https://doi.org/10.1137/S1052623499363220 — Kleywegt・Shapiro・Homem-de-Mello（2002）The Sample Average Approximation Method for Stochastic Discrete Optimization（SIAM Journal on Optimization 12。書誌のみ。掘り下げ最適化 L2-11） 〔要旨、2026-12-17〕

### 掘り下げ資料で足した出典（最適化 L2-12・L2-13・L1-14・L1-15・L3-10・L3-11、S160）

`book/deep-dive/optimization/` の L2-12・L2-13・L1-14・L1-15・L3-10・L3-11 が引く（[500]・[572]・[660]・[661] は既存の番号を再び引く）。章ではないので、件数の表の「主軸の章が引く」には数えない。商用ツールと OpenModelica・Reference FMUs のソースは `curl -sL` で取得して読んだ（`本文`・`一部`）。論文・教科書は書誌だけ確かめた（`要旨`）。SimulationX の公式ページは 403 で取れず、番号を振っていない。

- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [832]〜[859] のうち、[857] は S165 の節で使い、[858]・[859] は使わなかった。

[832] https://www.siemens.com/en-us/products/simcenter/systems-simulation/amesim/ — Siemens Simcenter Amesim 製品ページ（解析と最適化の道具、設計空間の探索。算法の名前はない。掘り下げ最適化 L3-10） 〔本文、2026-12-17〕
[833] https://blogs.sw.siemens.com/simcenter/discover-the-design-exploration-tools-of-simcenter-amesim/ — Siemens ブログ Discover the design exploration tools of Simcenter Amesim（2016-10-11。実験計画・NLPQL か遺伝的アルゴリズム・Monte Carlo。LMS Imagine.Lab 15 の時点。掘り下げ最適化 L3-10） 〔本文、2026-12-17〕
[834] https://de.maplesoft.com/products/maplesim/demo/player/ResourceCenter/AnalyzeOptimize.aspx — Maplesoft MapleSim How to Analyze & Optimize（Maple の数学の道具で同調質量ダンパの最適な値を求める例。掘り下げ最適化 L3-10） 〔本文、2026-12-17〕
[835] https://cn.maplesoft.com/products/maplesim/gallery/fitted_model.aspx — Maplesoft MapleSim モデルギャラリー Model Fitting（Maple の最適化の道具で当てはめ。掘り下げ最適化 L3-10） 〔本文、2026-12-17〕
[836] https://www.maplesoft.com/support/help/Maple/view.aspx?path=Optimization — Maple のヘルプ Optimization パッケージ（線形・二次・非線形の計画と最小二乗、`LPSolve` は整数計画を受け付ける。Maple の手引きで MapleSim のものではない。掘り下げ最適化 L3-10） 〔本文、2026-12-17〕
[837] https://www.3ds.com/products/catia/dymola/latest-release — Dassault Systemes Dymola Latest Release（2025x Refresh 1 の最適化の画面とライセンス、2026x の随伴微分、設定の保存。掘り下げ最適化 L3-10） 〔本文、2026-12-17〕
[838] https://scil.dlr.de/simulationsbibliotheken/kommerziell-verfuegbar/optimization/ — DLR SCIL Optimization ライブラリの紹介（連続・離散のパラメータ、複数の運転点、最適制御、並列。販売元は LTX と Dassault Systemes。開発元のページ。掘り下げ最適化 L3-10） 〔本文、2026-12-17〕
[839] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/SimCode/SimCodeUtil.mo — OpenModelica v1.27.2 `SimCodeUtil.mo`（GitHub。variability を決める所の `// TODO SimCodeVar.TUNABLE()`。掘り下げ最適化 L3-11） 〔一部、2026-12-17〕
[840] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/Compiler/Template/CodegenFMUCommon.tpl — OpenModelica v1.27.2 `CodegenFMUCommon.tpl`（GitHub。`variability` を出力する関数に `tunable` の分岐。掘り下げ最適化 L3-11） 〔一部、2026-12-17〕
[841] https://raw.githubusercontent.com/modelica/Reference-FMUs/v0.0.42/Feedthrough/model.c — Reference FMUs v0.0.42 `Feedthrough/model.c`（GitHub。`Float64_tunable_parameter` の設定の条件。読んだだけで実行していない。掘り下げ最適化 L3-11） 〔一部、2026-12-17〕
[842] https://raw.githubusercontent.com/modelica/Reference-FMUs/v0.0.42/VanDerPol/model.c — Reference FMUs v0.0.42 `VanDerPol/model.c`（GitHub。`getPartialDerivative` に偏微分の式。読んだだけで実行していない。掘り下げ最適化 L3-11） 〔一部、2026-12-17〕
[843] https://arxiv.org/abs/1502.05767 — Baydin ほか（2018）Automatic differentiation in machine learning: a survey（arXiv 1502.05767 v4。概要ページのみ。掘り下げ最適化 L3-11） 〔要旨、2026-12-17〕
[844] https://raw.githubusercontent.com/modelica/fmi-standard/v3.0.2/docs/4_2_co-simulation_api.adoc — FMI 3.0.2 Co-Simulation API（4_2_co-simulation_api.adoc。`tunable` のパラメータの設定。掘り下げ最適化 L3-11） 〔一部、2026-12-17〕
[845] https://doi.org/10.2307/1910129 — Land・Doig（1960）An Automatic Method of Solving Discrete Programming Problems（Econometrica 28。書誌のみ。掘り下げ最適化 L2-12） 〔要旨、2026-12-17〕
[846] https://doi.org/10.1017/S0962492913000032 — Belotti ほか（2013）Mixed-integer nonlinear optimization（Acta Numerica 22。書誌のみ。掘り下げ最適化 L2-12） 〔要旨、2026-12-17〕
[847] https://doi.org/10.1002/9781119606475 — Wolsey（2020）Integer Programming、第 2 版（Wiley。書誌のみ。掘り下げ最適化 L2-12） 〔要旨、2026-12-17〕
[848] https://doi.org/10.1115/1.3662552 — Kalman（1960）A New Approach to Linear Filtering and Prediction Problems（Journal of Basic Engineering 82。書誌のみ。掘り下げ最適化 L2-13） 〔要旨、2026-12-17〕
[849] https://doi.org/10.1109/TAC.2002.808470 — Rao・Rawlings・Mayne（2003）Constrained state estimation for nonlinear discrete-time systems: stability and moving horizon approximations（IEEE Transactions on Automatic Control 48。書誌のみ。掘り下げ最適化 L2-13） 〔要旨、2026-12-17〕
[850] https://doi.org/10.1002/0470045345 — Simon（2006）Optimal State Estimation（Wiley。書誌のみ。掘り下げ最適化 L2-13） 〔要旨、2026-12-17〕
[851] https://doi.org/10.1137/16M1082469 — Peherstorfer・Willcox・Gunzburger（2018）Survey of Multifidelity Methods in Uncertainty Propagation, Inference, and Optimization（SIAM Review 60。書誌のみ。掘り下げ最適化 L1-14） 〔要旨、2026-12-17〕
[852] http://incompleteideas.net/book/the-book-2nd.html — Sutton・Barto Reinforcement Learning: An Introduction 第 2 版（著者のページ。ページの存在のみ。掘り下げ最適化 L1-14） 〔要旨、2026-12-17〕
[853] https://doi.org/10.1007/BF00992698 — Watkins・Dayan（1992）Q-learning（Machine Learning 8。書誌のみ。掘り下げ最適化 L1-14） 〔要旨、2026-12-17〕
[854] https://doi.org/10.1016/j.apenergy.2020.115036 — Wang・Hong（2020）Reinforcement learning for building controls: The opportunities and challenges（Applied Energy 269。書誌のみ。掘り下げ最適化 L1-14） 〔要旨、2026-12-17〕
[855] https://doi.org/10.1137/100786125 — Moré・Wild（2011）Estimating Computational Noise（SIAM Journal on Scientific Computing 33。書誌のみ。掘り下げ最適化 L1-15） 〔要旨、2026-12-17〕
[856] https://doi.org/10.1016/j.buildenv.2004.01.022 — Wetter・Wright（2004）A comparison of deterministic and probabilistic optimization algorithms for nonsmooth simulation-based optimization（Building and Environment 39。書誌のみ。掘り下げ最適化 L1-15） 〔要旨、2026-12-17〕

### 掘り下げ資料で足した出典（最適化 L3-6・L3-15、S163）

`book/deep-dive/optimization/` の L3-6・L3-15 が引く（[470]・[577]・[640]・[643]・[710]〜[743] は既存の番号を再び引く。台帳の確認日は S163 では更新していない）。ライブラリを手元の使い捨ての venv で実行した結果は出典ではなく、`data/optimization-libs-run/` の記録。章ではないので、件数の表の「主軸の章が引く」には数えない。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [900]〜[919] のうち、[903]〜[919] は使わなかった。

[900] https://pip.pypa.io/en/stable/topics/secure-installs/ — pip documentation: Secure installs（ハッシュの検査 `--require-hashes` と `--only-binary :all:`。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[901] https://pip.pypa.io/en/stable/cli/pip_install/ — pip documentation: pip install（`--only-binary` の項。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕
[902] https://pypi.org/pypi/scipy/1.18.1/json — PyPI: scipy 1.18.1 の JSON（wheel の SHA-256。入れた 45 件を同じ形の URL で照合し全件一致。掘り下げ最適化 L3-6） 〔本文、2026-12-17〕

### 掘り下げ資料で足した出典（最適化の新しいページの監査、S165）

`book/deep-dive/optimization/` の L1-15 が引く。章ではないので、件数の表の「主軸の章が引く」には数えない。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [857]〜[859] と [903]〜[919] のうち、[857] だけを使った。

[857] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/ida_solver.c — OpenModelica v1.27.2 `ida_solver.c`（GitHub。イベントの後の再初期化が前進感度を 0 にして IDASensReInit を呼ぶ。掘り下げ最適化 L1-15） 〔一部、2026-12-17〕

### 掘り下げ資料で足した出典（章の外の【未確認】の解消、S172）

`book/deep-dive/solvers/`・`book/deep-dive/optimization/`・`book/appendix/notebooks/`・`book/start/` のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。すべて `curl -sL` で原文を取得して読んだ（`本文`）。2026-12-23 の確認。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [920]〜[949] のうち、[922]・[923]・[928]・[932]〜[949]。

[920] https://raw.githubusercontent.com/scipy/scipy/v1.18.1/scipy/optimize/_shgo_lib/_complex.py — SciPy v1.18.1 `_shgo_lib/_complex.py`（shgo の単体複体。344〜355 行で重心を足す。掘り下げ最適化 L3-15） 〔本文、2026-12-23〕
[921] https://raw.githubusercontent.com/SciML/OrdinaryDiffEq.jl/325eb20e932902b0e9e88e719704d1fcd0feb303/lib/OrdinaryDiffEqRosenbrockTableaus/src/rosenbrock_tableaus.jl — OrdinaryDiffEq.jl の `rosenbrock_tableaus.jl`（コミット 325eb20e。ROS2 の係数、621〜633 行。掘り下げ L2-8・L2-11） 〔本文、2026-12-23〕
[924] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMNotebook/OMNotebook/OMNotebookGUI/omcinteractiveenvironment.cpp — OpenModelica v1.27.2 `omcinteractiveenvironment.cpp`（OMNotebook が omc を同じプロセスに組み込んで呼ぶ。付録 A の OMNotebook） 〔本文、2026-12-23〕
[925] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMNotebook/OMNotebook/OMNotebookGUI/graphcell.cpp — OpenModelica v1.27.2 `graphcell.cpp`（グラフのセルが OMPlot の `PlotWindow` を使う。付録 A の OMNotebook） 〔本文、2026-12-23〕
[926] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/util/simulation_options.c — OpenModelica v1.27.2 `simulation_options.c`（`gbode` の方法の名前 `GB_METHOD_NAME`。掘り下げ L2-8・L2-11） 〔本文、2026-12-23〕
[927] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/fmi/export/openmodelica/fmu2_model_interface.c — OpenModelica v1.27.2 `fmu2_model_interface.c`（`fmi2SetRealInputDerivatives`・`fmi2DoStep` の入力の外挿。掘り下げ L3-7） 〔本文、2026-12-23〕
[929] https://playground.openmodelica.org/README.html — Playground のルートの README（版ごとのディレクトリ、zip の自己ホスト。利用条件・保存期間の記述なし。入口 browser） 〔本文、2026-12-23〕
[930] https://playground.openmodelica.org/latest/simulator/index.html — Playground の Simulator のソース（latest。`?config=` のコメント。入口 browser） 〔本文、2026-12-23〕
[931] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca/src/cli.rs — Rumoca v0.10.4 `cli.rs`（`--dt` は出力間隔、484 行。掘り下げ L3-4 Rumoca） 〔本文、2026-12-23〕
[932] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/perform_simulation.c.inc — OpenModelica v1.27.2 `perform_simulation.c.inc`（`saveIntegratorStats` が状態イベントのたびに累計の統計を足す。掘り下げ L3-1） 〔本文、2026-12-23〕
[933] https://raw.githubusercontent.com/OpenModelica/OpenModelica/v1.27.2/OMCompiler/SimulationRuntime/c/simulation/solver/solver_main.c — OpenModelica v1.27.2 `solver_main.c`（`euler_ex_step` の歩数の数え方。掘り下げ L3-1） 〔本文、2026-12-23〕
[934] https://raw.githubusercontent.com/OpenModelica/OMCompiler-3rdParty/dfc66f9ee9ab081c79a33bcb208e3b307f48f16f/Cdaskr/README — OMCompiler-3rdParty `Cdaskr/README`（DASKR は DASPK の変種で根探索を足す。DASSL との違い。掘り下げ L3-3） 〔本文、2026-12-23〕
[935] https://raw.githubusercontent.com/OpenModelica/OMCompiler-3rdParty/dfc66f9ee9ab081c79a33bcb208e3b307f48f16f/Cdaskr/README.md — OMCompiler-3rdParty `Cdaskr/README.md`（DASKR を ANSI C に翻訳、最初は f2c。掘り下げ L3-3） 〔本文、2026-12-23〕
[936] https://raw.githubusercontent.com/CogniPilot/rumoca/v0.10.4/crates/rumoca-solver-velimplicit/src/me_integrator.rs — Rumoca v0.10.4 `me_integrator.rs`（velimplicit は固定刻みの線形陰的 Euler、既定の刻み 1.0e-3。掘り下げ L3-4） 〔本文、2026-12-23〕
[937] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Air/MoistAir.mo — MSL v4.1.0 `Media/Air/MoistAir.mo`（飽和水蒸気圧の式、X と x の基準、湿り空気の関数。掘り下げ hvac L1-1〜L3-1） 〔本文、2026-12-25〕
[938] https://en.wikipedia.org/wiki/Arden_Buck_equation — Arden Buck equation（Wikipedia。二次資料。Buck 1996 の定数。掘り下げ hvac L2-1） 〔一部（式と定数の節のみ）、2026-12-25〕
[939] https://webbook.nist.gov/cgi/cbook.cgi?ID=C7732185&Mask=4 — NIST Chemistry WebBook: water, phase change data（Antoine 式の係数。掘り下げ hvac L2-1） 〔一部（Antoine の表のみ）、2026-12-25〕
[940] https://en.wikipedia.org/wiki/International_Standard_Atmosphere — International Standard Atmosphere（Wikipedia。二次資料。海面の圧力と温度減率。掘り下げ hvac L2-1） 〔一部（海面の値と減率の行のみ）、2026-12-25〕
[941] https://en.wikipedia.org/wiki/Dew_point — Dew point（Wikipedia。二次資料。Magnus 式の定数の組。掘り下げ hvac L2-1） 〔一部（Magnus 式の節のみ）、2026-12-25〕
[955] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/DryCoilEffectivenessNTU.mo — Buildings 12.1.2 `DryCoilEffectivenessNTU.mo`（掘り下げ hvac L2-2） 〔本文、2026-12-25〕
[956] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/BaseClasses/HADryCoil.mo — Buildings 12.1.2 `HADryCoil.mo`（掘り下げ hvac L2-2） 〔本文、2026-12-25〕
[957] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/BaseClasses/epsilon_ntuZ.mo — Buildings 12.1.2 `epsilon_ntuZ.mo`（掘り下げ hvac L2-2） 〔本文、2026-12-25〕
[958] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/BaseClasses/lmtd.mo — Buildings 12.1.2 `lmtd.mo`（掘り下げ hvac L1-3） 〔本文、2026-12-25〕
[959] https://en.wikipedia.org/wiki/Logarithmic_mean_temperature_difference — Logarithmic mean temperature difference（Wikipedia、掘り下げ hvac L1-3） 〔本文、2026-12-25〕
[960] https://en.wikipedia.org/wiki/NTU_method — NTU method（Wikipedia、掘り下げ hvac L1-3・L2-2） 〔本文、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L1-4・L2-3・L3-2、S218）

`book/deep-dive/hvac/` のポンプ・ファンのページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [967]〜[978] のうち、[973]〜[978]。

[967] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Machines.mo — Modelica Standard Library v4.1.0 `Fluid/Machines.mo`（`quadraticFlow` は 3 点の 2 次式で範囲外を直線で延ばす（626 行〜）。ポンプの相似則の揚程は 440 行、既定の効率 0.8 は 354 行。掘り下げ hvac L1-4・L2-3・L3-2） 〔本文、2026-12-25〕
[968] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Examples/PumpingSystem.mo — Modelica Standard Library v4.1.0 `Fluid/Examples/PumpingSystem.mo`（ポンプの曲線 `{0,0.25,0.5}`・`{100,60,0}`、`N_nominal=1200`。掘り下げ hvac L3-2） 〔本文、2026-12-25〕
[969] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/Examples/PumpsParallel.mo — Buildings v12.1.2 `Fluid/Movers/Examples/PumpsParallel.mo`（2 台並列、150 s で片方を止めて逆流が出る例。掘り下げ hvac L3-2） 〔本文、2026-12-25〕
[970] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/BaseClasses/Characteristics/pressure.mo — Buildings v12.1.2 `Fluid/Movers/BaseClasses/Characteristics/pressure.mo`（昇圧は `r_N^2*` 曲線、`r_N -> 0` で 2 次で 0 になる記述。掘り下げ hvac L3-2） 〔本文、2026-12-25〕
[971] https://www.energy.gov/sites/prod/files/2014/05/f16/pump.pdf — Improving Pumping System Performance: A Sourcebook for Industry, Second Edition（米国エネルギー省、Hydraulic Institute と共同、2006 年 5 月）（複数台の運転の効率の利点は曲線と需要に依存する。静圧の大きい系で回転数を下げすぎると不具合が出ることがある。掘り下げ hvac L2-3） 〔一部、2026-12-25〕
[972] https://www.energy.gov/sites/prod/files/2014/05/f16/fan_sourcebook.pdf — Improving Fan System Performance: A Sourcebook for Industry（米国エネルギー省、AMCA と共同）（ファンの法則、空気密度 0.075 lb/ft³ を仮定した性能曲線の密度補正。掘り下げ hvac L1-4・L2-3） 〔一部、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L1-6・L2-12・L2-13、S220）

`book/deep-dive/hvac/` の壁体と熱伝達のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。

[979] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Thermal/HeatTransfer/Components/ThermalConductor.mo — Modelica Standard Library v4.1.0 `Thermal/HeatTransfer/Components/ThermalConductor.mo`（`Q_flow = G*dT` と、箱の形の `G = k*A/L`。掘り下げ hvac L1-6） 〔一部、2026-12-25〕
[980] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Data/Solids.mo — Buildings v12.1.2 `HeatTransfer/Data/Solids.mo`（コンクリート・断熱ボード・石膏ボード・ガラスの k・密度・比熱と、拡散率からセル数を決める式。石膏ボードの題文字列は k=0.58 だが値は 0.16。掘り下げ hvac L1-6・L2-12） 〔本文、2026-12-25〕
[981] https://en.wikipedia.org/wiki/Thermal_transmittance — Thermal transmittance（Wikipedia。二次資料。`U` の定義、表面 0.04 と 0.13 の計算例、熱橋では別の計算が要ること。掘り下げ hvac L1-6） 〔一部（定義・例・熱橋の節）、2026-12-25〕
[982] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Conduction/SingleLayer.mo — Buildings v12.1.2 `HeatTransfer/Conduction/SingleLayer.mo`（`stateAtSurface_a`・`_b` の既定が真、両方が偽のときの抵抗と質量の配置。掘り下げ hvac L2-12） 〔一部（パラメータと配置の式）、2026-12-25〕
[983] https://en.wikipedia.org/wiki/Von_Neumann_stability_analysis — Von Neumann stability analysis（Wikipedia。二次資料。1 次元の熱方程式の陽解法の倍率と `r ≤ 1/2`。掘り下げ hvac L2-12） 〔一部（熱方程式の例の節）、2026-12-25〕
[984] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Thermal/HeatTransfer/Components/BodyRadiation.mo — Modelica Standard Library v4.1.0 `Thermal/HeatTransfer/Components/BodyRadiation.mo`（`Q_flow = Gr*sigma*(T_a^4 - T_b^4)`、放射率の例、小さな物体と 2 枚の平行な板の `Gr`。掘り下げ hvac L2-13） 〔本文、2026-12-25〕
[985] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Constants.mo — Modelica Standard Library v4.1.0 `Constants.mo`（`sigma = 2*pi^5*k^4/(15*h^3*c^2)` と、`k`・`h`・`c` が定義値であること。掘り下げ hvac L2-13） 〔一部（定数の部分）、2026-12-25〕
[986] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Convection/Interior.mo — Buildings v12.1.2 `HeatTransfer/Convection/Interior.mo`（`hFixed` の既定 3 W/(m²·K)、温度に依存する選択肢が壁・床・天井の関数を使うこと。掘り下げ hvac L2-13） 〔本文、2026-12-25〕
[987] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Convection/Functions/HeatFlux/wall.mo — Buildings v12.1.2 `HeatTransfer/Convection/Functions/HeatFlux/wall.mo`（壁の自然対流 `h = 1.3 |ΔT|^0.3333`。掘り下げ hvac L2-13） 〔本文、2026-12-25〕
[988] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Convection/Exterior.mo — Buildings v12.1.2 `HeatTransfer/Convection/Exterior.mo`（強制対流 `h_f = 2.537 W R √(4v/√A)` と粗さの係数、Sparrow らと EnergyPlus 6.0 に基づくという記述。原典は読んでいない。掘り下げ hvac L2-13） 〔本文、2026-12-25〕
[989] https://en.wikipedia.org/wiki/Operative_temperature — Operative temperature（Wikipedia。二次資料。作用温度の定義と、対流・放射の熱伝達率で重み付けした式。掘り下げ hvac L2-13） 〔一部（定義と式の節）、2026-12-25〕
[990] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Thermal/HeatTransfer/Components/Convection.mo — Modelica Standard Library v4.1.0 `Thermal/HeatTransfer/Components/Convection.mo`（`Q_flow = Gc*dT`、`Gc = A*h`。掘り下げ hvac L2-13） 〔一部（説明の前半）、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L1-5・L2-8・L3-4、S221）

`book/deep-dive/hvac/` の冷凍サイクルのページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。
- 空き番号（欠番。本文では使われていない）: この節に振った範囲 [991]〜[1002] のうち、[997]〜[1002]。

[991] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/R134a.mo — Modelica Standard Library v4.1.0 `Media/R134a.mo`（`R134a_ph` の範囲 169.85〜455 K、`setState_pTX` の飽和近傍の assert、`dtofpsOnePhase` の収束判定、`ReferenceStates`。手元の MSL 4.1.0 と同一。掘り下げ hvac L1-5・L2-8・L3-4） 〔本文、2026-12-25〕
[992] https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatT&Digits=5&THigh=313.15&TLow=273.15&TInc=40&RefState=IIR&TUnit=K&PUnit=MPa&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm — NIST Chemistry WebBook R134a の飽和表（温度の指定は効かず圧力刻みの既定の表が返った。8 行を読んだ。掘り下げ hvac L3-4） 〔一部、2026-12-25〕
[993] http://www.coolprop.org/coolprop/HighLevelAPI.html — CoolProp High-Level API（Reference States の節。IIR・ASHRAE・NBP の基準状態。掘り下げ hvac L3-4） 〔一部、2026-12-25〕
[994] https://openstax.org/books/university-physics-volume-2/pages/4-3-refrigerators-and-heat-pumps — OpenStax University Physics Volume 2, 4.3 Refrigerators and Heat Pumps（冷凍機とヒートポンプの COP の定義。式 4.3・4.4 の定義を読んだ。掘り下げ hvac L1-5） 〔一部、2026-12-25〕
[995] https://openstax.org/books/university-physics-volume-2/pages/4-5-the-carnot-cycle — OpenStax University Physics Volume 2, 4.5 The Carnot Cycle（Carnot の COP が作動流体によらないという記述。式 4.6・4.7 を読んだ（理想気体の Carnot サイクルから導かれる式）。掘り下げ hvac L1-5） 〔一部、2026-12-25〕
[996] https://doi.org/10.1063/1.555958 — Tillner-Roth and Baehr (1994), HFC-134a の基礎式、J. Phys. Chem. Ref. Data 23, 657-729（Crossref の書誌と要旨のみ。170〜455 K、70 MPa まで。掘り下げ hvac L3-4） 〔要旨、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L2-15・L2-16、S223）

`book/deep-dive/hvac/` の換気と多室のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。

[1015] https://en.wikipedia.org/wiki/Stack_effect — Stack effect（圧力差 `ΔP = C a h (1/T_o - 1/T_i)` と `C = 0.0342 K/m`。掘り下げ hvac L2-15） 〔一部、2026-12-25〕
[1016] https://en.wikipedia.org/wiki/Air_changes_per_hour — Air changes per hour（換気回数の定義、減衰の式、人数を見ないこと。掘り下げ hvac L2-15） 〔一部、2026-12-25〕
[1017] https://laws.e-gov.go.jp/api/2/law_data/345CO0000000304?response_format=json — 建築物における衛生的環境の確保に関する法律施行令（二酸化炭素の含有率が百万分の千以下。掘り下げ hvac L2-15） 〔一部、2026-12-25〕
[1018] https://en.wikipedia.org/wiki/Carbon_dioxide — Carbon dioxide（人体の CO2 は 1 日に約 1.0 kg、大気は 428 ppm（2025 年 7 月）。掘り下げ hvac L2-15） 〔一部、2026-12-25〕
[1019] https://en.wikipedia.org/wiki/Infiltration_%28HVAC%29 — Infiltration (HVAC)（隙間風が風・負圧・煙突効果で生じること。掘り下げ hvac L2-15） 〔一部、2026-12-25〕
[1020] https://www.nist.gov/services-resources/software/contam — NIST CONTAM（機械・風・浮力による室間の流れと汚染物質の濃度を扱う。掘り下げ hvac L2-16） 〔一部、2026-12-25〕
[1021] https://en.wikipedia.org/wiki/Blower_door — Blower door（`Q = C ΔP^n`、指数は 0.5〜1。掘り下げ hvac L2-15・L2-16） 〔一部、2026-12-25〕
[1022] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Airflow/Multizone/Coefficient_V_flow.mo — Buildings v12.1.2 `Airflow/Multizone/Coefficient_V_flow.mo`（`V̇ = C Δp^m`。Dols と Walton は、試験結果が無いとき m = 0.6〜0.7 を勧める。掘り下げ hvac L2-15） 〔本文、2026-12-25〕
[1023] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Airflow/Multizone/Examples/CO2TransportStep.mo — Buildings v12.1.2 `Airflow/Multizone/Examples/CO2TransportStep.mo`（3 室のモデルに CO2 の発生源を足し、室間の輸送を見る例。掘り下げ hvac L2-16） 〔本文、2026-12-25〕
[1003] https://en.wikipedia.org/wiki/Position_of_the_Sun — Position of the Sun（Wikipedia、英語）（Almanac の低精度の式（黄経・赤経・赤緯。1950〜2050 年で約 0.01°）。赤緯の近似 `-23.44° cos(360/365 (N+10))` と、離心率の項を足した式（誤差の記述つき）。掘り下げ hvac L1-7） 〔一部（近似の節）、2026-12-25〕
[1004] https://en.wikipedia.org/wiki/Equation_of_time — Equation of time（Wikipedia、英語）（均時差は見かけの太陽時から平均太陽時を引いた差で、日時計が進んでいるとき正。2 つの正弦の和の近似式と、arctan を使う代替の計算。掘り下げ hvac L1-7） 〔一部（近似式の節）、2026-12-25〕
[1005] https://aa.usno.navy.mil/data/api — U.S. Naval Observatory: Data Services API（返り値の項目と、屈折・視差・半径は別に与えるという記述。方位の基準の記述は読み取れず、値の一致で北から時計回りと決めた。掘り下げ hvac L1-7） 〔一部（天文航法データの説明）、2026-12-25〕
[1006] https://en.wikipedia.org/wiki/Solar_gain — Solar gain（Wikipedia、英語）（`SHGC = T + N A`。垂直入射の SHGC は 30° までは多くの場合に良い推定。g 値と実質同じ。掘り下げ hvac L2-14） 〔一部（窓の日射取得の節）、2026-12-25〕
[1007] https://en.wikipedia.org/wiki/Fresnel_equations — Fresnel equations（Wikipedia、英語）（非偏光の反射率は s 偏光と p 偏光の平均。垂直入射の反射率 `((n1-n2)/(n1+n2))²`。掘り下げ hvac L2-14） 〔一部（反射率の節）、2026-12-25〕
[1008] https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.iam.physical.html — pvlib python: pvlib.iam.physical（反射・吸収・透過の物理モデル。屈折率 n=1.526 と消散係数 K=4 /m（water white）の既定値、厚さ L=0.002 m。掘り下げ hvac L2-14） 〔本文、2026-12-25〕
[1009] https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.iam.ashrae.html — pvlib python: pvlib.iam.ashrae（`IAM = 1 - b (sec(aoi) - 1)`、b の典型値 0.05。掘り下げ hvac L2-14） 〔本文、2026-12-25〕
[1010] https://pvlib-python.readthedocs.io/en/stable/reference/generated/pvlib.irradiance.isotropic.html — pvlib python: pvlib.irradiance.isotropic（等方モデル。空を一様な光源とみなした傾斜面の天空日射 `DHI (1 + cos β)/2`。掘り下げ hvac L1-7） 〔本文、2026-12-25〕
[1011] https://bigladdersoftware.com/epx/docs/24-2/auxiliary-programs/energyplus-weather-file-epw-data-dictionary.html — EnergyPlus Weather File (EPW) Data Dictionary（EnergyPlus 24.2）（1 行 35 項目、時は 1〜24（1 時は 00:01〜01:00）、気温はその時刻の値、日射は直前の分数の積算（Wh/m²）、欠測の値（99.9、999、999999、9999 など）。掘り下げ hvac L1-8） 〔一部（ヘッダと主な項目）、2026-12-25〕
[1012] https://www.data.jma.go.jp/env/radiation/format_rad.html — 気象庁: 日射・赤外放射（データの形式）（観測時刻は日本標準時の 24 時制。時別値は正時までの 1 時間で積算した量、単位は MJ/m²。掘り下げ hvac L1-8） 〔本文、2026-12-25〕
[1013] https://kaken.nii.ac.jp/ja/report/KAKENHI-PROJECT-10450215/104502151999jisseki — 科研費の研究成果報告（課題番号 10450215、1999 年度）: 建築環境評価のための拡張 AMeDAS 気象データの開発（拡張アメダスの作り方の概要、8 要素、標準年気象データ（842 地点）、日本建築学会を通じた CD-ROM の公開。時刻の約束・単位・欠測の符号は要旨から分からない。掘り下げ hvac L1-8） 〔要旨、2026-12-25〕
[1014] https://en.wikipedia.org/wiki/Typical_meteorological_year — Typical meteorological year（Wikipedia、英語）（TMY は少なくとも 12 年のデータバンクから選んだ 1 年分の時別値。TMY・TMY2・TMY3（1020 地点）の版。典型を表すので、最悪の条件の設計には向かない。掘り下げ hvac L1-8） 〔本文、2026-12-25〕
[1027] https://raw.githubusercontent.com/NREL/EnergyPlus/v26.2.0/doc/engineering-reference/src/simulation-models-encyclopedic-reference-001/coils.tex — EnergyPlus Engineering Reference `coils.tex`（タグ v26.2.0。最初に取得したブランチ develop の先頭と同じ記述を確かめて固定した。暖房の季節性能 HSPF の節（単速）の部分負荷係数 `1 − Cd(1 − X)`（電力を割る）と `Cd` の既定 0.25、ビンの計算の構造、暖房コイルの霜の節の表面温度の式・Δω・オンデマンドの霜取りの時間の割合。掘り下げ hvac L2-9・L2-10） 〔一部、2026-12-25〕
[1028] https://en.wikipedia.org/wiki/Heating_seasonal_performance_factor — Heating seasonal performance factor（HSPF は暖房期の熱出力と使った電力量の比。二次資料。掘り下げ hvac L2-10） 〔本文、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L2-4・L2-5・L3-3、S226）

`book/deep-dive/hvac/` の配管網と弁のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。MSL・Buildings のソースは `curl -sL` で取得してファイル全体を読み、手元の MSL 4.1.0+maint.om・Buildings 12.1.2 と差が無いことを確かめた（`本文`）。Wikipedia と Engineering ToolBox は二次情報で、該当の節だけ読んだ（`一部`）。取得できなかった 1 件（制御弁の教科書のページ、HTTP 403）は迂回せず、引いていない。

[1039] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Valves.mo — Modelica Standard Library v4.1.0 `Modelica/Fluid/Valves.mo`（`ValveIncompressible` の流量が `valveCharacteristic(opening)·Av·√ρ·regRoot(dp)`。`Kv2Av = 27.7e-6`・`Cv2Av = 24.0e-6`（543〜544 行）。`equalPercentage` の既定 `rangeability = 20`・`delta = 0.01`（821〜835 行）。掘り下げ hvac L2-4・L2-5）〔本文、2026-12-25〕
[1040] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Examples/IncompressibleFluidNetwork.mo — Modelica Standard Library v4.1.0 `Modelica/Fluid/Examples/IncompressibleFluidNetwork.mo`（グリコール 47 の媒体で、非圧縮のため圧力の動特性が消えるという説明（255 行）。弁 1 が 50 s に閉じるステップ。掘り下げ hvac L3-3）〔本文、2026-12-25〕
[1041] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Examples/HeatingSystem.mo — Modelica Standard Library v4.1.0 `Modelica/Fluid/Examples/HeatingSystem.mo`（閉じた流れの循環が質量流量の式を循環させ、圧力が未定義になる。`tank.massDynamics` を `FixedInitial` にして液位が圧力の基準になる（180〜197 行）。掘り下げ hvac L3-3）〔本文、2026-12-25〕
[1042] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Actuators/BaseClasses/ValveParameters.mo — Buildings v12.1.2 `Fluid/Actuators/BaseClasses/ValveParameters.mo`（Kv が m³/h/√bar、Cv が USG/min/√psi で、`Kv_SI = Kv·rhoStd/3600/√1e5`。Cv の換算に `0.0631/1000` と `√6895`。掘り下げ hvac L2-5）〔本文、2026-12-25〕
[1043] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Actuators/Valves/TwoWayEqualPercentage.mo — Buildings v12.1.2 `Fluid/Actuators/Valves/TwoWayEqualPercentage.mo`（`R = 50`（コメント「50...100 typically」）、`delta0 = 0.01`、`phi = max(0.1*l, ...)`、`l < 1/R` の assertion。掘り下げ hvac L2-5）〔本文、2026-12-25〕
[1044] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Actuators/BaseClasses/equalPercentage.mo — Buildings v12.1.2 `Fluid/Actuators/BaseClasses/equalPercentage.mo`（`y < delta/2` で直線、`y > 3 delta/2` で `R^(y-1)`、間は 3 次式。掘り下げ hvac L2-5）〔本文、2026-12-25〕
[1045] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/ExpansionVessel.mo — Buildings v12.1.2 `Fluid/Storage/ExpansionVessel.mo`（`port_a.p = p_start`（47 行）と、体積が足りないときの「Expansion vessel is undersized」の assertion（39 行）。掘り下げ hvac L3-3）〔本文、2026-12-25〕
[1046] https://en.wikipedia.org/wiki/Hardy_Cross_method — Hardy Cross method（補正の式 `ΔQ = -ΣrQ0^n / Σ n r Q0^(n-1)` をテイラー展開の一次で導くこと、連続の式を満たす初期値から始めること。掘り下げ hvac L2-4）〔一部、2026-12-25〕
[1047] https://en.wikipedia.org/wiki/Flow_coefficient — Flow coefficient（`Kv = Q √(ρ/ρ0/ΔP)` の形の定義、`Cv = 1.156 Kv`、Kv を 1 kgf/cm² の圧力差の流量とする説明。掘り下げ hvac L2-5）〔一部、2026-12-25〕
[1048] https://www.engineeringtoolbox.com/control-valves-flow-characteristics-d_485.html — Control Valves - Flow Characteristics（取り付けた状態の特性、弁権限が弁の圧力損失と系全体の圧力損失の比であること、直線は急開に、等比率は直線に近づくという一般的な説明。掘り下げ hvac L2-5）〔一部、2026-12-25〕
[1049] https://en.wikipedia.org/wiki/Net_positive_suction_head — Net positive suction head（NPSHA の式（入口の圧力のヘッドと速度ヘッドから蒸気圧のヘッドを引く）。掘り下げ hvac L3-3）〔一部、2026-12-25〕
[1050] https://en.wikipedia.org/wiki/Expansion_tank — Expansion tank（膨張タンクが暖房・給湯の系の水の膨張を吸収し、圧力の上昇を防ぐという説明。掘り下げ hvac L3-3）〔一部、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L1-9・L2-17、S228）

`book/deep-dive/hvac/` の熱負荷と設備容量のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。EnergyPlus の資料 5 件はブランチ develop の先頭を `curl -sL` で取得し、該当の節だけ読んだ（`一部`）。Wikipedia の 1 件は本文を全体読んだ二次資料（`本文`）。

[1051] https://raw.githubusercontent.com/NREL/EnergyPlus/v26.2.0/doc/engineering-reference/src/loop-equipment-sizing-and-other-design-data/zone-design-loads-and-air-flow-rates.tex — EnergyPlus Engineering Reference `zone-design-loads-and-air-flow-rates.tex`（タグ v26.2.0。最初に取得したブランチ develop の先頭と同じ記述を確かめて固定した。顕熱・潜熱の負荷の定義（室温・湿度を一定に保つために除く熱と水分の割合）、熱収支法、設計日ごとの最大負荷に倍率（sizing factor）を掛けること。掘り下げ hvac L1-9・L2-17） 〔一部、2026-12-25〕
[1052] https://raw.githubusercontent.com/NREL/EnergyPlus/v26.2.0/doc/engineering-reference/src/loop-equipment-sizing-and-other-design-data/system-design-loads-and-air-flow-rates.tex — EnergyPlus Engineering Reference `system-design-loads-and-air-flow-rates.tex`（タグ v26.2.0。最初に取得したブランチ develop の先頭と同じ記述を確かめて固定した。同時（coincident）と非同時（noncoincident）の系統の大きさの決め方。各室の最大の合計は同時の合計の最大より大きい。掘り下げ hvac L2-17） 〔一部、2026-12-25〕
[1053] https://raw.githubusercontent.com/NREL/EnergyPlus/v26.2.0/doc/input-output-reference/src/overview/group-internal-gains-people-lights-other.tex — EnergyPlus Input Output Reference `group-internal-gains-people-lights-other.tex`（タグ v26.2.0。最初に取得したブランチ develop の先頭と同じ記述を確かめて固定した。人体の項の放射の割合の既定 0.30、活動ごとの発熱量の表（座って静か 108 W、タイプ 117 W、事務作業の多くは 100〜150 W）、CO2 の発生率の既定。掘り下げ hvac L1-9） 〔一部、2026-12-25〕
[1054] https://raw.githubusercontent.com/NREL/EnergyPlus/v26.2.0/doc/input-output-reference/src/overview/group-design-objects.tex — EnergyPlus Input Output Reference `group-design-objects.tex`（タグ v26.2.0。最初に取得したブランチ develop の先頭と同じ記述を確かめて固定した。`Sizing:Parameters` の節。暖房・冷房の全体の倍率、平均の窓、夜の設定温度の緩和で予熱の流量が設計値を支配しうるという注意（出力例の倍率 1.3 は例で、勧める値ではない）。掘り下げ hvac L2-17） 〔一部、2026-12-25〕
[1055] https://raw.githubusercontent.com/NREL/EnergyPlus/v26.2.0/doc/input-output-reference/src/overview/group-location-climate-weather-file-access.tex — EnergyPlus Input Output Reference `group-location-climate-weather-file-access.tex`（タグ v26.2.0。最初に取得したブランチ develop の先頭と同じ記述を確かめて固定した。`SizingPeriod:DesignDay` の節。設計日（夏・冬）の最高気温と日較差、日の最低が朝 5 時ごろ・最高が 15 時ごろ、ASHRAE の設計条件の表の 99.6 %（暖房）・1 %（冷房）の欄の記述。割合の定義の本文は読んでいない。掘り下げ hvac L2-17） 〔一部、2026-12-25〕
[1056] https://en.wikipedia.org/wiki/Diversity_factor — Diversity factor（Wikipedia、英語）（diversity factor は個別の最大の合計 ÷ 全体の最大で 1 以上。coincidence factor はその逆数。simultaneity factor の定義は出典で分かれる。熱供給の分野では coincidence を diversity factor と呼び 1 未満になる。二次資料。掘り下げ hvac L2-17） 〔本文、2026-12-25〕
[1063] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/BaseClasses/PartialStratified.mo — Buildings v12.1.2 `Fluid/Storage/BaseClasses/PartialStratified.mo`（`nSeg`（既定 2、最小 2）、`tau` = 1 s、層の間と壁の熱コンダクタンスの式、層の体積 `VTan/nSeg`。掘り下げ hvac L3-5） 〔本文、2026-12-25〕
[1064] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/BaseClasses/Buoyancy.mo — Buildings v12.1.2 `Fluid/Storage/BaseClasses/Buoyancy.mo`（逆転した隣の層の間に k dT² の熱を流す浮力のモデル。k = V ρ c / τ / nSeg を W/K と宣言し dT² を掛ける。掘り下げ hvac L2-11・L3-5） 〔本文、2026-12-25〕
[1065] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/BaseClasses/ThirdOrderStratifier.mo — Buildings v12.1.2 `Fluid/Storage/BaseClasses/ThirdOrderStratifier.mo`（QUICK（3 次の風上）の面の温度の式、緩和係数 alpha = 0.5、両端の隣の面は 1 次の風上、nSeg ≥ 4。掘り下げ hvac L3-5） 〔本文、2026-12-25〕
[1066] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/StratifiedEnhanced.mo — Buildings v12.1.2 `Fluid/Storage/StratifiedEnhanced.mo`（`nSeg` の既定 4 と、`ThirdOrderStratifier` の接続（`PartialStratified` を拡張）。掘り下げ hvac L3-5） 〔本文、2026-12-25〕
[1067] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Stratified.mo — Buildings v12.1.2 `Fluid/Storage/Stratified.mo`（`port_a` を `vol[1]`、`port_b` を `vol[nSeg]` につなぎ、層を直列に接続する式。掘り下げ hvac L3-5） 〔本文、2026-12-25〕
[1068] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/UsersGuide.mo — Buildings v12.1.2 `Fluid/Storage/UsersGuide.mo`（槽のモデル 3 つの説明、最上段が添字 1、断熱の外側の熱ポートと、つながない場合の扱い。掘り下げ hvac L3-5） 〔本文、2026-12-25〕
[1069] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/Storage/BaseClasses/PartialStratified.mo — Buildings v12.1.0 `Fluid/Storage/BaseClasses/PartialStratified.mo`（CI が固定する v12.1.0 と手元の v12.1.2 で、同じパスの 4 ファイル（PartialStratified・Buoyancy・ThirdOrderStratifier・StratifiedEnhanced）がバイト単位で同一。掘り下げ hvac L3-5） 〔本文、2026-12-25〕
[1070] https://raw.githubusercontent.com/RWTH-EBC/AixLib/v3.0.1/AixLib/Fluid/Storage/BaseClasses/HeatTransferLambdaEff.mo — AixLib v3.0.1 `Fluid/Storage/BaseClasses/HeatTransferLambdaEff.mo`（逆転した組の有効熱伝導率 λ_eff = √(g β ΔT/h) (2/3) ρ c κ h² と、定数（β 350e-6、κ 0.41、λ_water 0.64）。掘り下げ hvac L2-11・L3-5） 〔本文、2026-12-25〕
[1071] https://raw.githubusercontent.com/RWTH-EBC/AixLib/v3.0.1/AixLib/Fluid/Storage/StorageDetailed.mo — AixLib v3.0.1 `Fluid/Storage/StorageDetailed.mo`（層の数 n（既定 5、最小 3）、層間の熱移動の差し替え（既定は伝導のみ）、最下層を 1 とする接続の判定。掘り下げ hvac L3-5） 〔一部、2026-12-25〕
[1072] https://raw.githubusercontent.com/RWTH-EBC/AixLib/v3.0.1/AixLib/Fluid/Storage/BaseClasses/PartialStratified.mo — AixLib v3.0.1 `Fluid/Storage/BaseClasses/PartialStratified.mo`（ライブラリ名を置換して Buildings v12.1.2 の同じファイルと diff すると、差は注釈の末尾の 1 箇所。掘り下げ hvac L3-5） 〔本文、2026-12-25〕
[1073] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Water/package.mo — Modelica Standard Library v4.1.0 `Modelica/Media/Water/package.mo`（`ConstantPropertyLiquidWater` の定数（cp 4184、密度 995.586、λ 0.598）。Buildings.Media.Water が拡張する。掘り下げ hvac L2-11・L3-5） 〔一部、2026-12-25〕
[1074] https://en.wikipedia.org/wiki/Numerical_diffusion — Numerical diffusion（Wikipedia、英語）（数値拡散は、シミュレーションの媒体が実際より大きな拡散率を示す現象という定義。二次資料。掘り下げ hvac L2-11） 〔一部、2026-12-25〕
[1075] https://en.wikipedia.org/wiki/Thermal_comfort — Thermal comfort（Wikipedia、英語）（快適の 6 つの要素、PMV・PPD の説明、ASHRAE 55 の範囲の記述、現場調査での PMV の当たりの低さ。二次資料。掘り下げ hvac L2-18） 〔一部、2026-12-25〕
[1076] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Utilities/Comfort/Fanger.mo — Buildings v12.1.2 `Utilities/Comfort/Fanger.mo`（宣言と Documentation の説明だけ。式は読んでいない。動かしていない。掘り下げ hvac L2-18） 〔一部、2026-12-25〕
[1077] https://www.iso.org/standard/39155.html — ISO 7730（ISO のページ。HTTP 403 で取得できなかった。有料の規格。掘り下げ hvac L2-18） 〔未取得、2026-12-25〕
[1078] https://www.mlit.go.jp/jutakukentiku/house/shoenehou.html — 建築物省エネ法のページ（国土交通省。最終更新 令和 8 年 12 月 18 日。住宅・非住宅のプログラムと技術情報への案内。掘り下げ hvac L3-12） 〔本文、2026-12-25〕
[1079] https://www.kenken.go.jp/becc/ — 建築物のエネルギー消費性能に関する技術情報（建築研究所。告示の名前、更新の頻度、住宅・非住宅の項目。掘り下げ hvac L3-12） 〔本文、2026-12-25〕
[1080] https://www.kenken.go.jp/becc/building.html — 建築物のエネルギー消費性能に関する技術情報、非住宅（建築研究所。算定方法・設定ファイルの欄の名前、気象データの記述。PDF・ZIP は取得していない。掘り下げ hvac L1-8・L3-12） 〔一部、2026-12-25〕
[1081] https://www.kenken.go.jp/becc/house.html — 建築物のエネルギー消費性能に関する技術情報、住宅（建築研究所。算定方法の章立て。PDF は取得していない。掘り下げ hvac L3-12） 〔一部、2026-12-25〕
[1082] https://webpro-nr.github.io/BESJP_EngineeringReference/index.html — 一次エネルギー消費量算定方法の解説（非住宅建築物）の最初のページ（国総研・建築研究所。設計一次エネルギー消費量の構成、共通の定数の表があること。各章は読んでいない。掘り下げ hvac L3-12） 〔一部、2026-12-25〕
[1083] https://laws.e-gov.go.jp/api/2/law_data/427AC0000000053?response_format=json — 建築物のエネルギー消費性能の向上等に関する法律（e-Gov 法令検索 API、2026-07-31 施行の版。第一条・第二条・第十条。掘り下げ hvac L3-12） 〔一部、2026-12-25〕
[1084] https://laws.e-gov.go.jp/api/2/law_data/428M60000C00001?response_format=json — 建築物エネルギー消費性能基準等を定める省令（e-Gov 法令検索 API、2026-04-01 施行の版。第一条・第二条。表の数値は写していない。掘り下げ hvac L3-12） 〔一部、2026-12-25〕
[1085] https://www.ibec.or.jp/best/ — The BEST Program のページ（建築物総合エネルギーシミュレーションツール。省エネ基準対応ツールの記述。ページの前半を読んだ。掘り下げ hvac L3-12） 〔一部、2026-12-25〕
[1091] https://raw.githubusercontent.com/modelica/ModelicaSpecification/v3.6/chapters/stream.tex — Modelica Language Specification v3.6 `chapters/stream.tex`（ゼロ流量で `inStream` の方程式が特異になり、近似が要ること。近似の小さい流量を `nominal` から作る参考の実装。該当の節を読み、ファイル全体は読んでいない。掘り下げ hvac L2-7） 〔一部、2026-12-25〕
[1092] https://raw.githubusercontent.com/modelica/ModelicaSpecification/v3.6/chapters/classes.tex — Modelica Language Specification v3.6 `chapters/classes.tex`（`Real` の属性 `nominal`（スケーリングと相対の許容誤差のための値、既定値が無く式で伝わる）。該当の節だけ読み、ファイル全体は読んでいない。掘り下げ hvac L2-6） 〔一部、2026-12-25〕
[1093] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/FixedResistances/PressureDrop.mo — Buildings v12.1.2 `Fluid/FixedResistances/PressureDrop.mo`（`k = m_flow_nominal/√dp_nominal`、`deltaM`（既定 0.3）と `m_flow_turbulent = deltaM·|m_flow_nominal|`。掘り下げ hvac L2-6） 〔本文、2026-12-25〕
[1094] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/BaseClasses/PartialResistance.mo — Buildings v12.1.2 `Fluid/BaseClasses/PartialResistance.mo`（`dp`・`m_flow` の `nominal` に `dp_nominal`・`m_flow_nominal` を渡すこと、`final m_flow_small = 1E-4*abs(m_flow_nominal)`。掘り下げ hvac L2-6） 〔本文、2026-12-25〕
[1095] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/BaseClasses/FlowModels/basicFlowFunction_dp.mo — Buildings v12.1.2 `Fluid/BaseClasses/FlowModels/basicFlowFunction_dp.mo`（`smooth(2, …)` と領域の中の C2 の多項式 `(1.40625 + (0.15625x² - 0.5625)x²)·m_t·x`。掘り下げ hvac L2-7） 〔本文、2026-12-25〕
[1096] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/BaseClasses/FlowModels/basicFlowFunction_m_flow.mo — Buildings v12.1.2 `Fluid/BaseClasses/FlowModels/basicFlowFunction_m_flow.mo`（差圧を流量から出す逆関数の多項式 `(0.375 + (0.75 - 0.125x²)x²)·dp_t·x`。掘り下げ hvac L2-7） 〔本文、2026-12-25〕
[1097] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Interfaces/StaticTwoPortConservationEquation.mo — Buildings v12.1.2 `Fluid/Interfaces/StaticTwoPortConservationEquation.mo`（`dTMax` の検査（`max(m_flow_small/1E3, |m_flow|)` との比）と、出口のエンタルピーの `regStep`（`x_small = m_flow_small/1E3`）。該当の行だけ読み、ファイル全体は読んでいない。掘り下げ hvac L2-6） 〔一部、2026-12-25〕
[1098] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/MixingVolumes/BaseClasses/PartialMixingVolume.mo — Buildings v12.1.2 `Fluid/MixingVolumes/BaseClasses/PartialMixingVolume.mo`（`allowFlowReversal = false` で流量が `-m_flow_small` を下回ったときの `assert` と、`regStep` の `x_small = m_flow_small/1E3`。該当の行だけ読み、ファイル全体は読んでいない。掘り下げ hvac L2-7） 〔一部、2026-12-25〕
[1099] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Utilities.mo — Modelica Standard Library v4.1.0 `Modelica/Fluid/Utilities.mo`（`regRoot`（`x/(x²+δ²)^¼`、x = 0.01・δ = 0.01 で √x から 16 % ずれる）、`regSquare`、`regRoot2`・`regSquare2`、`regStep`。該当の関数だけ読み、ファイル全体は読んでいない。掘り下げ hvac L2-7） 〔一部、2026-12-25〕
[1100] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/System.mo — Modelica Standard Library v4.1.0 `Modelica/Fluid/System.mo`（`use_eps_Re`・`m_flow_small`（1e-2）・`dp_small`（1）・`m_flow_nominal` の既定と、絶対値の小さい量への注意。掘り下げ hvac L2-6） 〔本文、2026-12-25〕
[1101] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Fittings.mo — Modelica Standard Library v4.1.0 `Modelica/Fluid/Fittings.mo`（`SimpleGenericOrifice` の `m_flow_nominal`・`dp_nominal`・`dp_small` の既定と、`regRoot2`・`regSquare2` の使い方。該当のモデルだけ読み、ファイル全体は読んでいない。掘り下げ hvac L2-6・L2-7） 〔一部、2026-12-25〕
[1102] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Fluid/Interfaces.mo — Modelica Standard Library v4.1.0 `Modelica/Fluid/Interfaces.mo`（`PartialTwoPortTransport` の `m_flow` の下限（`allowFlowReversal` が false なら 0）と、`Reversing flow occurs even though allowFlowReversal is false` の `assert`。該当の行だけ読み、ファイル全体は読んでいない。掘り下げ hvac L2-7） 〔一部、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L3-6・L3-7、S235）

`book/deep-dive/hvac/` の気象ファイルと空調機のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。

[1103] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/ReaderTMY3.mo — Buildings v12.1.2 `BoundaryConditions/WeatherData/ReaderTMY3.mo`（`.mos` の表 `tab1(8760,30)` を 2 つの `CombiTable1Ds` で読み、日射の 3 列は 1800 秒先で読むこと、`ContinuousDerivative` の補間、`#LOCATION` から場所を取ること、TMY3 のデータにだけ使う注意、母線の信号。掘り下げ hvac L3-6） 〔本文、2026-12-25〕
[1104] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/BaseClasses/ConvertTime.mo — Buildings v12.1.2 `BoundaryConditions/WeatherData/BaseClasses/ConvertTime.mo`（時刻の変換と、年の繰り返し `canRepeatWeatherFile`。掘り下げ hvac L3-6） 〔本文、2026-12-25〕
[1105] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/BaseClasses/PartialConvertTime.mo — Buildings v12.1.2 `BoundaryConditions/WeatherData/BaseClasses/PartialConvertTime.mo`（ファイルの終わりの時刻 = 最後の刻印 + 平均の刻み、繰り返せないときの assert「Insufficient weather data provided for the desired simulation period」。掘り下げ hvac L3-6） 〔本文、2026-12-25〕
[1106] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/WeatherData/BaseClasses/EquationOfTime.mo — Buildings v12.1.2 `BoundaryConditions/WeatherData/BaseClasses/EquationOfTime.mo`（均時差の式。掘り下げ hvac L3-6） 〔本文、2026-12-25〕
[1107] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/SolarGeometry/BaseClasses/Declination.mo — Buildings v12.1.2 `BoundaryConditions/SolarGeometry/BaseClasses/Declination.mo`（赤緯の式 `asin(-sin 23.45° cos((t/86400+10)·2π/365.25))`。掘り下げ hvac L3-6） 〔本文、2026-12-25〕
[1108] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/BoundaryConditions/SkyTemperature/BlackBody.mo — Buildings v12.1.2 `BoundaryConditions/SkyTemperature/BlackBody.mo`（空の温度の 2 つの計算（雲量と露点、地平面の赤外放射）。掘り下げ hvac L3-6） 〔本文、2026-12-25〕
[1109] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/Preconfigured/SpeedControlled_y.mo — Buildings v12.1.2 `Fluid/Movers/Preconfigured/SpeedControlled_y.mo`（公称の流量と圧力の 1 組から曲線を作ること。掘り下げ hvac L3-7） 〔本文、2026-12-25〕
[1110] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Movers/BaseClasses/Characteristics/pressure.mo — Buildings v12.1.2 `Fluid/Movers/BaseClasses/Characteristics/pressure.mo`（圧力の曲線の関数、相似則の変換、端の外の直線。掘り下げ hvac L3-7） 〔本文、2026-12-25〕
[1111] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Utilities/Math/Functions/splineDerivatives.mo — Buildings v12.1.2 `Utilities/Math/Functions/splineDerivatives.mo`（単調な 3 次エルミート補間の導関数。掘り下げ hvac L3-7） 〔本文、2026-12-25〕
[1112] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Actuators/BaseClasses/PartialDamperExponential.mo — Buildings v12.1.2 `Fluid/Actuators/BaseClasses/PartialDamperExponential.mo`（ダンパーの `k`、`deltaM` の既定 0.3 と正則化、`k1` の既定 0.45。掘り下げ hvac L3-7） 〔本文、2026-12-25〕
[1113] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Actuators/BaseClasses/exponentialDamper.mo — Buildings v12.1.2 `Fluid/Actuators/BaseClasses/exponentialDamper.mo`（開度と損失係数の関数。掘り下げ hvac L3-7） 〔本文、2026-12-25〕
[1114] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Media/Air.mo — Buildings v12.1.2 `Media/Air.mo`（密度 `1.2·p/101325`（温度に依らない）と比熱。該当の行だけ読み、ファイル全体は読んでいない。掘り下げ hvac L3-7） 〔一部、2026-12-25〕
[1115] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Examples/VAVReheat/BaseClasses/VAVReheatBox.mo — Buildings v12.1.2 `Examples/VAVReheat/BaseClasses/VAVReheatBox.mo`（VAV の箱の部品: `Exponential` のダンパー（20 Pa）、再熱コイル、弁。部品の宣言だけ読み、全体は読んでいない。掘り下げ hvac L3-7） 〔一部、2026-12-25〕
[1116] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Examples/VAVReheat/BaseClasses/PartialHVAC.mo — Buildings v12.1.2 `Examples/VAVReheat/BaseClasses/PartialHVAC.mo`（空調機の部品: 加熱・冷却コイル、送風機、ダンパー、区画数 5 の VAV の箱。部品の宣言だけ読み、全体は読んでいない。掘り下げ hvac L3-7） 〔一部、2026-12-25〕
[1117] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/PrescribedOutlet.mo — Buildings v12.1.2 `Fluid/HeatExchangers/PrescribedOutlet.mo`（出口温度を指定するコイル。パラメーターだけ読み、全体は読んでいない。掘り下げ hvac L3-7） 〔一部、2026-12-25〕
[1118] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Examples/VAVReheat/ASHRAE2006.mo — Buildings v12.1.2 `Examples/VAVReheat/ASHRAE2006.mo`（VAVReheat の例の構成。冒頭と実験の注釈だけ読み、全体は読んでいない。掘り下げ hvac L3-7） 〔一部、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L3-10・L3-11、S237）

`book/deep-dive/hvac/` の地中熱・太陽熱と、放熱器・太陽光発電・蓄電池のページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。Buildings のソースはタグ v12.1.2 の raw を `curl -sL` で取得し、手元の Buildings 12.1.2 と同一だと `cmp` で確かめた（[1130] を含む 17 ファイル）。[1134] は v12.1.0 の同じ 17 ファイルを取得して v12.1.2 と比べたもの（12 が同一。5 つに型の宣言・`when` の書き換えなどの差）。MSL の水の媒体は [1073]（既存の番号を再び引く）。

[1119] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/PartialBorefield.mo — Buildings v12.1.2 `Fluid/Geothermal/Borefields/BaseClasses/PartialBorefield.mo`（TExt0_start（54 行）、z0・dT_dz（既定 0.01 K/m。69〜73 行）。パラメータの部分を読み、ファイル全体は読んでいない。掘り下げ hvac L3-10） 〔一部、2026-12-25〕
[1120] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/GroundTemperatureResponse.mo — Buildings v12.1.2 `Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/GroundTemperatureResponse.mo`（tLoaAgg・nCel（3〜5 行）、lvlBas（30 行）、der(delTBor) = dTStepdt·QBor_flow + derDelTBor0（129 行）、sample（132 行）。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1121] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/ThermalResponseFactors/gFunction.mo — Buildings v12.1.2 `Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/ThermalResponseFactors/gFunction.mo`（ts = H²/(9α)（27 行）、時間の領域（28〜33 行）、g = FLS + (CHS − ILS)（133 行）。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1122] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/LoadAggregation/temperatureResponseMatrix.mo — Buildings v12.1.2 `Fluid/Geothermal/Borefields/BaseClasses/HeatTransfer/LoadAggregation/temperatureResponseMatrix.mo`（tmp/temperatureResponseMatrix/<SHA-1>TStep.mat の保存先（37 行、70〜71 行）。実行したフォルダからの相対。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1123] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/EN12975.mo — Buildings v12.1.2 `Fluid/SolarCollectors/EN12975.mo`（connect(HDifTilIso.H, solGai.HSkyDifTil)（45 行）。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1124] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/EN12975SolarGain.mo — Buildings v12.1.2 `Fluid/SolarCollectors/BaseClasses/EN12975SolarGain.mo`（取得の式（81〜85 行）と、上限温度での打ち切り（dTMax = 1、TMedMax = T_max − 1、TMedMax2 = T_max − 2。51〜56 行）。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1125] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/EN12975HeatLoss.mo — Buildings v12.1.2 `Fluid/SolarCollectors/BaseClasses/EN12975HeatLoss.mo`（損失 A/nSeg·dT·(a1 − a2·dT)（4 行）。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1126] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/IAM.mo — Buildings v12.1.2 `Fluid/SolarCollectors/BaseClasses/IAM.mo`（3 次エルミート補間、範囲外は直線、smoothMax で 0 以上（26〜35 行）。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1127] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/Data/GlazedFlatPlate/FP_VerificationModel.mo — Buildings v12.1.2 `Fluid/SolarCollectors/Data/GlazedFlatPlate/FP_VerificationModel.mo`（記録の値（A = 4.302、η0 = 0.720、a1 = 2.8312、a2 = 0.00119、IAM の表）と、検証のために作った記録だという説明。掘り下げ hvac L3-10） 〔本文、2026-12-25〕
[1128] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/Radiators/RadiatorEN442_2.mo — Buildings v12.1.2 `Fluid/HeatExchangers/Radiators/RadiatorEN442_2.mo`（m_flow_nominal（5 行）、nEle（17 行）、fraRad（19 行）、n = 1.24（38 行）、UAEle（112〜116 行）、対流と放射の熱（138〜156 行）。式の部分を読み、ファイル全体は読んでいない。掘り下げ hvac L3-11） 〔一部、2026-12-25〕
[1129] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Electrical/DC/Sources/PVSimple.mo — Buildings v12.1.2 `Electrical/DC/Sources/PVSimple.mo`（P = A fact η G（67〜73 行）。掘り下げ hvac L3-11） 〔本文、2026-12-25〕
[1130] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/SolarCollectors/BaseClasses/PartialSolarCollector.mo — Buildings v12.1.2 `Fluid/SolarCollectors/BaseClasses/PartialSolarCollector.mo`（HDifTilIso は outSkyCon = true・outGroCon = true の DiffusePerez（67〜73 行）。該当の部分を読み、ファイル全体は読んでいない。掘り下げ hvac L3-10） 〔一部、2026-12-25〕
[1131] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Electrical/DC/Storage/Battery.mo — Buildings v12.1.2 `Electrical/DC/Storage/Battery.mo`（etaCha・etaDis（3〜5 行）、SOC_start（7 行）、SOC の min・max（20 行）。掘り下げ hvac L3-11） 〔本文、2026-12-25〕
[1132] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Electrical/DC/Storage/BaseClasses/Charge.mo — Buildings v12.1.2 `Electrical/DC/Storage/BaseClasses/Charge.mo`（PAct（35 行）、der(SOC)（36 行）、when と assert（41〜46 行）。掘り下げ hvac L3-11） 〔本文、2026-12-25〕
[1133] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/DHC/Loads/BaseClasses/PartialFanCoil4Pipe.mo — Buildings v12.1.2 `DHC/Loads/BaseClasses/PartialFanCoil4Pipe.mo`（暖房コイル DryCoilEffectivenessNTU（45 行）、冷房コイル WetCoilEffectivenessNTU（65 行）、説明（PI 制御、空気量、室温の入力）。FanCoil4Pipe.mo も取得し、PartialFanCoil4Pipe を拡張する 37 行だと確かめた。掘り下げ hvac L3-11） 〔本文、2026-12-25〕
[1134] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.0/Buildings/Fluid/SolarCollectors/EN12975.mo — Buildings v12.1.0 の 17 ファイル（`Fluid/Geothermal/…`、`Fluid/SolarCollectors/…`、`Fluid/HeatExchangers/Radiators/RadiatorEN442_2.mo`、`Electrical/…`、`DHC/Loads/BaseClasses/…`）。同じパスを v12.1.2 と `cmp` し、12 が同一、5 つの差（`Battery.mo` の注釈、`GroundTemperatureResponse.mo` の `when` の書き換え、`temperatureResponseMatrix.mo` の型の宣言、`gFunction.mo` の配列の初期化、`EN12975.mo` の注釈）を `diff` で読んだ。掘り下げ hvac L3-10・L3-11 〔本文、2026-12-25〕

### 掘り下げ資料で足した出典（熱流体・設備の物理 L3-8・L3-9、S238）

`book/deep-dive/hvac/` のチラー・冷却塔・氷蓄熱と熱源プラントのページが引く。章ではないので、件数の表の「主軸の章が引く」には数えない。2026-12-25 の確認。すべて Buildings のタグ v12.1.2 のファイルを `curl -sL` で取得し（HTTP 200）、手元の Buildings 12.1.2 と一致することを `cmp` で確かめた。v12.1.0（CI が使う版）の同じ 16 ファイルも取得して比べ、物理の式は同じで、違いは図の注釈の 3 か所と `defaultComponentName` の綴りだけだった。

[1135] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/ElectricEIR.mo — Buildings v12.1.2 `Fluid/Chillers/ElectricEIR.mo`（ElectricEIR（DOE-2 と EnergyPlus の電気チラーの係数法。能力と電力の曲線に蒸発器出口温度と凝縮器入口温度を使う）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1136] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/BaseClasses/PartialElectric.mo — Buildings v12.1.2 `Fluid/Chillers/BaseClasses/PartialElectric.mo`（`QEva_flow_ava`・`PLR1`・`PLR2`・`CR`・`P`・`QCon_flow`・`COP` の式、`PLRMin`・`PLRMinUnl`・`PLRMax` の意味、双二次の関数 `biquadratic`。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1137] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/Data/ElectricEIR.mo — Buildings v12.1.2 `Fluid/Chillers/Data/ElectricEIR.mo`（記録 `ElectricEIRChiller_McQuay_WSC_471kW_5_89COP_Vanes` の定格（471.2 kW、COP 5.89、流量、温度の範囲）と 3 組の係数だけ。ファイルは 487708 バイトで約 160 の記録を持ち、全体は読んでいない。EnergyPlus と DOE-2 の資料から来たという注記。掘り下げ hvac L3-9。該当の記録だけ読み、ファイル全体は読んでいない） 〔一部、2026-12-25〕
[1138] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/Carnot_TEva.mo — Buildings v12.1.2 `Fluid/Chillers/Carnot_TEva.mo`（`Carnot_TEva`（蒸発器側の温度でカルノー COP に効率を掛けるチラー。`COP_nominal` などの引数と容量の上限が無いこと）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1139] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Chillers/BaseClasses/Carnot.mo — Buildings v12.1.2 `Fluid/Chillers/BaseClasses/Carnot.mo`（`TConAct = T + QCon/QConNom·TAppCon`、`TEvaAct = T - QEva/QEvaNom·TAppEva` の式、`COP = etaCarnot·COPCar·etaPL`、部分負荷の多項式 `a`。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1140] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/YorkCalc.mo — Buildings v12.1.2 `Fluid/HeatExchangers/CoolingTowers/YorkCalc.mo`（`YorkCalc`（アプローチの相関、設計点で `FRWat0` を解く、ファンの出力と `fraFreCon`・`yMin`、`TAppCor` の分岐）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1141] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/Correlations/yorkCalc.mo — Buildings v12.1.2 `Fluid/HeatExchangers/CoolingTowers/Correlations/yorkCalc.mo`（27 個の係数の相関 `yorkCalc`。入力の範囲の値（湿球 −34.4〜26.7 °C、レンジ 1.1〜22.2 K、水と空気の流量比）は別の `BoundsYorkCalc.mo` にあり、このファイルは参照するだけ。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1142] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/Merkel.mo — Buildings v12.1.2 `Fluid/HeatExchangers/CoolingTowers/Merkel.mo`（`Merkel`（等価な湿り空気の ε-NTU、`ratWatAir`、`UACor` の補正）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1143] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/BaseClasses/Merkel.mo — Buildings v12.1.2 `Fluid/HeatExchangers/CoolingTowers/BaseClasses/Merkel.mo`（`Merkel` の計算（ε-NTU、定格の UA、改訂の注記）。v12.1.0 とは図の注釈だけが違う。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1144] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/HeatExchangers/CoolingTowers/FixedApproach.mo — Buildings v12.1.2 `Fluid/HeatExchangers/CoolingTowers/FixedApproach.mo`（`FixedApproach`（出口水温 = 入口空気の湿球温度 + `TApp`）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1145] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/Tank.mo — Buildings v12.1.2 `Fluid/Storage/Ice/Tank.mo`（氷蓄熱槽 `Tank`（`SOC_start`、`Hf`、`TFre`、熱流量の制限、`m_flow_nominal`）。v12.1.0 とは `defaultComponentName` の注釈の綴りだけが違う。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1146] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/BaseClasses/Tank.mo — Buildings v12.1.2 `Fluid/Storage/Ice/BaseClasses/Tank.mo`（氷蓄熱槽の `q*Δt` の曲線と LMTD* の式、充放電の `x`、`SOC` の積分。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1147] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/BaseClasses/StateOfCharge.mo — Buildings v12.1.2 `Fluid/Storage/Ice/BaseClasses/StateOfCharge.mo`（`SOC` の積分と `discharged`・`charged` の判定（`SOC_start = 0` で充電が始まらないことの元）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1148] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/Fluid/Storage/Ice/Data/Tank/EnergyPlus.mo — Buildings v12.1.2 `Fluid/Storage/Ice/Data/Tank/EnergyPlus.mo`（氷蓄熱槽の記録 `EnergyPlus`（充電と放電の係数 6 個ずつ、刻み 3600 s）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1149] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Data/SolidsPCM.mo — Buildings v12.1.2 `HeatTransfer/Data/SolidsPCM.mo`（相変化材料の記録 `PCM020`（k、d、c、固相と液相の温度 23 °C と 27 °C、潜熱 38900 J/kg、出典 Feustel 1995）。掘り下げ hvac L3-9。ファイル全体を読んだ） 〔本文、2026-12-25〕
[1150] https://raw.githubusercontent.com/lbl-srg/modelica-buildings/v12.1.2/Buildings/HeatTransfer/Conduction/SingleLayer.mo — Buildings v12.1.2 `HeatTransfer/Conduction/SingleLayer.mo`（`SingleLayer`（相変化があるとき内部エネルギー `u` を従属変数にして `ρ ∂u/∂t = k ∂²T/∂s²` を解く）。相変化に関わる部分だけ読んだ。掘り下げ hvac L3-9。相変化の部分だけ読み、ファイル全体は読んでいない） 〔一部、2026-12-25〕
[1151] https://specification.modelica.org/maint/3.6/ — Modelica Language Specification 3.6 の目次（[51] と同じ文書。掘り下げ language。章立てだけ読み、各章の本文は読んでいない） 〔要旨、2026-12-26〕
[1152] https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/ — OpenModelica User's Guide 開発版（v2.0.0-dev.404）の目次（掘り下げ language。見出しだけ読み、節の本文は読んでいない。1.27.2 の手引きではない） 〔要旨、2026-12-26〕
[1153] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/ — OpenModelica User's Guide 1.27（v1.27.2）の目次（掘り下げ language。見出しだけ読み、節の本文は読んでいない） 〔要旨、2026-12-26〕
[1154] https://specification.modelica.org/maint/3.6/arrays.html — Modelica Language Specification 3.6 の第 10 章 Arrays（10.1・10.1.1 の添字の下限、10.3.1 の size、10.6.2 の加減算と `.-`。掘り下げ language L1-1。章の一部の節だけ読んだ） 〔一部、2026-12-26〕
[1155] https://specification.modelica.org/maint/3.6/equations.html — Modelica Language Specification 3.6 の第 8 章 Equations（8.3.2 の for 方程式。掘り下げ language L1-1。その節だけ読んだ） 〔一部、2026-12-26〕
[1156] https://specification.modelica.org/maint/3.6/operators-and-expressions.html — Modelica Language Specification 3.6 の第 3 章 Operators and Expressions（3.2 の演算子の優先順位の表。掘り下げ language L1-1。その節だけ読んだ） 〔一部、2026-12-26〕
[1157] https://specification.modelica.org/maint/3.6/statements-and-algorithm-sections.html — Modelica Language Specification 3.6 の第 11 章 Statements and Algorithm Sections（11.2.2 の for 文。掘り下げ language L1-1。その節だけ読んだ） 〔一部、2026-12-26〕
[1158] https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html — Modelica Language Specification 3.6 の第 4 章 Classes, Predefined Types, and Declarations（4.4.5 の条件付き部品、4.6 の record と operator record、4.7 の式と変数の数え方、4.8.1 の Real 型、4.8.5 の列挙型。掘り下げ language L1-2・L2-1。その節だけ読んだ） 〔一部、2026-12-29〕
[1159] https://specification.modelica.org/maint/3.6/overloaded-operators.html — Modelica Language Specification 3.6 の第 14 章 Overloaded Operators（14.1 の概要と目次。掘り下げ language L1-2） 〔一部、2026-12-29〕
[1160] https://specification.modelica.org/maint/3.6/connectors-and-connections.html — Modelica Language Specification 3.6 の第 9 章 Connectors and Connections（9.2 の接続集合から式を作る節。掘り下げ language L2-8。その節だけ読んだ） 〔一部、2026-12-29〕
[1170] https://specification.modelica.org/maint/3.6/scoping-name-lookup-and-flattening.html — Modelica Language Specification 3.6 の第 5 章 Scoping, Name Lookup, and Flattening（5.3.1 の単純名の探索の順と import が継承されないこと、5.3.3 の先頭の点、5.4 の inner と outer、5.5 の inner outer。掘り下げ language L2-3・L2-4。その節だけ読んだ） 〔一部、2026-12-29〕
[1171] https://specification.modelica.org/maint/3.6/packages.html — Modelica Language Specification 3.6 の第 13 章 Packages（13.2 の import の書き方、13.2.1 の import の名前の探索、13.2.2 の規則。掘り下げ language L2-3。その節だけ読んだ） 〔一部、2026-12-29〕
[1172] https://specification.modelica.org/maint/3.6/inheritance-modification-and-redeclaration.html — Modelica Language Specification 3.6 の第 7 章 Inheritance, Modification, and Redeclaration（7.2.5 の each、7.2.6 と 7.3.3 の final、7.3 と 7.3.2 の置換の制約の型と修飾。掘り下げ language L2-4。その節だけ読んだ） 〔一部、2026-12-29〕
[1200] https://specification.modelica.org/maint/3.6/functions.html — Modelica Language Specification 3.6 の第 12 章 Functions（12.1〜12.4 の宣言・制限・純粋な関数・呼び出し、12.6 の record の生成関数、12.7 の smoothOrder と derivative、12.8 の Inline・GenerateEvents。掘り下げ language L2-2。その節だけ読んだ） 〔一部、2026-12-29〕
[1222] https://specification.modelica.org/maint/3.6/interface-or-type-relationships.html — Modelica Language Specification 3.6 の第 6 章 Interface or Type Relationships（6.2 の型と部分型、6.4 の互換性。掘り下げ language L2-4。その節だけ読んだ） 〔一部、2026-12-29〕
[1223] https://specification.modelica.org/maint/3.6/modelica-concrete-syntax.html — Modelica Language Specification 3.6 の付録 A Modelica Concrete Syntax（A.2.5 の修飾の文法。掘り下げ language L2-4。その節だけ読んだ） 〔一部、2026-12-29〕
[1212] https://specification.modelica.org/maint/3.6/annotations.html — Modelica Language Specification 3.6 の第 18 章 Annotations（冒頭、18.1 のベンダー固有の注記、18.2 と 18.2.1 の Documentation・info・revisions・リンク、18.3 の Evaluate、18.4 の experiment と HideResult、18.7 の DocumentationClass、18.8.2 の uses。掘り下げ language L1-4・L3-4。その節だけ読んだ） 〔一部、2026-12-29〕
[1213] https://specification.modelica.org/maint/3.6/unit-expressions.html — Modelica Language Specification 3.6 の第 19 章 Unit Expressions（冒頭と 19.1 の単位式の文法。掘り下げ language L2-5。その節だけ読んだ） 〔一部、2026-12-29〕
[1214] https://specification.modelica.org/maint/3.6/class-predefined-types-and-declarations.html — Modelica Language Specification 3.6 の第 4 章 Classes, Predefined Types, and Declarations（4.8.1 の Real 型の属性。掘り下げ language L2-5。その節だけ読んだ） 〔一部、2026-12-29〕
[1215] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html — OpenModelica 利用者の手引き 1.27 の OpenModelica Compiler Flags（`--unitChecking`・`--ignoreSimulationFlagsAnnotation`・`--ignoreCommandLineOptionsAnnotation`。掘り下げ language L1-4・L2-5。その旗だけ読んだ） 〔一部、2026-12-29〕
[1216] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html — OpenModelica 利用者の手引き 1.27 の Simulation Flags（`-override`・`-ignoreHideResult`・`-s`・`-lv`。掘り下げ language L1-4。その旗だけ読んだ） 〔一部、2026-12-29〕
[1217] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html — OpenModelica 利用者の手引き 1.27 の Scripting API（`getDocumentationAnnotation`・`getClassComment`・`getAnnotationNamedModifiers` の項。掘り下げ language L3-4。`simulate` の `outputFormat`・`variableFilter` の項。掘り下げ language L1-7。その項だけ読んだ。`diffSimulationResults`・`deltaSimulationResults` の項。掘り下げ language L2-12。その項だけ読んだ）〔一部、2026-12-30〕
[1218] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/Conventions.mo — Modelica Standard Library v4.1.0 `UsersGuide/Conventions.mo`（Documentation の Format の Code・Figures・Hyperlinks、Structure、RevisionHistory の書き方の約束。掘り下げ language L3-4。ファイルは 1865 行で、その節だけ読んだ。手元の 4.1.0+maint.om の同じファイルと差が無い）〔一部、2026-12-29〕
[1219] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/package.mo — Modelica Standard Library v4.1.0 `UsersGuide/package.mo`（5 行目の `DocumentationClass=true`。掘り下げ language L3-4。ファイルは 123 行で、冒頭と表の一部だけ読んだ。手元の 4.1.0+maint.om の同じファイルと差が無い）〔一部、2026-12-29〕
[1237] https://specification.modelica.org/maint/3.6/operators-and-expressions.html — Modelica Language Specification 3.6 の第 3 章 Operators and Expressions（3.6.7 の組み込み変数 time、3.7.2・3.8.4 の事象と離散時間の式、演算子 3.21 の noEvent。掘り下げ language L2-2。その節だけ読んだ） 〔一部、2026-12-29〕
[1238] https://specification.modelica.org/maint/3.6/statements-and-algorithm-sections.html — Modelica Language Specification 3.6 の第 11 章 Statements and Algorithm Sections（11.1 の algorithm 節、11.2.1 の単純な代入文。掘り下げ language L2-2。その節だけ読んだ） 〔一部、2026-12-29〕
[1227] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html — OpenModelica 利用者の手引き 1.27 の Scripting API（`getErrorString`・`setCommandLineOptions`・`linearize`・`diffSimulationResults`。掘り下げ language L3-2・L1-6・L2-12。その項だけ読んだ） 〔一部、2026-12-30〕
[1242] https://specification.modelica.org/maint/3.6/state-machines.html — Modelica Language Specification 3.6 の第 17 章 State Machines（冒頭、17.1 の transition・initialState・activeState、17.3 の意味。掘り下げ language L3-1。17.3.2 は読んでいない） 〔一部、2026-12-29〕
[1243] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/StateGraph.mo — Modelica Standard Library 4.1.0 の StateGraph.mo（FirstExample・PartialStep・PartialTransition・Transition。掘り下げ language L3-1。その部分だけ読んだ） 〔一部、2026-12-29〕
[1252] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/ommatlab.html — OpenModelica 利用者の手引き 1.27 の OMMatlab の節（Linearization の項の `linearize()`・`getLinearStates`・`getLinearInputs`・`getLinearOutputs`。この頁に OMPython の語は無い。掘り下げ language L1-6。その項だけ読んだ） 〔一部、2026-12-30〕
[1267] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/technical_details.html — OpenModelica 利用者の手引き 1.27 の Technical Details の「The MATv4 Result File Format」（`.mat` の 6 つの行列と `dataInfo`。掘り下げ language L1-7。その節だけ読んだ） 〔一部、2026-12-29〕
[1268] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Sources.mo — Modelica Standard Library 4.1.0 の Blocks/Sources.mo の CombiTimeTable（宣言・式・説明の節。掘り下げ language L2-11。そのブロックだけ読んだ） 〔一部、2026-12-29〕
[1269] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Types.mo — Modelica Standard Library 4.1.0 の Blocks/Types.mo の Smoothness・Extrapolation・TimeEvents（掘り下げ language L2-11。その 3 つの列挙型だけ読んだ） 〔一部、2026-12-29〕
[1282] https://specification.modelica.org/maint/3.6/packages.html — Modelica Language Specification 3.6 の第 13 章 Packages（掘り下げ language L3-5。13.4 の 13.4.1・13.4.2） 〔一部、2026-12-29〕
[1283] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omedit.html — OpenModelica 利用者の手引き 1.27: OMEdit の章（掘り下げ language L3-5・L3-7） 〔一部、2026-12-29〕
[1284] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/ReleaseNotes.mo — Modelica Standard Library v4.1.0 `UsersGuide/ReleaseNotes.mo`（掘り下げ language L3-5。VersionManagement と 4.0.0・4.1.0 の冒頭） 〔一部、2026-12-29〕
[1285] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/package.mo — Modelica Standard Library v4.1.0 `package.mo`（掘り下げ language L3-5。冒頭の注記） 〔一部、2026-12-29〕
[1286] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Resources/Scripts/Conversion/ConvertModelica_from_3.2.3_to_4.0.0.mos — Modelica Standard Library v4.1.0 `ConvertModelica_from_3.2.3_to_4.0.0.mos`（掘り下げ language L3-5。呼び出しの数と実例の行） 〔一部、2026-12-29〕
[1300] https://specification.modelica.org/maint/3.6/functions.html — Modelica Language Specification 3.6 の第 12 章 Functions の 12.9 外部関数（掘り下げ language L3-3。12.9 の全体。12.9.5 の例と 12.9.6 のユーティリティ関数は一覧だけ） 〔一部、2026-12-30〕
[1310] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Logical.mo — Modelica Standard Library v4.1.0 `Blocks/Logical.mo`（掘り下げ language L3-8。`Hysteresis` と `OnOffController`） 〔一部、2026-12-30〕
[1311] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Blocks/Nonlinear.mo — Modelica Standard Library v4.1.0 `Blocks/Nonlinear.mo`（掘り下げ language L3-8。`Limiter`） 〔一部、2026-12-30〕
[1312] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Complex.mo — Modelica Standard Library v4.1.0 `Complex.mo`（掘り下げ language L3-8。`operator record Complex`） 〔一部、2026-12-30〕
[1313] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/ComplexMath.mo — Modelica Standard Library v4.1.0 `ComplexMath.mo`（掘り下げ language L3-8。`j`・`exp`・`abs`・`arg`） 〔一部、2026-12-30〕
[1320] https://raw.githubusercontent.com/lbl-srg/BuildingsPy/master/buildingspy/development/regressiontest.py — BuildingsPy `buildingspy/development/regressiontest.py`（`Tester` の説明・許容 `tol`・比べる関数・時間軸の点数 `_nPoi`・`compareVars` の書き出し。掘り下げ language L3-6。全体は読んでいない） 〔一部、2026-12-30〕
[1321] https://api.github.com/repos/modelica/MAP-LIB_ReferenceResults/readme — MAP-LIB_ReferenceResults の README（本文 3 行。参照結果が MSL のリポジトリに移ったという案内。掘り下げ language L3-6） 〔一部、2026-12-30〕
[1322] https://api.github.com/repos/modelica/ModelicaStandardLibrary/contents/ReferenceResults — ModelicaStandardLibrary の `ReferenceResults` フォルダ（フォルダの名前だけ。`Modelica` と `ModelicaTest`。掘り下げ language L3-6） 〔一部、2026-12-30〕
[1323] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md — ModelicaStandardLibrary の README（回帰試験のバッジの行。掘り下げ language L3-6） 〔一部、2026-12-30〕
[1324] https://github.com/lbl-srg/modelica-buildings — Buildings ライブラリ 12.1.2（手元の写しの `Resources` を数えた。配布元とは照合していない。掘り下げ language L3-6） 〔一部、2026-12-30〕
[1330] https://iapws.org/public/documents/UWTF-/IF97-Rev.pdf — IAPWS R7-97(2012) Revised Release on the IAPWS Industrial Formulation 1997 for the Thermodynamic Properties of Water and Steam（2007 年 8 月版。掘り下げ language L2-6。5.1 の Table 5 と 5.2 の式 (12)） 〔一部、2026-12-30〕
[1331] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/package.mo — Modelica Standard Library v4.1.0 `Media/package.mo`（掘り下げ language L2-6。`PartialMedium`・`PartialSimpleMedium`） 〔一部、2026-12-30〕
[1332] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Water/package.mo — Modelica Standard Library v4.1.0 `Media/Water/package.mo`（掘り下げ language L2-6。`ConstantPropertyLiquidWater`・`WaterIF97_ph`） 〔一部、2026-12-30〕
[1333] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/Incompressible.mo — Modelica Standard Library v4.1.0 `Media/Incompressible.mo`（掘り下げ language L2-6。`Glycol47`・`TableBased`） 〔一部、2026-12-30〕
[1334] https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Media/IdealGases/Common/package.mo — Modelica Standard Library v4.1.0 `Media/IdealGases/Common/package.mo`（掘り下げ language L2-6。`SingleGasNasa`・`MixtureGasNasa`） 〔一部、2026-12-30〕
[1340] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html — OpenModelica 利用者の手引き 1.27: Simulation Runtime Flags（`-deltaXLinearize`・`-l` の項だけ。掘り下げ language L1-6） 〔一部、2026-12-30〕
[1350] https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/profiler.html — OpenModelica 利用者の手引き 1.27: Modelica Performance Analyzer（`--profiling` の使い方と出力、5〜25% の費用。掘り下げ language L2-13） 〔本文、2026-12-30〕
