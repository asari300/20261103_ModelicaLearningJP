# 本文の直しが演習に写っているかの監査（S212）

2026-12-23・24 の本文の直し（章 160 件と、掘り下げ資料の直しの監査で入った約 30 件。`git diff b59bf9b 4497c1d -- book/chapters book/deep-dive`）が、演習の問い・ヒント・解答・評価基準に写っているかを見た。日付は 2026-12-25。手元の Python は 3.14.7（標準ライブラリだけ）。omc は動かしていない（手元の omc は 1.28.0-dev.beta.2、教材と CI は 1.27.2）。試験は `tests/test_fix_propagation_exercises.py`（core、SKIP 0、約 0.01 秒）。

見た型は 4 つ。(a) 直す前の言い方（誤りだった理由・条件の無い一般化・古い数・古い版の書き方）が、言い換えも含めて残っている。(b) 問いの前提が、直した本文と食い違う。(c) 解答の「理由」が、本文の今の理由と合わない（数は既存の試験が守るが、理由は守られていない）。(d) 節・表への参照が違う内容を指す。すでに直された問い（13 章の IBPSA、15 章の VCLib、28 章の (b)、33 章の 100.67、ソルバー L1-1-2(c)・L1-6-2・L1-6-3(c)・L1-10-2、L2-2-3(b)・L2-4-2・L2-9-3・L2-12-1、L3-10-1、最適化 L1-4・L2-6-3・L3-9 など）は数えていない。

## 1. 結果

| 区分 | 件数 |
| --- | --- |
| 読んだ演習のファイル | 42（`book/exercises/` 36、`book/deep-dive/{solvers,optimization}/exercises/l1〜l3.md` 6）。問い 5〜9 問ずつの章 36 本と、ソルバー 91 問・最適化 102 問 |
| 写し漏れ（再現した） | 13 |
| 直した | 13 |
| 直さず残した | 0 |
| 再現できなかった（§4。直していない） | 9 |
| 本文側が怪しいもの（直していない。§5） | 2 |

13 件の内訳は、型 (a) が 9（E2、E3、S1、S3、S4、S5、O1、O2、O3）、(c) が 2（E4、E5）、(b) が 1（E1）、(d) が 1（S2）。すべて、試験が先に落ちることを確かめてから直した（§6）。

## 2. 演習ごとの読んだ数・写し・直した数

「見出し数」は `## 問題` の見出しの数（`28` には発展の問いも別にある）。写しは、このファイルで再現した数。

| ファイル | 見出し数 | 写し | 直した |
| --- | --- | --- | --- |
| `book/exercises/01.md` | 5 | 0 | 0 |
| `book/exercises/02.md` | 5 | 0 | 0 |
| `book/exercises/03.md` | 5 | 0 | 0 |
| `book/exercises/04.md` | 4 | 0 | 0 |
| `book/exercises/05.md` | 6 | 0 | 0 |
| `book/exercises/06.md` | 5 | 0 | 0 |
| `book/exercises/07.md` | 6 | 0 | 0 |
| `book/exercises/08.md` | 6 | 0 | 0 |
| `book/exercises/09.md` | 5 | 0 | 0 |
| `book/exercises/10.md` | 5 | 0 | 0 |
| `book/exercises/11-buildings.md` | 7 | 0 | 0 |
| `book/exercises/12-ibpsa.md` | 6 | 0 | 0 |
| `book/exercises/13-aixlib.md` | 6 | 1 | 1 |
| `book/exercises/14-clara.md` | 5 | 0 | 0 |
| `book/exercises/15-vclib.md` | 5 | 0 | 0 |
| `book/exercises/16-library-comparison.md` | 6 | 0 | 0 |
| `book/exercises/17-other-domains.md` | 5 | 0 | 0 |
| `book/exercises/18-fossee.md` | 6 | 0 | 0 |
| `book/exercises/19-ide-history.md` | 5 | 0 | 0 |
| `book/exercises/20-fmi.md` | 6 | 0 | 0 |
| `book/exercises/21-fmu-export.md` | 6 | 0 | 0 |
| `book/exercises/22-python-fmu.md` | 7 | 0 | 0 |
| `book/exercises/23-rust.md` | 5 | 0 | 0 |
| `book/exercises/24-ssp.md` | 5 | 0 | 0 |
| `book/exercises/25-cosimulation.md` | 6 | 1 | 1 |
| `book/exercises/26-openfoam.md` | 5 | 1 | 1 |
| `book/exercises/27-rumoca.md` | 5 | 0 | 0 |
| `book/exercises/28-controls.md` | 5 | 1 | 1 |
| `book/exercises/29-modbus.md` | 6 | 0 | 0 |
| `book/exercises/30-bacnet.md` | 6 | 0 | 0 |
| `book/exercises/31-knx.md` | 7 | 0 | 0 |
| `book/exercises/32-integration.md` | 6 | 0 | 0 |
| `book/exercises/33-validation.md` | 5 | 0 | 0 |
| `book/exercises/34-ip-cases.md` | 5 | 0 | 0 |
| `book/exercises/35-fmu-distribution.md` | 5 | 0 | 0 |
| `book/exercises/36-integrated-hvac.md` | 9 | 1 | 1 |
| `book/deep-dive/solvers/exercises/l1.md`（31 問） | - | 3 | 3 |
| `book/deep-dive/solvers/exercises/l2.md`（29 問） | - | 0 | 0 |
| `book/deep-dive/solvers/exercises/l3.md`（31 問） | - | 2 | 2 |
| `book/deep-dive/optimization/exercises/l1.md`（39 問） | - | 1 | 1 |
| `book/deep-dive/optimization/exercises/l2.md`（31 問） | - | 1 | 1 |
| `book/deep-dive/optimization/exercises/l3.md`（32 問） | - | 1 | 1 |

比べた本文は、`git diff b59bf9b 4497c1d` の変更行を、章ごとと掘り下げ資料のページごとに語単位の差にして読んだもの（演習が扱うページはすべて）。

## 3. 写し漏れ 13 件（再現して直した）

E は章の演習、S はソルバーの演習、O は最適化の演習。「写し元」は、その演習が写している本文の直し。再現は、`4497c1d` の演習に対して `tests/test_fix_propagation_exercises.py` の直す前の言い方が見つかり、本文の今の条件の語が無いこと（`git show 4497c1d:<path>` で確かめた）。

| # | 場所 | 前 → 後 | 写し元（本文の直し） |
| --- | --- | --- | --- |
| E1 | `book/exercises/13-aixlib.md:19`・`:42`・`:46` | 壁の蓄熱だけで「時定数は最大 3 つ」 → 空気の容量を足すと状態 4・時定数は最大 4（問いも「空気の容量を足すと時定数は最大いくつになるか」に） | 13 章 `book/chapters/13-aixlib.md:50`（S200 の直し。図解だけが直り、演習は残っていた。型 (b)） |
| E2 | `book/exercises/25-cosimulation.md:15`・`:46`・`:56` | 部分が陽 Euler を 1 回だけ使う → Jacobi 型で（限界 `2/lam` は Jacobi 型だけ） | 25 章 `book/chapters/25-cosimulation.md:31`・`:113`（S199。型 (a)） |
| E3 | `book/exercises/26-openfoam.md:37` | 累積のずれは 9.7e-6（相対） → 累積のずれは 9.7e-6（相対の最大） | 26 章 `book/chapters/26-openfoam.md:76`（累積ずれは最大 9.7e-6）。答の「記録の最大 132 J」とは合っていた。型 (a)。既存の試験 `tests/test_chapter_bodies_c.py:305` が「累積のずれは 9.7e-6」を要求するので、その文を残したまま「の最大」を足した |
| E4 | `book/exercises/28-controls.md:61` | 半幅は 0.015 K と 0.090 K → 実効の半幅の上限は 0.015 K と 0.090 K。外気 5 °C の実測は上限の半分 | 28 章 `book/chapters/28-controls.md:88`（S199・S200。実測は 0.0075 K と 0.045 K。型 (c)）。新しい数は足していない |
| E5 | `book/exercises/36-integrated-hvac.md:72` | 終点が 0.098 K 低いのは「出力が 99.02 W で上限に達していないため」（症状） → 出力が止まるのは条件つき積分が、足すと上限を超える刻みで積分を止めるから（評価基準も） | 36 章 `book/chapters/36-integrated-hvac.md:103`（型 (c)） |
| S1 | `book/deep-dive/solvers/exercises/l1.md:265`（答 L1-9-1(c)） | 食い違わなければ警告のうえで実行できる → （開発版の omc で確認。教材が使う版は未確認）を足した | `book/deep-dive/solvers/l1-9-initialization.md:106`（1.28.0-dev で確認、1.27.2 は未確認。型 (a)）。版の数字は答に書くと `test_solver_exercises` の数の検査に落ちるので、「開発版」「教材が使う版」と書いた |
| S2 | `book/deep-dive/solvers/exercises/l1.md:189`（答 L1-2-2） | 「本文はこの例の index を決めていないので、ここで定義から数えた」 → L1-2 の本文は書かず、L2-6 が同じ例を index 2 と書くので、定義から数えた結果と合う | `book/deep-dive/solvers/l2-6-dae-math.md:17`（並列コンデンサは index 2。型 (d)） |
| S3 | `book/deep-dive/solvers/exercises/l1.md:297`（答 L1-11-3） | 傾きは 0.5 に近く、0.5 次 → 雑音が状態に比例する（乗法雑音）この例では 0.5 次。加法雑音なら 1 次 | `book/deep-dive/solvers/l1-11-beyond-ode.md:90`（強収束 0.5 次は雑音が状態に比例する例の話。型 (a)） |
| S4 | `book/deep-dive/solvers/exercises/l3.md:350`（答 L3-6-2(c)） | CVode は `relative_tolerance`（条件なし） → （記録は指定なしと 1e-08 の 2 点だけ） | `book/deep-dive/solvers/l3-6-other-fmu-types.md:67`（「許容誤差を 1e-8 にすると誤差が下がりました（2 点だけ）」。型 (a)） |
| S5 | `book/deep-dive/solvers/exercises/l3.md:394`（答 L3-10-3(d)） | 1 演算は 11.84 マイクロ秒以下 → ヤコビアンの成分の計算は演算に数えていないので、実際の上限はこれより低い | `book/deep-dive/solvers/l3-10-fixed-realtime.md:34`（「ヤコビアンの成分の計算は数えず」。型 (a)） |
| O1 | `book/deep-dive/optimization/exercises/l1.md:437`（答 L1-5-1(c)） | 300 反復では、ほとんど動かない → 300 反復では収束せず、`G` は解と逆向きに動くだけ | `book/deep-dive/optimization/l1-5-gradient-methods.md:53`（「解と逆向きに動いただけで」。落とした文は「動かない」。型 (a)） |
| O2 | `book/deep-dive/optimization/exercises/l2.md:187`（答 L2-3-2(c)） | 連続の随伴は 1 乗のずれが残り、食い違う → 本文の形（漸化式に右端 `T_{k+1}`、勾配に左端 `λ_k`）ではずれが残り、食い違いうる。漸化式に `T_k`、勾配に `λ_{k+1}` を使うと離散と同じ式で差は 0。線探索との整合は【未確認】 | `book/deep-dive/optimization/l2-3-adjoint.md:80`・`:101`（「ずれる」→「ずれうる」。型 (a)） |
| O3 | `book/deep-dive/optimization/exercises/l3.md:292`（答 L3-2-2(a)） | 書き出した FMU にヤコビアンが無いことが原因として読める → 方向微分の関数が未実装だったことまでで、ヤコビアンが無いことが原因とは言えない | `book/deep-dive/optimization/l3-2-fmi-flags.md:89`（「にヤコビアンが無く」→「の方向微分の関数は未実装で」。型 (a)） |

## 4. 再現できなかったもの（直していない）

演習を本文の直しに当てて、写しとは言えなかったもの。

1. `book/exercises/10.md` のヒントの「帯の上下端と…距離を比べる」と、10 章の「帯の中心から等距離」。直した文の写しではなく、元から別の言い方。
2. `book/exercises/33-validation.md` の発展「窓の合計の最小は 1500 s で 10.2 %」。「この雑音では」を足す余地はあるが、条件の無い一般化ではない（雑音は問いに書いてある）。
3. 最適化 L2-7-1(c)・L2-7-2(c)。本文は、8 区間でも `λT` が 80・120・160 では悪化すると足した。答は `λT` = 40・5・10 と、8 区間の場合に限って書いてあり、条件の無い一般化ではない。
4. 最適化 L2-12-1(c)。本文の「細かくするほど下がる」は、切れ目が入れ子の組だけと直した。答の「ブロックを増やすと差は縮む」は 12 と 24 の 2 点の割合の計算で、12 と 24 は入れ子の組である。
5. 最適化 L1-13-1・L1-13-2。本文は「`d < 1.5` にあたる `r1` の境界は 0.21 で、37 点では `d` は `2(1 − r1)` より約 0.07 小さい」と足した。問い L1-13-1 は `d` を「およそ `2(1 − r1)`」と書いて与えており、答はその前提に従う。L1-13-2 の答は 30 個の種の割合を `r1` と `d` で別々に挙げるだけで、2 つを比べていない。
6. ソルバー L1-8-2。本文が `gbode` に「（既定の `esdirk4`）」を足したのは、1.28.0-dev の別の 5 モデルの比較。問いは 1.27.2 の 3 モデルの表だけを扱う。
7. 最適化 L3-3-3。本文は 1.28.0-dev.beta.2 で `g` の感度の値がすべて 0 と足したが、1.27.2 は【未確認】。答は「感度が付いた」「受け付けた」と書くだけで、値には触れていない。
8. 最適化 L1-14。本文の「24 時間先読みの MPC は 1130、動的計画法は 1090」は、強化学習との比較の話。演習は多忠実度の個数と順位だけを扱う。
9. 最適化 L1-5-1・L1-5-3 の「停止基準は勾配の精度より厳しくしない」と L2-5-3 の「0.234 は無限次元の極限」。本文の直しで消えた文だが、同じ内容が別の行に残っている（`doc/audit/2026-12-24-optimization-l2-bodies.md:92`、`doc/audit/2026-12-24-deep-dive-l1-fix-audit.md:118`）ので、答は本文と食い違っていない。

## 5. 本文側が怪しいと見たもの（直していない）

- `book/deep-dive/optimization/l2-11-uncertain-opt.md:67`: 同じ段落で「`N = 5` の範囲の端の上限 4.5 kW では…基準を守る率が 43 % でした」と測った値を書き、そのあと「基準を守る率や最悪の費用は…同じようには平らになりません（この表では測っていません）」と書く。後ろの括弧が何を指すのか（最悪の費用だけか、守る率も含むか）が読み取れない。演習の答 L2-11-2(c) は「本文は測っていないと書く」と写している。持ち主の判断で、本文の括弧を「最悪の費用は」に絞るか、答を直す。
- `book/deep-dive/optimization/l1-13-validate-fit.md:29`: 「`r1` が 54 %、`d` が 85 %」の差の理由を、境界の違いと足した。演習の問い L1-13-1 は `d ≈ 2(1 − r1)` を与えるので、答の `d = 1.32`（`r1 = 0.34`）は近似のまま。本文の「約 0.07 小さい」を使うと 1.25 前後になる。問いの前提は変えていない（問いは「およそ」と書く）。

## 6. 試験

`tests/test_fix_propagation_exercises.py` は、13 件それぞれに「直す前の言い方が無いこと」と「本文の今の条件を表す言い方があること」を、演習の文字列で見る。`tests/validation_groups.json` の core に登録した。標準ライブラリだけ、通信なし、約 0.01 秒、SKIP 0。

直す前に実行した結果は `FAILED (failures=33)`（`FAIL:` のサブテスト 33 行、うち「直す前の言い方がまだある」が 14 行）。直した後は `OK`。`git show 4497c1d:<path>` に当てると、13 件のすべてで直す前の言い方が見つかり、新しい言い方は見つからない。

既存の演習の試験への影響: 26 章の演習は、`tests/test_chapter_bodies_c.py:305` が「累積のずれは 9.7e-6」を要求するので、この文を残して「（相対の最大）」を足した。ソルバー L1-9-1 は、答に「1.28」「1.27」の数字を書くと `tests/test_solver_exercises.py` の数の検査（`NUM` と `matches`）に落ちたので、数字なしの言い方にした。検査は弱めていない。

## 7. 再現手順

```bash
cd tests
../.venv/bin/python -m unittest test_fix_propagation_exercises test_chapter_exercises_a test_chapter_exercises_b test_chapter_exercises_c test_solver_exercises test_solver_exercises_l3 test_optimization_exercises test_book_shape test_deep_dive_shape
```

直した後で 61 件 OK（約 27 秒）。直す前の確認は、`git show 4497c1d:<演習のパス>` に、試験の `CASES` の「無いこと」「あること」を当てる。
