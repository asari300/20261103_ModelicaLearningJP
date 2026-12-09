# Chemical と PowerSystems を新しい版に上げられるかの検証（S114）

所有者の依頼（2026-12-09）「バージョンアップできるか検証したい」。S111 が CI で回している Chemical v2.0.0 と PowerSystems v2.0.0 を、配布元の新しい候補に置き換えても同じ検証が通るかを、手元の OpenModelica 1.27.2 + MSL 4.1.0 で確かめた。確認日はすべて 2026-12-09。値は実行して得たものだけを書く。CI の固定（`ci.yml` の `CHEMICAL_COMMIT`・`POWERSYSTEMS_COMMIT`）は変えていない。上げるかどうかは所有者が決める。

## 1. 結論

| ライブラリ | 結論 | 一言 |
| --- | --- | --- |
| PowerSystems | 上げられる（同じ検証がそのまま通る） | `master`（commit `a6ec86f7`、`package.mo` の version は 2.1.0）。変更は 1 commit・2 ファイルで、`Introductory.Units` の式・変数・値は v2.0.0 と同一 |
| Chemical | 上げられる（同じ検証がそのまま通る） | `master`（commit `33474b4f`、version 2.0.1）と `Branch_21818556`（commit `b25facbd`、version 2.0.2）の両方で通る。式の数は 264 から 272 に変わるが、検証は式の数が一致することしか見ないので手直し不要。assertion 警告 2 件は消えない（値も同じ） |

どちらも検証スクリプトとその試験の手直しは要らなかった（スクリプトは変えていない）。ただし、候補はどれも**タグが付いていない**（PowerSystems の 2.1.0、Chemical の 2.0.1・2.0.2 はタグも Release も無い）。上げるなら「タグ固定」から「ブランチの commit 固定」に方針が変わる。この判断は所有者に残す。

## 2. 候補の一覧（配布元、確認 2026-12-09）

### Chemical（https://github.com/modelica-3rdparty/Chemical）

| 候補 | commit（40 桁） | commit の日付 | `package.mo` の version | `uses`（Modelica） | v2.0.0 との関係 |
| --- | --- | --- | --- | --- | --- |
| タグ `v2.0.0`（今の固定） | `2da36279db8adf3effa142a8dfa270c40b0e517d` | 2025-09-06 | 2.0.0（versionDate 2025-09-06） | 4.0.0 | 基準 |
| `master` | `33474b4f04f7767fd5a40c4880200d44e32a884b` | 2026-05-01 | 2.0.1（versionDate 2025-11-27。それ以降の commit も入る） | 4.0.0 | 40 commit 先（ahead 40、behind 0）。タグ・Release は無い |
| `Branch_21818556` | `b25facbd18f4e96f288603cfff5cba618f7113de` | 2026-04-05 | 2.0.2 | **4.1.0** | `master` から見て 1 commit 先・5 commit 後ろ。commit の題は「verze 2.0.2 - revert of default values #41」。`master` との差は `Examples.mo`・`Interfaces.mo`・`package.mo` と CI 設定の少数行 |
| `Branch_v1.4.1` | `1efed9d5c7812c2d10b65bae111c842ab1e62949` | 2026-05-01 | 1.4.2（versionDate 2023-11-23） | 4.1.0 | 1.x 系列の保守ブランチ（`master` から見て 4 commit 先・158 後ろ）。2.x の「上げる」候補ではない |

ほかのブランチ（保守されていないと判断）: `Branch_eb2c5eb3`（2.0.0-alpha、2025-04-15）、`ThermofluidStream`（2025-02-24）、`ChemicalKinetics`（2021-02-25）、`ClimateChange`（2020-11-24）、`dev`（2018-12-30）、`release`（2015-05-21、v1.1.0-beta と同じ commit）。

- 最新のタグは `v2.0.0`。GitHub の Releases は空。原作者のリポジトリ（https://github.com/MarekMatejak/Chemical）の `master` も同じ commit `33474b4`（2026-05-01）。
- ライセンス: 変化なし。`LICENSE`（BSD 3-Clause、2008-2025）は v2.0.0 と `master` で同一。GitHub の API の判定も BSD-3-Clause。
- OpenModelica の索引（https://libraries.openmodelica.org/index/v1/index.json、確認 2026-12-09）: `2.0.0` は `support`、`2.0.1-master` は `noSupport`。

v2.0.0 から `master` までの変更点（commit 40 件の題と差分の要約。一次の変更記録は無く、`UsersGuide` に 2.0.1 の項も無い）:

- 数値の安定化: 「introduced static state selection for Boundaries.Substance」（2025-11-20）、「Relative regulation forward/backward flow tolerance of chemical kinetics」（2025-12-10）、「Relative regulation of flow turn around in boundaries」（2025-12-12）、「Fix theoretical oscillation of flow zero crossing」（2025-11-30）、「Chemical solution temperature integration」（2025-12-06）、「Fix redundant substance enthalpy equation」（2025-12-08）。
- 初期化と例: 「Examples initialization to start with zero flow」、「Initialization of SimpleReactionsWithJunction example」、「Fix OxygenInWater」、「SimpleFlow as example」、「ADD default values to address issue #41」（2026-03-10）。
- ほか: 注釈と綴りの修正（HTML Tidy、typos）、連絡先（skype・電話）の削除、数値手法の文書（`NumericalMethods.pdf`・`.docx` の追加）、CI の `actions/checkout` を v6 に。
- 変更ファイルは `Boundaries.mo`・`Interfaces.mo`・`Processes.mo`・`Examples.mo`・`Obsolete.mo` など 21 ファイル。`Examples.HeatingOfWater` のモデル本体のテキストは v2.0.0 と `master` で同一（差分なし。依存先の `Boundaries.mo`・`Interfaces.mo` は変わった）。

### PowerSystems（https://github.com/modelica-3rdparty/PowerSystems）

| 候補 | commit（40 桁） | commit の日付 | `package.mo` の version | `uses`（Modelica） | v2.0.0 との関係 |
| --- | --- | --- | --- | --- | --- |
| タグ `v2.0.0`（今の固定、Release あり） | `1ecfd2648d7cd54ed88926594455b713186529de` | 2024-05-07 | 2.0.0（versionDate 2024-05-07） | 4.0.0 | 基準 |
| `master` | `a6ec86f7f0ac64a70155ffcb0bd8bb2d3c3612db` | 2026-10-02 | 2.1.0（versionDate 2026-09-18、`conversion(noneFromVersion = "2.0.0")`） | 4.0.0 | 1 commit 先（ahead 1、behind 0）。タグ・Release は無い |

- ほかのブランチは `release`（commit `df65a546`、2019-02-04、1.0.0 への改名の commit）だけで、保守されていない。最新のタグ・Release は `v2.0.0`。
- 変更点は 1 commit「Make PhaseSystem used by AC3ph replaceable on model level」（理由の本文: PowerSystems が固定していた `PackagePhaseSystem` を、ライブラリの利用側が差し替えられるようにする）。変更は `PowerSystems/AC3ph/Ports.mo`（`package PS` を `replaceable` にし、端子に `redeclare package PhaseSystem = PS` を足す）と `PowerSystems/package.mo`（version と `conversion`）の 2 ファイル。`Examples/` は変わっていない。`ReleaseNotes` に 2.1.0 の項は無い。
- ライセンス: 変化なし。`package.mo` の Modelica License 2.0 の記述も `README.md` も v2.0.0 と同一（`LICENSE` ファイルは今も無い）。
- OpenModelica の索引: `2.0.0` は `support`、`2.1.0-master` は `noSupport`。

## 3. 実行の方法

候補ごとに、専用の空ディレクトリへ SHA 固定で取得した（`git init`、`git fetch --depth 1 origin <sha>`、`git checkout --detach FETCH_HEAD`。`rev-parse HEAD` が指定の SHA と一致することを確かめた）。`HOME` を MSL 4.1.0（`Modelica`・`ModelicaServices`・`Complex`）だけのディレクトリにして、他のライブラリ（手元にある Chemical 2.0.0 など）を拾わないようにした。今の `src/Modelica/external/verify-chemical.mos`・`verify-powersystems.mos` と `verify_chemical.py`・`verify_powersystems.py` を無改造で使った（`CHEMICAL_ROOT`・`POWERSYSTEMS_ROOT` を候補のディレクトリに向けただけ）。同じ例（`Chemical.Examples.HeatingOfWater`、`PowerSystems.Examples.Introductory.Units`）はどの候補にも同じクラス名であった。実行は OpenModelica 1.27.2、WSL。所要時間は `simulate` の戻りの `timeTotal`（コンパイルと実行の合計。同じ候補を 2〜3 回回した範囲）と、`omc` 全体の壁時計の時間。

## 4. 結果

### Chemical.Examples.HeatingOfWater

| | v2.0.0（`2da3627`） | `master`（`33474b4`） | `Branch_21818556`（`b25facb`） | 参考: `Branch_v1.4.1`（`1efed9d`、1.x） |
| --- | --- | --- | --- | --- |
| 読み込み | 成功。「Chemical は Modelica 4.0.0 を要求、4.1.0 を使う」の通知 | 同左 | 成功。通知なし（`uses` が 4.1.0） | 成功。通知なし |
| `checkModel` | 成功。264 式・264 変数（うち自明 214） | 成功。272 式・272 変数（自明 221） | 成功。272 式・272 変数（自明 221） | 成功。117 式・117 変数（自明 81） |
| `simulate`（1 s） | 成功 | 成功 | 成功 | 成功 |
| 質量の変化（相対） | 2.2e-16 | 0 | 0 | 0 |
| 1 s の温度上昇 | 1.0000466 K | 1.0000493 K | 1.0000493 K | 1.0000367 K |
| 暗黙の比熱（基準: 4184 の 0.5 % 以内） | 4179.805 J/(kg K) | 4179.794 J/(kg K) | 4179.794 J/(kg K) | 4179.846 J/(kg K) |
| 中間（0.5 s）の上昇の偏差（許容 1e-4 K） | 1.3e-6 K | 1.8e-9 K | 1.8e-9 K | 1.1e-6 K |
| 検証スクリプトの判定 | 全項目が許容幅内（終了コード 0） | 同左 | 同左 | 同左 |
| `checkModel` の警告 | 3 件（単位の不整合 2、`inner` の自動生成 1） | 同じ 3 件（行番号だけ違う） | 同じ 3 件 | 0 件 |
| `simulate` の assertion 警告（t = 0） | 2 件（`SelfClustering_K` = 53.6963、`liquidWater.X` = 1.00733） | 2 件（**同じ変数・同じ値**） | 2 件（同じ） | 3 件（`solution.mass` 1、`liquidWater.solution.n` 1.01486、`SelfClustering_K` 53.6963） |
| 線形ソルバの「fallback」警告 | あり（3 回とも） | なし | なし | なし |
| 別の警告 | 別名変数の開始値・公称値の衝突の警告 | 同左 | 同左 | なし |
| `timeTotal`（2〜3 回の範囲） | 2.8〜3.4 s | 1.4〜1.7 s | 1.5〜1.8 s | 2.0 s（1 回） |
| `omc` 全体の壁時計 | 6.0〜9.2 s | 4.4〜5.2 s | 4.6〜4.9 s | 5.5 s（1 回） |

- 「初期化時の範囲外の assertion 警告 2 件が新版で消えるか」の答え: **消えない**。`master` も 2.0.2 も同じ 2 件で、値（53.6963 と 1.00733）まで同じ。初期化とシミュレーションは成功する。
- 変わったのは、式の数（264 から 272）、線形ソルバの fallback 警告が消えたこと、`timeTotal` が約半分になったこと。温度上昇と比熱は有効数字 6 桁目から動くが、基準（0.5 %）に対して 4 桁以上の余裕がある。
- 参考の 1.x（`Branch_v1.4.1`）は別のモデル構成（`package.mo` 1 ファイル、117 式）で、assertion は 3 件。2.x を上げる候補ではなく、同じ検証が通ることだけを記録した。

### PowerSystems.Examples.Introductory.Units

| | v2.0.0（`1ecfd26`） | `master`（`a6ec86f`） |
| --- | --- | --- |
| 読み込み | 成功。「PowerSystems は Modelica 4.0.0 を要求、4.1.0 を使う」の通知 | 同左 |
| `checkModel` | 成功。208 式・208 変数（自明 141） | 成功。208 式・208 変数（自明 141） |
| `simulate`（0.1 s） | 成功 | 成功 |
| 有効電力 P（SI の計測器、全時刻の最小〜最大） | 8323.199999999997〜8323.200000000003 W（期待 V²/R = 8323.2 W、相対 1e-9） | 同じ値 |
| 電流の大きさ | 20.4 A（期待 V/R = 20.4 A） | 同じ値 |
| 電圧ベクトルの 50 Hz の回転の誤差（許容 1e-3 V） | 1.4068746168049984e-12 V | 同じ値（全桁一致） |
| 無効電力 0、力率 1、pu と SI の一致 | 許容幅内 | 許容幅内 |
| 検証スクリプトの判定 | 全項目が許容幅内（終了コード 0） | 同左 |
| 警告 | `checkModel`・`simulate` とも 0 件 | 0 件 |
| `timeTotal`（2〜3 回の範囲） | 1.2〜1.6 s | 1.1〜1.4 s |
| `omc` 全体の壁時計 | 4.2〜4.9 s | 4.1〜5.0 s |

`master` の結果は v2.0.0 と数値が全桁一致した（変更が `AC3ph.Ports` の `replaceable` 化だけで、この例の式を変えないため）。

## 5. 適用するならこの差分

PowerSystems と Chemical を別々に上げてよい（取得・cache・検証の step が別）。

1. `.github/workflows/ci.yml`（`ibpsa-aixlib` ジョブ）
   - `CHEMICAL_COMMIT: 2da36279db8adf3effa142a8dfa270c40b0e517d` を `33474b4f04f7767fd5a40c4880200d44e32a884b`（`master`、version 2.0.1）か `b25facbd18f4e96f288603cfff5cba618f7113de`（`Branch_21818556`、version 2.0.2、MSL 4.1.0 を直接要求）に。
   - `POWERSYSTEMS_COMMIT: 1ecfd2648d7cd54ed88926594455b713186529de` を `a6ec86f7f0ac64a70155ffcb0bd8bb2d3c3612db`（`master`、version 2.1.0）に。
   - コメント（387 行）の「Chemical v2.0.0」「PowerSystems v2.0.0」を新しい版の言い方に。step 名の「（v2.0.0）」（449・460 行）を「（master の commit）」などに。
   - `actions/cache` のキーは commit を含むので、そのまま新しい cache になる。`grep 'uses(Modelica'` の step は新版でも通る（Chemical `master` は 4.0.0、2.0.2 は 4.1.0 を出すだけ）。
2. `src/Modelica/external/README.md`（87 行の表）の版と commit、89 行の「264 式・264 変数」（Chemical を上げるなら 272 式・272 変数）。
3. 検証スクリプトの変更は無し。`verify-chemical.mos`・`verify-powersystems.mos`・`verify_chemical.py`・`verify_powersystems.py` の冒頭コメントの「v2.0.0」の語だけ、上げるなら書き換える（動作に関係しない）。試験（`tests/test_modelica_chemical_powersystems_check.py`）はコミットの値を持たず、変更は要らない。
4. `book/chapters/17-other-domains.md`（109・117・118 行）の「v2.0.0」と、Chemical の「264 式・264 変数」（上げるなら 272）は章の編集（このセッションの持ち分の外）。出典 [23] は PowerSystems v2.0.0 が MSL 4.0.0 を宣言する、という記述で、`master` も `uses` は 4.0.0 のまま。
5. `doc/research/libraries-2026-12-09.md` の版の表に新しい commit を書く（S114 の節から参照）。

上げた後の CI の確認は、`gh run list --branch main --limit 3` と `gh run watch <id> --exit-status`（CLAUDE.md の 3 節）。

## 6. 注意（所有者の判断が要る点）

- 候補はどれもタグが無く、`master`（または別ブランチ）の commit 固定になる。commit 固定は、タグの付け替えに影響されない点では今と同じだが、「リリースされた版」ではない。配布元が `master` を巻き戻す、ブランチを消す、という場合に備えて、取得できなくなる可能性は残る（SHA で `git fetch` するので、GitHub が commit を保持する限りは取れる【未確認】）。
- Chemical の `Branch_21818556`（2.0.2）は `master` とは別系統の 1 commit（`master` の 5 commit を含まない）で、題は「revert of default values #41」。どちらを採るかは、配布元の意図（2.0.2 が正式な次の版なのか）を見ないと言えない【未確認。配布元の説明は無い】。
- OpenModelica の索引は、どちらの `master` も `noSupport` と分類する（タグ付きの 2.0.0 は `support`）。
- この検証は 1 つの例ずつの確認で、ライブラリ全体の互換は見ていない。ほかの `Examples`・`Tests` との比較、ライブラリ付属の参照結果との比較もしていない。

## 7. 出典（すべて確認 2026-12-09）

- https://github.com/modelica-3rdparty/Chemical（ブランチ・タグ・commit の一覧、`compare/v2.0.0...master`、`compare/master...Branch_21818556`、各 commit の `Chemical/package.mo`、`LICENSE`）
- https://github.com/modelica-3rdparty/PowerSystems（ブランチ・タグ・Release、`compare/v2.0.0...master`、各 commit の `PowerSystems/package.mo`、`PowerSystems/AC3ph/Ports.mo`、`README.md`）
- https://github.com/MarekMatejak/Chemical（原作者のリポジトリ。タグと `master` の commit）
- https://libraries.openmodelica.org/index/v1/index.json（OpenModelica の索引。`2.0.1-master`・`2.1.0-master` の区分）
