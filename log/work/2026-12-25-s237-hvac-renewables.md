# S237 `hvac-renewables`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s237-hvac-renewables` |
| worktree | `.git-worktree/s237-hvac-renewables` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理の持ち分 (p) renewables） |
| セッション文書 | `doc/sessions/S237-hvac-renewables/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの持ち分 (p) renewables の 2 ページ L3-10（地中熱と太陽熱）・L3-11（放熱器・ファンコイル・太陽光発電・蓄電池）を、実験・図・試験・確かめる問い・出典・用語集・入口の行つきで書く。手元の omc で Buildings の地中熱交換器・集熱器・放熱器・太陽光発電・蓄電池を動かした記録を持つ。出典の番号は [1119]〜[1134]。マージと push は親。途中でコンテキストが尽きて要約から続けた。親から 2 回連絡があった（S236 の監査の型として、provenance の Modelica の版は `getVersion(Modelica)`、ソルバーは実行の記録、残った差は `tolerance` を変えて確かめる、Buildings の `dTMax` の検査は流量が `m_flow_small/1e3` を下回ると働かない。S235 の取り込みと、`sources-book.json` の項は `sources` の列の末尾に入れる注意）。

## 決めたこと

- omc は手元の 1.28.0-dev.beta.2、Buildings 12.1.2（`getVersion(Modelica)` の答えは 4.1.0）、`buildModel` の `tolerance` は 1e-8。実行ファイルの設定は `solver = "auto"` で、`-lv=LOG_SOLVER` で「-s=auto chooses solver method cvode」と出る（cvode。dassl ではない）。本文と CI は 1.27.2 なので「1.27.2 では未実行」と書いた。Buildings v12.1.0 の 17 ファイルは v12.1.2 と `cmp` で 12 が同一、5 つが差（Battery の注釈、GroundTemperatureResponse の `when`、temperatureResponseMatrix の型、gFunction の配列の初期化、EN12975 の注釈）。
- 地中熱は 3000 W を 100 m に入れた壁温を、無限線熱源の解（Python が指数積分を自前に計算）と比べた。1 % 以内は 2.0 日から 70 日。1 時間で omc が +73 %、10 年で −5.6 %、熱伝導率 5.0 の 10 年で −7.5 %。円筒熱源 `CHS` は独立に計算していない（本文に書いた）。
- 集熱器は `EN12975` の取得・損失を Python で組み、17 ケースで突き合わせた（出口温度の最大差 3.6e-8 K）。`EN12975` が「天空拡散」の入力に天空と地表の拡散の合計を受けている（122.4 対 113.3 W/m²）ことを示した。空だきは omc 129.0 ℃（取得の打ち切り）、Python の釣り合いだけなら 222.6 ℃。
- 放熱器は 5・20 要素と連続の式、供給温度 35 ℃の大きさ 9.35 倍、流量 3 倍で +7.5 %。COP は L2-9 の曲線の 4.85 と 3.14。太陽光発電は `PVSimple` に温度の項がなく、傾きで冬至と夏至の最適が変わる。蓄電池は充電率が 0〜1 に抑えられず（1.54 と −1.94）、警告だけ。往復の効率 0.81。
- Python と omc の差（集熱器 3.6e-8 K、放熱器 5e-8 W、充電率 8.1e-11）は、`tolerance` を 1e-6・1e-8・1e-10 に変えても同じで、記録の CSV が有効数字 10 桁に丸める大きさと一致した。買う電力量の 5.27 と 5.33 の差は数え方で、Python を omc の記録と同じ数え方（各時刻の値を整流して台形で足す）にすると 5.33 と 0.18 で一致した。
- Buildings の `dTMax` の検査が流量が `m_flow_small/1e3` を下回ると働かない点は、このセッションの実験が公称流量の 0.1 倍以上（と、空だきの `m_flow = 0`）なので当たらない。ページには書いていない。
- ファンコイルは読むだけ（`FanCoil4Pipe`）。床暖房・放射パネル・空調の配電網は扱わない。coverage は P24・P25 を「有」（範囲を深さの欄に書いた）、P21 は L3-8・L3-9 が未執筆なので「浅」のまま。
- L1-3・L2-2 の「準備中」の行は、L3-10・L3-11 が書かれたので試験 `test_hvac_bodies_h5` が失敗した（core で 1 件）。この 2 ページは字数が 3993・3999 で上限 4000 に近く、リンクの URL を足すと超えるので、`L3-9〜L3-11（準備中）` を「入口（`index.md`）の表」への案内に替えた。

## やったこと

- 実験 `src/Python/hvac/renewables.py`（標準ライブラリのみ）、図と記録 `src/Python/figures/fig_hvac_renewables.py` → `data/hvac-renewables/`（CSV 5、SVG 4）。
- omc のモデルと更新用スクリプト `src/Modelica/hvac-experiments/renewables/`（`RenewablesExperiments.mo`、`refresh_hvac_renewables.py`）、記録 `data/hvac-renewables-omc/`（50 ケースの CSV と `provenance.json`）。スクリプトは CPU・メモリ・`omc` の有無を確かめ、一時フォルダで動かして消す。
- ページ 2 本（`book/deep-dive/hvac/l3-10-ground-solar-thermal.md`・`l3-11-terminals-pv-battery.md`）、確かめる問い 6 問（`exercises/renewables.md`）、試験 `tests/test_hvac_renewables.py`（`tests/validation_groups.json` の core に登録）。
- 入口 `book/deep-dive/hvac/index.md`、`doc/plan/hvac-deep-dive.csv`、`tests/test_deep_dive_shape.py` の `shares`（`'renewables'`）、coverage の P21・P24・P25、出典 [1119]〜[1134]（`book/references.md`・件数の表・`doc/research/sources-book.json` の `sources` の末尾）、用語 8 項。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。

## 検証

- 自分の試験 `tests/test_hvac_renewables.py`: 32 件 OK（約 2 秒。omc・通信・外部ライブラリを使わず、omc の記録（CSV）を読む）。確かめる問いは 6 問で、解答の数字を計算し直して照合した（`--dump`）。
- 関連の試験（main 6b5f53a を取り込んだ 528a87e で）: `test_deep_dive_shape` 16 件、`test_curriculum_gaps` 21 件、`test_entry_docs_counts` 3 件、`test_references_status` 7 件、`test_hvac_bodies_h5` 34 件、`test_hvac_bodies_h6` 26 件、`test_hvac_tmyvav` 31 件が OK。
- 地の文の字数（`prose_chars`）: L3-10 3995、L3-11 3985（試験の上限 4000、目安 2500〜4000）。
- 一次情報: [1119]〜[1134] は `curl -sL` で固定タグ（v12.1.2、[1134] は v12.1.0）のファイルを取得して読んだ。本文 13・一部 3（[1119]・[1128]・[1130]）。式や数値を出典に結び付けたのは本文を読んだときだけ。
- 実行した範囲: omc 1.28.0-dev.beta.2・Buildings 12.1.2 で 50 ケース（放熱器 14、集熱器 17 と空だき 2、蓄電池 4、1 日の太陽光発電 1、地中熱 7 と g 関数の表、ボアホール）。ピークの子プロセスは約 1.3 GB。1.27.2 と Buildings v12.1.0 では未実行。AixLib・ファンコイルは動かしていない。実 FMU・実 CFD・実機は使っていない。
- yomiyasu（3.4.1）: 2 ページに各 1 回、run `20261225T140145Z-ffb6470c`・`20261225T140147Z-d6c9a86c`、verify 合致。`meaning_risk` は 0 と 0。「版」を「バージョン」に替えていない。
- 取り込み: main（98f3b33、最後に 6b5f53a = S235 の L3-6・L3-7）を `git merge main` で取り込んだ。衝突は `tests/test_deep_dive_shape.py`（`shares` を 1 行にして末尾に `'renewables'`）、`tests/validation_groups.json`（`test_hvac_bodies_h6.py` の次に自分の行）、`book/references.md`（件数の表は 本文 415・一部 105・合計 731、番号のある出典 729 件）、`doc/research/sources-book.json`（main の版を取り、自分の 16 件を `sources` の末尾に足した。`sources` 694 件、`existing_numbers_rechecked` は main と同じ 33 件）、`book/glossary.md`・`book/deep-dive/hvac/index.md`・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`（両方残した）。
- core の全群（`validate_all.py`）: 1 回目（main 98f3b33 を取り込んだ版）PASS 2303・FAIL 1・SKIP 0（失敗は L1-3・L2-2 の「準備中」の古い記述。直した）。2 回目（最後の取り込み 528a87e のあと）: PASS 2335・FAIL 0・SKIP 0（約 16 分）。
- `scripts/build_figures.py --check`: 取り込み前に 60 モジュール・681 ファイル・差 0・エラー 0。取り込み後: 61 モジュール・688 ファイル・差 0・エラー 0（main の S235 の図を含む）。
- `check_docs.py`: 文書 964 件・相対リンク 2089 件・切れ 0 件（この作業記録を足す前）。`validate_repository.py`: 0 件のエラー。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci --ignore-scripts`、`npm run build`、`tests/test_site_build.py`）: `npm run build` 217 ページ OK、`tests/test_site_build.py` 16 件 OK。
- 許可の拒否: 0 件。
- CPU の確認: 実行の前に別のコマンドで `top` の idle が 40 % 以上、利用可能メモリ 2000〜3000 MB 以上を確かめた。ほかの worktree の core が走っている間は自分の core を待ち、omc は `pgrep -x omc` が空のとき 1 回だけ回した。
- ステージした差分の漏洩検査: 追加行 6706 行に、ログイン名・メール・トークン・ホスト名・課金・支払・支出上限・payment・spending limit・billing は 0 件（`/home/` は試験が「書いていないこと」を確かめる 1 行だけ）。`git ls-files data/hvac-renewables data/hvac-renewables-omc` は 9 件と 28 件で、ディレクトリのファイル数と一致。`git log main..HEAD --format=%ae` は noreply だけ。
- CI の run ID: S237 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-25、統合の前）: 2 ページを読み、数字を抜き取りで検算した（無限線熱源の 5 日 0.9549 × E1(0.002814) = 5.06 K、熱伝導率 2 倍の比 0.529、2 本・間隔 6 m の増分 3.00 K、集熱の効率 2093 ÷ (4.302 × 789.0) = 0.617 と 90 ℃の 0.351、蓄電池の 0.1 + 0.9 × 6 ÷ 10 = 0.64・8748 s・1.54、発電 4.18 × 3.24 = 13.54 kWh、負荷 22.06 kWh と電池なしの差 15.09 − 6.56。食い違いは無し）。出典の台帳は `sources` に 16 件（678 → 694）で、ほかの列は main と同じ。**次の監査に渡す点 2 つ**: (1) L3-10 の表の「3 年」「10 年」は 1080 日・3600 日（1 年 = 360 日。`fig_hvac_renewables.py` の 71 行）で、`ts` の 30.4 年は 365 日の年。10 年を 3650 日とすると無限線熱源は 11.35 K（表は 11.34 K）、`t/ts` は 3600 日なら 0.32。年の数え方を本文に書くか、揃える。(2) 集熱器の損失の式 `dT·(a1 − a2·dT)` の `dT` の向き（外気 − 流体で負）が本文に無い。
- セッション記録の `--check`: このセッションでは行わない（`log/sessions/` の更新は親の担当）

## 残したこと

- 円筒熱源 `CHS` を独立には計算していない。無限線熱源との照合の外（2 日より前、70 日より後）の差は、`CHS − ILS` の補正によると読めるだけで、確かめていない。
- omc 1.27.2 と Buildings v12.1.0 での取り直しは未実行。AixLib の端末・熱源の部品とファンコイルは読むだけ。床暖房・放射パネル・空調の配電網は扱っていない。
- 空だきが沸騰を超える場合（水は 130 ℃まで）の扱いは書いていない。
- 気候・負荷・日射は合成または仮定。実測の集熱器・地盤・電池とは比べていない。
- L1-3・L2-2 の「準備中」の行は「入口の表」への案内に替えた（直接のリンクにすると字数の上限を超える）。L3-9 が書かれても、この案内は変えなくてよい（入口の表を直すのは L3-9 を書く側）。
