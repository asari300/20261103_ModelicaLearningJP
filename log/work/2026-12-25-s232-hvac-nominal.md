# S232 `hvac-nominal`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s232-hvac-nominal` |
| worktree | `.git-worktree/s232-hvac-nominal` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理 持ち分 (m) nominal） |
| セッション文書 | `doc/sessions/S232-hvac-nominal/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの持ち分 (m) nominal の 2 ページ L2-6（流体モデルの公称値）・L2-7（逆流・ゼロ流量の正則化）を、実験（標準ライブラリの Python と手元の omc）・図・試験・確かめる問い・出典・用語集・入口の行つきで書く。出典の番号は [1091]〜[1102]。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 公称値は 3 種類に分けた。Buildings のパラメーター（`m_flow_nominal`・`dp_nominal`・`deltaM`）、変数の属性 `nominal`、MSL の `system.m_flow_small`・`dp_small`。
- omc は手元の 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）。1.27.2 と、CI の Buildings 12.1.0 では未実行。Python と omc の一致は式を写した実装の照合で、独立の検証ではない。
- 出典は版を固定した URL（Modelica 仕様 v3.6、MSL v4.1.0、Buildings v12.1.2）。`specification.modelica.org/maint/3.6` は動く指し先なので使わない。
- ブリーフの前提と実験が食い違った点は実験に従った。(1) `allowFlowReversal = false` で逆流させても、抵抗と温度センサーだけのモデルはエラーで止まらず、警告 1 回で走り 80 °C を読み続けた。assert を持つ体積（Buildings の `PartialMixingVolume`・MSL の `ClosedVolume` と絞り）は止まる。(2) `m_flow_small` は Buildings の `PressureDrop` の流量の式に現れない。(3) Buildings の `basicFlowFunction_dp` と `_m_flow` は inverse と注釈されるが領域の中では厳密な逆でない（100 Pa の流量 0.0466 と 0.0783 kg/s）。omc の既定（`from_dp = false`）の掃引は dp の形と一致した。(4) 実際の流量が公称値から離れたときの `dTMax` の検査は、公称値でなく実際の流量と熱量で決まり、今回は公称値が関わらなかった。
- `nominal` の実験の誤差は `tolerance·nominal` の 0.09〜16 倍で、上限でなく大きさの目安と書いた。cvode の式は読んでいない【未確認】。
- coverage の D03・D04・D05 を「有」にした（D04 は監査時の「無」の探した語を残した）。

## やったこと

- 実験 `src/Python/hvac/nominal.py`（標準ライブラリのみ）、omc のモデル `src/Modelica/hvac-experiments/nominal/NominalExperiments.mo`（19 モデル）と記録の作成 `refresh_hvac_nominal.py`、記録 `data/hvac-nominal-omc/`（CSV 9、`messages.txt`、`provenance.json`）、図と表 `src/Python/figures/fig_hvac_nominal.py` → `data/hvac-nominal/`（CSV 6、SVG 4）。
- ページ 2 本（`book/deep-dive/hvac/l2-6-nominal-values.md`・`l2-7-flow-regularization.md`）、確かめる問い 6 問（`exercises/nominal.md`）、試験 `tests/test_hvac_nominal.py`（`tests/validation_groups.json` の core に登録）。
- 入口 `book/deep-dive/hvac/index.md` の自分の行・「知りたいことから降りる」・問いの表、`doc/plan/hvac-deep-dive.csv` の持ち分とファイル、`tests/test_deep_dive_shape.py` の `shares`（`'nominal'` を足した 1 か所）、coverage の D03・D04・D05、出典 [1091]〜[1102]（`book/references.md` と件数の表・`doc/research/sources-book.json`）、用語集 2 項。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録 `doc/yomiyasu/2026-12-25-S232-hvac-nominal.md`。

## 検証

- 自分の試験 `tests/test_hvac_nominal.py`: 28 件 OK（1 秒未満。omc は呼ばない）。確かめる問いは 6 問で、解答の数字を計算し直して照合した（`--dump`）。
- 関連の試験: `test_deep_dive_shape` 16 件、`test_curriculum_gaps` 21 件、`test_entry_docs_counts` 3 件、`test_references_status` 7 件が OK（合わせて 47 件）。S231 を取り込んだ後と、自分の試験と合わせた 75 件が OK。
- 地の文の字数（`prose_chars`）: L2-6 3983、L2-7 3976（目安 2500〜4000、試験は 2000〜4500）。
- omc の実行（手元の 1.28.0-dev.beta.2、1.27.2 では未実行）: 差圧の掃引 510 点で Python と相対 5.3e-9（`m_flow_nominal` 比）以内、関数 10 個を 19 点で 2.4e-9 以内、絞り 9.7e-9 以内。
- 取り込み: main の S231（8810c79）を `git merge main` で取り込み、衝突は `book/references.md`・`doc/research/sources-book.json`（main の版を取り、自分の [1091]〜[1102] を末尾に足し直した）・`tests/test_deep_dive_shape.py` の `shares`（main の行に `'nominal'` を足した 1 行）・`book/glossary.md`・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`（両方を残した）。続いて S233（6951aaf0）を取り込み、衝突は `doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`（両方を残した）。
- S231 取り込み後の検査: core の全群（`validate_all.py`）PASS 2181・FAIL 0・SKIP 0。`build_figures.py --check` 58 モジュール・658 ファイル・差 0・エラー 0。サイト（`npm ci --ignore-scripts`、`npm run build` 208 ページ）OK、`tests/test_site_build.py` 16 件 OK。S233 の取り込み（CI の設定と文書だけ）の後に回したのは、`check_docs.py`・`validate_repository.py` と関連の試験で、core・図・サイトは回していない。
- `check_docs.py`: 文書 936 件・相対リンク 2058 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。
- yomiyasu（3.4.1）: 2 ページに各 1 回、run `20261225T112148Z-ce196430`・`20261225T112151Z-44ab46fb`、verify 合致、`meaning_risk=0`。「版」を「バージョン」に替えていない。
- 実行した範囲: 標準ライブラリの Python と手元の omc。実 FMU・実 CFD・実機は使っていない。気候・負荷に当たる値はなく、抵抗・体積・流量は合成の値。
- 許可の拒否: 0 件。標準入力の Python を中身なしで 1 度呼んでしまった（取り込みの途中、本文のない空の呼び出し。結果は何も実行されず、以後は `.py` を書いて実行した）。
- CPU の確認: 実行の前に別のコマンドで `top`・`free`・`pgrep -x omc` を確認（idle 79〜94 %、利用可能メモリ 2.9 GB 以上、omc 0 プロセス）。重い検査は 1 つずつ回した。途中の `build_figures.py --check` は、main が進んだので自分で止めて取り込み後にやり直した。
- ステージした差分の漏洩検査: 追加行にログイン名・メール・トークン・ホスト名・`/home/`・課金・支払・支出上限・payment・spending limit・billing は 0 件（「token」は試験の関数名 `tokens` と `lstrip` の行だけ、`@` は試験のデコレーターだけ）。`git log main..HEAD --format=%ae` は noreply だけ。`git ls-files data/hvac-nominal data/hvac-nominal-omc` は 22 件、無視されたファイルは無い。
- CI の run ID: S232 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）

## 残したこと

- 1.27.2 での再現（手元の omc は 1.28.0-dev.beta.2 だけ）。cvode の許容誤差の式と、`inverse` 注釈の使われ方、`inStream` の 35 °C の内訳は読んでいない。
- AixLib の流体部品と、実機の機器の公称値は扱っていない。
