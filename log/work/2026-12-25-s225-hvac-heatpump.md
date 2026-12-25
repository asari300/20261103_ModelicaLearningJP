# S225 `hvac-heatpump`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s225-hvac-heatpump` |
| worktree | `.git-worktree/s225-hvac-heatpump` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理の第 4 バッチ (h) heatpump） |
| セッション文書 | `doc/sessions/S225-hvac-heatpump/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの持ち分 (h) heatpump の 2 ページ L2-9（ヒートポンプの外気温依存と部分負荷）・L2-10（季節性能と霜取り）を、実験（標準ライブラリの Python）・図・試験・確かめる問い・出典・用語集・入口の行つきで書く。出典の番号は [1027]〜[1038]。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 冷媒の物性は `data/hvac-refcycle-omc/` の表だけ。飽和は 2.5 K 刻みの表を補間し、等エントロピーの仕事は蒸発 -20〜10 ℃・凝縮 35〜70 ℃の 5×5 格子を 4 次のラグランジュで補間する（範囲外は ValueError）。補間の誤差は、密な断面で 2.5e-06 と 1.3e-06、1 本を抜く検査で 9.6e-05、飽和の圧力 0.13 %。
- COP は二分法の列 `h2s` から出す（`isentropicEnthalpy` の列は使わない。S224 の監査の指摘）。
- 機器の仮定: η = 0.7、蒸発 = 外気 − 5 K、凝縮 = 送水 + 5 K、隙間容積 C = 0.05・n = 1.1（自分の導出で出典なし）、7 ℃・35 ℃で 6 kW。
- 暖房 COP は 7 ℃で 5.12、-15 ℃で 3.14（-39 %）、能力は 6.00 kW から 2.28 kW。固定 COP 3 の 1 日（36 章、6 kW × 24 h）は 48.00 kWh、温度ごとの COP では +4.6〜5.6 %、-15 ℃では +47.6 %。
- 部分負荷: 7 ℃・35 ℃で、補機なしのインバータは負荷率 0.12 で COP 6.71、補機 5 % では 0.45 で最大 5.31、0.12 で 4.35（全負荷 5.12 より低い）。発停の PLF は負荷率 0.5 で 0.90（`Cd` の当てはめ 0.35、τ = 2 分なら 0.57。EnergyPlus の既定 0.25 は HSPF の節）。
- 季節の COP（合成の寒く乾いた気候 / 温和で湿った気候）: 理想 3.34 / 4.22、補助込み 2.11 / 4.04、発停 2.06 / 3.70、霜取り 10 % で 1.98 / 3.38。補助が出す熱量の割合 27.1 % / 1.5 %。
- 3 つの数の順序（季節 < 平均外気温の COP < COP の平均）は 22 気候で成り立ち、反例は 0 件（2 気候は表の範囲外で除いた）。
- 範囲が逆転する例: 暖房 COP は外気温で上がるが冷房 COP は下がる。部分負荷の COP は補機の割合で上下する（損益分岐 15 %（負荷率 0.5）・9.3 %（0.3）・3.3 %（0.1））。Carnot との比は同じ凝縮温度では 0.602〜0.629 でほぼ一定だが、格子全体では 0.52〜0.64。霜取りの損失は温和で湿った気候のほうが大きく（d = 5 % で -4.2 % 対 -2.0 %）、相対湿度 40 % ではどの外気温でも着霜しない。
- omc は新しく回していない。APF・SCOP の算定方法は有料の規格で、EUR-Lex の取得は空で回避せず、【未確認】にした。
- 気象データは第三者のものを使わず、合成の正弦波（乱数なし、8760 時間）で、合成と明記した。

## やったこと

- 実験 `src/Python/hvac/heatpump.py`（標準ライブラリのみ）、図と記録 `src/Python/figures/fig_hvac_heatpump.py` → `data/hvac-heatpump/`（CSV 12、SVG 4、README）。
- ページ 2 本（`book/deep-dive/hvac/l2-9-heat-pump-part-load.md`・`l2-10-seasonal-performance.md`）、確かめる問い 6 問（`exercises/heatpump.md`）、試験 `tests/test_hvac_heatpump.py`（`tests/validation_groups.json` の core に登録）。
- 入口 `book/deep-dive/hvac/index.md` の自分の行と問いの表、`doc/plan/hvac-deep-dive.csv` の持ち分とファイル、`tests/test_deep_dive_shape.py` の `shares`（`'heatpump'` を足した）、coverage の P11・P12・P28、出典 [1027]・[1028]（`book/references.md` と件数の表・`doc/research/sources-book.json`）、用語 6 項。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。
- 出典 [1029]〜[1038] は使わなかった。

## 検証

- 自分の試験 `tests/test_hvac_heatpump.py`: 30 件 OK（約 55 秒）。確かめる問いは 6 問で、解答の数字を計算し直して照合した（`--dump`）。
- 関連の試験: `test_deep_dive_shape` 16 件、`test_curriculum_gaps` 21 件、`test_entry_docs_counts` 3 件、`test_references_status` 7 件が OK（main 取り込み前）。
- 地の文の字数（`prose_chars`）: L2-9 3875、L2-10 3647（目安 2500〜4000）。
- 物理の突き合わせ: 補間した `ws` と cases.csv の格子点の差は 1e-15、`cycle` と `refcycle.py` の値は格子点で一致。
- 一次情報: [1027] は `curl -sL` で取得し、HSPF の節と霜の節を読んだ（ブランチ develop の先頭、版は固定でない）。[1028] は本文を取得して全体を読んだ。
- yomiyasu（3.4.1）: 2 ページに各 1 回、run `20261225T073932Z-5625e271`・`20261225T073936Z-5bdca448`、verify 合致、`meaning_risk=0`。「版」を「バージョン」に替えていない。
- 取り込み: main（6d0adc5）を `git merge main` で取り込んだ。衝突は入口 `index.md` の L2-8 と L2-9・L2-10 の行だけで、両方残した（L2-8 は main の文言）。
- 実行した範囲: 標準ライブラリの Python。R134a の値は omc 1.28.0-dev.beta.2 の表（1.27.2 は未実行）。実 FMU・実 CFD・実機は使っていない。気候は合成で、実測ではない。
- 許可の拒否: 1 件（中身のない標準入力の Python 呼び出しを自動の確認が拒否した。私の誤り。同じ内容を別の方法で通さなかった）。
- 取り込み（2 回目）: main（c5e91e1、S222 の日射と気象が入った）を `git merge main` で取り込んだ。衝突は入口・用語集・references（件数の表と末尾）・sources-book.json・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`・`test_deep_dive_shape.py` の `shares` で、両方残した（件数の表は main の値に本文 +1・一部 +1 を足して 646 件に、`shares` は main の行の末尾に `'heatpump'` を足した）。S222 の `solar.py` の気象は使っていない（L2-10 の気候は自前の合成）。
- 取り込み後の検査: `test_hvac_heatpump` 30 件・`test_hvac_solar` 34 件・`test_deep_dive_shape` 16 件・`test_curriculum_gaps` 21 件・`test_entry_docs_counts` 3 件・`test_references_status` 7 件 OK。`build_figures.py --check`: 54 モジュール・610 ファイル・差 0・エラー 0。`validate_repository.py`: 0 件のエラー。`check_docs.py`: 文書 911 件・相対リンク 2034 件・切れ 0 件、全デッキ OK。
- サイト（`npm ci --ignore-scripts`、`npm run build` 195 ページ、`tests/test_site_build.py` 16 件）: OK。
- core の全群（`validate_all.py`、main c5e91e1 取り込み後の本文・試験で 1 回）: PASS 2021・FAIL 0・SKIP 0。取り込み前の本文では PASS 1987・FAIL 0・SKIP 0。
- ステージした差分の漏洩検査: 追加行 2121 行（取り込み前）で、ログイン名・メール・トークン・ホスト名・課金・支払・支出上限・payment・spending limit・billing は 0 件。`/home/` は試験が「書いていないこと」を確かめる 1 行だけ。`git log main..HEAD --format=%ae` は noreply だけ。自分のファイルに `.gitignore` 済みのものは無い。
- CI の run ID: S225 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）（S225 自身の CI は、マージ後に親が確かめる）
- セッション記録の `--check`: このセッションでは行わない（`log/sessions/` の更新は所有者の判断待ちで保留中。親の記録）

## 残したこと

- 日本の APF・欧州の SCOP の算定方法は未確認。
- 熱交換器の温度差・η・補機の割合・隙間容積は仮定で、実機の値で置き直していない。
- omc 1.27.2 での R134a の表の取り直しは未実行。
