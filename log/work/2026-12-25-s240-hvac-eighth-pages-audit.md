# S240 `hvac-eighth-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s240-hvac-eighth-pages-audit` |
| worktree | `.git-worktree/s240-hvac-eighth-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S240-hvac-eighth-pages-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの第 8 バッチの独立の監査。S237 の地中熱と太陽熱 L3-10、放熱器・ファンコイル・太陽光発電・蓄電池 L3-11、演習 6 問、これらを引く用語集、coverage の P21（L3-10 の分）・P24・P25 を上から読み直す。再現できた誤りを、先に失敗する試験で守ってから最小の変更で直す。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 読んで論証しただけの指摘は直さない。再計算か手元の omc の対照で再現できたものだけ直した（26 件）。
- 手元の omc は 1.28.0-dev.beta.2 のまま（入れ直し・更新はしていない）。1.27.2 と Buildings v12.1.0 では未実行で、1.28 の結果を 1.27.2 のふるまいとして書いていない。
- 表の「3 年・10 年」は 3600 日（1 年 = 360 日）の行なので「1080 日・3600 日」に直し、データは 3600 日のまま。`t/ts` は 0.32・0.65。
- 年周期の最大差は全行で 0.31 K。図の関数と書き手の試験も全行に直した（上限 0.25 → 0.35）。
- 外のずれの理由は、自前の有限線熱源と円筒熱源の計算で説明できたと書いた。残る約 0.7 ポイントは「確かめていません」のまま。
- 字数は 4000 以下。足す前に、同じ内容が別の行に残る文を削り、数字の羅列を表に移した（値は変えていない。監査報告に一覧）。条件・警告・実行の区分の文は削っていない。
- 気象バスの天頂角（手置きの 0.6 rad）の食い違いは、ページに影響しないので直さず、監査報告だけに書いた。

## やったこと

- 試験 `tests/test_hvac_bodies_h8.py`（29 件、`tests/validation_groups.json` の core に h7 の次に登録。omc を呼ばない）、記録 `data/hvac-bodies-audit-2026-12-h8/`（CSV 12（`omc_tolerance.csv` と `sensor_sink_control.csv` を含む）、`H8Ctl.mo`、`build_h8_records.py`、`run_h8_omc.py`、`summarise_tolerance.py`、`provenance.json`）。
- 本文の直し: L3-10（年の数え方、年周期の最大差、`-override` の版、長い側・短い側の理由、2 本の差の基準、見かけの抵抗の定義、設定、損失の `dT` の向き、センサーが両側の平均を返すこと、取得の絞りの 129・130 ℃、空だきの条件、IAM の入れ替わり、拡散の入力、年平均のゆれ）、L3-11（`A·fAct·η`、ピークの時刻、5° 刻み、ファンコイルの説明と冷房コイル、自家消費・自給の定義、`UAEle` の倍率、電池の警告、出典の行）、演習 L3-10-2・L3-10-3 の答、用語集（空だき）、coverage（P21 の L3-10 の分、P24、P25）。
- `src/Python/figures/fig_hvac_renewables.py`（全行の最大差、増分の確認項目を合計に）と `tests/test_hvac_renewables.py`（全行）。
- 監査報告 `doc/audit/2026-12-25-hvac-eighth-pages.md`、セッション文書、yomiyasu の記録、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行。
- 手順の逸脱: 記録の CSV は、試験より先に作った（試験が読むため）。ページの本文は、試験を書いて回し、24 件の失敗を確かめてから直した。omc の実行は 1 プロセスずつ、事前に CPU・メモリ・他の omc を確かめて回した。許された出典の取得は 0 回（手元のファイルで照合）。自動の判定に拒否された呼び出しは無い。Bash の 1 行に標準入力の `python3 -` を紛れ込ませた誤りが 1 回あった（入力は空で何も実行されず、自分のプロセスを止めた。以後使っていない）。

## 検証

- 自分の試験 `tests/test_hvac_bodies_h8.py`: 29 件 OK（約 6 秒）。本文を直す前は 29 件中 24 件が失敗した。`H8_BEFORE_DIR` に直す前の複製を置いても 24 件が失敗する。
- 関連の試験: `test_hvac_bodies_h8`・`test_hvac_renewables`・`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status` の 108 件 OK（約 9 秒）。
- omc の実行（手元の 1.28.0-dev.beta.2、1.27.2 では未実行）: `refresh_hvac_renewables.py` の全ステージの再実行（約 12 分、ピーク 1317 MB）で 27 個の CSV・txt は 1 バイトも変わらず。許容誤差 1e-6・1e-10 の再実行は結果が同じ。空だきのセンサーのシンク 10・30 ℃の対照（8 時間）で、センサー = (シンク + 区間) / 2。
- `build_figures.py --check`: 61 モジュール・688 ファイル・差 0・エラー 0。
- 地の文の字数（`prose_chars`）: L3-10 3989（前 3995）、L3-11 3998（前 3985）。
- core の全群（main の S238（4316d0d）を取り込んだ後、`validate_all.py`）: PASS 2419・FAIL 0・SKIP 0（1029 秒）。1 回目の実行は、途中で main が進んだので自分のプロセスだけ止め、取り込み後にやり直した。
- サイト（`mise run site:check`、`npm ci --ignore-scripts`、220 ページ）OK、`tests/test_site_build.py` 16 件 OK。
- `build_figures.py --check`（最後の取り込みのあと）: 62 モジュール・702 ファイル・差 0・エラー 0。
- `check_docs.py`: 文書 978 件・相対リンク 2105 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。`build_slides.py`: 36 章・489 枚、差なし。
- 取り込み: main の S239（a904cf0）と S238（4316d0d）を `git merge main` で取り込み。衝突は `tests/validation_groups.json`（h7、h8、plant の順に両方残した）と `data/curriculum-gaps-2026-12/coverage.csv` の P21（main の版を土台に、L3-10 の分に「外のずれは円筒熱源と有限線熱源の自前の計算で説明」を足した）。
- ステージした差分の漏洩検査: 下の「漏洩検査」の節。
- CI の run ID: 【親が記入】

## 残したこと

- omc 1.27.2 と Buildings v12.1.0 での再実行（手元は 1.28.0-dev）。
- 有限線熱源と omc の残る約 0.7 ポイントの原因。ファンコイルの冷房の結露の実行。
- [1134]（v12.1.0 との 17 ファイルの比較）の再現（取得していない）。
- 判断の待ち（5 件）は解説書の「次回」に 1 件 1 行で書いた。
