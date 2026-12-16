# ソルバーの掘り下げ資料の通し監査 2026-12-17（S147）

監査: Sonnet 5.5 のワーカー / 日付 2026-12-17 / 対象 `book/deep-dive/solvers/`（入口 1 + 25 ページ）。書き手は S123〜S145 の 9 セッションで別々。`main` e5fb517 から切った `feature/s147-solver-deep-dive-audit` で、直せるものは直した。

読んで論証しただけの指摘は、失敗する試験で再現してから直した（`tests/test_solver_audit.py`。修正前の `main` の写しに当てると 6 件が落ち、修正後は 13 件すべて通る）。区分は「実行した（手元）」「公式の記述」「未実行」を分けて書く。

## 先頭に: 切替時刻の誤差 137.6 s の原因

2 つの別の実行（FMPy の Euler と、自作の RK4）で同じ 137.6 s になる。**計算の誤りでも、FMPy の再初期化でもない。刻みの終わりでしか切替を見つけない遅れが、切替ごとに積み上がった値**。

- `src/Modelica/solver-experiments/refresh_solver_fmu_types.py:152,159,160` と `refresh_solver_borrow.py:247` は、見つけた i 番目の切替を、厳密な i 番目の切替（`room.segments()[:-1]` の 127 個、周期およそ 666.91 s）と比べ、個数が同じときだけ最大を取る。
- Euler（出力間隔 1 s）も、自作の RK4（刻み 1 s、刻みの終わりで指標を見る）も、切替を 1 s の格子の終わりでしか見つけない。遅れは 1 回目が 0.769 s、2 回目が 1.855 s、3 回目が 2.941 s と、切替ごとに約 1.09 s ずつ増え、127 回目で 137.637 s になる。刻み 10 s では切替が 124 回しか見つからず、個数が合わないので、誤差は空欄（CSV の仕様どおり）。
- 実行した（手元、実行体なし）: 解析解の 1 歩の指数を 1 s の格子に載せた純 Python（`fig_room_control.py` の定数）が、127 回・最大 137.637 s・刻み 10 s で 124 回を再現した。`tests/test_solver_audit.py` の `SwitchTimeDrift`。
- 対処: CSV（`data/solver-fmu-types/me_events.csv`、`data/solver-borrow/events_borrow.csv`）の再生成は不要。L3-6 は「137.6 s の原因は FMPy 0.3.26 の再初期化の欠如」と書いていた（誤り。再初期化で説明できるのは CVode の 68 回と 106 回だけ）。直した。L3-9 には「1 s 刻みでも切替の遅れが積み上がる」と書き足した。

## 指摘（重大度順）

| # | 重さ | 場所 | 内容と証拠 | 扱い |
| --- | --- | --- | --- | --- |
| 1 | 高 | `l3-6-other-fmu-types.md:77` | 137.6 s の原因の誤り（上） | 直した。試験で再現 |
| 2 | 中 | `l1-7-dae-events.md`・`l3-1`（dassl の行）・`l3-3`（DASPK2.0 の行）・`l2-8` | `dassl` の元のコードの書き方が 4 ページでそろわない。OpenModelica 1.27 の手引き（solving.html）は「DASPK2.0 を f2c で C にした」と書く。1.27.2 の `dassl.c`（`DDASKR` の宣言と呼び出し、`dassl.h` の `#define DDASKR _daskr_ddaskr_`）は DDASKR を呼ぶ。netlib の目録は DASPK（別名 DASPK2）を「daskr.tgz に置き換えられた」とし、DASKR を「根探索つき」と説明する。両者の関係は一次情報で確かめられない | 4 ページを同じ書き方にそろえ、関係は【未確認】で残す。[474]（netlib の目録）を L1-7 に引いた。新しい番号は足していない |
| 3 | 中 | `l3-1-openmodelica-solvers.md:70` | `cvode` の歩数が出力の区間数に追随する理由が【未確認】だった。1.27.2 の `cvode_solver.c` は区間ごとに `tout = currentTime + currentStepSize`（920 行付近）、`CVodeSetStopTime`（920〜922 行）、`CVode(..., CV_NORMAL)`（941〜945 行）で呼ぶため、区間ごとに少なくとも 1 歩になる（RC の区間 50・500・5000 で歩数 89・507・5004）。`dassl` は `info[3]` を設定せず、netlib の `ddassl.f`（243〜254 行）の INFO(4)=0 は TOUT を越えて積分して補間する。`dassl` の歩数は 72 で一定。DDASKR の仕様は読んでいない | 直した（理由をソースから説明。DDASKR の出力点の扱いは【未確認】に残す）。L3-3 も合わせた |
| 4 | 中 | `l3-1-openmodelica-solvers.md:19` | `cvode` の次数「1〜12」。BDF は 5 次まで（SUNDIALS の手引き）。Adams は 12 次まで | 「1〜12（BDF は 5 まで）」に直した |
| 5 | 中 | `l3-8-solver-in-other-cae.md:91-93`・`book/references.md` [554]〜[556] | `bigladdersoftware.com` は EnergyPlus の公式のドメインではない。NREL/EnergyPlus の README が「Big Ladder は Web 版の文書の独立したアーカイブを保つ」と書く。`energyplus.net/documentation` は 404 だった。[460]（CATIA の非公式の写し）と同じ種類 | 出典の行と `references.md`・`sources-book.json` の題に「公式のドメインではない独立のアーカイブ」と書いた。取得状態は本文のまま。新しい番号なし |
| 6 | 中 | L1-2・L2-1〜L2-5・L3-1 | 地の文が 4000 字を超えていた（4268、4005、4222、4244、4041、4057、4003。ほかに 3990 以上が L2-6 3994・L3-5 3994）。S145 の解説書の L3-1 4003 も同じ | 意味・数字・CLAIMS を変えず 4000 以下に。全 25 ページが 4000 以下（最大 3999）。`Form.test_every_page_has_at_most_4000_chars_of_prose` |
| 7 | 中 | 数字の守り | 数字の守られていないもの（下の節） | 重要な数字に試験を足した |
| 8 | 低 | `l1-4-order-accuracy.md:16` | 「Euler は 1 次、次の 2 つが高次の例です [312]」は、要旨だけ読んだ Wikipedia の断定 | 「Wikipedia の要旨。次数は下の実験で確かめます」と書いた |
| 9 | 低 | `l1-6-step-control.md:16` | FSAL が未定義（定義は L2-2）。L1 は大学入学程度で読める前提 | 「（FSAL。L2-2）」の案内 |
| 10 | 低 | `l1-8-choosing.md:13`・表 | 略語（ME・CS・BDF・RK）の説明なし、「もっと深く」に L3-2・L3-8・L3-9 の案内なし、表の「読むページ」が文字だけで降りられない（リンク 8 ページのみ） | 略語の 1 文、案内、表の 20 か所をリンクに。表は字数に数えない |
| 11 | 低 | 全体 | 用語の揺れ: 刻み幅（5）、適応刻み（3）、硬い（1）・硬くない（1）、ヤコビアン（6。ほかは Jacobian 35）、指数低減・次数低減（L1-2）、求根（L1-7、L2-8）。`book/glossary.md` と照合 | 刻み・可変刻み・剛い・Jacobian・index の低減・根探索に統一（字数は増やさず）。`Terms` の試験 |
| 12 | 低 | `index.md:14,30`・`l1-1-glossary-map.md:98` | 要件の言い方（ODE・DAE の式、FMU に同梱できる積分法）が入口で見つけにくい。L1-1 から L3-8 への案内なし | 言い方を足した。L1-1 に L3-8 |
| 13 | 低 | `l3-4-rumoca-solvers.md:25` | RoomControl の条件（Rumoca は `--dt 60`、omc は 500 区間）が L3-4 に書かれていない（L2-8 には書いてある） | 出力間隔を 1 文で書いた |
| 14 | 低 | `tests/browser_ui.py` | 掘り下げ資料の mermaid（L1-8）の構文を検査する試験が無かった（スライド用の試験だけ） | 構文の骨格の試験（`Form.test_mermaid_blocks_...`）と、CI の browser ジョブ用の描画の試験を足した（下） |
| 15 | 残 | 全体 | 「最大誤差」（37 か所）と「最大差」（114 か所）が混在。L1-8 の中でも混ざる。意味は同じだが定義を替えると CLAIMS の文字列が変わる | 直さず（判断待ち） |
| 16 | 残 | `l1-2-model-to-solver.md` | L1 としては濃い。05 章・04 章を前提に読む量が多い | 直さず（判断待ち） |
| 17 | 残 | `l3-2-other-tools.md` | Dymola の説明が薄い（2018 年の解析の文書 [477] と Vol.2 [478] だけで、ソルバーの表がない。[460] は公式でない写しで切り分け済み） | 直さず。要件 (2) の薄い点 |
| 18 | 残 | L3-1 ほか | DDASKR の根探索の機能・出力点の扱い・DASPK2.0 との関係は【未確認】 | 一次情報が取れていない |

重大度: 高 1、中 6、低 7、残 4（合計 18。直した 14、残した 4）。

### 章（`book/chapters/`）との食い違い

`137.6`・`DASPK`・`DDASKR`・「再初期化」を章で grep し、掘り下げと食い違う記述は見つからなかった（章は触っていない）。

## 数字の守り

`nums.py`（数字の字面を拾う走査。ページごとの異なる数字の数）の結果。

| 区分 | 件数 |
| --- | --- |
| 地の文・表に出る数字（ページごとに数えて合計） | 1298 |
| CLAIMS で CSV と照合されている | 1058 |
| 既存の試験の字面に出る | 108 |
| CSV にあるが照合されていない | 92 |
| CSV に無い（版・年・節番号・出典の行番号・日付が大半） | 40 |

守られていなかったもので、結論を支えるもの（試験を足した）:

- L1-8 の地の文: 0.004465・0.0004408・0.003012・4.811e-08、1/1.41〜1/3.39、1280 回と 40 回、`rtol` の 14.6 倍、99212 歩・0.9992 K、0.001824、条件数が 4 倍ずつ悪化
- L2-5 の「比 178」「比 4134」（熱伝導の鎖の固有値の比。`implicit.eigenvalue_range` から再計算）
- L2-8 の 3.26（λ = 500）・604 歩、L3-1 の「歩数 1.7〜2 倍、最大差 35〜130 分の 1」（実測は最大で約 132.6 倍の丸め）
- L3-1 の cvode の歩数が出力の区間に追随し、dassl は 72 で一定

守っていない（試験なし、公式の文書や仕様に依る）: SUNDIALS の実行の数字（L3-3 の 121・1477・161・202・397・5004・507・581・607 ほか）の一部、L3-5・L3-7 の 1600・16000 の例。件数は上の 92 に含む。

## 出典

- 各ページの出典の番号は `book/references.md` と `doc/research/sources-book.json` に在り、取得状態は一致する（`tests/test_references_status.py`、`tests/test_deep_dive_shape.py`）。
- 引かれている 124 件の状態: 本文 106、要旨 12、一部 5、未取得 1（[476]）。要旨だけで断定していたのは #8 の 1 か所。ほかは「書誌のみ」と書いてある。
- ホスト（数は引かれている番号の数）: raw.githubusercontent.com 51、doi.org 11、en.wikipedia.org 9、openmodelica.org 9、www.mathworks.com 6、precice.org 5、specification.modelica.org 4、reference.wolfram.com 3、doc.cfd.direct 3、bigladdersoftware.com 3（公式でない）、www.netlib.org 2→3（[474] を足した）、api.github.com 2（[447]・[601]、GitHub の API の応答）、docs.sciml.ai 2、www.3ds.com 2、opensees.github.io 2、fmi-standard.org・catiahelp.azurewebsites.net（[460]、公式でないと L3-2 に書いてある）ほか 1 件ずつ。`Sources.test_hosts_are_known_and_unofficial_copies_are_labelled` が、新しいホストと、公式でないホストの注記を見張る。
- [476] は未取得で、本文で断定していない。

## 12 の要件の対応

入口（`index.md`）の「知りたいこと」の表から、12 の要件は**すべて 1 回**で届く（`Navigation` の試験）。L1-1 から 1 回で届くのは、下の表で ○ か 1 つのページ名が書いてあるものです（要件 3・7・8・12 は 2 回）。L1-8 から 1 回で届くのは L3-1・L3-2・L3-4・L3-8・L3-9・L2-7・L2-8・L1-1。表の「読むページ」をリンクにしたので、L1-8 の表の中の L1-5〜L3-7 にも 1 回で降りられる。

| # | 要件 | 主なページ（節） | 入口から | L1-1 から | L1-8 から | 厚み |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | ODE 型の式と Modelica | L1-2、L2-6 | 1 | ○（L1-2） | 2 | 厚い |
| 2 | 現行ソフトのソルバー（商用含む） | L3-1（OpenModelica）、L3-2（Dymola・Wolfram・Modelon・MapleSim・Simulink）、L3-3、L3-4 | 1 | L3-1 | ○（L3-1・L3-2） | L3-2 が薄い（Dymola） |
| 3 | 推奨されないソルバーと理由 | L2-7、L3-1 | 1 | 2 | ○（L2-7） | 厚い |
| 4 | 特性・アルゴリズム・実装の比較 | L2-8、L2-1〜L2-5 | 1 | L2-1〜L2-5 | ○（L2-8） | 厚い |
| 5 | 剛い・陰的・陽的・n 次 | L1-3、L1-4、L1-5 | 1 | ○ | 表から 1 | 厚い |
| 6 | FMU Co-Simulation に同梱できるもの | L3-5 | 1 | ○（L3-5） | 表から 1 | 厚い |
| 7 | 他の FMU（ME・SE） | L3-6 | 1 | 2 | 表から 1 | 中（SE は文書のみ） |
| 8 | Rumoca | L3-4 | 1 | 2 | ○ | 厚い（v0.10.4 の実行あり） |
| 9 | Runge–Kutta | L2-1 | 1 | ○ | 2 | 厚い |
| 10 | Dormand–Prince | L2-2 | 1 | ○ | 表から 1 | 厚い |
| 11 | 他の CAE のソルバーの役割 | L3-8 | 1 | ○ | ○ | 中（実行なし。公式の文書の読みだけ） |
| 12 | 外部・連成ソフトからの借用 | L3-9、L3-7 | 1 | L3-7・L3-8 経由 | ○（L3-9） | 中（preCICE は文書の読み） |

薄い要件: (2) の Dymola・Simulink・MapleSim は公式の公開文書の読みだけで未実行。(7) の SE は文書のみ。(11) は実行なし。(12) の preCICE は実行なし。

## 欠けている主題の候補（提案のみ。ページは足していない）

優先度の順:

1. 連続拡張・密出力（dense output）。L2-2 が「まだ扱っていない」と書く。出力点の扱い（#3 の cvode・dassl の違い）にも効く。
2. 初期化（整合初期化、初期値の探索）。L1-8 の症状「初期化に失敗する」の受け皿がない。
3. 非線形・線形ソルバーの詳細（Krylov・疎行列・前処理。KLU）。L2-5 は立ち入らないと書く。
4. 実時間・HIL・固定刻みの制約。L1-8 の「実時間」の問いの先が薄い。
5. 離散時間・状態機械・クロックつきモデル（Modelica 3.3 以降の同期の仕組み）とソルバーの関係。
6. Radau IIA・Rosenbrock・IMEX。未実装・未実行で、出典の記述だけ（L2-8）。
7. 並列・GPU・大規模系。
8. 確率微分方程式（SDE）、偏微分方程式の線の方法（method of lines）、遅延微分方程式。
9. 追加のツール: SimulationX、Amesim、Scilab/Xcos、JModelica 系。
10. 感度・随伴（CVODES・IDAS）。最適化の資料と接続する。

## 形

- 地の文 25 ページすべて 4000 字以下（最大 3999。直前は 4268）。
- 図・表・コードブロックの前後の空行の乱れ: 0 件（`Form.test_blank_lines_...`）。
- mermaid: L1-8 の 1 つ。`slides/assets/mermaid.min.js` を使うヘッドレス Chromium で構文と描画が通った（実行した、手元）。`tests/browser_ui.py` に `test_deep_dive_mermaid_syntax` を足した。Playwright は手元の `.venv` に入っておらず、この試験は CI の browser ジョブで初めて回る（手元では未実行）。
- 切れたリンク: 0（`check_docs.py`）。
