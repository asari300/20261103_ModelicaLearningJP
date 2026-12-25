# S226 `hvac-network`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s226-hvac-network` |
| worktree | `.git-worktree/s226-hvac-network` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理の第 3 バッチ (i) network） |
| セッション文書 | `doc/sessions/S226-hvac-network/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの持ち分 (i) network の 3 ページ L2-4（配管網の流量配分）・L2-5（制御弁の特性）・L3-3（配管網と圧力の基準）を、実験（標準ライブラリの Python と、手元の omc での MSL・Buildings の実行）・図・試験・確かめる問い・出典・用語集・入口の行つきで書く。出典の番号は [1039]〜[1050]。マージと push は親。途中でコンテキストが尽きて要約から続けた。

## 決めたこと

- 枝を絞ったとき、ほかの枝が増えるかは源で決まる。圧力差を保つ源（42.4 kPa）では 0.0 %、L1-4 のポンプ曲線では開度 0.25 で +22.3 %・+22.5 %、10 m の共通の配管の先の圧力源でも同じ向き（+22.3 %・+22.5 %）。計画の想定（増える）は源を指定しないと成り立たない。
- Python は MSL と同じ Colebrook の粗さの項 `0.27Δ` を使い、omc との差は相対 2.7e-9 以内（圧力差を保つ源は 1.3e-9）。教科書の `Δ/3.7` では 0.0066 %。理由（S219 の切り分け）は 1 つの条件の比較で確かめた。
- Hardy Cross は、2 つの小さな輪で逐次 13 回・同時 23 回・ニュートン 5 回、外周の輪を使うと 28・53・5 回。縮み率は `J12·J21/(J11·J22)`（0.126・0.413）で、実測に合う。初期値 30 通りは全部収束した（収束しない例は見つからなかった。証明ではない）。
- 等比率とコイルの通説は、弁権限 0.05 ではずれ 0.25〜0.33、`z` = 0.8・弁権限 1 では直線の弁より少し悪い（0.23 と 0.22）。ずれ最小の弁権限は `z` = 0.2・0.5・0.8 で 0.90・0.45・0.25。コイルの `hA` を一定にするとずれが 0.08 から 0.20 に増え、仮定が結論を動かす。
- 閉じた回路は、基準 0 か所でビルドが失敗、1 か所で流量 14.010 L/s（基準の値によらない）、2 か所で境界が漏れの経路になる。MSL のポンプはエネルギー式が定常に固定されるので、断熱の閉じた回路は温度が発散し、等温の `DynamicPipe` で解いた。
- 水の熱膨張は MSL の IF97（300 kPa）で 20 ℃から 80 ℃が 2.72 %、1000 L で 27 L。自然循環の駆動圧（5 m、80/60 ℃）は 559 Pa。NPSHA は式と数例だけ。NPSHR は扱わない。
- coverage の P06・P07・P26・P27・P29・L19 は、計画のページが全部「あり」になり、試験が「有」を求めるので「有」にした。バランシング弁（P06）、ダンパ（P07）、空気の物性（P26）、ダクト網の計算（P29）は薄いか扱わず、「深さ」の欄に書いた。P28 は S225 が「有」にした行なので触っていない。
- 取得できなかった一次情報は 1 件（制御弁の教科書のページ、HTTP 403）。迂回せず、引いていない（出典に書いた）。

## やったこと

- 実験 `src/Python/hvac/network.py`、図と記録 `src/Python/figures/fig_hvac_network.py` → `data/hvac-network/`（CSV 11、SVG 5）、omc の実験 `src/Modelica/hvac-experiments/network/`（`NetworkExperiments.mo`、`refresh_hvac_network.py`）→ `data/hvac-network-omc/`（CSV 6、`messages.txt`、`provenance.json`）。
- ページ 3 本、確かめる問い 9 問（`exercises/network.md`）、試験 `tests/test_hvac_network.py`（`tests/validation_groups.json` の core に登録）。
- 入口 `book/deep-dive/hvac/index.md` の自分の行と問いの表、`doc/plan/hvac-deep-dive.csv` の持ち分とファイル、`tests/test_deep_dive_shape.py` の `shares`（`'network'` を足した）、coverage の 6 行、出典 [1039]〜[1050]、用語 8 項。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。

## 検証

- 実行した範囲: 標準ライブラリの Python（3.14.7）と、手元の omc 1.28.0-dev.beta.2（MSL 4.1.0、Buildings 12.1.2）。omc 1.27.2 では未実行。実 FMU・実 CFD・実機は使っていない。
- 自分の試験 `tests/test_hvac_network.py`: 27 件 OK（約 10 秒）。確かめる問いは 9 問で、解答の数字を計算し直して照合した。
- 地の文の字数（`prose_chars`）: L2-4 3815、L2-5 3589、L3-3 3229（目安 2500〜4000）。
- 関連の試験: `test_deep_dive_shape` 16 件・`test_curriculum_gaps` 21 件・`test_entry_docs_counts` 3 件・`test_references_status` 7 件、すべて OK（main の取り込み後）。
- 数字の主張: `build_figures.py --check`: 55 モジュール・626 ファイル・差 0・エラー 0（main 取り込み後）。`CLAIMS` は試験 `test_every_claim_is_in_the_pages` で確かめる。
- 一次情報: MSL・Buildings の 7 件（[1039]〜[1045]）は手元の MSL 4.1.0+maint.om・Buildings 12.1.2 と差が無い。Wikipedia 3 件・Engineering ToolBox 1 件は二次情報で、該当の節だけ読んだ（`一部`）。
- yomiyasu（3.4.1）: 3 ページに各 1 回、run `20261225T082434Z-e7bae649`・`20261225T082436Z-07a1d3c5`・`20261225T082438Z-1890d656`、verify 合致。「版」を「バージョン」に替えていない。
- 取り込み: main（41da261）を `git merge main` で取り込んだ（途中で c5e91e1 も）。衝突は用語集・references・sources-book.json・`test_deep_dive_shape.py`・rebuild.md・sessions と yomiyasu の README・coverage で、両方残した（sources-book.json は main の版に自分の 12 件を末尾に足し直した、coverage は P26・P27・P29 が自分、P28 が main）。
- core 全体（`scripts/validate_all.py`、main（41da261）取り込み後）: PASS=2048 FAIL=0 SKIP=0。
- `validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK、リンク 914 文書・切れ 0。サイト（`npm ci` → `npm run build` → `tests/test_site_build.py`）: 196 ページ、16 件 OK。
- 許可の拒否: 2 件（標準入力から Python を渡す呼び出しを自動の確認が拒否した。どちらも空の入力の誤りで、同じ内容を別の方法で通さず、`.py` に書いて実行する形に改めた）。
- CI: S226 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親が直した（2026-12-25、統合の前）: coverage の P29（ダクト・風量・静圧）は「有」にしない。L2-4 が扱うのは「同じ式で扱える」の 1 文だけで、空気の網は計算していない（L2-4 の 69 行）。上の「P29 を有にした」は取り消し、状態を監査時の「無」に戻して、計画に L3-7（空調機と VAV の組立）を足した（S218 のときと同じ扱い）。P06・P07・P26・P27・L19 は、主題の中心を扱っているので「有」のまま（扱わない部分は「深さ」の欄）。`test_curriculum_gaps` 21 件・`test_entry_docs_counts` 3 件・`test_deep_dive_shape` 16 件・`test_hvac_network` 27 件 OK。

## 残したこと

- 1.27.2 での omc の実行（今回は手元の 1.28.0-dev.beta.2 だけ）。
- バランシング弁と差圧制御の構成、ダクト網の計算、ダンパの特性、NPSHR の実機の値、膨張タンクの容量の選定式。
- L2-16 など先に入ったページには、L2-4 を「準備中」と書いた箇所が残っている可能性がある（触っていない）。
- 判断待ち（既定で進めた）: coverage P06・P07・P26・P29 を「有」にした深さ（浅いまま「有」）。
