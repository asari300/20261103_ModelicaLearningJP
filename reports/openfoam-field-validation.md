# Foundation 12 ASCII field 交換の検証記録

確認 2026-11-06 UTC。実装はPython標準ライブラリ。**実OpenFOAM実行は依存不足で未実施**。fixtureは公式書式を参考に独自人工値で作成したsynthetic fieldであり、実ソルバ出力ではない。

## 一次資料と静的再確認

- [Foundation 12 User Guide 4.2](https://doc.cfd.direct/openfoam/user-guide-v12/basic-file-format): FoamFile、dimensions、boundaryField、uniform/nonuniform List<scalar>を取得して確認。
- [Foundation 12 wallHeatFlux.H](https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/src/functionObjects/field/wallHeatFlux/wallHeatFlux.H): wallHeatFluxはvolScalarField、patch選択、既定でfieldを書き出す、ライブラリ設定例を確認。
- [wallHeatFlux.C](https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/src/functionObjects/field/wallHeatFlux/wallHeatFlux.C): dimensionはmass/time³ = W/m²、`wallHeatFluxBf = -qBf`、面積積分。放射field `qr`がある場合は更に差引く。
- [solid isotropic.C](https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/src/ThermophysicalTransportModels/solid/isotropic/isotropic.C): `q = -interpolate(alpha*kappa)*snGrad(T)`。solidの外向き法線でwallHeatFlux正はCFD内向き（JSON adapterの外向き正とは逆）。放射項を含むケースや他モデルへの符号一般化は未検証。
- [heatedDuct metal physicalProperties](https://raw.githubusercontent.com/OpenFOAM/OpenFOAM-12/master/tutorials/multiRegion/CHT/heatedDuct/constant/metal/physicalProperties)とcaseのphysicalPropertiesを再読: thermoTypeとρ=2700、kappa=200、Cv=900、molWeight=27、hf=0は一致し、locationは単一領域`constant`に変更。blockMeshDictは1 m立方、20×1×1、coldは1面で1 m²。fvSchemes Euler、Gauss linear corrected、fvSolution e/eFinal・PIMPLEを静的に再読。静的整合は実行成功や物理精度の証明ではない。

## 契約

`field_adapter.exchange`: 同一の数値時刻ディレクトリにある`wallHeatFlux`と`T`のASCII `volScalarField`、単一の英数字・underscore patch、面積配列[m²]を入力。dimはそれぞれ `[1 0 -3 0 0 0 0]` と `[0 0 0 1 0 0 0]`。fluxのvalueは`uniform scalar`か `nonuniform List<scalar> N (...)`、Tは固定値`type fixedValue; value uniform ...;`のみ。配列はfieldの面順序に正確に対応するのが呼出側責任。`Q_external=-sum(wallHeatFlux*area)`、温度更新 `T_new=T_old+Q_external*dt/C`、CFD界面エネルギーは逆符号。fieldのTは区間中に保持された0D温度と一致しなければ拒否。境界のvalue数値だけを置換、他patch含む残りはバイト相当のASCII文字列として保全し、同ディレクトリ一時ファイル＋fsync＋os.replaceで原子的に置換。

パーサは通常の辞書の対になったbraceと括弧、`;`、単純な引用文字列、`//` と `/* ... */` コメントを扱う限定実装。nested comments、式、include、`$`置換、ワイルドカードpatch、binary、圧縮list、vector、多領域locationなどは未対応で拒否。キー重複やbrace不整合、非有限値、単位次元、面数、温度、step、時刻およびルート外パスを拒否。`time_s=(step+1)*dt`で0開始一定刻みのみ。header locationがあれば時刻と照合する。信頼済み静止ディレクトリ内で使用すること: symlinkやファイルの同時差替え・クラッシュ後再実行・step履歴/リプレイの永続管理は扱わず、呼出側の排他・再開管理が必須。1Dモデルも同じ単一境界温度と熱流インターフェースを実装すれば接続可能だが、具体的1D solverは含まない。

## 同期driver

`python3 examples/openfoam/run_field.py /tmp/foam-slab-new --dt 1 --steps 10`

Foundation 12環境を設定し、blockMeshとfoamRunがPATHにある場合のみ。新規destinationにケースをコピーし、blockMesh後、`controlDict`に`solver solid`、`deltaT=交換刻み`、writeInterval 1、ASCII、wallHeatFlux function object (`libfieldFunctionObjects.so`, `patches (cold)`, 毎step実行/書出) を設定して`foamRun -case ...`を各区間で再起動する。時刻ディレクトリのflux/Tを読み、cold面積1 m²、0D 10000 J/Kで更新して次区間の初期境界にする。途中失敗時はコピーと途中結果を残して停止し、自動再開しない。出力と状態を消去・上書きしない。時間表現は12桁、単純な正の一定刻みに限定。上記は実solver未検証で、function objectの実ファイル配置、fieldの表現、restart挙動、face順序は実機で確認が必要。

## 実行結果と限界

- `python3 -m unittest tests.test_openfoam_field tests.test_openfoam_boundary tests.test_adapter_acceptance -v`: 10 tests OK。正負符号、人工fluxの80 W、エネルギー±400 J、300→296 K、他patch保全、uniform/nonuniform、値や単位・時刻・パスの拒否を確認。合成定常fluxでdt=1/0.5/0.25秒を5秒まで繰返し、固定300 Kとの差−4 Kを照合。これらは境界計算の代数的検査であり、CFD熱収支や実際の単独CFDとの差、CFD刻み収束ではない。
- `python3 examples/openfoam/run_field.py /tmp/openfoam-run-not-created`: `foamRun unavailable; Foundation 12 environment required` と表示、実行不可。`foamRun`と`blockMesh`はPATHに存在しなかった。
- 次にFoundation 12実出力と各面積・ordering・符号の確認、単独CFDの線形定常解比較、連成の領域全体エネルギー収支、solver/交換刻みと格子掃引を実施する必要がある。ネットワーク一次資料と人工fixtureの検査を実CFD成功と見なさない。
