# 外部 Modelica ライブラリの例（Buildings の SimpleHouse、CI で実行）

外部ライブラリは同梱しない。Buildings の公式 `Buildings.Examples.SimpleHouse`（水放熱器、空気ゾーン、壁熱容量、気象読込）を、CI の OpenModelica 1.27.2 でロード・検査・1 日積分している（S025）。

## 版の選択と理由

| | |
| --- | --- |
| 版 | Buildings **v12.1.0**（2025-05-29）、commit `560c8e4337169b95d6570716784ff0bff5d7ad4e` |
| MSL | `uses` は 4.0.0（`Buildings/package.mo` の `uses(Modelica(version="4.0.0"))`）。OpenModelica 1.27.2 は 4.1.0 を読み込み（CI のログの通知、run 46892562086）、教材の他のモデルと同じ MSL 4.1.0 を使う。どちらも `omlibrary` に入っている |
| OpenModelica との相性 | OpenModelica のパッケージ索引で `fullSupport`（12.0.0・12.1.0・12.1.2・13.0.1・14.0.0 などが `fullSupport`。12.1.1 以降は MSL 4.1.0 を使う） |
| 取得 | `git clone --depth 1 --branch v12.1.0` して、`git rev-parse HEAD` が上の commit と一致するかを確かめる。リリースの zip（255 MB）ではなく git にした理由: GitHub のリリース資産の直リンクが 504 を返し続けることがあり（この回の run 42466173046 の Rumoca の取得と、手元での Buildings の zip の取得で確認）、git の commit は内容で決まるので SHA-256 の固定と同じ強さになる。`actions/cache`（キー = commit）で 2 回目以降は取得しない |
| ライセンス | 3-clause BSD（[Buildings README](https://github.com/lbl-srg/modelica-buildings/blob/v12.1.0/README.md)、[legal.html](https://github.com/lbl-srg/modelica-buildings/blob/v12.1.0/Buildings/legal.html)）。リポジトリには取り込まない |

出典: [Buildings v12.1.0](https://github.com/lbl-srg/modelica-buildings/releases/tag/v12.1.0)、[SimpleHouse.mo](https://github.com/lbl-srg/modelica-buildings/blob/v12.1.0/Buildings/Examples/SimpleHouse.mo)、[OpenModelica のパッケージ索引](https://libraries.openmodelica.org/index/v1/index.json)（確認 2026-11-08）。

## 実行（CI の `buildings` ジョブ）

```sh
git clone --depth 1 --branch v12.1.0 https://github.com/lbl-srg/modelica-buildings.git /tmp/modelica-buildings
export BUILDINGS_ROOT=/tmp/modelica-buildings OUTDIR=/tmp/buildings-out
omc src/Modelica/external/verify-buildings.mos | tee /tmp/buildings.log   # リポジトリの根で
python3 src/Modelica/external/verify_buildings.py /tmp/buildings.log /tmp/buildings-out
```

[verify-buildings.mos](verify-buildings.mos) が `loadModel(Modelica, {"4.0.0"})`、Buildings の `loadFile`、`checkModel`、1 日（86400 s、1440 区間、許容差 1e-6、`dassl`）の `simulate` を行う。[verify_buildings.py](verify_buildings.py) が、結果を見る前に決めた基準で確かめる。

## 結果（run 42466555449、2026-11-08）

- `checkModel` 成功（1247 式・1247 変数）、初期化とシミュレーションが成功。全体で 12 秒（コンパイル 3.4 s、積分 0.12 s）。
- 室温 19.84〜22.00 ℃（基準は 15〜25 ℃）。外気は −12.3〜−1.1 ℃（Chicago の 1 月 1 日。気象ファイルが読めている）。
- 暖房は 20〜22 ℃のヒステリシスどおり（オン 85 %、切り替え 4 回。22 ℃を 0.3 K 超えてオン・20 ℃を 0.3 K 下回ってオフの標本は 0 個）。ダンパは 0.25〜1。
- エネルギー: 壁の熱容量 C ΔT = 1.403e7 J、ポートの熱流の積分 1.405e7 J、各部品の熱流の和 1.405e7 J（基準は流れた量の 2 %）。放熱器が出した熱 5.10e7 J、加熱器が入れた熱 5.17e7 J（1.2 % の差。基準は 10 %）。

**符号の約束（最初の run の訂正）**: Buildings の放熱器の `Q_flow` は、出した熱の符号を反転したもの（暖房中は −700 W）。基準を決めたときの私の想定は逆で、最初の run（42465933711）で 3 つの基準が落ちた。符号の解釈だけを直し、閾値は変えていない（log/work/2026-11-08-s025-buildings-rumoca.md）。

## 制限

- 1 日（1 月 1 日）だけ。年間（SimpleHouse の既定は 3.1536e7 s）は回していない。
- 結果の絶対値（暖房 5.2e7 J など）は、この気象とモデルの設定での値で、実建物の性能ではない。参照結果（Buildings 付属の `Resources/ReferenceResults`）との比較はしていない。
- 他の Buildings のクラス（`Buildings.Examples.Tutorial` など）、Buildings 以外の外部ライブラリ（IBPSA、AixLib など）は未実行。
- [buildings-simplehouse.mos](buildings-simplehouse.mos) は、手元に Buildings を `Buildings/` に展開した人向けの元のスクリプトで、CI では使わない。
