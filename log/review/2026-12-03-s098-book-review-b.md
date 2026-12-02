# S098 本編の読み取りレビュー（後半 11 章。2026-12-03）

対象: main 9bc0eec。S094 が本文を読めなかった章のうち後半の 11 章、すなわち 18・19・20・23・24・27・29・30・31・34・35 章と、その演習（`book/exercises/`）、対応する図のモジュール・データ・ノートブック（`src/marimo/ch*.py`）・図解のソース（`book/figures/explainers/ch*.src.html`）・章の試験（`tests/test_ch18_fossee.py` ほか）。別のレビュー役（S097）が前半の 10 章（01・02・03・04・06・07・12・14・16・17）を読んでおり、持ち分は重ならない。

レビュー役は本文・コード・試験・設定を直していない。確かめるための一時変更は 34 回（改変 30 種）行い、そのたびに `git checkout -- <file>` で戻し、`git status --porcelain` が空に戻ったことを確かめた。外部モデルのレビューは保留のまま、行っていない。

## 要約

| 重さ | 件数 | 確かめたもの | 論証だけのもの |
| --- | --- | --- | --- |
| 高 | 0 | 0 | 0 |
| 中 | 0 | 0 | 0 |
| 低 | 11 | 9（B1〜B9） | 2（B10・B11） |
| 要確認 | 2 | - | - |

- 高・中は 0 件。式・数値・単位・符号の誤り、演習の答えと本文・図のモジュール・実物の食い違い、章どうしの矛盾は、11 章と演習のどこにも見つからなかった。読んだ範囲は 11 章の本文と演習のすべて。
- 検証の約束の破れ（実機・実バス・手元の cargo・SSP の連成・Rumoca の対応範囲・ハッシュの一致を「安全」の証明とする書き方）は、見つからなかった。弱いのは、CI の記録の引き方（B4）と、1 つの断定（B3）、試験が守らない箇所（B1 と改変の表）。
- 34 章は、新しい企業・特許・人名を足していない。旧本文の事例 5 件の部分集合で、人名 2 件は外れたまま。「法的な助言ではない」の明記がある（`book/chapters/34-ip-cases.md:9`）。
- 試験の改変は 34 回（30 種）。落ちた 18 回、落ちなかった 16 回（下の「改変の結果」）。落ちなかった 13 種のうち 12 種は S094 の M2（`CLAIMS` が連結した本文に数字があるかだけを見る）の再現で、新しい原因は 1 種だけ（B1）。
- 手で検算した値は約 282 個（下の表）。一致しなかったものは 0。表示桁の違いで読者が詰まりうる 1 件を B2 にした。
- 全体の件数の数え方: ID は B（指摘）・Q（要確認）・K（改変）。確かめた=再現手順を動かした。論証=読んで考えただけ（CLAUDE.md 6 節により、直す前に失敗する試験で再現する）。

## 指摘

| ID | 重さ | 観点 | 場所 | 何が起きるか | 確かめ | 再現の手順 | 直すなら |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | 低 | 4 | `src/Python/figures/fig_fmu_anatomy.py:181`〜`:182`、`book/chapters/20-fmi.md:52` | 20 章の中心の主張「能力の宣言は 1 つで、`canGetAndSetFMUstate` は既定の false。だから 25 章の刻みのやり直しが使えない」を、XML を書き換えても試験が守らない。モジュールは宣言された属性を数える（`declared = [...]`）だけで、何が宣言されているかを `assert` しない。数は CSV にも残らず、`CLAIMS` は `'2'`・`'8'` の短い数字で、本文のほかの場所にもある。M2 の延長だが、原因が違う（守る相手の値がデータに無い）。 | 確かめた | K7: `src/C/thermal-fmu/modelDescription.xml:3` の `<CoSimulation .../>` に `canGetAndSetFMUstate="true"` を足し、`.venv/bin/python scripts/build_figures.py --check` → `0 differences, 0 errors`、終了コード 0 | `fig_fmu_anatomy.py:181` の後に `assert declared == ['canHandleVariableCommunicationStepSize']` |
| B2 | 低 | 1 | `book/chapters/27-rumoca.md:31`、`book/exercises/27-rumoca.md:51`、`:11`（ほか `27-rumoca.md:73`・`:75`） | 数の言い方が 2 つ読者を詰まらせる。(1) 本文は「x(10) は 0.36787963、exp(-1) は 0.36787944 で、差は 1.86e-7」、演習の答えは「0.36787963 - 0.36787944 = 1.86e-7」と書く。8 桁の引き算は 1.9e-7（0.00000019）で、1.86e-7 は丸め前の 0.36787962728… から出る値（`fig_recorded_convergence.py:84` の `RUMOCA_LOG_ROWS`）。(2) 「ログに残った 4 行」は t = 0 を除く数え方で、図のモジュールと README は 5 行（`head -n 4` と `tail -n 2`）。 | 確かめた | `.venv/bin/python -I` で `0.36787963 - 0.36787944` → 1.9e-7、`0.36787962728322426 - math.exp(-1)` → 1.861e-7。`RUMOCA_LOG_ROWS` は 5 行 | 「（丸め前の 0.367879627 から）」と 1 句。「t = 0 を除く 4 行」と 1 句 |
| B3 | 低 | 2 | `book/chapters/27-rumoca.md:88` | 「`--dt 0.1` を積分の刻みと読んだ: 出力の間隔」と、`--dt` の意味を断定する。Rumoca の README に `--dt` の説明は無い（2026-12-03 に取得して確かめた。`--t-end` は例にあるだけ）。図解（`ch27-rumoca-decay.src.html:63`）と引き継ぎ（`doc/plan/book-handoff/P13.md:92`）は「積分の刻みとは限らない」と控えめで、本文だけが断定している。出力が 101 点になる事実とは合うが、意味は CSV からの推定。 | 確かめた（README の取得 1 回） | `https://raw.githubusercontent.com/CogniPilot/rumoca/main/README.md` を取得し、`--dt` の記述が無いことを確認 | 「`--dt 0.1` は出力が 0.1 s 間隔になる。README に説明は無く、積分の刻みとは限らない」 |
| B4 | 低 | 2 | `book/chapters/20-fmi.md:96`、`book/chapters/23-rust.md:29`・`:88`、`book/exercises/23-rust.md:61`、`book/exercises/20-fmi.md:58`、`src/Python/figures/fig_fmu_anatomy.py:29`、`src/Python/figures/fig_rust_fmi_order.py:28` | 「`t=1 output=2` は run 42457703276 の記録」。その run の `rust` ジョブのログに `t=1 output=2` は 0 件（`reference_feedthrough_at_communication_points ... ok` は出る。試験が子プロセスの標準出力を捕まえて `contains("t=1 output=2")` を `assert` するので、ログには出ない）。「記録」は、試験が通った事実から言える値で、ログの行ではない。さらに `RECORDED` の `('t=1 output=2', 'doc/reports/STATUS.md', 'run 42457703276')` は、STATUS.md に文字列はあるが run の ID が無い（ID は `doc/plan/rebuild.md:191` にある）。S094 の「`RECORDED` の run ID は 90 件すべてが引用先に載っていた」の例外 2 件。 | 確かめた | `gh run view 42457703276 --job 128660148661 --log \| grep -c "output=2"` → 0（run 全体でも 0）。`grep -n 42457703276 doc/reports/STATUS.md` → 無し | 「実 FMU の試験が通った（run 42457703276 のログに `ok`。`t=1 output=2` は試験の `assert` の文字列）」。`RECORDED` の相手のファイルを `doc/plan/rebuild.md` に |
| B5 | 低 | 2・4 | `book/chapters/23-rust.md:22`、`book/figures/explainers/ch23-rust-ownership-order.src.html:103`、`src/marimo/ch23_rust_fmi_order.py:78` | 「順序そのものを見る試験も無い」。実行時の順序（モックに free と dlclose の順を記録させる試験）は確かに無いが、ソースの `drop(instance); drop(lib);` を入れ替えると図のモジュールが `AssertionError: the events are not in source order` で落ちる（K5）。文字の並びは守られている。 | 確かめた | K5: `fmi2-feedthrough.rs:53` の `drop(instance); drop(lib);` を `drop(lib); drop(instance);` にして `build_figures.py --check` → 終了コード 1 | 「実行時の順序を見る試験も無い（ソースの並びは図のモジュールが見る）」 |
| B6 | 低 | 1 | `book/figures/explainers/ch23-rust-ownership-order.src.html:74` | 「FMI は `fmi2Error`・`fmi2Fatal` の後の呼び出しを認めない」。FMI 2.0.5 の共通 API の文書（2026-12-03 に取得）は、`fmi2Terminate` を Error・Fatal の後に呼べないとし、Error の後は `fmi2Reset` や `fmi2SetFMUstate` による再開を認める。本文（`23-rust.md:23`）は「`fmi2Terminate` を認めない」と限っていて正しいが、図解が広い。 | 確かめた（仕様の取得 1 回） | `https://raw.githubusercontent.com/modelica/fmi-standard/v2.0.5/docs/2_1_common_api.adoc` の `fmi2Error`・`fmi2Fatal`・`fmi2Terminate` の記述 | 「の後の `fmi2Terminate`」 |
| B7 | 低 | 1 | `book/chapters/35-fmu-distribution.md:29` | 3 つの期待値（Reference FMUs の ZIP、SSP 2.0 の ZIP、FMU）を持つと書いて、行を `fetch_reference_fmu.py:17` だけにする。`:17` は FMU の `FMU_HASH` で、ZIP の 2 つは `:14`・`:15`。 | 確かめた | `cat -n scripts/fetch_reference_fmu.py \| sed -n 13,17p` | `:14`〜`:17` |
| B8 | 低 | 1 | `book/chapters/20-fmi.md:48` | 「start はどれも min と max の内側にある」。`Q` は start = 0、min = 0（`modelDescription.xml:12`）で、端に当たる。図のモジュールの検査は `min <= start <= max`（`fig_fmu_anatomy.py:162`）で、本文だけが狭い言い方。 | 確かめた | XML の `Q` の行を読む | 「min と max の間（`Q` は min と同じ 0）」 |
| B9 | 低 | 6 | `book/exercises/23-rust.md:1`、`book/exercises/24-ssp.md:1`（22 章の演習も同じ） | 演習の 1 行目に章の型のマーカー `[//]: # (chapter-type: v2)` がある。ほかの演習には無く、章では末尾。試験は演習のマーカーを見ない（`tests/test_book_shape.py`、`tests/test_marimo_notebooks.py` は章だけ）ので、害は無いが、置き場所がそろっていない。 | 確かめた | `grep -c chapter-type book/exercises/*.md` → 22・23・24 の 3 ファイルだけが 1 | 3 ファイルの 1 行目を削る |
| B10 | 低 | 6 | `book/chapters/34-ip-cases.md:58` | 「旧本文の「開始年は未確認」を直した」。前の版との差の説明が、教材の本文に入っている。読者に要る事実は「ページは開始を 2012 年と書く [15]」まで。 | 論証 | 読むだけ | 後半の 1 文を外す（変更の記録は `doc/sessions/S092-book-p14-ch34/` にある） |
| B11 | 低 | 5 | `book/figures/explainers/ch31-dpt9-quantization.src.html:107` | 見出し「20.48 ℃ をまたぐと、誤差が 0.004 K から 0.010 K になる」。0.004・0.010 は表に挙げた入力（20.474・20.49）の誤差で、刻みの境で変わるのは最大誤差（0.005 K から 0.010 K）。本文（`31-knx.md:67`）は最大誤差で書いていて、図解の見出しだけ入力の例の値。 | 論証 | 本文の表と比べる | 「最大誤差が 0.005 K から 0.010 K になる」 |

## 要確認（確信が持てないもの）

| ID | 何を疑うか | 何を見れば決まるか |
| --- | --- | --- |
| Q1 | 19 章の年表のうち、FMI 2.0（2014-07）・1.0.1（2017-07）、SSP 1.0（2019-03）・1.0.1（2022-08）、仕様 1.0〜3.4 の年は、GitHub のリリースの一覧に無く（FMI・SSP は知らせのページ [283][284]、仕様は一覧 [280]）、今回取り直していない。GitHub のリリースで確かめられた 25 件（MSL 5、仕様 3.5〜3.7 の 3、OpenModelica 7、FMI 2.0.1〜3.0.2 の 8、SSP 2.0・2.0.1 の 2）はすべて一致した。 | `https://fmi-standard.org/news/`、`https://ssp-standard.org/news/`、`https://specification.modelica.org/` を読み直す |
| Q2 | 18 章の FOSSEE の趣旨の文（「インドの教育省の ICT による教育の国家ミッションの一部」`18-fossee.md:13`）と、Completed Books の 68 冊の題・年は取り直していない。題・年は図のモジュールの表（`fig_fossee_map.py` の `BOOKS`）と本文が一致するだけで、頁との一致は S091 が確かめたまま。Resources の 3 つの数（2・5・14）だけは頁を取り直して一致した。 | `https://om.fossee.in/textbook-companion/completed-books`、`https://fossee.in/` |

## 手で検算した値

数え方は「比べた値の個数」で、日付と行番号を含む。方法の列の「モジュール」は、図のモジュールを `.venv/bin/python -I` で動かし、本文の値と突き合わせたこと。

| 章 | 値 | 検算の方法 | 一致 | 個数 |
| --- | --- | --- | --- | --- |
| 18 | 年別 18・11・27・11・1、和 68、2019 年の 39.7 %、5 語の冊数 9・11・8・14・1、重なり 1、和集合 27、混合器 4 kg/s・1.4 kg/s・35 % | モジュール。`BOOKS` の題を別のスクリプトで数え直し（Sl No まで）、混合器は手計算（0.2 + 1.2、1.4/4） | 一致 | 17 |
| 19 | 月数 59・94・38・17、年だけの行の 49〜71 か月、2.0 系の件数 2、行数 37、CI の行 5。日付 25 件（MSL 5・仕様 3・OpenModelica 7・FMI 8・SSP 2） | 式 `(Y2*12+M2)-(Y1*12+M1)` を手計算。日付は `gh api repos/.../releases` の公開日とリリース名 | 一致 | 34 |
| 20 | 変数 5（入力 2・出力 1・パラメータ 2）、単位 4、`valueReference` 0〜4、能力 1/9、ZIP 3/8、呼び出し 7/3、τ = 1000/10 = 100 s、4 つの単位の `BaseUnit` の指数 | 実物の `modelDescription.xml` を読み、指数を手で引き算（J/K − W/K = s） | 一致 | 17 |
| 23 | 55 行、FMI の関数 9、`extern` 7（libdl 4）、`unsafe` 8（内訳 2・2・2・1・1）、戻る場所 8（`?` 7・`return Err` 1）、C の 7 行、行番号 14 個 | 実物の `fmi2-feedthrough.rs`・`fmi_callbacks.c` を `cat -n` で読み、数え直し | 一致 | 28 |
| 24 | 確認 16（群別 2・2・1・4・3・4）、エントリ 4、System 1・Component 2・Connector 2・Connection 1・Binding 1、サイズ 1212・298・249 B、`.ssd` 19 行、行番号 14 個、演習 4 の 4 通りの拒否 | 実物の XML を数え、`wc -c`、`build_ssp.py` の `raise` を数え、合成の FMU（変数 3 個の ZIP）で `validate()` を 4 通り動かした | 一致 | 35 |
| 27 | g = 0.99、0.99^100 = 0.36603、誤差 1.85e-3、比 約 9500（9521）、差 1.86e-7・1.91e-9、相対 5.1e-7、exp(-1) | `.venv/bin/python -I` で再計算 | 一致（8 桁の引き算だけ 1.9e-7。B2） | 8 |
| 29 | CRC-16 の 7 個（0x0A84・0x1AF8・0xF9DD 系・0xF1C0・0xA083・0x0BC4・0xC082）、int16 の表 9 行の raw・語・復号、float32 4 通りの線上・読み値、取り違え 3、枠の長さ 6、演習 1・2（8 回のシフトの状態 0xFFFE → 0x807E）・4 | CRC は標準ライブラリで独立に書き直し、`struct` で float32 を作り、2 の補数は手計算 | 一致 | 63 |
| 30 | 優先度配列の 7 手順の Present_Value、PID の 4 ケースの Present_Value と定常の室温（20.0・11.0・20.0・20.0）、偏差 9.0 K、演習 14.0・6.0・15.5・0.4・解除の 6 手順 | `T = Tout + Qmax*u/G` を手計算し、モジュールの出力と比べた | 一致 | 27 |
| 31 | DPT 9.001 の符号 12 件（20.0 ℃ = 0x07D0 を含む）、同じ値の 5 通り（0x07D0・0x0BE8・0x11F4）、E = 0〜4 の刻みと範囲、境の 20.47 / 20.48 / 20.49 ℃、0x7FFE = 670433.28、0x7FFF = 670760.96、演習 0x0C65・0x860C・15.48・0x15DC・163.76 | `0.01 × M × 2^E` を手計算し、`round` の偶数丸めまで追った | 一致 | 30 |
| 34 | 同梱 5・取得だけ 4・同梱しない 1、計 10、カタログ 15 のうち埋 9・空 6・注記あり 7・なし 2、Apache-2.0 の第 2・3・6 節 | `catalog/libraries.json` を `.venv/bin/python -I` で数え直し、`LICENSE` の見出しを読み、`data/ip-inventory/inventory.csv` を読んだ | 一致 | 12 |
| 35 | 先頭 8 文字 70ea46e5・d172b6fe、139 ビット、15 バイト、120 通りの最小 108・最大 148・平均 127.5（正確には 127.475）、`mise.lock` の 56 件・8 道具 | `hashlib`・`printf \| sha256sum`・`grep -c` で再計算 | 一致 | 11 |
| 合計 |  |  | 不一致 0 | 282 |

## 章をまたぐ食い違い

読んだ範囲で、読者を誤らせる食い違いは見つからなかった。確かめた対応:

| 量・言い方 | 11 章の側 | 相手 | 結果 |
| --- | --- | --- | --- |
| 30 章の一室（外気 5 ℃、目標 20 ℃、G = 100 W/K、Qmax = 3000 W、u = 0.5） | `30-bacnet.md:62` | 28 章 `:48`、S094 の定数の表 | 一致 |
| PID の年齢の条件 0〜10 s | `31-knx.md:119` | 32 章 `:45` | 一致 |
| 熱 FMU の C = 1000 J/K、G = 10 W/K、τ = 100 s | `20-fmi.md:37` | 08 章 `:68`、32 章 `:80` | 一致 |
| `canGetAndSetFMUstate` が false で刻みのやり直しができない | `20-fmi.md:52` | 25 章 `:51` | 一致 |
| 公式 Feedthrough の 1 刻み遅れ | `23-rust.md:29` | 22 章 `:45` | 一致 |
| OpenModelica の RC の最大差 2.72e-6 V | `27-rumoca.md:60` | 05 章 `:91` | 一致 |
| MSL 4.0.0 を要求し 4.1.0 が読み込まれる | `19-ide-history.md:142` | 07 章（`doc/plan/rebuild.md:45`） | 一致 |
| ライセンスの欄 9/15（空 6） | `34-ip-cases.md:37` | 16 章 `:86`（空欄 6 件） | 一致 |
| `rust` ジョブの根拠の run | 23 章は 46887221268、29 章は 44459563568 | `gh run view` で 2 つとも `rust` ジョブが成功 | 矛盾ではない（時点が違う記録）。29 章は「この章が根拠にする記録は」の言い方になっていない（S095 は 30・31 章だけ直した） |
| 章の題の文字（リンクの文字と H1） | 19・20・23・24・29・30・31・35 章の末尾・冒頭のリンク | 相手の H1 | 短縮はあるが、誤りは既知の D02 の 2 件（23 章 `:9` の「FMIとFMUの境界」、35 章 `:116` の「36 統合」）だけ |

## 改変の結果（試験の実効性）

「守っているはずの値や文」を 1 か所変え、`.venv/bin/python scripts/build_figures.py --check`（図）か指定の試験を動かし、`git checkout -- <file>` で戻した。34 回（30 種）、毎回 `git status --porcelain` は空に戻った。CPU は毎回待ち関数で確かめ、全部すぐ通った（`未実行（CPU）` は 0）。

| # | 変えた場所 | 動かしたもの | 結果 |
| --- | --- | --- | --- |
| K1 | `19-ide-history.md:41` の MSL 1.3.1 の `1999-12` を `1999-11` | 図 | 落ちた（`CLAIMS not found: '\| 1.3.1 \| 1999-12 \| [282] \| 読んだだけ \|'`） |
| K2 | `19-ide-history.md:97` の `= 59 か月` を `= 58` | 図 | 落ちない（`:152` に同じ数字。M2） |
| K3 | `20-fmi.md:48` の `0 から 4` を `0 から 5` | 図 | 落ちない（本文の文は守る相手が無い。XML の側は `fig_fmu_anatomy.py:163` が守る） |
| K4 | `20-fmi.md:37` の `100 s` を `110 s` | 図 | 落ちない（`100` が別の場所にある。M2） |
| K5 | `fmi2-feedthrough.rs:53` の `drop(instance); drop(lib);` の順を入れ替え | 図 | 落ちた（`the events are not in source order`）。B5 |
| K6 | `build_ssp.py:9` に空行を 1 行足して行番号をずらす | 図 | 落ちた（`CLAIMS not found: 'build_ssp.py:41'` ほか 7 件） |
| K7 | `modelDescription.xml:3` に `canGetAndSetFMUstate="true"` を足す | 図 | 落ちない。B1 |
| K8 | `27-rumoca.md:35` の `0.36603` を `0.36703` | 図 | 落ちない（演習 27 の答えに同じ値。M2） |
| K9 | `29-modbus.md:87` の RTU 要求 `84 0A` を `84 0B` | 図 | 落ちた（`CLAIMS not found: '01 03 00 00 00 01 84 0A'`） |
| K10 | `29-modbus.md:60` の `2.36e-41` を `2.46e-41`（表の 1 か所） | 図 | 落ちない（同じ値が `:61`・`:102` にある。M2） |
| K11 | `30-bacnet.md:67` の B の室温 `11.0` を `12.0` | 図 | 落ちない（`:71` に同じ値。M2） |
| K12 | `31-knx.md:49` の `0x0C1A` を `0x0C1B`（表の 1 か所） | 図 | 落ちない（`:42`・`:53` にある。M2） |
| K13 | `35-fmu-distribution.md:37` の `d172b6fe` を `d172b6ff` | 図 | 落ちた（`CLAIMS not found: 'd172b6fe'`） |
| K14 | `35-fmu-distribution.md:37` の `139 が変わる` を `138 が変わる` | 図 | 落ちない（演習 35 に `139`。M2） |
| K15 | `18-fossee.md:37` の thermodynamics の冊数 `8` を `7` | `tests.test_ch18_fossee` | 落ちた（`test_keyword_table_matches_the_module`） |
| K16 | `18-fossee.md:29` の `39.7%` を `39.8%` | `tests.test_ch18_fossee` | 落ちない（試験は割合を見ない） |
| K17 | 同じ変更 | 図 | 落ちない（演習に `39.7%`。M2） |
| K18 | `18-fossee.md:120` の出典 `- [304] https` を `- [3040] https` | `tests.test_ch18_fossee` | 落ちた（`test_every_cited_number_is_listed_under_the_constraints_section`） |
| K19 | `34-ip-cases.md:37` の `空は 6` を `空は 5` | 図 | 落ちた（S095 が足した文ごとの照合） |
| K20 | `34-ip-cases.md:35` の `取得だけ 4` を `取得だけ 5` | 図 | 落ちた（同上） |
| K21 | `24-ssp.md:45` の `Connection 1` を `Connection 2` | 図 | 落ちない（1 桁の数字。M2） |
| K22 | `24-ssp.md:55` の `16 個` を `15 個` | 図 | 落ちない（`16` が別の場所にある。M2） |
| K23 | `parameters.ssv:3` の `value="2.0"` を `"3.0"` | 図 | 落ちた（`SSV or SSM changed`） |
| K25 | `esp32-modbus/src/lib.rs` の試験の値 `0xF8, 0x1A]` を `0xF8, 0x1B]` | 図 | 落ちた（`not test vectors in lib.rs`） |
| K26 | `lib.rs` の CRC の多項式 `0xA001` を `0xA002` | 図 | 落ちない（Rust は手元で動かさない。CI の `cargo test` が守る設計） |
| K27 | `fetch_reference_fmu.py:17` の `FMU_HASH` の先頭 8 文字を 1 文字変える | 図 | 落ちた（`pins.csv differs`、`CLAIMS not found: '98efc93d'`） |
| K28 | 同 `FMU_HASH` の中ほどの 1 文字（先頭 8 文字の外） | 図 | 落ちた（`data/sha256-example/pins.csv differs from a fresh build`） |
| K29 | `adapters.py:14` の `round(` を `int(`（切り捨て） | 図 | 落ちた（誤差の `assert`） |
| K29b | 同じ変更 | `tests.test_adapter_acceptance` | 落ちない（3 件 OK。丸めは単体試験が見ない。図が見る） |
| K30 | `modbus_loopback.py:67` の `word - 65536` を `word - 65535` | 図 | 落ちた（`int16_encoding.csv differs`） |
| K30b | 同じ変更 | `tests.test_modbus_loopback` | 落ちない（2 件 OK。負の値は単体試験が見ない。図が見る） |
| K31 | `fig_recorded_convergence.py:84` の `RUMOCA_LOG_ROWS` の x(10) の 1 桁 | 図 | 落ちた（`the rows of the CI log differ from the values in ... README.md`） |
| K34 | `fig_fossee_map.py` の Sl No 68 の完了年 2021 を 2020 | 図 | 落ちた（`unexpected completion years`） |
| K34b | 同じ変更 | `tests.test_ch18_fossee` | 落ちた（モジュールの読み込みで `AssertionError`） |

種の数え方: K16 と K17、K29 と K29b、K30 と K30b、K34 と K34b は同じ変更を 2 通りの検査で見た（4 種を重ねて数えず、30 種）。K24 は欠番（実行していない）。

- 落ちた 18 回（K1・K5・K6・K9・K13・K15・K18・K19・K20・K23・K25・K27・K28・K29・K30・K31・K34・K34b）。落ちなかった 16 回（K2・K3・K4・K7・K8・K10・K11・K12・K14・K16・K17・K21・K22・K26・K29b・K30b）。
- 30 種のうち、どの検査も落ちなかった種は 13（K2・K3・K4・K7・K8・K10・K11・K12・K14・K16/K17・K21・K22・K26）。うち K2・K4・K8・K10・K11・K12・K14・K16/K17・K21・K22 の 10 種は M2 の再現（同じ数字が連結した本文の別の場所にある）。K3 は文を守る相手が無い。K26 は Rust を手元で動かさない設計。新しい原因は K7（B1）だけ。
- 落ちた変更の多くは、S095 が足した行ごと・文ごとの照合（K1・K19・K20）か、ハッシュ・行・バイト列のように文字が長く一意な値（K9・K13・K27）か、実物を読むモジュールの `assert`（K5・K23・K25・K29・K31・K34）で守られていた。

## 34 章の名前の突き合わせ

旧本文は `git show 24a2703:book/chapters/34-ip-cases.md` と演習。新本文・演習・ノート（`src/marimo/ch34_ip_inventory.py`）・図解のソース（`ch34-ip-handling.src.html`）・Excalidraw・図のモジュール・`data/ip-inventory/` の固有名を、旧本文の固有名と比べた（ASCII の固有名の集合差を取り、目で確かめた。人名は旧本文の 2 件の名字を検索し、新しい本文・演習・ノート・図解・Excalidraw・図のモジュール・CSV・SVG の 11 ファイルで 0 件）。

| 突き合わせ | 結果 |
| --- | --- |
| 新しい企業名 | 増えていない（0 件）。旧本文に出ていた会社・機関の部分集合 |
| 新しい特許番号 | 増えていない（0 件）。旧本文の CN113591280A 1 件のまま |
| 新しい人名 | 増えていない（0 件）。旧本文の人名 2 件は外れたまま（引き継ぎの D07 どおり）。会議のプログラム委員長は所属だけで書いている（`34-ip-cases.md:55`） |
| 新しく出た製品・ソフトの名 | Mermaid・OpenFOAM・frontend-slides・visual-explainer・その同梱物・参照 FMU など。いずれも、このリポジトリが第三者の資産として実際に持つものの台帳（`THIRD_PARTY_NOTICES.md` と ADR-0005）の項目で、公開「事例」ではない。判断 6（事例の追加をしない）の範囲か、台帳の項目なら許すかは、所有者の判断（Q は立てず、下の「ユーザーの判断」に置く） |
| 評価・優劣・法的な当否の断定 | 見つからなかった。各所が「確かめたのはページの記述まで」「採用や権利の状態は言えない」「【未確認】」で止まっている |
| 「法的な助言ではない」の明記 | あり（`34-ip-cases.md:9`、演習 `34-ip-cases.md:3`、図解 `ch34-ip-handling.src.html:12`） |
| 18・19 章の特定の組織・製品の評価・優劣・推奨 | 見つからなかった（19 章 `:9` は「商用の道具の評価や比較もしない」と明記） |

## 既知として済ませた点（新しい指摘に数えない）

1. MSL の版 4.0.0 / 4.1.0（19 章 `:142`、24 章ほか）: wave2 群 j・wave3 J01。
2. Modelica 仕様 3.6 と 3.7（19 章 `:24`）: wave3 J02・D08。
3. 公式のダウンロードページが 1.27.1、リリースが 1.27.2（19 章 `:75`）: wave3 U10・J03。
4. FMI 1.0 の日付、各ツールの初出年、JModelica の終了日（19 章 `:49`・`:87`）: wave3 U07・U09。年表の「CI で実行」の対応づけ: U11。
5. Modelica 仕様 3.4 の年が一覧とリリースで食い違う（19 章 `:24`）: wave3 U08。
6. `fmi2Fatal` の後の解放、出力検査の失敗で `terminate` を呼ばない、Python の `finally`（23 章 `:23`・`:114`）: wave3 U12・U13・H01〜H03。
7. 公式 Feedthrough の GUID と値の参照が直書き、`dlclose(3)` が要旨のみ、Rust の版は CI のログ（23 章）: wave3 U14〜U16。
8. 「Rust 実 FMU 込み 6 テスト」「公式 XSD 合格」: wave3 E01・E02。
9. `.ssv` の章は冒頭だけ、`two.ssp` の FMU の 15 変数と手元の `--xsd` が作業記録だけが根拠、`ZipFile.write` の更新時刻、start=output・end=input の固定（24 章）: wave3 U17〜U20・H04・G09。
10. 最大差 1.94e-7 の時刻、積分法と許容差、対応範囲、v0.11.0、README の「最新リリース」、1.94e-7 と 1.9e-7、`RUMOCA_LOG_ROWS` が記録に無い（27 章）: wave3 U24〜U27・E04・E05・H07。`RECORDED` の `'101'`・`'1.9e-7'` の短さ: S094 の L5。
11. float32 の語順の呼び名、Rust と Python の丸めの全域（29 章）: wave2 U37・U38。BACnet の規格本文（有料）、優先度 12 の選び（30 章）: U39〜U41。KNX の仕様書（31 章）: U42。
12. CN113591280A の官庁の公報、第三者の許諾の中身、GPL 由来 3 ファイルの扱い、DLR のライセンス、各社の実機導入、THIRD_PARTY_NOTICES の同梱の行、人名の削除（34 章）: wave3 U28〜U32・D03〜D07・G07。
13. 参照 FMU の期待値の経路、FIPS 180-4 が要旨のみ、署名、Actions の SHA 固定（35 章）: wave3 U33〜U36・I01〜I03・H05。
14. 18 章の Spoken Tutorial の題、解答コードの中身、完了年の定義、68 冊の題の表を図のモジュールが持つこと、字数の上限: wave3 U01〜U06・H08・G04。
15. ノート 19 章が開いただけで `omc --version` を 1 回呼ぶ（ボタンなし）: S094 の L8（`src/marimo/README.md` に例外を明記済み）。
16. `CLAIMS` が連結した文字列しか見ない: S094 の M2（K2・K4・K8・K10〜K12・K14・K16・K17・K21・K22 はその再現）。
17. 20 章の旧題「FMIとFMUの境界」を引くリンク（23 章 `:9`）、「36 統合」（35 章 `:116`）: wave3 D02。
18. `ch*.py` の手書きの数字が本文と照合されない: S094 の L3（今回は手書きの数字を grep で拾って本文と突き合わせ、食い違い 0 件）。

18 件。

## 確かめたこと（問題の無かったもの）

- 図のモジュール 9 本（`fig_fossee_map.py`・`fig_timeline.py`・`fig_fmu_anatomy.py`・`fig_rust_fmi_order.py`・`fig_ssp_tree.py`・`fig_register_encoding.py`・`fig_sha256_example.py`・`fig_ip_inventory.py` を個別に実行、`fig_recorded_convergence.py` は `build_figures.py --check` で）: 本文の表・数・行番号と一致。`scripts/build_figures.py --check` は 23 モジュール・120 ファイル・差分 0・誤り 0（実行した、手元、Python 3.14.7）。
- 実行した計算: 標準ライブラリで CRC-16・float32 の並び・SHA-256・DPT 9.001・陽 Euler を書き直し、本文の値と一致。
- 実物の突き合わせ: `modelDescription.xml`（5 変数・4 単位・10 属性中 1 つ宣言）、`SystemStructure.ssd`（19 行・Component 2・Connection 1）と `.ssv`・`.ssm` の大きさ、`build_ssp.py` の 16 個の `raise` と行番号、`fmi2-feedthrough.rs` の 55 行・9 関数・`unsafe` 8・戻る場所 8・行番号、`esp32-modbus/src/lib.rs` の試験 7 件と試験の値、`modbus_loopback.py` の応答の作り、`mise.lock` の 56 件、`catalog/libraries.json` の license の欄。
- 演習 24 の問題 4（拒否 4 通り）は、変数 3 個だけの合成の FMU（ZIP）を作って `validate()` を動かし、(a) `connector does not match FMU`、(b) `invalid connection endpoint`、(c) `expected two unique components`、(d) `missing FMU reference` を再現した（合成 fixture。参照 FMU は取得していない）。
- GitHub の公開日との照合: MSL（1.3.1・3.0・3.2.3・4.0.0・4.1.0）、Modelica 仕様 3.5〜3.7、OpenModelica 1.16.0〜1.27.2（7 件）、FMI 2.0.1〜3.0.2（8 件）、SSP 2.0・2.0.1 の公開日が本文の年月と一致（`gh api`、読み取り）。
- CI の run: 46887221268（13 ジョブ成功、`rust`・`fmi`・`protocols` を含む）、46892562086（13 ジョブ成功、`openmodelica` を含む）、42457703276（5 ジョブ成功。`rust`・`fmi` の `FMI: PASS=9`・`SSP references verified; XSD not checked`）を `gh run view`（読み取り）で確認。Actions は起動していない。
- 外部ページの読み直し（各 1 回、本リポジトリの情報は送っていない）: Rumoca の README（B3）、FOSSEE の Resources 頁（2・5・14 件が一致）、DOE の Spawn の頁（開始 2012 年）、Google Patents の CN113591280A（題・出願 2021-07-13・公開 2021-11-02）、FMI 2.0.5 の共通 API（B6）。
- 通信の章（29・30・31）と 35・23・24・27 章: 「実機」「実バス」「手元の cargo」「SSP の連成」「Rumoca の手元の実行」をしたと読める文は無い。loopback・メモリ上・CI の記録・未実行が実態どおりに書き分けられている。Rumoca は手元に無い（`command -v rumoca` が終了コード 1）。
- ノートブック（`ch18`〜`ch35` の 11 本）: ソケット・`subprocess`・`urllib`・`open(` の経路は `ch19_timeline.py:180`〜`:187` の `omc --version` 1 つだけ（既知の L8）。29〜31 章は `fig_register_encoding` が `mock.patch` したメモリ上の接続で、ソケットを開かない。手書きの数字を grep で全部拾い、本文との食い違いは 0 件。
- 図解のソース（11 枚）の数字を拾い、本文と比べた。食い違いは B6・B11 の 2 件（言い回し）。
- 試験の登録: `tests/validation_groups.json` に `test_ch18_fossee.py`・`test_modbus_loopback.py`・`test_adapter_acceptance.py`・`test_ssp_units.py`・`test_protocol_loopback.py` が登録されている。

## 読めなかった範囲・実行しなかったもの

- 読めなかった章: なし。11 章の本文と演習はすべて最初から最後まで読んだ。
- 一次情報の全面的な取り直しはしていない（Q1・Q2）。FMI・SSP の知らせのページ、FOSSEE の 68 冊の題、Reference FMUs・FIPS 180-4・KNX・BACnet の規格は読み直していない。
- 実行しなかった: `mise run check`・`lang:test`・`rust:test`・cargo・`fmi:test`・`browser:test`・`explainers:check`、全ノートブックの `marimo_check.sh`、OpenModelica の `omc`。参照 FMU と SSP の XSD は手元に取得していない。FMU を動かしていない。
- 図解の目視とスクリーンショットの撮り直しはしていない。
- 外部モデル（Mimo・Qwen・GLM）のレビューは保留。行っていない。

## 直す順の案

1. B4・B3・B2: 27 章の数の言い方（1.86e-7 の由来、4 行）、`--dt` の断定、20・23 章の「`t=1 output=2` は run の記録」の言い方（B4 は `RECORDED` の相手のファイルも）。本文 5 か所と `RECORDED` 2 行。
2. B1: `fig_fmu_anatomy.py` に `assert declared == [...]` を 1 行。K7 を再現してから足す。
3. B5・B6・B11: 23 章の「順序の試験」の言い方、図解 23 の `:74`、図解 31 の `:107`。
4. B7・B8・B10・B9: 35 章の行番号、20 章の「内側」、34 章 `:58` の履歴、演習 23・24 の 1 行目。
5. M2（S094）の判断が出たら、K2・K4・K8・K10〜K12・K14・K16・K21・K22 の表（行ごとの照合の対象）を、先に 29・30・31・19・24・35 章に。

## ユーザーの判断が要る点（質問せずに貯めた）

- 34 章の台帳に製品名（Mermaid・OpenFOAM など）が出ることを、判断 6（事例の追加をしない）の範囲として許すか。今は、実在の同梱物の台帳として許している。
- M2 の直し方（S094 から持ち越し）。今回の K2・K4・K8・K10〜K12・K14・K16・K21・K22 の 10 種が同じ原因。行ごとの照合にすると、書き手が表の書き方を変えにくくなる。
- B1 のような「数がデータに残らない」値を、図のモジュールの `assert` で守るか。`assert` を足すと、XML を変える人が先に本文を直す形になる。

## 対応（S099）

指摘の本文は書き換えていない。対応は [S099](../../doc/sessions/S099-review-fixes-2/解説書.md)（`feature/s099-review-fixes-2`）。

| ID | 対応 |
| --- | --- |
| B1 | `fig_fmu_anatomy.py` に、宣言は `canHandleVariableCommunicationStepSize` だけという `assert` と文の `CLAIMS`。XML に `canGetAndSetFMUstate="true"` を足すと落ちる |
| B2・B3 | 27 章・演習 27・図解を、8 桁の引き算 1.9e-7 と全桁の差 1.86e-7、「t = 0 を除く 4 行」、`--dt` の意味は【未確認】に |
| B4 | `t=1 output=2` は run のログに無く、S009 の手元の記録（`STATUS.md:16`）。20・23 章・演習・図解・ノート・`RECORDED` を直した |
| B5・B6 | 23 章を「実行時の順序の試験は無い（並びは図が見る）」に。図解を「後の `fmi2Terminate`」に |
| B7・B8 | 35 章を `:14`〜`:17` に、20 章を「`Q` は min と同じ 0」に（どちらも `CLAIMS` で守る） |
| B9 | 演習 22・23・24 の 1 行目のマーカーを外し、「演習にマーカーは無い」試験を足した |
| B10・B11 | 34 章の変更履歴の 1 文を外した。31 章の図解の見出しを「最大誤差が 0.005 K から 0.010 K」に |
| Q1・Q2 | 直さない（取り直しは別の作業） |
