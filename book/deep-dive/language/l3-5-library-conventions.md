# L3-5 ライブラリの規約（命名・ファイルの並び・版と互換）

- 段: L3（実装・仕様・ツール別）
- 前提: [06 設計](../../chapters/06-design.md)の package と `package.order`（`06-design.md:11`）、[07 MSL](../../chapters/07-msl.md)の要求した版と読み込まれた版（`07-msl.md:84`）、[L1-4](l1-4-annotations.md)・[L3-4](l3-4-documentation.md)
- 読む時間: 約 40 分
- ここで分かること:
  - MSL 4.1.0 の命名の約束と、パッケージの名前・`package.order` の実際
  - `version`・`uses`・`conversion` が決めることと、変換スクリプトが書き換えるもの
  - 版を上げるときに MSL が書いていることと、この教材のライブラリが守る約束・守らない約束

## 先に断ること

読むだけのページです。omc も OMEdit も動かしません。MSL は手元の `4.1.0+maint.om` の写しを読み、数は写しを数えた記録（`data/language-tools/`）から写しました。試験は記録とページを照合します。写しは配布元の v4.1.0 と同じでした（`package.mo` は `revisionId` の 1 行だけ違う）[1218][1284][1285][1286]。この教材のライブラリは直していません。

## 命名（MSL の約束）

MSL の `UsersGuide.Conventions` は名前を次のように決めます [1218]。行は手元の写しです。

- クラス名は大文字で始めます。ただし関数は小文字です（`Conventions.mo:884`・`885`）。
- コンポーネントと変数の名前は、普通は小文字で始めます。`T`（温度）のような慣用は例外です（`:887`）。
- `constant` の名前は、大文字で始めるのが普通です（`:893`）。
- 絵だけ違う 2 つのコネクタは `_a`・`_b` か `_p`・`_n` で区別します（`:898`〜`:899`）。
- 変数名の表があり、`T` は温度、`V` は体積、`v` は電圧です。
- 書式は説明を大文字で始め、字下げを 2 空白にし、クラスの間に空行を入れます（`:746`・`:833`・`:843`）。

MSL では個別のファイルの関数 131 個のうち 125 個が小文字始まりで、関数以外の 2033 個のうち 2031 個が大文字始まりです。例外は関数 6 個と `type` 2 個。

パッケージ名の意味を、読んだ範囲の `Conventions.mo` は定めていません。数えると、`Interfaces` 22・`Utilities` 21・`Examples` 20・`UsersGuide` 18・`Components` 16・`Sensors` 14・`Sources` 13・`Icons` 10・`BaseClasses` 6・`Types` 6 個のフォルダがあります。`Connectors` の表はコネクタの定義の場所に `…Analog.Interfaces` などを挙げます（`Connectors.mo:30`）。変換スクリプトには `FluidHeatFlow` の `Interfaces.Partials` を `BaseClasses` へ移す規則があります（`...mos:273`）。ほかの使い分けを書いた文は見つけていません【未確認】。

## ファイルの並び（仕様 13.4）

フォルダにしたパッケージは `package.mo` を持ち、中の定義はフォルダ名のクラスです [1282]。子はフォルダか `X.mo` です。1 つの `.mo` に 2 つ以上のクラスを置くと、`MODELICAPATH` から読むときに誤りです（13.4.2）。`package.order` は、1 行に 1 つの名前を書くファイルで、あれば、その順に子が加わります。中身が子と合わないと、順は道具しだいで、警告が出てよいとされます。`package.mo` に書いたクラスも載せ、相対順は `package.mo` と同じにします（13.4.1）。

MSL 4.1.0 の `package.order` は 388 個で、`package.mo` を持つ 388 個のフォルダと過不足なく対応し、388 個すべてが子を全部載せます。`UsersGuide` を載せる 21 個は、21 個とも先頭が `UsersGuide` です【理由は未確認】。

## 版と互換（仕様 18.8）

トップのクラスに付ける注記です [1212]。

- `version`: そのクラスの版。中のクラスはみな同じ版です。
- `uses(X(version="…"))`: 使うライブラリ X の版。07 章の数値例 2 の通知は、この宣言を道具が読んだ結果です。
- `conversion(noneFromVersion="…")`: その版のモデルは変更なしで上げられます。
- `conversion(from(version={…}, script="…"))`: 列挙した版のモデルはスクリプトで上げられます。
- `versionDate` など: 日付と build の情報です（18.8.4）。

MSL 4.1.0 の `package.mo` は、`version="4.1.0"`・`versionDate="2025-05-23"`（7〜8 行）、`uses(Complex…, ModelicaServices…)`（11 行）、`noneFromVersion="4.0.0"`（13 行）、7 つの版を挙げる `from(version={…})`（14 行）を持ちます [1285]。4.0.0 のモデルは変更なし、3.x は変換スクリプトで上げる宣言です。

変換スクリプトは 1954 行で、行頭の呼び出しは `convertClass` 173・`convertElement` 101・`convertModifiers` 29・`convertMessage` 21、計 324 です [1286]。規則の意味は仕様の 18.8.2.1 が決めます。実例を 4 つ、縮めて示します。

```text
convertClass("Modelica.Blocks.Sources.Clock", "Modelica.Blocks.Sources.ContinuousClock");   // 56 行
convertElement("Modelica.Media.Water.WaterIF97_base.BaseProperties", "R", "R_s");            // 1950 行
convertModifiers({"…LeakageWithCoefficient", …}, fill("",0), {"c_usefulFlux=0.7"});         // 263〜265 行
convertMessage("Modelica.Electrical.Spice3.Internal.Mosfet.Mosfet", "No support of automatic conversion for internal classes.");   // 344 行
```

1 つ目はクラスの改名、2 つ目はクラスの要素 `R` の改名です。3 つ目は、旧い修飾子の組が空なので、そのクラスの全部の使用に `c_usefulFlux=0.7` を書き足します（書いてあれば、その値が優先。18.8.2.1）。仕様は、既定値が変わった場合に使えると注記します。なぜ 0.7 なのかは読んだ範囲に無く【未確認】です。4 つ目は通知だけです。

## 版を上げるときの約束

MSL のリリースノートは版を `MAJOR.MINOR.BUGFIX` と決め、4.0.0 から使います（`ReleaseNotes.mo:15`・`18`）[1284]。書いてあることは次の 3 つです。

- 4.0.0 は以前の版と互換でありません。検査した変換スクリプトを付け、クラスの改名と移動をしました（`:600`・`:612`）。
- 4.1.0 は 4.0.0 と互換で、名前の変更も移動もなく、変換は要りません。ただし結果は変わりえて、非互換のおそれがある変更が 18 件あります（`Constants.inf` など。`:133`・`:138`）。
- BUGFIX の版は公開の部分に新しい名前を足しません。足したモデルを旧い版で開くと誤りになるからです（`:117`）。

互換を壊す変更の型はスクリプトの 4 つの関数の種類として読めます。クラスの改名・移動は `convertClass`、要素の改名は `convertElement`、修飾子や既定値の変更は `convertModifiers`、自動で直せないものは `convertMessage` です。これは読みで、MSL の定義ではありません。コネクタの変更を別の枠で書いた文は見つけていません【未確認】。

OMEdit には `uses` を読んで変換を出す機能があります（[1283]。[L3-7](l3-7-omedit.md)）。

## この教材のライブラリは、どこまで守るか

`ModelicaLearningJP`（8 つのモデル）と `ThermalPlant`（FMU 用の 1 モデル）を、上の約束に当てました（ファイルから計算した記録 `own_library.csv`）。

| 約束 | この教材 | 判定 |
| --- | --- | --- |
| `package.order` を置く（仕様 13.4.1） | ModelicaLearningJP に有る。ThermalPlant は 1 ファイル 1 クラスで要らない | 守る |
| `package.order` の行は `package.mo` のクラスと同じ順（13.4.1） | 8 行と 8 クラス、順序は同じ | 守る |
| 1 ファイルは 1 クラスで、名前はファイル名（13.4.2） | ThermalPlant.mo は ThermalPlant 1 つ | 守る |
| クラス名は大文字始まり（`Conventions.mo:884`） | 9 個のうち 9 個 | 守る |
| 記号の表: `V` は体積、`v` は電圧 | RC の `V` が電圧 | 守らない |
| `version` と `versionDate`（仕様 18.8.4） | 0 / 2 個のトップクラスが持つ | 守らない |
| `uses`（仕様 18.8.2） | ModelicaLearningJP が Modelica 4.1.0 を宣言。ThermalPlant は MSL を使わない | 守る |
| `conversion`（仕様 18.8.2） | 公開した旧い版が無い | 該当せず |
| `UsersGuide`・`Examples` のパッケージ | 無い。8 つのモデルが 1 つの `package.mo` に並ぶ | 守らない |
| クラスの説明の文字列 | `package.mo` のモデル 4 / 8。ThermalPlant は 0 / 1 | 守らない |
| パラメータは `start` だけにして、既定値を持たせない（ParameterDefaults） | 17 個のうち 17 個が宣言式（`= 値`）で既定値を持つ | 守らない |
| クラスの定義の間は空行（`Conventions.mo:843`） | 7 個の継ぎ目のうち 6 個 | 守らない |
| 説明の文字列は大文字で始める（`Conventions.mo:746`） | ThermalPlant の説明 1 個のうち、小文字始まり 1 個 | 守らない |
| 図の注記（`Placement`・接続の `Line`。仕様 18.6.2・18.6.4） | `connect` 12 個、`Placement` 0 個、`Line` 0 個 | 該当せず |

既定値の約束は翻訳器が値の無いパラメータに警告を出す前提です（`Conventions.mo:1144`）。17 個を `start` に替えるかは、解説書の判断待ちに挙げました。

## 数値例（この教材で数えたもの）

| 数えたもの | 値 |
| --- | --- |
| `package.order`・`package.mo` を持つフォルダ | 388・388 |
| `UsersGuide` を載せる `package.order` と、先頭に置くもの | 21・21 |
| 関数以外の個別ファイルと、大文字始まり | 2033・2031 |
| 変換スクリプトの行数と、行頭の呼び出し | 1954・324（173・101・29・21） |
| この教材の 2 つのライブラリが、約束を守る・守らない・該当せず（表の 14 行） | 5・7・2 |

```bash
python3 src/Python/language/tools.py "<OpenModelica の library にある Modelica 4.1.0+maint.om のフォルダ>"
.venv/bin/python -m unittest tests.test_language_tools
```

1 本目は写しを数えて記録を書き直し、2 本目は記録とページを照合します（MSL も omc も使いません）。

## よくある誤り

- 「命名の約束は仕様が決めている」: 決めているのは MSL の文書です。
- 「`package.order` が無いと読めない」: 仕様は無いことを誤りとしません。順を保つために置くものです（13.4.1）。
- 「`noneFromVersion` を書けば、結果も変わらない」: 宣言は、書き換えが要らないことだけを言います。4.1.0 でも結果は変わりえます。
- 「変換は何でも直す」: `convertMessage` は通知だけです。

## もっと深く

- [06 設計](../../chapters/06-design.md)・[07 MSL](../../chapters/07-msl.md)
- 注記の働きと `uses`: [L1-4](l1-4-annotations.md)。文書の書き方の約束: [L3-4](l3-4-documentation.md)
- OMEdit での読み込みと変換: [L3-7](l3-7-omedit.md)
- 確かめる問い: [exercises/tools.md](exercises/tools.md)

## 出典

- 確認日: 2026-12-29。読むだけのページで、omc・OMEdit は動かしていない。
- [1282] [Modelica Language Specification 3.6 の第 13 章 Packages](https://specification.modelica.org/maint/3.6/packages.html)（確認日 2026-12-29。13.4 の 13.4.1・13.4.2 を読んだ）
- [1212] [Modelica Language Specification 3.6 の第 18 章 Annotations](https://specification.modelica.org/maint/3.6/annotations.html)（確認日 2026-12-29。18.6.2・18.6.4、18.8 の 18.8.1〜18.8.4 を読んだ）
- [1218] [Modelica Standard Library v4.1.0 の UsersGuide/Conventions.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/Conventions.mo)（確認日 2026-12-29。ModelicaCode の Format・Naming・ParameterDefaults を、手元の写しで読んだ）
- [1284] [Modelica Standard Library v4.1.0 の UsersGuide/ReleaseNotes.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/ReleaseNotes.mo)（確認日 2026-12-29。VersionManagement と、4.0.0・4.1.0 の冒頭を読んだ）
- [1285] [Modelica Standard Library v4.1.0 の package.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/package.mo)（確認日 2026-12-29。冒頭の注記を読んだ）
- [1286] [Modelica Standard Library v4.1.0 の ConvertModelica_from_3.2.3_to_4.0.0.mos](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/Resources/Scripts/Conversion/ConvertModelica_from_3.2.3_to_4.0.0.mos)（確認日 2026-12-29。呼び出しを数え、実例の行を読んだ。全体は読んでいない）
- [1283] [OpenModelica 利用者の手引き 1.27: OMEdit](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omedit.html)（確認日 2026-12-29。「Convert Libraries using Conversion Scripts」の節を読んだ）
- 【未確認】MSL がパッケージ名（`Interfaces` など）の使い分けを書いた文。コネクタの変更を互換の枠で書いた文。`package.order` の先頭に `UsersGuide` を置く理由。`c_usefulFlux=0.7` の理由。MSL の `Conventions.mo` のうち、Documentation と Icons の節（L3-4 が読んだ分を除く）。上流の `.mo` は 3 つを取得し、`Conventions.mo` は S273 の取得を使った（今回の取得は 6 回）。
