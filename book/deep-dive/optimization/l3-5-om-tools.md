# L3-5 OMPython・OMSens・OMSysIdent・OMOptim の現状

- 段: L3（実装・仕様・ツール別）
- 前提: [L1-2 感度解析](l1-2-sensitivity.md)、[L1-3 同定](l1-3-identification.md)、[L3-1 OpenModelica の `-override` 掃引](l3-1-omc-override-sweep.md)
- 読む時間: 約 25 分
- ここで分かること:
  - OpenModelica の周辺にある 4 つの道具（OMPython・OMSens・OMSysIdent・OMOptim）の、リポジトリの状態（archive、最後の push、最新の release）。2026-12-17 に確認
  - 公式の利用者の手引き（1.27 と latest）が、それぞれをどう書いているか
  - 手元の omc 1.27.2 の配布物に、どれが入っているか
  - 「更新が無い」と「動かない」を分けて書く方法

## 確かめたこと、確かめていないこと

この教材の最適化の資料は、omc の旗（L3-1・L3-3・L3-4）と自作の Python で動かしてきました。OpenModelica には、ほかにも道具があります。このページは、その道具が今どういう状態かを、日付つきの事実で整理します。確認は 2026-12-17 です。日付は変わるので、数字を使うときは取り直してください。

一方で、**この教材ではどの道具も入れておらず、動かしてもいません**。OMPython は pip で入れる Python のパッケージですが、依存を増やさない方針で入れていません。ここにあるのは、公式の文書、GitHub の API、手元の omc のファイルの有無だけです。「動く」とも「動かない」とも書きません。

## 公式の記述

OpenModelica の利用者の手引きは、1.27 と latest（開発版 v2.0.0-dev）の両方を読みました。

- **OMPython**: 手引きは「OMPython は単独のパッケージではなく、OpenModelica のインストールに依存する」と書きます（1.27）[669]。latest の頁は、OMPython v4.0.0 の主な使い方に合わせた互換の層があること、実行体を直接動かして OMC を使わずに走れる形があることを書きます [670]。OMPython の README は、Python 3.10 以上、pip か conda での導入、使う OpenModelica を選ぶ順序を書きます [665]。
- **OMSens**: 手引きは、感度解析と最適化のモジュールとして紹介し、個別・複数パラメータの掃引・ベクトルの 3 つの型と、OMEdit からの実行を書きます。1.27 と latest で、この節は同じです [500]、[505]。README は Python 3.12 以上、`pip install OMSens` を書きます [664]。
- **OMSysIdent**: 手引きは「OpenModelica の道具の一部だが、主な配布物には同梱されず、別に取得する」と書き、Ceres ソルバーを使うこと、2020 年 9 月に OMSimulator から切り出したこと、2020-10-07 時点で Linux で動き、Windows には作業が要ると書きます。1.27 と latest で同じ文面です [667]、[668]。README にも同じ経緯があります [334]。
- **OMOptim**: 1.27 の手引きの Optimization の頁には、OMOptim による掃引の節が残っています [501]。latest の同じ頁には、OMOptim の節も CasADi の節もありません [503]。OMOptim の README は「保守されておらず、1.28 の後で OpenModelica から取り除かれた。1.28 が OMOptim を作れる最後の版」と書きます [333]。
- **OMSens_Qt**: OMEdit に載せる OMSens の GUI のプラグインです [666]。

## リポジトリの状態

GitHub の API（読み取りだけ）で、各リポジトリの状態を取りました [671]。

| 道具 | archive | 最後の push | 最新の release |
| --- | --- | --- | --- |
| OMPython | archive ではない | 2026-11-18 | v4.1.0（2026-09-01） |
| OMSens | archive ではない | 2026-12-12 | v1.0.3（2026-12-12） |
| OMSens_Qt | archive ではない | 2026-09-24 | なし |
| OMSysIdent | archive ではない | 2021-10-14 | なし |
| OMOptim | archive 済み | 2026-12-07 | なし |
| OpenModelica-doc | archive 済み | 2019-06-17 | なし |

最後の push の日付と release の有無は、事実の列挙です。OMOptim は、archive 済みで、最後の push が 2026-12-07 です。OMSysIdent は archive ではなく、最後の push が 2021-10-14 で、release がありません。OpenModelica-doc（旧い手引きの元）は archive 済みで、最後の push が 2019-06-17 です。このため、このページの出典には、旧い手引きの URL（OpenModelica-doc の元）を使いませんでした（[L3-3](l3-3-omc-forward-sensitivity.md) は、注記の有無を比べるために引いています）。

## 手元の omc 1.27.2 の配布物

apt で入れた omc 1.27.2 のパッケージに、ファイルがあるかを調べました（実行はしていません）。

| 手元にあるか | 結果 |
| --- | --- |
| `OMSimulator`（コマンド） | ある |
| `OMSimulatorPython3`（コマンド） | ある |
| `libOMSimulator.so` | ある |
| `libomsensplugin.so`（OMEdit の OMSens_Qt プラグイン） | ある |
| `libipopt.a` | ある |
| `OMOptim`（コマンド） | ない |
| `OMSysIdent` という名前のファイル | ない |
| Python のモジュール `OMPython` | ない |
| Python のモジュール `OMSens` | ない |

OMSysIdent が無いのは、手引きの「同梱されない」と合います。OMOptim も、1.27.2 の配布物には入っていません。理由は確かめておらず、事実だけを書きます（README は 1.28 の後で取り除かれたと書きます）。`libomsensplugin.so` が OMEdit から OMSens を動かすための部品であることは、パッケージの説明にあります。それが GitHub の OMSens（Python）の全体を含むかは【未確認】です。OMSimulator は同梱されています。

## 「止まっている」と「動かない」

最後の push が古いことは、動かないことの証明ではありません。逆に、最近の push があっても、自分のモデルで動く保証にはなりません。確かめるなら、この順序を勧めます。

1. 公式の手引きに載っているか（1.27 と latest で差があるか）。
2. リポジトリが archive か、最後の push と release はいつか。
3. 手元の omc の版が、道具の対応する版か（OMPython の README は、`version` 引数で 1.27 の系列を選べると書きます [665]）。
4. 小さなモデルで 1 回動かす。

4 を実行するのは、依存を入れてよいと決めたときです。入れるかどうかは、教材の判断事項です。L3-1 の自作の呼び出し（`subprocess`）は、1 点ずつの掃引には足りています。

## 数値例（この教材で実行したもの）

実行したのは、データの取得と、手元のファイルの有無の確認だけです。

```bash
python3 src/Modelica/optimization-experiments/refresh_optimization_tools.py   # gh api で GitHub を読み取る
python3 src/Python/figures/fig_optimization_tools.py                          # CSV から表の行を作る
python3 -m unittest tests/test_optimization_tools_results.py
```

結果は [`data/optimization-tools/`](../../../data/optimization-tools/README.md) にあります。試験は通信せず、表が CSV と合うことを見ます。OMPython・OMSens・OMSysIdent・OMOptim は入れていません。

## よくある誤り

- 「archive ではないから、使える」: archive の有無は、保守の状態の一部です。確認: 手引きの版と、手元の omc の版を合わせる
- 「手引きに載っているから、手元の配布物に入っている」: OMSysIdent は載っていて、入っていません。確認: ファイルの有無を見る
- 「README に最近の日付があるから、新しい手引きと合っている」: 手引きの 1.27 と latest で、OMOptim の節が消えているように、差があります。確認: 両方の版を読む

## もっと深く

- 感度解析の旗: [L3-3](l3-3-omc-forward-sensitivity.md)。最適化の旗: [L3-4](l3-4-omc-optimize.md)。FMU の側から見た最適化: [L3-2](l3-2-fmi-flags.md)
- 同定の入口: [L1-3](l1-3-identification.md)
- 入口: [最適化・スイープ・同定の掘り下げ資料](index.md)

## 出典

- 確認日: 2026-12-17。手引き・README・GitHub の API は、この日に取り直した。
- [333] [OMOptim README](https://raw.githubusercontent.com/OpenModelica/OMOptim/master/README.md)（確認日 2026-12-16。2026-12-17 に取り直して再確認。保守終了の記述）。
- [334] [OMSysIdent README](https://raw.githubusercontent.com/OpenModelica/OMSysIdent/master/README.MD)（確認日 2026-12-16。2026-12-17 に取り直して再確認。切り出しの経緯）。
- [500] [OpenModelica 利用者の手引き 1.27: Parameter Sensitivities](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/parametersensitivity.html)（確認日 2026-12-16。2026-12-17 に取り直して再確認。OMSens の節）。
- [501] [OpenModelica 利用者の手引き 1.27: Optimization](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/optimization.html)（確認日 2026-12-16。2026-12-17 に取り直して再確認。OMOptim の節）。
- [503] [OpenModelica 利用者の手引き latest: Optimization](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/optimization.html)（確認日 2026-12-16。2026-12-17 に取り直して再確認。OMOptim の節の有無）。
- [505] [OpenModelica 利用者の手引き latest: Parameter Sensitivities](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/parametersensitivity.html)（確認日 2026-12-16。2026-12-17 に取り直して再確認）。
- [664] [OMSens README](https://raw.githubusercontent.com/OpenModelica/OMSens/master/README.md)（確認日 2026-12-17。本文を取得）。
- [665] [OMPython README](https://raw.githubusercontent.com/OpenModelica/OMPython/master/README.md)（確認日 2026-12-17。本文を取得）。
- [666] [OMSens_Qt README](https://raw.githubusercontent.com/OpenModelica/OMSens_Qt/master/README.md)（確認日 2026-12-17。本文を取得）。
- [667] [OpenModelica 利用者の手引き 1.27: System Identification](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/systemidentification.html)（確認日 2026-12-17。本文を取得）。
- [668] [OpenModelica 利用者の手引き latest: System Identification](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/systemidentification.html)（確認日 2026-12-17。本文を取得）。
- [669] [OpenModelica 利用者の手引き 1.27: OMPython](https://openmodelica.org/doc/OpenModelicaUsersGuide/1.27/ompython.html)（確認日 2026-12-17。本文を取得）。
- [670] [OpenModelica 利用者の手引き latest: OMPython](https://openmodelica.org/doc/OpenModelicaUsersGuide/latest/ompython.html)（確認日 2026-12-17。本文を取得）。
- [671] [GitHub REST API: OpenModelica/OMSens](https://api.github.com/repos/OpenModelica/OMSens)（確認日 2026-12-17。ほかの OpenModelica 組織のリポジトリも同じ形の URL で `gh api` により読み取り。状態だけ）。
- 【未確認】`libomsensplugin.so` と GitHub の OMSens（Python）の関係の範囲。各道具が 1.27.2 で動くか（入れていない）。OMOptim が 1.27.2 の配布物に入っていない理由。
