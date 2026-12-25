# S230 `hvac-storage`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s230-hvac-storage` |
| worktree | `.git-worktree/s230-hvac-storage` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理の第 7 バッチ (k) storage） |
| セッション文書 | `doc/sessions/S230-hvac-storage/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの持ち分 (k) storage の 2 ページ L2-11（蓄熱槽の成層）・L3-5（蓄熱槽のライブラリ部品）を、実験（標準ライブラリの Python）・図・試験・確かめる問い・出典・用語集・入口の行つきで書く。L3-5 は手元の omc で Buildings の `Stratified`・`StratifiedEnhanced` を動かした記録を持つ。出典の番号は [1063]〜[1074]。マージと push は親。途中でコンテキストが尽きて要約から続けた。途中で main が b877a01（S227）と e05b519（S229）に進み、締めに取り込んだ。親から「Python に Buildings の式を写して omc と突き合わせた一致は、実装の照合と書き、式の独立の検証とは書かない」と連絡があり、L3-5 に 2 か所足した。

## 決めたこと

- 槽は 1 m³・高さ 1.5 m・断熱 0.1 m（0.04 W/(m K)）・周囲 20 ℃。水の物性は `Buildings.Media.Water` が拡張する MSL v4.1.0 の `ConstantPropertyLiquidWater`（密度 995.586、cp 4184、λ 0.598）。層 1 が最上層。
- 層の式は 1 次の風上の移流、層間の伝導、側面・上下の損失、浮力。浮力は Buildings の `k dT²`（`k = C/τ`、ソースは W/K と宣言して K² を掛けるので、数値を W として使う）、AixLib の `HeatTransferLambdaEff`（v3.0.1）、平均、伝導率 ×1000 を比べた。
- omc は手元の 1.28.0-dev.beta.2、Buildings 12.1.2（Modelica 4.0.0 を読み込む。MSL 4.1.0 ではない）、許容 1e-8。本文と CI は 1.27.2 なので「1.27.2 では未実行」と書いた。Buildings v12.1.0 の 4 ファイル（PartialStratified・Buoyancy・ThirdOrderStratifier・StratifiedEnhanced）は v12.1.2 とバイト単位で同一（`cmp`）。AixLib は読むだけで、omc では動かしていない。
- 一致は「実装の照合」。Python と omc の最大差は 9.3e-6 K（放熱 3 件 4.9e-6・9.3e-6・5.8e-6、Enhanced 2 件 5.4e-6・7.7e-6、待機 5.4e-6、逆転 2 件 2.8e-6・1.3e-6）。切り分け: 移流だけ 0.0773、＋伝導 0.0526、＋損失 0.0026、＋浮力 4.9e-6 K。残りの差が omc の積分誤差かモデルの細部かは分けていない。
- Python の刻みの収束を確かめた（刻みを 1/4 にしても 4e-9 K）。最初の突き合わせで見えた 4.9e-5 K の差は Python 自身の時間誤差だったので、刻みを `0.1/rate_bound`（上限 2 s）に直した。
- 成層の主な値: 鎖の使える体積 θ*（N = 1, 10, 100, 1000）= 0.288・0.773・0.931・0.979、不足分は N の約 -0.5 乗。数値拡散は N = 10 で物理拡散の 196.8 倍。成層した槽は 50 ℃の閾値で 0.428（一様・完全混合は 0）。
- 逆転が 1 K 未満になる時間: Buildings τ = 1 s で 40 s、τ = 60 s で 1880 s、AixLib 700 s、×1000 で 2210 s、平均 10 s、τ = 600 s は残る。
- 陽的オイラー法は `C ≤ 1`。`C` = 1.1 で N = 10 は入口より 64 K、N = 100 は 1.2e9 K 低い。移流と伝導の限界が並ぶのは N = 1968。
- 待機: 損失の熱コンダクタンス 2.45 W/K、60 ℃で 98.1 W、2.03 K/日。omc の初めの損失 98.09 W は `G` × 40 K と一致。
- omc の使える体積: `Stratified` 10・20・40 層で 0.771・0.840・0.887、`StratifiedEnhanced` 10・20 層で 0.816・0.879（Python 200 層 0.949）。Enhanced は 20 ℃を 0.0115 K 下回り、60 ℃を 0.0041 K 上回る。
- 範囲外の反例を本文に入れた: 低い閾値（35 ℃以下）では一様 40 ℃の槽が体積で成層を上回る（0.899 対 0.526）。流量が小さいと伝導・損失が効く（0.7563 対 0.7726）。Buildings の `tau` は逆転が消える時間ではない。
- coverage の P13 は氷蓄熱・PCM を扱わないので「浅」のまま。`test_curriculum_gaps` が計画の全ページ「あり」で「有」を求めるため、計画の列に `L3-9` を足した（親への確認事項）。

## やったこと

- 実験 `src/Python/hvac/storage.py`、図と記録 `src/Python/figures/fig_hvac_storage.py` → `data/hvac-storage/`（CSV 11、SVG 3 の 14 ファイル）。
- omc のモデルと更新用スクリプト `src/Modelica/hvac-experiments/storage/`（`StorageExperiments.mo`、`refresh_hvac_storage.py`）、記録 `data/hvac-storage-omc/`（8 ケースの CSV と `provenance.json`）。スクリプトは CPU・メモリ・`omc` の有無を確かめ、一時フォルダで動かして消す。
- ページ 2 本（`book/deep-dive/hvac/l2-11-stratified-storage.md`・`l3-5-storage-components.md`）、確かめる問い 6 問（`exercises/storage.md`）、試験 `tests/test_hvac_storage.py`（`tests/validation_groups.json` の core に登録）。
- 入口 `book/deep-dive/hvac/index.md` の 2 行・「知りたいことから降りる」・問いの表の行、`doc/plan/hvac-deep-dive.csv` の持ち分とファイル、`tests/test_deep_dive_shape.py` の `shares`（`'storage'` を足した 1 か所）、coverage の P13、出典 [1063]〜[1074]（`book/references.md` と件数の表・`doc/research/sources-book.json`）、用語 5 項。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。

## 検証

- 自分の試験 `tests/test_hvac_storage.py`: 28 件 OK（約 60 秒）。確かめる問いは 6 問で、解答の数字を計算し直して照合した（`--dump`）。試験は omc・通信・外部ライブラリを使わず、omc の記録（CSV）を読む。
- 関連の試験（213d159 の取り込み後）: `test_hvac_storage` 28 件、`test_hvac_comfort` 27 件、`test_hvac_nominal` 28 件、`test_deep_dive_shape` 16 件、`test_curriculum_gaps` 21 件、`test_entry_docs_counts` 3 件、`test_references_status` 7 件、`test_ci_workflow` 45 件が OK。
- 地の文の字数（`prose_chars`）: L2-11 3975、L3-5 3736（試験の上限 4000、目安 2000〜4000）。
- 一次情報: [1063]〜[1070]・[1072] は `curl -sL` で固定タグのファイルを取得して読んだ（本文）。[1071]・[1073]・[1074] は該当部分だけ（一部）。Wikipedia [1074] は二次資料。
- 実行した範囲: 標準ライブラリの Python 3.14.7。omc は 1.28.0-dev.beta.2・Buildings 12.1.2 で 8 ケースを実行した（約 2.5 分、全部終了）。1.27.2・Buildings v12.1.0 では未実行。AixLib は未実行。実 FMU・実 CFD・実機は使っていない。
- yomiyasu（3.4.1）: 2 ページに各 1 回（L3-5 は足した文のあとにもう 1 回）、run `20261225T102940Z-e9c87994`・`20261225T102941Z-f65003c2`・`20261225T104900Z-32d27256`、verify 合致。`meaning_risk` は 0 と 0 と 2（最後の 2 は足した文そのもの）。「版」を「バージョン」に替えていない。
- 取り込み: main（b877a01、e05b519、最後に 8810c79 = S231 の熱的快適 L2-18・L3-12）を `git merge main` で取り込んだ。衝突は 10 ファイル。`tests/test_deep_dive_shape.py` の `shares`（main の行の末尾に `'storage'` を足して 1 行）、`tests/validation_groups.json`（`test_hvac_comfort.py` の次に `test_hvac_storage.py`）、`book/references.md`（[1063]〜[1085] を番号順、件数の表は 本文 386・一部 90・要旨 204・未取得 3・不明 4・合計 687、番号のある出典 685）、`doc/research/sources-book.json`（main の版に自分の 12 件を id 1075 の前へ。main の項は変えていない）、`book/glossary.md`・`book/deep-dive/hvac/index.md`・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`（両方残した）、`handoff/manifest.json`（main の版を取り、作り直した）。最後に main 213d159（S232 の公称値 L2-6・L2-7、S233 の CI の修理）を取り込んだ。衝突は `book/glossary.md`・`book/references.md`（件数の表は 本文 391・一部 97・要旨 204・未取得 3・不明 4・合計 699、番号のある出典 697）・`doc/plan/rebuild.md`・`doc/sessions/README.md`・`doc/yomiyasu/README.md`・`tests/test_deep_dive_shape.py`（main の行に `'storage'` を足して 1 行）で、`doc/research/sources-book.json` は自動で合い、自分の 12 件が [1075]〜[1085] の前に入っている。取り込み後の `build_figures.py --check` は 59 モジュール・672 ファイル・差 0・エラー 0。
- 取り込み後の検査（213d159）: `validate_repository.py` 0 件のエラー。`check_docs.py` は文書 946 件・相対リンク 2069 件・切れ 0 件。
- サイト（`npm ci --ignore-scripts`、`ASTRO_TELEMETRY_DISABLED=1`）: 取り込み後（main 213d159）に `npm run build` 211 ページ OK、`tests/test_site_build.py` 16 件 OK。
- core の全群（`validate_all.py`）: main 8810c79 を取り込んだ版で 1 回、PASS 2181・FAIL 0・SKIP 0。213d159 を取り込んだあとは core の全体を回さず、関連の試験・`build_figures.py --check`・`validate_repository.py`・`check_docs.py`・サイトの検査だけをやり直した（指示どおり）。
- 許可の拒否: 1 件（中身のない標準入力の Python 呼び出しを自動の確認が拒否した。私の誤りで、同じ呼び出しは別の方法で通さず、`.py` を書いて実行した）。
- CPU の確認: 実行の前に別のコマンドで `top` の idle が 40 % 以上、利用可能メモリ 2000 MB 以上を確かめた。ほかの worktree の core が走っている間は自分の core を待った。omc は `pgrep -x omc` が空のとき 1 回だけ回した。
- ステージした差分の漏洩検査: 追加行にログイン名・メール・トークン・ホスト名・課金・支払・支出上限・payment・spending limit・billing は 0 件（「token」は試験の関数名 `tokens`・`significant`・`matches` の引数名だけ。`/home/` は試験が「書いていないこと」を確かめる 1 行だけ）。`git log main..HEAD --format=%ae` は noreply だけ。`git ls-files data/hvac-storage data/hvac-storage-omc` は 23 件で、ディレクトリの 23 ファイルと一致。
- CI の run ID: S230 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- セッション記録の `--check`: このセッションでは行わない（`log/sessions/` の更新は親の担当）

## 残したこと

- 氷蓄熱・PCM・潜熱蓄熱は扱っていない（L3-9 に回した）。
- omc 1.27.2 と Buildings v12.1.0 での取り直しは未実行。AixLib の層モデルは読むだけ。
- Python と omc の最後の 9.3e-6 K の差の原因は分けていない。
- 槽の混合（流入口の形・実機の逆転の挙動）は実測と比べていない。気候・負荷・流量は合成または仮定。
