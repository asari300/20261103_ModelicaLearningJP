# S236 `hvac-sixth-pages-audit`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s236-hvac-sixth-pages-audit` |
| worktree | `.git-worktree/s236-hvac-sixth-pages-audit` |
| Phase | hvac 掘り下げ資料 |
| セッション文書 | `doc/sessions/S236-hvac-sixth-pages-audit/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの第 6 バッチの独立の監査。S230 の蓄熱槽の 2 ページ（L2-11・L3-5）と S232 の公称値とゼロ流量の 2 ページ（L2-6・L2-7）、演習 12 問、これらを引く用語集、coverage の P13・D03・D04・D05 を、上から読み直す。再現できた誤りを、先に失敗する試験で守ってから最小の変更で直す。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 読んで論証しただけの指摘は直さない。再計算か手元の omc の対照で再現できたものだけ直した（20 件）。
- 手元の omc は 1.28.0-dev.beta.2 のまま（入れ直し・更新はしていない）。1.27.2 では未実行で、1.28 の結果を 1.27.2 のふるまいとして書いていない。
- L3-5 の Modelica の版は 4.1.0（`getVersion(Modelica)` の答え）。`refresh_hvac_storage.py` を 4.1.0 を頼む形に直し、再実行して層ごとの CSV が同じことを確かめた（変わったのは `provenance.json` の `modelica` と `solver`）。
- 残った 9.3e-6 K は omc の許容誤差（`tolerance` 1e-11 で 1.3e-8 K）。
- Courant 数の記号を `Co` に替えた（熱容量 `C` との衝突）。既定で進めた。判断は解説書の「次回」。
- 字数は 4000 以下。足す前に、同じ内容が別の行に残る文を削り、監査報告に一覧した。条件・警告・実行の区分の文は削っていない。
- `index.md` の自分の 4 ページの行は直さなかった（説明が本文と合っている）。coverage の D03・D04 は、見出しの行番号が 1 行動いたので :65 → :64、:29 → :28 に直した。

## やったこと

- 試験 `tests/test_hvac_bodies_h6.py`（26 件、`tests/validation_groups.json` の core に登録。omc を呼ばない）、記録 `data/hvac-bodies-audit-2026-12-h6/`（CSV 7、`omc_libs.txt`、`H6Ctl.mo`、`build_h6_records.py`、`run_h6_omc.py`、`provenance.json`）。
- 本文の直し: L2-11（AixLib の式、「層を増やすほど正しい」の理由、`Co`）、L3-5（Modelica の版、9.3e-6 K の原因、要素を足す表と 1 つ外した差、逆転の原因、鎖の列の意味）、L2-6（5.37 % の基準、`dTMax` の検査の条件、スケーリングの文）、L2-7（2 つの式の倍率、幅を狭くした反復の条件、0.1346、35 °C の内訳、MSL の絞り、`inverse`）、演習 L2-11-3・L2-6-3 の答、用語集の Courant 数、出典の欄に記録の行。
- `src/Modelica/hvac-experiments/storage/refresh_hvac_storage.py`（4.1.0 を頼む、`getVersion` と cvode/dassl を記録）、`data/hvac-storage-omc/provenance.json`、`src/Python/figures/fig_hvac_nominal.py`（`m_300` を 4 桁）。
- 監査報告 `doc/audit/2026-12-25-hvac-sixth-pages.md`、セッション文書、yomiyasu の記録、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行。
- 手順の逸脱: 記録の CSV と `refresh_hvac_storage.py` の読み込みの行は、試験より先に作った（試験が読むため）。ページの本文は、試験を書いて回し、21 件の失敗を確かめてから直した。許された出典の 25 件のほかに `Buildings/package.mo`（v12.1.2）を 1 回取得した。自動の判定に 1 回拒否された（私が Bash の 1 行に標準入力の `python3 -` を紛れ込ませた誤り。別の経路で通さず、`Edit` で直した）。

## 検証

- 自分の試験 `tests/test_hvac_bodies_h6.py`: 26 件 OK（約 1 秒）。本文を直す前は 26 件中 21 件が失敗した。`H6_BEFORE_DIR` に直す前の複製を置くと 20 件が失敗する（用語集の 1 件は複製の対象外）。
- 関連の試験: `test_hvac_storage`・`test_hvac_nominal` を含む 82 件 OK（約 56 秒。図の再生成を含む）。`test_deep_dive_shape`・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status` と自分の試験の 73 件 OK。
- core の全群（main の S234 を取り込んだ後、`validate_all.py`）: PASS 2272・FAIL 0・SKIP 0（1060 秒）。
- 地の文の字数（`prose_chars`）: L2-11 3987（前 3975）、L3-5 3992（前 3736）、L2-6 3972（前 3983）、L2-7 3997（前 3976）。
- omc の実行（手元の 1.28.0-dev.beta.2、1.27.2 では未実行）: `refresh_hvac_nominal.py` の再実行で記録は 1 バイトも変わらず。`refresh_hvac_storage.py` は CSV が同じ。新しい対照（`run_h6_omc.py`）は、読み込まれた Modelica の版、別名の警告のモデル別、`inverse` の対照、`dTMax`、混合の下限、許容誤差の 3 通り。
- `build_figures.py --check`（直した後と、main を取り込んだ後の 2 回）: 59 モジュール・672 ファイル・差 0・エラー 0。
- サイト（`npm ci --ignore-scripts`、`npm run build` 211 ページ）OK、`tests/test_site_build.py` 16 件 OK。
- `check_docs.py`: 文書 955 件・相対リンク 2081 件・切れ 0 件、全デッキ OK。`validate_repository.py`: 0 件のエラー。`build_slides.py`: 36 章・489 枚、差なし。
- 取り込み: main の S234（ff26c40）を `git merge main` で取り込み。衝突は `doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md` の 1 行ずつで、両方残した。`tests/validation_groups.json` は自動で合い、h6 と h5 の両方が残る。
- ステージした差分の漏洩検査: 下の「漏洩検査」の節。
- CI の run ID: S236 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-25、統合の前）: 直した文の数字を抜き取りで検算した（`basicFlowFunction_dp` の 300 Pa は 0.1346 kg/s、100 Pa は 0.0466 kg/s。流量 0.01·m_nom の差圧の倍率は流量の式で 11.3、差圧の式の逆で 21.3。最大のずれは 119 Pa で m_nom の 5.37 %。`dTMax` の下限 1e-4 × 1e5 ÷ 1e3 = 0.01 kg/s、本来の出口 20 + 1000 ÷ (0.001 × 4184) = 259 °C。手元の Buildings 12.1.2 の `uses` は 4.1.0、AixLib の `HeatTransferLambdaEff` は `lambdaWater` を足す。食い違いは無し）。親の直し 1 件: L2-11 の「層を増やすほど正しい」の項の「数値拡散は水の拡散率へ近づきます」を「N に反比例して減ります」に替えた（`u Δx/2` は 1/N で減り、N = 1968 付近で水の拡散率を下回る。水の値で止まるとは言えない）。試験の期待も合わせた（`test_hvac_bodies_h6` 26 件と `test_deep_dive_shape` 16 件 OK、L2-11 の字数は 3989）。

## 残したこと

- omc 1.27.2 での `inverse`・`flowThreshold`・`dTMax` の対照の再実行（手元は 1.28.0-dev）。
- v12.1.0 と v12.1.2 の `Buoyancy`・`ThirdOrderStratifier`・`StratifiedEnhanced` の同一性（3 ファイル）は、許された取得先の外で未再現。
- `refresh_hvac_nominal.py` は `getVersion(Modelica)` を記録しない（4.1.0 を頼んでいて一致している）。

## 漏洩検査

`main` との差分（追加行 1523 行を含む差分全体）で、ログイン名・ホスト名・メール（noreply 以外）・トークン・課金や支払の語は 0 件。`/home/` は試験の検査の文字列 1 件だけ。`git log main..HEAD --format=%ae` は noreply の 1 種類だけ。記録のフォルダに `.log` と `/home/`・`/tmp/` の文字列は無い（試験が見る）。
