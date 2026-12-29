# S260 `language-events-first`

| | |
| --- | --- |
| 日付 | 2026-12-29 |
| ブランチ | `feature/s260-language-events-first` |
| worktree | `.git-worktree/s260-language-events-first` |
| Phase | 本編の掘り下げ資料 |
| セッション文書 | `doc/sessions/S260-language-events-first/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフ。言語の資料の events の持ち分のうち、L1-3「離散事象の書き方」と L2-7「不連続の滑らかな置き換え」を、S249 の部品に乗せて書く。出典の番号は [1185]〜[1194] が割り当てられたが、新しい出典は要らず [310] と [1155]・[1156] を引いた。S257（names）と S259（arrays の監査）が並行。

## 決めたこと

- 必須は状態と厳密な折れ線の解だけ。離散変数・カウンターは在れば見る（親の連絡、S256 の 1.27.2 の csv の事実）。
- 事象の数・刻み・棄却は比べず、`LANG-DIAG` の行に出す。
- 許容: 室温 1e-6 度、積算時間 0.01 s、エネルギー 5 J。
- 帯の無いサーモスタットは止まらないのでモデルを消し、ページに記録なしと書いた。
- ファイル名 `events.py` を `language_events.py` にした（`tests/test_language_events.py` と同名の import 衝突を避ける）。
- 親の連絡（S259 の監査の抜け）を取り込んだ: 全称の言い方（「反比例して増え続ける」「幅の 2 乗」）を、記録した点の範囲（4 つの幅、h = 25〜400 s の 5 点）に限る文に直し、入切 × 幅が 15 % 以内で一定であることを試験に足した。必須の列は無ければ落ち、任意の列は `optional=True` と書き分けてある。診断が名指す変数に依る主張は書いていない。
- CI の run: S260 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の確認（2026-12-29、統合の前）: L1-3 の本文の前半（題材〜よくある誤り）を読み、最初に切る時刻 4000 ln 2.5 = 3665.16 s、切の 4000 ln 2 = 2772.59 s、入の 4000 ln(7/4) = 2238.46 s、周期 5011.05 s、デューティ 0.4467、20000 s までの入切 7 回（入 3 回）、積算時間 3665.16 + 3 × 2238.46 = 10380.5 s、`E` の最後 500 × 10380.55 − 2 × 2e6 = 1190276 J を手で計算し直して合った。台帳は [310] に確認の行が足されただけで、新しい番号は無い。既存の試験から消えた行は本数（81 → 82、45 → 46）と `LIVE_CALL` の辞書だけ。`_dd_language.py` は末尾への追加だけ（消えた行なし）。「条件が最初から真の `when` は働かない」の仕様の根拠（[1155] のどの文か）は親は確かめていない（後の監査に回す）。L2-7 の本文、試験 61 件、ノートの中身は読んでいない。core の全体はワーカーが最後の取り込みのあとに回した（PASS 3064）。**統合の時点で main の `openmodelica` ジョブは S257 の 1 件で赤い**（S264 が直す）。新しい 18 モデルは 1.27.2 で未実行で、この統合の run で初めて動く。ブランチの全コミットにログイン名・ホスト名が無いことを確かめた。

## やったこと

- 新しく作った: ページ 2（`l1-3-discrete-events.md` 本文 3467 字、`l2-7-smooth-noevent.md` 2855 字）、演習 `exercises/events.md`（6 問）、モデル 18 本と `refresh_language_events.py`（`src/Modelica/language-experiments/events/`）、`src/Python/language/language_events.py`、記録 `data/language-events/`、`tests/test_language_events.py`、ノート `src/marimo/dd_language_events.py`。
- 変えた: `src/marimo/_dd_language.py`（末尾に events の節）、`tests/test_marimo_dd_language.py`（`PAGE_OF`・`LIVE_CALL`）、`tests/validation_groups.json`、ノートと書いたページの数の文書と 3 つの試験（80 → 81、44 → 45、書いたページ 5 → 7）、入口・用語集・台帳（L06・L07 を「有」）。

## 検証

手元の omc は 1.28.0-dev.beta.2（1.27.2 はこの機械にない。CI は main に入ったあとの run）。

- 記録の生成: `refresh_language_events.py` を実行（22 実行）。
- 厳密な量: 室温の最大誤差 2.1e-8（`ThermoWhen`）、積算時間の誤差 6.8e-6 s、入切 7 回・事象 15 回、`ThermoReinit` の `E` の最後 1190276.19 J・戻し 2 回。
- 試験: `test_language_events` 60 件 OK、`test_marimo_dd_language` 46 件 OK、`test_deep_dive_shape` 24 件 OK、`test_marimo_prose_numbers` 6 件・`test_entry_docs_counts` 3 件・`test_fix_propagation_notebooks` 13 件・`test_curriculum_gaps`・`test_references_status`・`test_ch07_msl_usage`・`test_hvac_hx`・`test_ci_run_numbers` OK。
- ノートの STRICT（`MODELICALEARNING_STRICT_OMC=1`）: 手元で約 2 分、終了コード 0、`marimo check` 0 件。
- ブラウザ（`marimo_browser_check.py`）: ノート 1 本、部品 3、変化を確かめた 3、不具合 0（ボタンは 64.7 秒、40 件の量・不一致 0）。
- yomiyasu: 読点を L1-3 で 5 か所、L2-7 で 3 か所外した。
- main（S259 の aff79ca、S257 の dbb50cd）を取り込んだ。衝突は入口の文書の数・`validation_groups.json`・`test_marimo_dd_language.py` の 2 つの辞書・`_dd_language.py` の末尾（names の節の後ろに events の節）・`src/marimo/README.md`・索引。数を ノート 82（掘り下げ 46、言語 4）、書いたページ 9、サイト 234 ページに数え直した。取り込みの後に、ノートの STRICT（終了コード 0、`marimo check` 0 件）、サイトのビルドと `test_site_build` 18 件、`validate_repository` 0 件、`check_docs`（切れ 0 件）、`build_slides`（差 0）を回し直した。
- core 全体（`validate_all.py`、最後の merge と manifest のあと）: PASS=3064、FAIL=0、SKIP=0（約 28 分）。取り込みの前にも 1 回回しかけたが、S257 の merge の前だったので止めて回し直した。
- 通っていない・未実行: 1.27.2 での実行（18 モデル）。fmi・ssp・protocols・lang の任意群は未実行。

## 残したこと

- 1.27.2 の STRICT と `LANG-DIAG` の行の確認（親）。離散変数の列が csv に出るかは【未確認】。
- events の残りは L3-1（状態機械）。
