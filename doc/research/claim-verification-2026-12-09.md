# 出典に支えられていなかった主張 5 か所の検証（S113、2026-12-09）

S109 が「引いている出典の本文に書かれていない」と見つけた 5 か所を、一次情報（仕様書・原論文に近い文献・公開されている教科書や講義資料・ライブラリのソース）を取得して読み、支えられるかを確かめた。取得はすべて 2026-12-09。要求に利用者・リポジトリの情報は入れていない。403 や転送の出たサイトには 1 回しか当てていない。区分の定義は [source-status-2026-12-03.md](source-status-2026-12-03.md) の 1 節。

## 1 結果の一覧

| # | 章・行（今の位置） | 主張 | 結論 | 付け替え・新しい出典 |
|---|---|---|---|---|
| 1 | `28-controls.md:17` | 1 ステップ MPC は u=0 と 1 の 2 候補の 1 刻み先の室温を予測し、目標に近い方を選ぶ | 支えられた（原理）。室温の 0/1 暖房への当てはめは出典に無く、教材の適用 | [40] → [197] を足し、[40] は一般形に残す |
| 2 | `28-controls.md:28` | 位置形の離散 PID と、限界を外れたとき偏差が戻す向きのときだけ I を更新する条件つき積分 | 一部。和による積分と条件つき積分の考え方は支えられた。符号による条件そのものは、読んだどの出典にも無い | [196] を足し、Åström・Murray 10.5 を併記。条件は「このコードの規則」と書いた |
| 3 | `04-acausal.md:13` | 「式を関係として書き、どの変数を解くかを道具に任せる」書き方が acausal | 一部。acausal の語は仕様 1.1 にあるが定義の文は無い。「手で解かなくてよい」は [51]（入口）にある | [195] を足し、「仕様は定義を載せない」と書いた |
| 4 | `05-numerics.md:145`・`08-basic-models.md:165` | [51] を「式と方程式の定義」の出典とする | 支えられた。8 章の冒頭に定義がある | [51] → [181]（[181] を要旨から本文へ） |
| 5 | `09-fluid-media.md:35` | Colebrook の式 | 式の形は支えられた。定数が 3.7（本章・MSL）と 3.71（[198]）で違う。原論文 [54] は 403 のまま | [198] を足し、[54] に定数の差を書いた |

## 2 取得の一覧

| URL | 結果 | 使い道 |
|---|---|---|
| `https://specification.modelica.org/maint/3.6/` | 200、78 KB | 入口。「No particular variable needs to be solved for manually」。acausal の語は無い |
| `.../maint/3.6/equations.html` | 200、406 KB | 8 章。主張 4 |
| `.../maint/3.6/introduction.html` | 404（URL の推測違い） | 使わず |
| `.../maint/3.6/introduction1.html` | 200、52 KB | 1 章。主張 3 |
| `https://www.cds.caltech.edu/~murray/books/AM08/pdf/am08-pid_28Sep12.pdf` | 200、300 KB | 10 章。主張 2 |
| `https://www.mathworks.com/help/simulink/slref/pidcontroller.html` | 403（423 バイト） | 取得できず。再試行せず |
| `https://courses.grainger.illinois.edu/ECE486/fa2024/.../Lecture10B_IntegratorAntiwindup.pdf` | 302（授業のページへ転送） | 取得できず。使わず |
| `https://kth.se/social/upload/4fd0a7eaf276547ebf000001/lec07.pdf` | 200、438 KB | 読んだが条件つき積分の記述が無く使わず（逆算の anti-windup のみ） |
| `http://cse.lab.imtlucca.it/~bemporad/teaching/ac/pdf/AC2-09-AntiWindup.pdf` | 200、875 KB | 主張 2 |
| `https://idus.us.es/bitstream/handle/11441/80174/IEEETIE_Vazquez_Franquelo_2017_model_postprint.pdf` | 200、1.1 MB | 主張 1 |
| `https://arxiv.org/pdf/2005.07021` | 200、484 KB | 主張 5 |
| `https://raw.githubusercontent.com/modelica/ModelicaStandardLibrary/v4.0.0/Modelica/Fluid/Pipes.mo` | 200、163 KB | 主張 5（定数 3.7） |
| `https://en.wikipedia.org/wiki/Darcy_friction_factor_formulae` | 200、453 KB | 主張 5。一次情報ではない。定数の形の確認だけ |

加えて、候補を探す検索を 2 回（PID の条件つき積分、有限制御集合 MPC）。PDF は `mutool draw -F txt` で文字にした。

## 3 主張ごとの記録

### 3.1 1 ステップ MPC（28 章 17 行）

- 主張: u = 0 と 1 の 2 候補それぞれで 1 刻み先の室温を予測し、目標に近い方を選ぶ [40]。
- 読んだ箇所: Vazquez ほか「Model Predictive Control for Power Converters and Drives: Advances and Trends」（IEEE Trans. Ind. Electron.、査読後原稿、受理 2016-10-04）。
  - II 節: 「MPC defines the control action by minimizing a cost function ... compares the predicted system output with a reference」「only the first element of this sequence is applied」。同じ節に「a basic MPC strategy with a prediction horizon equal to 1」の 4 手順（現在値を測る、モデルで予測する、費用関数を評価する、費用が最小の操作を選ぶ）。
  - 概要の節: 「FCS-MPC takes into account the discrete nature of the power converter」。OSV-MPC は「uses the possible output voltage vectors ... as the control set」「only calculates predictions for this control set, and it reduces the optimal problem to an enumerated search algorithm」。
- 結論: 支えられた。操作の候補が有限個で、候補ごとの予測を参照と比べて最小を選ぶ予測区間 1 の MPC は、確立した形（FCS-MPC）である。ただし出典は電力変換器の総説で、室温の 0/1 暖房の例は無い。章の例は同じ形の当てはめで、教材の適用。最初の文献は取得していないので、章の【未確認】に「最初の文献」と残した。
- 変更: 17 行の末尾を「目標に近い方を選ぶ [40][197]。」にした。章には番号だけ置き、FCS-MPC の説明はここと `book/references.md` に任せる。[40]（Wikipedia）は区分も内容も変えていない。
- 費用が目標との差の 2 乗である点（`extended.mpc` は `(T_next - target)**2` を最小にする）は、Vazquez ほかの「cost function compares the predicted and reference」と同じ形。

### 3.2 位置形の離散 PID と条件つき積分（28 章 28 行）

- 主張: `I_k = I_{k-1} + e_k*dt`。出力が上下の限界を外れているとき、偏差が限界から戻す向きの場合だけ I を更新する [38][39]。
- 読んだ箇所:
  - Åström・Murray, Feedback Systems の 10 章（PDF、文字抽出）。10.4 Integrator Windup: 飽和で積分項が溜まる、逆算（back-calculation）。10.5 の式 (10.16): `I(t_{k+1}) = I(t_k) + k_i h e(t_k) + (h/T_t)(sat(v) - v)`。積分を和で近似する形で、章の位置形（ゲインを外に出す、現在の誤差を使う）と同じ考え方。演習 10.11: 「conditional integration is to update the integral only when the error is sufficiently small」。
  - Bemporad の講義資料（Trento 大学、2010-2011）「Anti-windup #3: Conditional integration」: 「update the integral term I(t) only when yp is within the proportional band」。結論の節に「it may not be immediate to find the conditions to block integration」。
- 結論: 一部。積分を和で近似する形と、積分を条件つきで止める考え方は支えられた。章の条件（限界を外れているとき、偏差が戻す向きなら更新する）は、Åström・Murray（偏差が小さいときだけ）とも Bemporad（比例帯の中だけ）とも違う。章の規則は `src/Python/controls/extended.py` の `PID.step`（出力が範囲内、または上限超えで偏差が負、または下限割れで偏差が正のとき更新）をそのまま写したもので、コードと一致する。MathWorks の文書にある clamping がこの形だと推測したが、403 で取得できず【未確認】。
- 変更: 28 行を「…だけ `I` を更新する（条件つき積分 [38][39][196]）。この条件はこのコードの規則で、出典の形とは違う。」とした。「（条件つき積分）[38][39]」の言い切りを外した。Åström・Murray 10.5 の式 (10.16) の確認は【未確認】の行に 1 句だけ置いた。

### 3.3 acausal の説明（04 章 13 行）

- 主張: 式を関係として書き、どの変数を解くかを道具に任せる書き方が acausal（非因果）モデリング [51]。
- 読んだ箇所:
  - 入口のページ: 「Models in Modelica are mathematically described by differential, algebraic and discrete equations. No particular variable needs to be solved for manually.」
  - 1 章 1.1（`introduction1.html`）: 「Modelica is a language for modeling of cyber-physical systems, supporting acausal connection of components governed by mathematical equations to facilitate modeling from first principles.」
  - 8 章（`equations.html`）に acausal の語は無い。入口にも無い。
- 結論: 一部。仕様は acausal を、定義せずに特徴として使う。「どの変数を解くかを道具に任せる」は入口の [51] にある。2 つをつないだ「だから acausal」は教材の言い方で、仕様の定義ではない。
- 変更: 13 行を「…書き方が非因果（acausal）モデリングです [51]。仕様は特徴に挙げるだけで定義は無い [195]。」とした。「手で解かなくてよい」は [51] のまま。

### 3.4 式と方程式の定義（05 章 145 行、08 章 165 行）

- 主張: [51] を「式と方程式の定義」の出典とする。
- 読んだ箇所: 8 章冒頭（`equations.html`）: 「An equation is part of a class definition. A scalar equation relates scalar variables, i.e., constrains the values that these variables can take simultaneously. When n-1 variables of an equation containing n variables are known, the value of the nth variable can be inferred (solved for). In contrast to an algorithm section, there is no order between the equations in an equation section and they can be solved separately.」8.1 に式の 5 分類（等式、宣言、修飾、束縛、初期）。8.6: 初期化、`fixed` の既定（parameter は true、ほかは false）。
- 結論: 支えられた。定義は入口ではなく 8 章にあり、03 章が引く [181] と同じ文書。
- 変更: 05 章・08 章の `- [51] ...（旧章から。式と方程式の定義。要旨のみ）` を `- [181] ...（2026-12-09。8 章冒頭の式の定義。本文を取得）` に替えた。[181] は要旨から本文へ、引く章に 05・08 を足した。[51] は 05・08 の引き先から外した（01・03・04・06・10 のまま）。
- 副産物: 03 章 72 行は「`fixed` の既定は確かめておらず【未確認】」と書くが、8.6 に既定（parameter は true、ほかは false）がある。03 章は S112 の持ち分なので触っていない。

### 3.5 Colebrook の式（09 章 35 行）

- 主張: `1/sqrt(f) = -2*log10(eps/(3.7*D) + 2.51/(Re*sqrt(f)))`。出典 [54] は 403。
- 読んだ箇所:
  - Praks・Brkić「Review of new flow friction equations」（arXiv 2005.07021、JRC 欧州委員会ほか）。式 (1): `1/√f = -2 log10( (2.51/Re)(1/√f) + ε/3.71 )`、ε は相対粗さ。文献 [1] に Colebrook, J. Inst. Civ. Eng. 11:133–156, 1939（doi:10.1680/ijoti.1939.13150）を挙げ、「based on the experiment by Colebrook and White from 1937」と書く。1 ページ目を画像にして式を目で確かめた。
  - MSL v4.0.0 `Modelica/Fluid/Pipes.mo`: 完全粗面の式は 2185 行目ほか `zeta := (length/diameter)/(2*Math.log10(3.7 /(roughness/diameter)))^2`（QuadraticTurbulent）。Colebrook-White の逆算は 3185 行目 `Re :=-2*sqrt(lambda2)*log10(2.51/sqrt(lambda2) + 0.27*Delta) "Colebrook-White"`（0.27 は 1/3.7 の丸め、Delta は相対粗さ）。
  - Wikipedia「Darcy friction factor formulae」（一次情報ではなく、定数の形の確認だけ）: 3.7 の形を挙げ、「Some sources use a constant of 3.71」と注記。
- 結論: 式の形（2.51、Re、相対粗さ、f の暗黙の式）は支えられた。定数は 3.7（章、MSL の完全粗面、Wikipedia の主形）と 3.71（[198]）で違い、差は ε/D の項で 0.3 %。Colebrook 1939 の原論文の定数は取得できず【未確認】。章の数値（14.6223 kg/s など）は 3.7 の式で計算したので変えていない。
- 変更: 09 章の 35 行に [198] を足し、[54] の行に「403 で未取得【未確認】。定数は [198] で 3.71、本章で 3.7」。[56] の行に「完全粗面の式は 3.7」。

## 4 区分の変化

| 番号 | 前 → 後 | 備考 |
|---|---|---|
| [181] | 要旨 → 本文 | 8 章を全文取得。03・05・08 章が引く |
| [195] | （新） 本文 | 04 章 |
| [196] | （新） 本文 | 28 章 |
| [197] | （新） 本文 | 28 章。図は見ていない |
| [198] | （新） 本文 | 09 章。式は画像で確認 |
| [51] | 要旨のまま | 05・08 章の引きを外した。再取得なし |
| [54] | 未取得のまま | 再取得せず（S109 でも 403） |
| Åström・Murray の PDF | 一部のまま | 10.5 の式と演習 10.11 を追加で確認 |

件数（`book/references.md`）: 本文 92 → 97、要旨 86 → 85、全体 193 → 197、主軸の章が引く分は本文 17 → 21、全体 23 → 27。

## 5 食い違いが残るもの

- 28 章の条件（偏差が戻す向き）は、出典の形ではなくコードの規則。出典の形にそろえるとコード・数値・図が変わるので、そろえていない。
- 09 章の定数 3.7 と [198] の 3.71。
- 図解（`book/figures/explainers/`）と marimo ノートは、これらの主張・出典番号を写していない（`[51]`・`[38]`〜`[40]`・`[54]` の番号つき引用が 0 件）ので、作り直しは要らなかった。

## 6 追補（S115）: 仕様 3.6 の本文で解ける【未確認】

S113 が取得した 8 章（[181]）と、新しく取得した 18 章・5 章のページで、02〜07 章と演習 02〜07 に残る【未確認】のうち、仕様の本文に答えがあるものを解いた。取得は 2026-12-09、`curl` で配布元の HTML を保存して読んだ（要約を経由していない）。要求に利用者・リポジトリの情報は入れていない。取得したのは equations・annotations・scoping-name-lookup-and-flattening・class-predefined-types-and-declarations の 4 ページで、すべて 200、1 ページ 1 回。最後の 4 章のページは、`fixed` の既定が 8.6 にあったので引いていない。

| 章 | 以前の【未確認】 | 仕様の文言（短く） | 出典 |
|---|---|---|---|
| 03 | `fixed` の既定 | 8.6 Initialization, initial equation, and initial algorithm: 「For parameters, fixed defaults to true. For other variables, fixed defaults to false.」。続けて「Constants shall be determined by declaration equations, and fixed = false is not allowed.」 | [181] |
| 03 | 注釈の節 | 18 章冒頭「Annotations are intended for storing extra information about a model, such as graphics, documentation or versioning」。18.4「The experiment annotation defines the default start time (StartTime) in [s], the default stop time (StopTime) in [s] …」。18.8.2「uses ( IDENT ( version = VERSION-NUMBER … ) ) Defines that classes within this top-level class uses version VERSION-NUMBER of classes within the top-level class IDENT」 | [307]（新） |
| 06 | `inner`・`outer` | 5.4 Inner Declarations - Instance Hierarchy Name Lookup: 「An element declared with the prefix outer references an element instance with the same name but using the prefix inner which is nearest in the enclosing instance hierarchy of the outer element declaration.」 | [308]（新） |

解かなかったもの（仕様に答えが無い、またはツールや環境の事情）:

| 場所 | 【未確認】の内容 | 理由 |
|---|---|---|
| 02 章 | Windows・macOS で動くか | 環境の事情。仕様の範囲外 |
| 04 章 | OpenModelica の 23 と 12 の式が表の式と 1 本ずつ対応するか。階層をまたぐ接続の符号の実例 | 前者はツールの出力。後者は仕様の規則（9 章）ではなく MSL の実例を求めている |
| 05 章 | CI の RC の 2.72e-6 V を得た積分法・許容誤差、1.27.2 の既定の積分法 | CI の記録とツールの挙動 |
| 07 章 | 実行しなかった `Examples` の中身、4.0.0 を読み込んだときのふるまい | MSL のソースとツールの挙動 |
| 演習 03 の問 4 | 初期条件が 1 つ足りないときツールがどう扱うか | 8.6 は「ツールは、診断つきで fixed でない `start` を fixed とみなしてよい（may）」と任せる書き方（許可であって要求ではない）。実際の OpenModelica の扱いはツールの挙動 |

03 章の字数は 3999 → 3998、06 章は 3498 → 3495（上限は 03 が 4000、06 が 3500。どちらも超えない）。図解は 06 章の `ch06-package-design.src.html` の「結果の区分」の表が同じ【未確認】を写していたので、同じ結論にそろえて作り直した。用語集の `fixed` の項（【未確認】）も直した。件数（`book/references.md`）: 本文 97 → 99、全体 197 → 199、主軸の章が引く分は変わらない。
