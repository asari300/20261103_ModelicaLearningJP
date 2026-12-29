# L3-6 回帰試験の仕組み（参照結果と許容差の考え方、この教材の CI の読み方）

- 段: L3（実装・仕様・ツール別）
- 前提: [L2-12](l2-12-compare-results.md)（結果の比べ方と許容）、[35 FMUの流通と再現可能性](../../chapters/35-fmu-distribution.md)の固定と照合（`35-fmu-distribution.md:60`）、[33 検証](../../chapters/33-validation.md)
- 読む時間: 約 45 分
- ここで分かること:
  - ライブラリの回帰試験が何を参照にし、どう比べるか。参照で、試験が守るものが変わること
  - この教材の CI の 3 つの層（記録・STRICT・観察）と、照合の許容の種類。どれも数えた件数つき
  - 照合が版の違いで落ちた例と、落ちたあとの直し方。回帰試験が守らないもの

## 先に断ること

読むだけのページです。omc は動かしません。数は 2 種類です。この教材のファイルを数えた記録（`data/language-regress/`。試験がページと照合し、作り直した数とも照合します）と、手元の Buildings 12.1.2 と MSL 4.1.0 の写しを数えた記録です。MSL の写しに `ModelicaTest` は無く、試験モデルの数は書きません。外のプロジェクトの話は読んだ範囲だけです（取得 6 回のうち、使えたのは 4 回）。

## ライブラリの回帰試験は、何を参照にするか

| 参照 | 例 | 守るもの | 守らないもの |
| --- | --- | --- | --- |
| 前の版の自分の結果 | MSL 3.2.2 は Dymola で、3.2.1+build.4 の参照ファイルに対して試験（`ReleaseNotes.mo:1411`〜`:1412`）[1284]。Buildings 12.1.2 の参照ファイル 1874 個（`ReferenceResults/Dymola`）[1324] | 変更で結果が動いていないこと | 最初の結果が正しいこと |
| 別の道具の結果 | BuildingsPy は `tool` に `openmodelica`・`optimica` を選べるが、参照のフォルダは `Dymola` の 1 つだけを読んだ [1320] | 道具が替わっても同じはずの量 | 参照を作った道具の癖 |
| 厳密解 | この教材のノート（式の解、手計算の行列） | 正しさ | 道具・版の違いで変わる形 |

MSL は試験用ライブラリ `ModelicaTest` を同梱し、リリースノートは「Modelica と付属の ModelicaTest を試した」と書きます（`:1401`）[1284]。参照結果は別のリポジトリにありましたが、そこは今は読み取り専用で、結果は MSL のリポジトリの `ReferenceResults`（`Modelica` と `ModelicaTest` の 2 つのフォルダ）に移ったと書いてあります [1321]、[1322]。README は `ModelicaTest` の回帰試験の状態を、Dymola の試験の報告から取って表示します [1323]。比べる信号を選ぶ `comparisonSignals.txt` の置き場所と形は読んでいません【未確認】。

BuildingsPy の `Tester` [1320] は `.mos` を動かし、結果を等間隔の 101 点以下に補間して参照ファイルにします。理由はコメントに、事象の位置が少し変わって出力の間隔が変わっても、精度を比べやすいからとあります。[L2-12](l2-12-compare-results.md) の `time_tol` と同じ問題への別の答えです。参照ファイル 1874 個のうち 1848 個は時刻を最初と最後の 2 値だけで書きます。既定の許容は `tol=1E-3` で、説明は時刻方向が絶対、値が絶対と相対です。新しい結果が許容の管から出た最大の距離が 0 なら合格です。比べる変数は変数名だけを並べた `compareVars` の `.mos` が持ちます。1810 個あり、`simulate` を含む Dymola の `.mos` と同数です。OpenModelica の `diffSimulationResults` は引数の説明まで読みました [1217]。時間軸の合わせ方と合否の決め方は読んでいません【未確認】。

## この教材の CI の 3 つの層

| 層 | 比べるもの | 動く所 |
| --- | --- | --- |
| 記録 | ページの数字・厳密解と、手元の omc の記録 | `core` ジョブ（omc なし）。`tests/test_language_*.py` と、ノートの記録の照合 |
| STRICT | CI の omc 1.27.2 の結果と、記録・厳密解 | `openmodelica` ジョブ。ノートの omc のセル |
| 観察 | 版で変わる量（`LANG-DIAG|` の行） | 同じジョブのログ。落とさない |

同じ量でも層で意味が違います。記録の層は手元の版（1.28.0-dev.beta.2）の結果をページと合わせるだけで、版が違えば値が変わることを知りません。STRICT の層は、版が違っても同じはずの量（式と変数の数、厳密解との差、名前の並び）だけを必須にします。**最初の 1.27.2 の run までは観察にとどめ、同じだった量だけを必須に上げる**（`SmStateGraph` ほか、`doc_live_api`、`linearize` の量）のが、この教材の手順です。観察の行は `print` を足す箇所が 22 か所あり、15 の run の写しが 1948 行あります。

## 許容と、照合の数え方

照合の許容は 2 種類あります。experiment の Tolerance の `SAFETY`（1000）倍を読む箇所（`tolerance_of`）が 33、固定の定数が 18 個です。固定は絶対（値・K・J）11、時刻（s）4、相対 3 に分かれます。**許容は一律に Tolerance の `SAFETY` 倍ではありません。** 余裕は定数のコメントが測った最大から出ます。放射の室の `AL_RAD_TOL` は 1e-5 K で、測った最大 7.7e-8 K の約 130 倍、`linearize` の `AL_LIN_RTOL` は 1e-4 で、最大 9.25e-6 の約 11 倍です。

照合の呼び出しは、`compare(` が 156、`at_most(` が 116、`Check(` が 73 か所です。これは**箇所の数**で、実行で走る件数ではありません（ループの中の 1 箇所が何件も照合する）。`Check(` のうち 28 か所は常に通る印で、見えた値を残すだけです。記録の層の照合は 942 件で、失敗は 0 です。

## 実例で読む

- **版の違いで落ちた**: 一定の補間の表の節点で、`Tout`・`Q` の最大差が 8 と 600 になり、1.27.2 の最初の run で落ちました。1.27.2 は事象の行を節点の約 1e-10 s 後に書くためで [L2-12](l2-12-compare-results.md)、節点から 1e-3 s 以内の行は左右どちらの値でも通す形に直すと、直したあとの run は 15 ジョブとも成功しました。言語の資料の 18 の run のうち failure の 4 回は、すべて `openmodelica` ジョブで、`core` は 0 回でした。記録の層が通っても、STRICT の層で落ちます。
- **1 本が落ちても残りを回す**: `arrays` の 1 件の不一致で、後ろの `diag`・`events`・`names` が 1.27.2 で動かず、変更が次の run まで確かめられませんでした。今の `marimo_check.sh` は落ちたノートを覚えて残りを全部回し、最後にまとめて失敗します。
- **時間切れ**: `openmodelica` ジョブが 20 分の制限に当たって cancelled（1215 s）になりました。同じ中身の次の run は 884 s で成功し、原因は仕事の量でなく、ランナーの速さで、制限は 45 分に上げました。
- **手元の版が止める所で、古い版は止まらない**: 外部関数の `FnHoldExt` は、手元が翻訳で止め、1.27.2 は結果を出して `Q` が 112.259 W ずれました。このモデルは「結果が出たら値を見る」にせず、観察に回しました。

## 回帰試験が守るもの、守らないもの

- 守る: 記録した量の変化、数と名前の並び、版が違っても同じと確かめた量。
- 守らない: 手元の版の末尾の桁（CI で再現されない）。許容の内側の違い（通ることは同じ値ではない）。観察の行（落ちない）。omc の結果の再現（core の層は omc を動かさない）。

## 数値例（この教材で数えたもの）

| ノート | omc の呼び出し | 記録の照合 |
| --- | --- | --- |
| `dd_language_arrays` | 83 | 178 |
| `dd_language_units` | 41 | 106 |
| `dd_language_diag` | 38 | 164 |
| `dd_language_names` | 40 | 190 |
| `dd_language_events` | 34 | 115 |
| `dd_language_data` | 19 | 55 |
| `dd_language_analysis` | 10 | 134 |
| `dd_language_tools`（読むだけ） | 0 | 0 |

omc の呼び出し 265 は、omc のセルが呼ぶ関数を、結果を出さない代役の omc で動かして数えました（実際の omc は動かしていません）。結果を出さないと通らない枝は数えないので、数は下限です。`analysis`（10）と `data`（12 に `ext` の 7 を足した 19）は、それぞれの試験が数える数と合います。

```bash
python3 src/Python/language/refresh_regress.py
.venv/bin/python -m unittest tests.test_language_regress
```

1 本目は数え直して記録を書き、2 本目は記録とページ、記録と今の木を照合します（omc は動かしません）。

## よくある誤り

- 「許容は Tolerance の 1000 倍」: 照合ごとに違います。固定の定数が 18 個あります。
- 「CI が通れば 1.27.2 で値が合った」: 観察の行と、必須でない量は、通っても合ったとは限りません。
- 「core が通れば手元の記録は正しい」: ページと記録が合うだけで、omc を動かし直しません。

## もっと深く

- 結果の比べ方・許容の決め方: [L2-12](l2-12-compare-results.md)。版の違いの診断: [L1-5](l1-5-read-diagnostics.md)・[L3-2](l3-2-diag-flags.md)
- 固定と照合の考え方: [35 FMUの流通と再現可能性](../../chapters/35-fmu-distribution.md)・[33 検証](../../chapters/33-validation.md)
- 確かめる問い: [exercises/analysis.md](exercises/analysis.md)

## 出典

- 確認日: 2026-12-30。読むだけのページで、omc は動かしていない。CI の run は一覧（`data/ci-run-numbers-2026-12/`）と写し（`data/language-ci-1272/`）から読んだ。節点で落ちた run 52545461330、直したあとの 52555870175、1 本の不一致で後ろが動かなかった 52475830341、時間切れの 52509959547 と、同じ中身が成功した 52511427736、`FnHoldExt` の値を写した 52487171643。取得は 6 回（`data/language-regress/provenance.json`）。使えたのは 4 回で、404 が 1 回、使わなかったのが 1 回。
- [1284] [Modelica Standard Library v4.1.0 の UsersGuide/ReleaseNotes.mo](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.1.0/Modelica/UsersGuide/ReleaseNotes.mo)（確認日 2026-12-30。3.2.2 の節の試験の記述を、手元の写し（配布元の v4.1.0 と同じ。S282）で読んだ）
- [1321] [MAP-LIB_ReferenceResults の README](https://api.github.com/repos/modelica/MAP-LIB_ReferenceResults/readme)（確認日 2026-12-30。本文は 3 行）
- [1322] [ModelicaStandardLibrary の ReferenceResults フォルダ](https://api.github.com/repos/modelica/ModelicaStandardLibrary/contents/ReferenceResults)（確認日 2026-12-30。フォルダの名前だけ読んだ）
- [1323] [ModelicaStandardLibrary の README](https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/master/README.md)（確認日 2026-12-30。回帰試験のバッジの行）
- [1320] [BuildingsPy の buildingspy/development/regressiontest.py](https://raw.githubusercontent.com/lbl-srg/BuildingsPy/master/buildingspy/development/regressiontest.py)（確認日 2026-12-30。master のソースの `Tester` の説明・許容・時間軸・比べる関数を読んだ。全体は読んでいない）
- [1324] [Buildings ライブラリ 12.1.2](https://github.com/lbl-srg/modelica-buildings)（確認日 2026-12-30。手元の写しの `Resources` を数えて読んだ。配布元とは照合していない）
- [1217] [OpenModelica 利用者の手引き 1.27: Scripting API](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/scripting_api.html)（確認日 2026-12-30。`diffSimulationResults` の引数までは L2-12 で読んだ。今回は再取得していない）
- 【未確認】`comparisonSignals.txt`。`ModelicaTest` の試験モデルの数（手元に写しが無い）。`diffSimulationResults` の中身。`compareVars` を OpenModelica の開発チームがどう使うか（BuildingsPy のコメントが「使う」と書くだけ）。Buildings の写しと配布元の一致。1.27.2 で回帰試験の数え方を動かし直した結果（数えたのは手元の木）。
