# S242 `hvac-ninth-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-26 |
| ブランチ | `feature/s242-hvac-ninth-pages-audit` |
| worktree | `.git-worktree/s242-hvac-ninth-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S242-hvac-ninth-pages-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの第 9 バッチの独立の監査。S238 の 2 ページ（L3-9 チラーと冷却塔・氷蓄熱と PCM、L3-8 熱源プラントの組立）、演習 6 問、これらを引く用語集 7 項目、`index.md` の 2 行、coverage の P13・P21（L3-8・L3-9 の分だけ）を、上から読み直す。再現できた誤りを、先に失敗する試験で守ってから最小の変更で直す。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 読んで論証しただけの指摘は直さない。再計算か手元の omc の対照で再現できた 29 件を直した。親の指摘 4（PCM の 7.3）は再現できず、7.3 は正しいとして、表示の桁（5.36）だけ直した。
- 手元の omc は 1.28.0-dev.beta.2 のまま（入れ直し・更新・apt はしていない）。1.27.2 では未実行で、1.28 の結果を 1.27.2 のふるまいとして書いていない。
- プラント COP は分子を負荷（有用な冷房）にして 3.73（旧 3.76 は蒸発器の冷却量が分子で、大きいポンプほど上がる）。チラー単体の COP 4.66 は今までどおり。
- 「最大」と書いた数字は全行で測り直した（S240 の教訓）。間引きだったのは氷の曲線の 2.7e-8 だけで、全行では切り替えの 1 行を除いて 9e-14。
- 【未確認】だった冷却塔の 0.18 K の差の原因は、直線近似の飽和エンタルピーの ε-NTU を独立に計算して 0.0051 K で合い、確かめられた。ポンプの効率と水の密度も手元のソースを読んで確かめた（番号つきの出典にはしていない）。
- 字数は L3-9 3991、L3-8 3611（いずれも 4000 以下）。足す前に、同じ内容が同じページに残る文を削るか、条件 × 値の自然な表へ移した（監査報告に一覧）。
- 演習の答 4 問と、図のモジュール `fig_hvac_plant.py`（プラント COP の分子、変流量の 3 乗則、PCM の桁）、`plant.py` のコメント 2 行、`tests/test_hvac_plant.py` の期待を、波及の直しとして変えた（弱めていない。理由は各行の直前のコメント）。

## やったこと

- 試験 `tests/test_hvac_bodies_h9.py`（36 件、`tests/validation_groups.json` の core に登録。h7・h8 の次。omc を呼ばない）、記録 `data/hvac-bodies-audit-2026-12-h9/`（CSV と、`build_h9_records.py`・`run_h9_omc.py`）。
- 本文の直し: L3-9（`PLR2` と `CR`、定格点の COP の内訳、COP の一定 1.92、カルノー形の低負荷の原因、範囲の中の COP の逆転、蒸発器 +1 K の理由、固定アプローチの表、約 32 ℃、ファンの支持点、Merkel の差の原因、`BoundsYorkCalc.mo` の出どころ、蒸発損失、氷の 60 秒刻みの数字と `SOC_start = 0` の読み、潜熱と顕熱の表、PCM の桁と壁ボード）、L3-8（流量 10.34、ポンプ 0.7 × 0.7 と密度 995.586、プラント COP と掃引表の 7 セル、Python のチラーの差の原因、変流量 3.07・3.00・3.86、相殺の説明、設定の文、台数制御の理由、「乾き空気 1 kg」）、演習 4 問の答、用語集 7 項目、`index.md`、coverage の P13 の行番号、`references.md` と `sources-book.json` の [1141] の説明。
- 監査報告 `doc/audit/2026-12-26-hvac-ninth-pages.md`、セッション文書、yomiyasu の記録、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行。
- 手順の逸脱: 記録の CSV とスクリプトは試験より先に作った（試験が読むため）。ページの本文は、試験を書いて回し、35 件中 29 件の失敗を確かめてから直した。出典 [1135]〜[1150] を取得する際、一覧を `references.md` から作って、対象外の [1130]〜[1134] の 5 件も 1 回ずつ取得した（内容は使っていない）。自動の判定による拒否は 1 回（grep と空の `python - <<EOF` を 1 つの Bash に混ぜた呼び出し。回避せず、grep だけをやり直した）。

## 検証

- 自分の試験 `tests/test_hvac_bodies_h9.py`: 36 件 OK（約 0.02 秒）。本文を直す前の複製（`H9_BEFORE_DIR`）では、記録・字数・実行の区分の 6 件以外の 29 件が失敗した（試験を足す前の 35 件のうち）。
- 関連の試験（`test_hvac_bodies_h9`・`test_hvac_plant`・`test_deep_dive_shape`・`test_marimo_dd_hvac`。main の S241 を取り込んだ後）: 96 件 OK（約 11 秒）。
- core の全群（main の S240 を取り込んだ後、S241 を取り込む前の `validate_all.py`）: PASS 2455・FAIL 0・SKIP 0。S241（marimo のノート 7 本）を取り込んだ後は、core の全体を再実行せず、関連の試験・`check_docs.py`・`validate_repository.py` などにとどめた。
- 地の文の字数（`prose_chars`）: L3-9 3991（前 3771）、L3-8 3611（前 3043）。
- omc の実行（手元の 1.28.0-dev.beta.2、1.27.2 では未実行）: `refresh_hvac_plant.py` を 1 回（28 ファイルがバイト単位で同一、`provenance.json` の日付 1 行だけ変わり元に戻した）、`run_h9_omc.py` を 3 回（氷の 60 秒刻み、`SOC_start = 0` の対照、曲線との全行の照合）。実行前に top の idle・free の available・`pgrep -x omc` を 1 つずつ別のコマンドで確かめた。
- `build_figures.py --check`（S241 を取り込んだ後）: 62 モジュール・702 ファイル・差 0・エラー 0。
- `check_docs.py`（S241 を取り込んだ後）: 文書 987 件・相対リンク 2142 件・切れ 0 件、S242 のデッキ OK。`validate_repository.py`: 0 件のエラー。`build_slides.py`: 36 章・489 枚。
- サイト（S241 を取り込んだ後）: `npm ci --ignore-scripts`・`npm run build`（220 ページ）OK、`tests/test_site_build.py` 16 件 OK。
- 取り込み: main（S240、続いて S241）を `git merge main` で 2 回取り込んだ。S240 の取り込みでは `doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`・`tests/validation_groups.json` が衝突し、両方残した（順は h7、h8、h9。索引は S240 の次に S242）。S241 の取り込みは衝突なし。`coverage.csv` の P21 は、S240 が直した L3-10 の文のままにし、L3-8・L3-9 の部分は変えていない（直した本文と合っている）。
- 16 件の出典の照合: [1135]〜[1150] を 1 回ずつ素の `curl -sL` で取得し、すべて HTTP 200、手元の Buildings 12.1.2 の同じファイルとバイト単位で同一（`BoundsYorkCalc.mo`・`CoolingTowerVariableSpeed.mo`・`FlowMachineInterface.mo`・`Media/Water.mo` は取得していない）。
- CI の run ID: S242 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: 2 ページ・演習・coverage の差分を読み、直した数字を抜き取りで検算した（プラント COP 3432.7 ÷ 920.9 = 3.73、4.66 からの低下 20.0 %、掃引の 7 行（負荷 3432.7 ÷ 総電力）、変流量 3432.7 ÷ 888.6 = 3.86、減った 32.3 kWh = ポンプ 25.44 + チラー 6.47 + ファン 0.39、ポンプ 10.35 ÷ 995.586 × 56 kPa ÷ 0.49 = 1188.1 W と 19.24 ÷ 995.586 × 66 kPa ÷ 0.49 = 2603.0 W、PCM 38.9 ÷ 5.36 = 7.3、氷 333.6 ÷ 25.1 = 13.3、0.227 ÷ 19.24 = 1.18 %、1 ÷ 1.052 で負荷率 −4.9 %、4.65 ÷ 8.37 = 0.56。食い違いは無し）。親が渡した 4 点のうち PCM の「7.3」は誤りではなかった（5.4 が丸めすぎで、5.36 なら 7.3）。ブランチの全コミットにログイン名・ホスト名が無いこと、表の前後の空行を確かめた。

## 残したこと

- プラント COP の分子（負荷か蒸発器の冷却量か）。
- Python の `plant_day` に冷水ポンプの熱を足す選択肢。
- omc 1.27.2 での氷の対照とポンプの密度の対照の再実行（手元は 1.28.0-dev）。
- [1141] の説明の確認記録、`BoundsYorkCalc.mo` などを番号つきの出典にするか。

## 漏洩検査

`main` との差分（`git diff main...HEAD`、追加行 1497 行）で、ログイン名・ホスト名・メール・トークン・課金や支払の語は 0 件。`/home/`・`/tmp/` は試験の検査の文字列 1 件（`('/home/', '/tmp/', 'Users/')`）だけ。`git log main..HEAD --format=%ae` は noreply の 1 種類だけ。記録のフォルダ（追跡 18 ファイル）に `.log` と `/home/`・`/tmp/` の文字列は無い（試験が見る）。`__pycache__` は `.gitignore` 済み。
