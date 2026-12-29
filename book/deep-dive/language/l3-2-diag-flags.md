# L3-2 診断のフラグと版ごとの文面

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-5 エラーと警告の読み方](l1-5-read-diagnostics.md)、[L2-9 初期化の失敗を読む](l2-9-init-failures.md)。この資料の `diag` のモデルと記録
- 読む時間: 約 30 分
- ここで分かること:
  - 診断が出る 3 つの場所（`getErrorString`・`-d=`・`-lv=`）と、同じ失敗に旗を付けると何が増え、何が増えないか
  - 版で変わる診断の 3 種類（文面・止めるかどうか・結果の列や統計）と、変わらない鍵の語
  - 版ごとの文面を引くときの決まり（鍵の語と数だけを照合する、引いた数字は引かれた側と照合する）

## 診断が出る 3 つの場所

omc の診断は、3 つの出し方があります。

- `getErrorString()`: スクリプトが、そこまでの呼び出しが積んだエラーと警告を文字列で返します [1227]。一度読むと空になります（手元の版で、同じ段を 2 回読んで確かめた）。この教材の実行は読み込み・検査・翻訳と実行の 3 段で呼び、段の目印をつけて標準出力へ出します（記録 `diag.json` の `stages`）。
- `-d=`（コンパイルの旗）: `setCommandLineOptions("-d=initialization")` で、翻訳の診断を増やします [1227] [322]。出た文は翻訳をする `simulate` の段の `getErrorString` に入ります。
- `-lv=`（実行の旗）: `simulate` の `simflags` に渡し、実行のログ（`LOG_` の行）を増やします [310]。出た文は `simulate` が返す `messages` に入ります。`LOG_STDOUT`・`LOG_ASSERT` は常に有効で（`-lv=-LOG_STDOUT` で止められます）、`-w` は、ログの流れが無効でも警告を全部出します [310]。

旗は結果の値を変えません。`InitFew` に `-d=initialization` を付けても、`-lv=LOG_INIT` を付けても、`TA`・`TW` の最後の行は旗なしと同じです。

## 同じ失敗に旗を付ける

| 失敗 | 旗なし | 増えるもの | CI の 1.27.2 |
| --- | --- | --- | --- |
| `InitFew`（足りない） | `The initial conditions are not fully specified.` | `-d=initialization` は `TW` を挙げる。`-lv=LOG_INIT` は初期化の開始と終わりの行だけで、変数名は無い。`-lv=LOG_INIT_V` は全部の状態の値（`TW(start=8) = 8`）を並べるが、固定とみなした変数は挙げない | `-d=initialization`・`LOG_INIT` は同じ。`LOG_INIT_V` は未実行 |
| `InitOver`（矛盾） | `over specified` と、実行の `LOG_INIT` の `inconsistent due to the following equation` | `-d=initialization` は取り除いた式（`T = $START.T`）を `redundant` として挙げる。`-lv=LOG_INIT` は初期化の開始と終わりの行 | 旗は未実行 |
| `InitNonlin`（`Q=-1000`、解が無い） | 診断は空。実行の `Solving non-linear system 3 failed at time=0.` | `-lv=LOG_NLS` は反復 4418 回と `FAILED`。`-lv=LOG_INIT` は `no suitable start values` の警告。`-d=initialization` と `--tearingMethod=omcTearing` は何も変えない（同じ失敗） | `LOG_NLS` は同じ（関数評価の回数だけ違う）。ほかは未実行 |

「足りない」は実行のログに固定とみなした変数の名前がありません（`LOG_INIT_V` は全部の状態の値を並べるだけです）。コンパイルの旗が名前を挙げます。「解けない」は実行の旗です。`LOG_INIT` の警告は `T(start=300)` に start を与えるよう勧めますが、この系は実数の解が無く（[L2-9](l2-9-init-failures.md)）、start を変えても直りません。**旗の案内は原因とは限りません。**

## 版で変わる診断

手元の 1.28.0-dev.beta.2 と、CI の 1.27.2 で、同じモデルの診断を突き合わせました。変わるものは 3 種類です。

| 項目 | 手元の 1.28.0-dev.beta.2 | CI の 1.27.2 |
| --- | --- | --- |
| 検査の数の行（`Grow1`） | `The model is globally balanced with 1 equation(s) and variable(s).` | `Class Grow1 has 1 equation(s) and 1 variable(s).` |
| `SingFew` の検査 | 数の行のあとに `Error: The model has 1 equation(s) too few.` | 数の行だけ。`Too few equations` は翻訳の段（両版）で出る |
| `BrokenAssert` | 14 行・最後の時刻 2600 s | 14 行・2600 s。`assert` の文はログに無い |
| `BrokenLoop` | 結果は 600 s の行まで | 結果は 8 行で、500 s まで |
| `StepTimeIf` の `LOG_STATS` | 状態事象 0・時間事象 1 | 状態事象 1・時間事象 0 |
| `FnHoldExt`（`derivative` の無い外部関数） | 翻訳で止まる（`is non-existent`） | 止まらず、`Q` が最大 112.259 W ずれる |
| `BrokenFinalRedeclare` | 検査が `Redeclaration of final component wall is not allowed.` で失敗 | 検査は診断なしで通り、`final` を無視して置換が効く（`room.T` の最後は 9.17915001 K。置換が無視されたなら 9.93262053 K） |
| `SingFixed` の `TA`・`TB` | 結果の csv に列がある | 列が無い |
| `UnitBadOff`（単位の検査の旗なし） | 検査で `INCONSISTENT due to specified unit information` の警告。式は `Kp*(Tset - T)` | 同じ警告で、式は `Kp * (Tset - T)`。旗なしでも出る理由は【未確認】 |
| `ConnDoubleFix` | `Found equation without time-dependent variables` | 同じ |
| `Init*` の `dassl` の警告 | `LOG_STDOUT` の `Integration method dassl is deprecated ...` が出る | 旗を付けた 3 回の実行のメッセージに無い |
| `InitNonlin`（`Q=-1000`）の `LOG_NLS` | 反復 4418 回・関数評価 6415 回 | 反復 4418 回・関数評価 6421 回 |

上の 2 行は文面、`UnitBadOff` は同じ警告の中の式の書き方、`BrokenAssert` から `BrokenFinalRedeclare` までの 5 行は止め方と結果の中身（行数・統計・値）、`SingFixed` は結果の列、最後の 2 行は実行のログの中身です。**手元の版が止める形を、ほかの版が止めるとは限りません。** `FnHoldExt` は 1.27.2 が止めずに誤った値を出し、`BrokenFinalRedeclare` は仕様が禁じる置換を止めずに効かせました（`room.T` の最後は置換が効いた値 9.17915001 K）。結果が出たから成功、と読むのは危険です。

## 版ごとの文面を引く決まり

1. 照合するのは、鍵の語（`Too few`・`out of bounds`・`inconsistent`）と数（式と変数の数、行数）です。位置、括弧の中の式の書き方（`C*der(T)` と `C * der(T)`）、周りの行は版で変わるので照合しません。
2. 文面と数字には、版と run を付けます。引く側の数字は引かれた側の今の値と試験で照合します（この表は `data/language-ci-1272/` の写しと、手元の記録と照合しています）。
3. 手元の版が止める・警告するモデルは、ほかの版で結果が出たときの値を、CI のログへ出すだけにします。必須にすると、止めない版で CI が落ちます。
4. ログに無いことは出さなかった証拠になりません。結果が出たモデルの `simulate` の `messages` は、CI のログに出ません（`BrokenAssert` の文）。

CI のログは `LANG-DIAG|<モデル>|<行>` の形で、`Error:` は `Error -` に替えて出ます。写しは `Error:` に戻したものです。

FMI の旗（`canGetAndSetFMUstate` など、FMU が宣言する能力）は別の話で、[最適化 L3-2](../optimization/l3-2-fmi-flags.md) に降りてください。

## 数値例（この教材で実行したもの）

旗の実験は手元の omc（1.28.0-dev.beta.2）で `refresh_language_diag_init.py` が行いました。記録は [`data/language-diag/init_diag.json`](../../../data/language-diag/init_diag.json)（旗ごとの文面）と `init_cases.csv` です。旗のうち `-d=initialization`・`-lv=LOG_INIT`（どちらも `InitFew`）と `-lv=LOG_NLS`（`InitNonlin`、`Q=-1000`）の 3 回は CI の 1.27.2 でも動き（[`diag_run52511427736.csv`](../../../data/language-ci-1272/diag_run52511427736.csv)）、表の「同じ」はこの写しとの照合です。ほかの旗は手元だけです。版の表の 1.27.2 は `data/language-ci-1272/` の写しにある行と、CI のノートがログに出した `rows:` の行（[`values_run52487171643.csv`](../../../data/language-ci-1272/values_run52487171643.csv)）と、置換の値の行（[`values_run52490696887.csv`](../../../data/language-ci-1272/values_run52490696887.csv)）と、単位の警告の行（[`values_run52495073518.csv`](../../../data/language-ci-1272/values_run52495073518.csv)）です。

```bash
python3 src/Modelica/language-experiments/diag/refresh_language_diag_init.py
.venv/bin/python -m unittest tests.test_language_diag_init
```

## よくある誤り

- 「旗を付けると結果が変わる」: 診断の量が変わるだけです。`InitFew` の最後の行は旗によらず同じでした。
- 「実行のログが勧める start を直す」: 解が無い系では直りません。
- 「手元で止まるなら、CI でも止まる」: `FnHoldExt` は 1.27.2 で止まりませんでした。
- 「ログが勧める `--tearingMethod=omcTearing` で直る」: 解が無い系では同じ失敗でした。
- 「文面を丸ごと照合する」: 文面は版で変わります。鍵の語と数を照合します。

## もっと深く

- 診断を読む入口: [L1-5](l1-5-read-diagnostics.md)、初期化の失敗: [L2-9](l2-9-init-failures.md)、式の過不足: [L2-8](l2-8-singular-systems.md)
- 事象の統計（`LOG_STATS`）: [L1-3](l1-3-discrete-events.md)・[L2-7](l2-7-smooth-noevent.md)
- 確かめる問い: [exercises/diag.md](exercises/diag.md)

## 出典

- 確認日: 2026-12-29。旗の文面は omc 1.28.0-dev.beta.2（手元）。1.27.2 は CI の run 52452157985・52464546783・52470382787・52475830341・52487171643・52490696887・52495073518・52511427736 の `openmodelica` ジョブのログの写し（旗の 3 回は最後の run）。
- [310] [OpenModelica 利用者の手引き 1.27: Simulation Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/simulationflags.html)（確認日 2026-12-29。`-lv` の説明（`LOG_INIT`・`LOG_NLS`・`LOG_STATS` と、常に有効な `LOG_STDOUT`・`LOG_ASSERT`）と、`LOG_INIT_V`、`-lv=-LOG_STDOUT` で止められること、`-w` を読んだ。本文を取得）。
- [322] [OpenModelica 利用者の手引き 1.27: Compiler Flags](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/omchelptext.html)（確認日 2026-12-29。`-d` と、デバッグの旗 `initialization`（既定は無効、初期化の追加情報）を読んだ。`--tearingMethod` の選択肢（`omcTearing` を含む）も読んだ。本文を取得）。
- [1227] [OpenModelica 利用者の手引き 1.27: Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html)（確認日 2026-12-29。`getErrorString` と `setCommandLineOptions` の項を読んだ。本文を取得）。
- 【未確認】`-d=` の旗の全体（`initialization` だけ読んだ）。`getErrorString` が読むと空になることの 1.27.2 での確認（手引きは「現在のエラーメッセージを返す」とだけ書く）。1.27.2 の `-lv=LOG_INIT_V` と、`-d=initialization` の `redundant` の文。`--tearingMethod=omcTearing` が、解の有る系で効くか。
