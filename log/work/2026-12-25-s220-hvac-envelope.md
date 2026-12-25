# S220 `hvac-envelope`

| | |
| --- | --- |
| 日付 | 2026-12-25 |
| ブランチ | `feature/s220-hvac-envelope` |
| worktree | `.git-worktree/s220-hvac-envelope` |
| Phase | 本編の掘り下げ資料（熱流体・設備の物理の第 2 バッチ (d) envelope） |
| セッション文書 | `doc/sessions/S220-hvac-envelope/` |
| セッション記録 | 親が `log/sessions/` にコピーする |

## 依頼

親のブリーフの持ち分 (d) envelope の 3 ページ L1-6（壁体の熱貫流）・L2-12（多層壁の 1 次元差分と RC への分割）・L2-13（対流・放射の熱伝達）を、実験・図・試験・出典・用語集つきで書く。出典の番号は [979]〜[990]。マージと push は親。途中で使用量の上限で止まり、親から「止まった場所から続ける」連絡を受けた（未コミットだった実験と図のモジュールを見直してコミットし、以後は区切りごとにコミットした）。

## 決めたこと

- 材料は Buildings 12.1.2 の `Data/Solids.mo` の値。石膏ボードは題文字列が k=0.58 だが値は 0.16 で、コードの値を使った。表面の抵抗 0.04・0.13 は [981] の計算例の値で、規格の表の値ではない。
- 陽解法の `Fo ≤ 1/2` は、表面に熱伝達があると成り立たない（Bi = 2 で限界 0.309、Fo = 0.4 は 1.17e+60 に発散）。限界は `2 / λ_max(L)` を冪乗法で測った。
- RC の収束は周期で変わる。24 h は 2 次（m = 8 から）、1 h は誤差の符号が変わり、次数 1.9 以上は m = 32 から。厳密解は層ごとの複素数の 2×2 行列（自分の導出）で、台形則の時間刻みとの相対差は 1.9e-4 以下。
- 断熱の位置で、同じ `U` でも周期応答が違う（24 h の減衰率が内断熱 0.5327、外断熱 0.2152。遅れの大小は 1 h で逆）。理由の切り分けはしていない。
- 放射の線形化は恒等式 `1 + (ΔT/(T_s + T_r))²` で示した。低放射のガラス（ε = 0.1 は仮定）は `U` を 42 % 下げるが、室内側の表面温度は 5.356 ℃ から 3.019 ℃ に下がる。
- Buildings の対流の式の原典（Sparrow ら）は読んでいないので【未確認】。熱橋・応答係数・Nusselt の相関式は扱わない。coverage の P16・P17 は「有」にせず、「計画」の列に未執筆のページ（P16 に L3-12、P17 に L2-18）を足した。
- omc は使っていない（ページにも書いた）。Python と omc の比較は該当しない。

## やったこと

- 実験 `src/Python/hvac/envelope.py`（標準ライブラリのみ）、図と記録 `src/Python/figures/fig_hvac_envelope.py` → `data/hvac-envelope/`（CSV 11、SVG 5、README）。
- ページ 3 本（`book/deep-dive/hvac/l1-6-wall-heat-transmission.md`・`l2-12-wall-finite-difference.md`・`l2-13-convection-radiation.md`）、確かめる問い 9 問（`exercises/envelope.md`）、入口の自分の行と問いの表、出典 [979]〜[990]（`book/references.md`・`doc/research/sources-book.json`）、用語集 7 項、計画 `doc/plan/hvac-deep-dive.csv` の持ち分、coverage の計画の列、試験 `tests/test_hvac_envelope.py`（`validation_groups.json` の core に登録）、`tests/test_deep_dive_shape.py` の持ち分の期待値に envelope を追加。
- セッション文書、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`doc/yomiyasu/README.md` に各 1 行、yomiyasu の記録。

## 検証

- 自分の試験 `tests/test_hvac_envelope.py`: 27 件 OK（約 0.6 秒）。`test_deep_dive_shape` 16 件・`test_curriculum_gaps`・`test_entry_docs_counts`・`test_references_status` を含む 74 件 OK。
- 地の文の字数（`prose_chars`）: L1-6 3464、L2-12 3957、L2-13 3981（目安 2500〜4000）。
- 数字の主張: `CLAIMS` を `build_figures.missing_claims` で確かめる試験が通る。`build_figures.py --check`: 50 モジュール・554 ファイル・差 0・エラー 0。
- 物理の突き合わせ（標準ライブラリの Python）: [981] の例で総抵抗 1.638・`U` 0.6104。厚さ 2 m のコンクリート板の減衰が半無限体の式と一致（2.346e-5 対 2.345e-5）。周波数領域と台形則の相対差 6.3e-5〜1.9e-4。放射の連立方程式と有効放射率の式は 1e-12 で一致。
- `validate_repository.py`: 0 エラー。`check_docs.py`: スライド OK、リンク 884 文書・切れ 0。
- サイト（`ASTRO_TELEMETRY_DISABLED=1`、`npm ci --prefix site --ignore-scripts` → `npm run build --prefix site` → `tests/test_site_build.py`）: 181 ページ、16 件 OK。
- yomiyasu（3.4.1）: 3 ページに各 1 回、run `20261225T043237Z-c863af72`・`20261225T043241Z-c9cb2bd1`・`20261225T043244Z-3dd12bab`、verify 合致。短い主題の直後の読点を外しただけ。「版」を「バージョン」に替えていない。
- core 全体（`scripts/validate_all.py`）: **未実行（CPU・負荷）**。idle が 40 % 未満か load average が 10 を超える状態が約 40 分続いた（他のセッションが同時に動いていた。load average 12〜20）。自分の試験とそれに関わる試験（74 件）、`build_figures.py --check`、`validate_repository.py`、`check_docs.py`、サイトの試験は、負荷が下がった間に実行した。core は親が回すか、CI の `core` ジョブに回す。
- 取り込み: main は 36f8e7d のまま動かず、衝突なし。
- 実行した範囲: 標準ライブラリの Python（3.14.7）。omc・実 FMU・実 CFD・実機は使っていない。
- CI: S220 自身の CI は、マージ後に親が確かめる（結果は次のセッションの記録に書く）
- 親の記録（2026-12-25、統合の前）: core の全体は手元では未実行（CPU）。ワーカーも親も、ほかの作業で load average が 12〜22・idle が 40% 未満の状態が続き、条件を満たさなかった（親は 20 回・20 分待った）。core は CI の core ジョブで確かめる（試験は可能な限り GitHub Actions、の決まりのとおり）。手元で通したのは、ワーカーの関連の 74 件・`build_figures.py --check`・`validate_repository.py`・`check_docs.py`・サイトのビルド。

## 残したこと

- 熱橋と応答係数（L3-12）、Nusselt の相関式（L2-18）、Buildings の対流の式の原典、実際の建材の測定値との比較。低放射の放射率 0.1 は仮定。
- 入口の「動かして学ぶ・確かめる問い」の前置きの「今は準備中です」は、ほかの持ち分が入るまで直していない（共有の文）。
