# S239 `hvac-seventh-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s239-hvac-seventh-pages-audit` |
| worktree | `.git-worktree/s239-hvac-seventh-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S239-hvac-seventh-pages-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの第 7 バッチの独立の監査。S235 の 2 ページ（L3-6 `ReaderTMY3`、L3-7 空調機と VAV の組立）、演習 6 問、これらを引く用語集 3 項目、`index.md` の 3 行、coverage の P04・P14・P29（深さの列の文だけ）を、上から読み直す。再現できた誤りを、先に失敗する試験で守ってから最小の変更で直す。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 読んで論証しただけの指摘は直さない。再計算か手元の omc の対照で再現できたものだけ直した（19 件のうち 18 件。1 件は字数の余裕がなく判断に回した）。
- 手元の omc は 1.28.0-dev.beta.2 のまま（入れ直し・更新・apt はしていない）。1.27.2 では未実行で、1.28 の結果を 1.27.2 のふるまいとして書いていない。
- 合成の年は「晴れ」でなく、日ごとに一定の雲の係数をかけたもの（6 月 21 日は 0.48）。図のソースと SVG も直した。
- 「誤差が 20 倍」は滑らかな真の値の場合。行ごとに雲が変わる合成の対照（種 10 通り）で 1.2 倍（10 分）・1.4 倍（30 分）。実データは【未確認】。
- PI の動力 0.47 倍は、水力の 3 乗則 0.393 との差がモーター効率の曲線（`GenericCurve`）。一定効率なら 0.393。
- コイルは顕熱だけの理想のコイル（潜熱は約 1152 W、顕熱の 11 %）。`VAVReheat` は湿りコイルでファンはコイルの下流で、本文は【未確認】に回した。
- 字数は L3-6 3992、L3-7 3999（いずれも 4000 以下）。足す前に、同じページの別の所に残る文を削り、監査報告に一覧した。L3-7 の「よくある誤り」から 2 項を削ったことは判断の待ちに書いた。
- `refresh_hvac_tmyvav.py` は全体を再実行せず、警告の正規表現（`HeatTransfer` を足した）と `vavreheat.csv` の 1 行だけを直した。

## やったこと

- 試験 `tests/test_hvac_bodies_h7.py`（25 件、`tests/validation_groups.json` の core に登録。omc を呼ばない）、記録 `data/hvac-bodies-audit-2026-12-h7/`（CSV 8、`omc_libs.txt`、`build_h7_records.py`、`run_h7_omc.py`）。
- 本文の直し: L3-6（合成の年と図、20 倍の前提、0 時の行の出どころ、`max(0, …)`、最大 6.0 K、日射の積分の差の約半分、Akima と cvode、assert の時刻の 1800 秒の対照）、L3-7（PI の動力と 3 乗則、顕熱だけのコイル、ファンの熱の配置の条件、2.3 % の基準、再熱のない VAV の条件、警告 40 の内訳、【未確認】に湿りコイル・ファンの位置・液体のファン曲線）、演習 L3-6-1 の答、用語集（ずれの項）、`index.md` の 2 行、coverage の P04・P14・P29 の深さの列。
- `src/Python/figures/fig_hvac_tmyvav.py`（タイトル・説明・コメント）と `data/hvac-tmyvav/reader_shift.svg`（作り直し）、`src/Modelica/hvac-experiments/tmyvav/refresh_hvac_tmyvav.py`（正規表現）、`data/hvac-tmyvav-omc/vavreheat.csv`（1 行）。
- 監査報告 `doc/audit/2026-12-25-hvac-seventh-pages.md`、セッション文書、yomiyasu の記録、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行。
- 手順の逸脱: 記録の CSV とスクリプトは試験より先に作った（試験が読むため）。ページの本文は、試験を書いて回し、25 件中 17 件の失敗を確かめてから直した（図の文字列の件は直したソースを読むので複製では失敗しない）。`vavreheat.csv` の件は本文のあとに足した。出典は許された 17 件だけを 1 回ずつ取得した。誤って標準入力から Python を走らせるコマンドを 1 回打った（何も書き込まず、自分のタスクとして止めた。入力は空で、コードは実行していない）。自動の判定による拒否は 0 回。

## 検証

- 自分の試験 `tests/test_hvac_bodies_h7.py`: 25 件 OK（約 0.5 秒）。本文を直す前の複製（`H7_BEFORE_DIR`）では 25 件中 17 件が失敗した。
- 関連の試験: `test_hvac_tmyvav`・`test_deep_dive_shape` と自分の試験の 72 件 OK（約 24 秒）。
- core の全群（main の S237 を取り込んだ後、`validate_all.py`）: PASS 2360・FAIL 0・SKIP 0（1130 秒）。自分の試験 25 件を含む。
- 地の文の字数（`prose_chars`）: L3-6 3992（前 3903）、L3-7 3999（前 3999）。
- omc の実行（手元の 1.28.0-dev.beta.2、1.27.2 では未実行）: `run_h7_omc.py` を 1 回（assert の時刻 3 通り、モーター効率 2 通りの動力、`ASHRAE2006` の `checkModel`＝警告 40・方程式 11,290・使用メモリ 約 1.8 GB）。実行前に top の idle・free の available・`pgrep -x omc` を確かめた（1 つずつ別のコマンド）。
- `build_figures.py --check`（main を取り込む前）: 60 モジュール・679 ファイル・差 0・エラー 0。
- `check_docs.py`（main を取り込む前）: 文書 964 件・相対リンク 2091 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。`build_slides.py`: 36 章・489 枚。
- サイト・main を取り込んだ後の再検査: `npm ci --ignore-scripts`・`npm run build`（217 ページ）OK、`tests/test_site_build.py` 16 件 OK。`check_docs.py`（文書 969 件・相対リンク 2095 件・切れ 0 件）、`validate_repository.py`（0 件のエラー）、`build_slides.py`（36 章・489 枚）、`build_figures.py --check`（終了コード 0。最後の行の出力は取りこぼした）を取り込みの後に再実行した。
- 取り込み: main（S237 の L3-10・L3-11）を `git merge main` で取り込み。衝突は `tests/validation_groups.json` の 1 か所で、`test_hvac_bodies_h7.py` と `test_hvac_renewables.py` の両方を残した。
- ステージした差分の漏洩検査: 下の「漏洩検査」の節。
- CI の run ID: S239 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-26、統合の前）: 差分を読み、足した数字を抜き取りで検算した（速度 0.7323 の 3 乗 = 0.3927、一定効率の動力の比 78.13 ÷ 198.96 = 0.393、水蒸気 0.01 の空気の露点 14.2 °C（分圧 1619 Pa）、13 °C までの潜熱 約 1150 W（顕熱 10348 W の 11 %）、線形補間の誤差の比 36.7 ÷ 5.1 = 7.2。食い違いは無し）。L3-7 のよくある誤りから削った 2 項は、本文の「ダンパーを絞ると、もう片方の枝が増える」と「閉じた系統と圧力の基準」の節に残ることを確かめた。

## 残したこと

- omc 1.27.2 での assert の時刻・モーター効率の曲線の対照の再実行（手元は 1.28.0-dev）。
- `refresh_hvac_tmyvav.py` の全体の再実行（`vavreheat.csv` は手で 1 行直した）。
- L3-7 のよくある誤りから削った 2 項、PI の調節器の係数（k = 0.01、Ti = 5 s）を本文に足すか。
- 実データ（雲のある年）での「ずらす効果」の倍率は【未確認】。

## 漏洩検査

`main` との差分（追加行 827 行）で、ログイン名・ホスト名・メール・トークン・課金や支払の語は 0 件。`/home/`・`/tmp/` は試験の検査の文字列 1 件ずつ。`git log main..HEAD --format=%ae` は noreply の 1 種類だけ。記録のフォルダに `.log` と `/home/`・`/tmp/` の文字列は無い（試験が見る）。記録の 11 ファイルはすべて追跡対象（`.gitignore` に当たらない）。
