# S160 `optimization-deep-dive-missing-b`

| | |
| --- | --- |
| 日付 | 2026-12-17 |
| ブランチ | `feature/s160-optimization-deep-dive-missing-b` |
| worktree | `.git-worktree/s160-optimization-deep-dive-missing-b` |
| Phase | 最適化の教材（掘り下げ） |
| セッション文書 | `doc/sessions/S160-optimization-deep-dive-missing-b/` |
| セッション記録 | 親がコミットする（`log/sessions/`） |

## 依頼

S149 の監査（`doc/audit/2026-12-17-optimization-deep-dive.md`）が挙げた欠けている主題 12 件のうち、S157 が書かなかった残り 6 件（混合整数、状態推定、多忠実度と強化学習との関係、事象・不連続の数値雑音と階層モデルの感度、商用ツールの追加、自動微分・FMI 3.0 随伴微分と `tunable`）を、既存ページと同じ形のページにする。出典の番号は [832]〜[859] だけ。L3-15 は並行の S163 が使うので使わない。

## 決めたこと

- ページの段と番号は L2-12（混合整数）、L2-13（状態推定）、L1-14（多忠実度と強化学習）、L1-15（イベントと階層の感度）、L3-10（商用の補遺）、L3-11（自動微分と FMI 3.0）。ファイル名は短くした。
- 状態推定と多忠実度・強化学習は外観だけにして、「まだ扱っていません」に残りを書いた。強化学習の実験は表の Q 学習を 1 つだけ。
- 乱数は `random.Random(種).random()` だけ（種は 160000 から）。種ごとの幅（30 通りか 10 通りの中央値と範囲）を表にし、「1 回の結果を一般の結論にしない」と各ページに書いた。費用はステップ数と評価回数で数え、秒を CSV に入れない。
- OpenModelica の実行は 1 本のスクリプト（`refresh_optimization_extra_b.py`）にまとめ、結果を `omc_*.csv` と `provenance.json` に置いた。図のモジュールはそれをコピーするだけで、omc を呼ばない。試験は値の性質だけ見る。
- 多忠実度の 2 段の探索が得にならなかった結果は、そのまま書いた（このモデル 1 つの結果と注記）。
- FMI 3.0 の随伴微分・`tunable` の FMU の実行は、していない。Reference FMUs の配布物を FMPy で動かすことを自動モードが許可しなかったので、回避せず、ソースと XML を読むだけにして「未実行」と書いた。
- SimulationX の公式ページは 403（別のドメインへ移ってから拒否された）。User-Agent などで回避せず、番号を振らず「未取得」と書いた。公式でない再掲（大学・販売店）は使っていない。
- 出典は [832]〜[856] の 25 件（本文 7、一部 5、要旨 13）。[857]〜[859] は使わなかった。[500]・[572]・[660]・[661] は既存の番号を再び引いた。
- コミット末尾の Co-Authored-By は、システムの指示（Claude Sonnet 5.5）に従った。

## やったこと

- 新規: `book/deep-dive/optimization/{l2-12-mixed-integer,l2-13-state-estimation,l1-14-multifidelity-rl,l1-15-noise-events,l3-10-commercial-more,l3-11-ad-fmi3}.md`、`src/Python/optimization/{mixedint,estimate,multifid,eventnoise,autodiff}.py`、`src/Python/figures/fig_optimization_extra_b.py`、`src/Modelica/optimization-experiments/{ExtraExperiments.mo,refresh_optimization_extra_b.py}`、`data/optimization-extra-b/`（CSV 21 本、`provenance.json`、`claims.json`、`README.md`）、`tests/test_optimization_extra_b.py`、`doc/sessions/S160-optimization-deep-dive-missing-b/`、`doc/yomiyasu/2026-12-17-S160-optimization-extra-b.md`、この作業記録。
- 変更: `book/deep-dive/optimization/index.md`（問いの表・動詞の地図・網羅の表・L1/L2/L3 の表・データの節）、`l1-9-multistep-mpc.md`・`l2-3-adjoint.md`・`l3-2-fmi-flags.md`・`l3-7-commercial.md`（「もっと深く」に 1 行）、`book/references.md`・`doc/research/sources-book.json`（[832]〜[856]、件数の表）、`book/glossary.md`（6 語）、`tests/test_deep_dive_shape.py`・`tests/test_optimization_audit.py`（40 ページ、許可するホスト 7 件）、`tests/validation_groups.json`（core に 1 本）、`doc/sessions/README.md`、`doc/plan/rebuild.md`、`doc/yomiyasu/README.md`。
- 触っていない: `book/chapters/`、`catalog/`、`.github/`、`.claude/`、`CLAUDE.md`、`book/deep-dive/solvers/`、`book/appendix/`、`src/marimo/`、`site/`、requirements、`mise.toml`、`log/sessions/`、S163 の持ち分（`l3-6-py-libs.md`・`l3-15-libs-run.md`・`data/optimization-libs-run/`）。

## 主な数字

| ページ | 字数 | 実験と主な数字（実行した。標準ライブラリの Python、omc は手元） | 出典 |
| --- | --- | --- | --- |
| L2-12 | 2595 | 12 ブロックで節点 41（全探索 4,096）、緩和の下限 14.33、整数の最適 23.69、0.5 の丸めは 208.8、最良のしきい値でも 33.9。24 ブロックで節点 729（16,777,216 点）。分岐の規則で 31〜41。断熱 `R = 2` は 1 節点、`R = 4` は 141 | [845]〜[847] 要旨 3 |
| L2-13 | 2763 | 30 通りの種。`sd_d = 75` で温度の誤差 0.091 K（測定そのもの 0.115 K）、`sd_d = 0.001` は 0.397 K。MHE（到着コストつき）とカルマンフィルタの最大差 2e-10。EKF の `G` は 3 つの出発点で 99.98〜100.42、報告された標準偏差 0.0073 に対し実際 0.0039 | [848]〜[850] 要旨 3 |
| L1-14 | 2922 | 30 組。0.5 時間刻みの順位相関 0.95、上位 10 の損失 2.4（最悪 25.6、最良が入った組 10/30）。2 段の探索は 19,560 ステップで細かいモデルだけの 13,104 より多い（損益分岐の費用比 18.8）。Q 学習は 1 万日で 1090 で動的計画法と同じ、MPC は 1215、モデルの `R = 1.5` を取り違えると 4176 | [851]〜[854] 要旨 4 |
| L1-15 | 3514 | 401 点の走査。刻みの終わりで判定は勾配 0 が 90 %、段差 40、降下 10/11 が止まる。時刻を求める方法は段差 1（19.72 で 14 回から 12 回）、降下は 20.005 か 20.068 の局所最小。自動微分は時刻を求める方法で差分と一致、刻みの終わりでは 0。omc: 部品の中の `wall.G` は感度の変数なし、イベントの後は IDA と差分が合わない（`G` 3024 s で符号も違う、`Tlow` は IDA 0 に対し差分 30.2） | [855]・[856] 要旨 2、[500] 本文 |
| L3-10 | 2906 | 実験なし。表 8 行（Amesim 2、MapleSim 2、Maple 1、Dymola 3）。SimulationX は 403 で未取得 | [832]〜[838] 本文 7 |
| L3-11 | 3924 | 二重数の勾配と随伴法の最大相対差 7e-16（N = 8）・1e-15（N = 96）。中心差分は `h = 1e-1` で 3.2e-14、`h = 1e-13` で 8.7e-2。omc 1.27.2 は 6 通りの書き方すべて `variability="fixed"`、`buildModelFMU(version="3.0")` は拒否。FMU は実行していない | [572]・[843] 要旨、[660]・[661] 本文（既存）、[839]〜[842]・[844] 一部 5 |

## 検証

実行した（手元）と未実行を分ける。

- 新しい試験 `tests/test_optimization_extra_b.py`: 28 件 OK（約 0.4 秒）。`test_deep_dive_shape`・`test_optimization_audit`・`test_references_status`・`test_optimization_tools_tables` と合わせて 83 件 OK（merge 前）。
- `scripts/build_figures.py --check`: 44 モジュール、470 ファイル、差分 0、誤り 0（main 取り込み後。`fig_optimization_extra_b` の CLAIMS が 6 ページに入っている）。
- ページの字数（`prose_chars`）: 上の表のとおり 2595〜3924。すべて 2500〜4000。既存の変更ページは L1-9 3843、L2-3 3830、L3-2 3811、L3-7 2743（すべて 4000 以下）。
- `scripts/validate_all.py`（core、実行した）: main（S163 を含む 038b5b7）を取り込んだ後の全件で PASS=946 FAIL=0 SKIP=0 EXPECTED_FAIL=0（ログは自分だけの名前のファイルに出力）。ページ数の期待値は 40（S163 の L3-15 を含む）。
- `check_docs.py`: 文書 644 件、相対リンク 1685 件、切れ 0 件。S160 のスライドは OK。
- `scripts/validate_repository.py`: 0 件。`scripts/build_slides.py`: 36 章 489 枚（`slides/` の差分なし）。
- `mise run site:check`: 15 件 OK。
- ステージした差分の漏洩検査: 下の「漏洩検査」を参照。作者のメールは noreply だけ（`git log main..HEAD --format=%ae`）。
- main の取り込み: `git merge main` の衝突は `book/deep-dive/optimization/index.md` の 3 か所（動詞の地図の 1 行、L3 の表、データの節）で、両方残して解決した。references の件数の表は、main の 319/32/189/2/4（合計 546）に 本文 +7・一部 +5・要旨 +13 を足して 326/37/202/2/4（合計 571、番号つき 569）にした。欠番の行は、[820]〜[859] を S157 が [820]〜[831]、S160 が [832]〜[856] を使ったと書き直した。
- omc の実行（手元、omc 1.27.2）: `refresh_optimization_extra_b.py` を 1 回実行（約 13 秒）。`omc_*.csv` 4 本と `provenance.json` を書いた。図のモジュールと試験は omc を呼ばない。
- 未実行: FMI 3.0 の FMU の実行（随伴微分・`tunable`。自動モードの許可が下りなかった）、商用ツールの実行、SimulationX のページ（403）、CI。
- manifest: 最後のコミットで `scripts/handoff.py build --base "$(git rev-parse HEAD)"` → `verify`。

## 残したこと

- 出典 [857]〜[859] は使っていない。
- FMI 3.0 の随伴微分・`tunable` の FMU の実行、商用ツールの実行は未実行。SimulationX は 403 で未取得。
- omc の実行（`refresh_optimization_extra_b.py`）は手元だけで、CI には入れていない。
- 所有者の判断を待つ事項は解説書の「次回」に 1 件 1 行で書いた。
- CI（GitHub Actions）の結果: S160 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
