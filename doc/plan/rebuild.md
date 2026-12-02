# リビルド計画と進捗（GlobeMode 流への再構築）

- 起点: 2026-11-08、S001、基準コミット `fea2a99`（`main` = `origin/main` = `rebuild/terra`）
- 参照する手本: `~/monorepo/Chaos/20261018_GlobeMode`（CLAUDE.md、`.claude/skills/{start,finish}-session`、`session-docs`、`doc/`・`log/` の構成）
- この文書は**計画と進捗の正本**。セッションごとに「進捗」の表を更新する。計画を変えたら同じコミットで ADR を足す。

## 0. 到達点（2026-11-08 の S001〜S026、2026-11-19 の S027〜S046、2026-11-26〜12-02 の S047〜S052）

1 日で、構成の作り直しと、それまで「未実行」だった外部ツールの実行を CI に載せるところまで進んだ。数字と run の ID は「5. 進捗」の表。

- **構成と運用**: `src/<言語>/`・`book/`・`doc/`・`log/`（ADR-0001）、worktree とセッション文書・作業記録（GlobeMode の 3 スキル）、道具は mise（ADR-0003）、CI は GitHub Actions の 13 ジョブ。
- **CI で実際に動かしているもの**: OpenModelica 1.27.2（8 モデル・Modelica 由来の FMU・Buildings の SimpleHouse）、OpenFOAM Foundation 12（solid-slab・0D との連成・収束）、ESI v2606 と preCICE の OpenFOAM adapter、preCICE と fmiprecice（C 製・Modelica 由来の FMU）、Rumoca、Rust（ESP32 の no_std・FMI）、5 言語（Julia・Zig・Go・Elixir・Gleam）から熱 FMU の呼び出し、スライドの UI。
- **手元の機械**: OpenFOAM・preCICE は入れていない（ADR-0002・0004）。OpenModelica は `omc` 1.27.2-1 が入っている（2026-11-19 に `dpkg -l` で確認。いつ入ったかは【未確認】）。ライブラリの版が CI と同じとは限らないので、教材の数値と図の根拠には CI の結果だけを使う（[book.md](book.md) の 8 節の判断待ち 1）。
- **まだ実行していないもの**: 実機・実設備（ESP32、BACnet・KNX の実機）、BOPTEST・Spawn・HIL、OMPython の例、Buildings の年間や他のクラス、preCICE の OpenFOAM adapter の Foundation 系。
- **2026-11-08 夜のユーザーの判断**（5 点。どこで反映したか）:
  1. yomiyasu による章・演習の推敲は**しない** → S027（CLAUDE.md の `doc/yomiyasu/` と推敲の項、この計画の行を外した）。
     **2026-11-19 に覆った**（ユーザーの指示: yomiyasu で日本語を推敲、サブエージェントは Sonnet / high で並列、8 体まで） → S030（章・演習・入口の文書の推敲、記録は `doc/yomiyasu/`、CLAUDE.md の 2・6 節を戻した）。
  2. セッション記録は `log/sessions/` に**コミットする** → 親が行う（自動モードの許可の都合。サブエージェントは触らない）。
  3. remote の不要なブランチは**消す** → 親が済ませた（remote は `main` だけ）。HANDOFF の記述は S027 で直した。
  4. 監査 9 の PID の統合は**進める**（教材の数値が変わってよい） → S028。
  5. リポジトリのライセンスは **Apache-2.0** → S027（`LICENSE`、[ADR-0005](../adr/0005-license-apache-2.md)、README・HANDOFF・CONTRIBUTING・THIRD_PARTY_NOTICES、マニフェスト）。
- **運用の変更**（ユーザーの指示）: 親は管理役（確認・マージ・push・報告）で、作業はサブエージェントに 1 件ずつ順に渡す。並行はしない（[CLAUDE.md](../../CLAUDE.md) の 6 節）。
  - 2026-11-19 の指示で、ワーカーは Sonnet / high で並列にしてよい（同時に 8 体まで）。共有ファイルは統合役か親が最後に触る。重い検査は同時に 1 つ。

- **2026-11-19 の監査と修正（S031〜S037）**: 全体監査（S031、Sonnet / high の `ponytail-audit`。ユーザーの指示で、CLAUDE.md の既定の Opus / medium とは違う）が 13 件（高 1・中 5・低 7、再現済み 8）を出し、報告は [doc/audit/2026-11-19-ponytail-audit.md](../audit/2026-11-19-ponytail-audit.md)。5 人のワーカーが並列に 11 件を直した（S032 伏せ字の穴、S033 OpenFOAM の検査の NaN と待ち・ZeroDivisionError・設定のパス、S034 本文のコマンドと試験件数、S035 CI の `timeout-minutes`・pipefail・OpenModelica の鍵の指紋、S036 試験の一時フォルダと `check_docs.py`）。S037 が索引・計画・README・件数をまとめ、`validate_repository.py` が `log/sessions/` を検査から外す試験を足した。core は 109 件合格（S034 開始時は 90 件）。S035 の `timeout-minutes`・指紋の照合と S033 の実 CFD の検査は、run 44451724135 で動いた（下の第 2 ラウンドの CI の事実）。
- **2026-11-19 の第 2 ラウンド（S038〜S041）**: S038 がセッション記録の伏せ字に機械の名前（`<host>`）と利用者の追加語（`log/local/redact-extra.txt`）を足し、S039 が設計判断・現状報告に yomiyasu を当て（読点 4 件と STATUS の事実 2 件）、S040 が S032〜S037 の差分をレビューして（指摘 6 件、採用 1）、S041 が残りの指摘（メールの規則の 2 乗の時間、引用符内の空白、`check_docs.py` の href）を直し、CI の `apt-get install` を取得だけ時間を切って 3 回までやり直す形（`scripts/apt-install.sh`）にした。CI の事実（2026-11-19、親が確かめた）: S030（main 2826227）の run 44449999172 は 10 ジョブ成功、`openfoam` と `precice` がインストールの step で 17〜18 分止まり、親が取り消した（結論 cancelled。この版の ci.yml には timeout が無かった）。S031〜S037（main ca46385）の run 44451724135 は 11 ジョブ成功（`openfoam`・`precice-openfoam`・`openmodelica`・`buildings` を含む）、`precice` だけが「libprecice 3.4.1 を入れる」の `apt-get install`（依存約 120 個の取得。Ubuntu のミラーからの取得が途中で止まった）で `timeout-minutes: 10` に達して cancelled、全体の結論は cancelled。同じ deb を入れる `precice-openfoam` は 77 秒で通った。**止まりの手当て（S041）は、ミラーが遅いときに早く切ってやり直すだけで、止まりの原因を確かめた直しではない。CI では未実行**（push 後の run で確かめる）。→ その後、S044 を含む run 44458511976 で `precice` は 96 秒で成功した（12 ジョブすべて成功。やり直しが起きたかは確かめていない）。
- **2026-11-19 の CI と S043（apt のミラーの切り替え）**: S041 までを取り込んだ main 1e4561d の run 44454478529 は、11 ジョブ成功（`precice` 98 秒・`precice-openfoam` 214 秒・`openmodelica`・`buildings`・`browser`・`core`・`lang`・`rust`・`fmi`・`protocols`・`rumoca`）、`openfoam` だけ failure（931 秒）。「OpenFOAM 12 を入れる」の取得（450 MB）が、遅い Ubuntu のミラー `us-east-2.ec2.archive.ubuntu.com` のせいで `apt-install.sh` の 300 秒を 3 回とも超え、残り 302 MB → 278 MB と進まずに exit 1。前の 2 回の run で止まった `precice` は今回成功した。S041 の手当ては動いたが、やり直しが同じミラーを叩くだけだった（apt の mirror 方式は失敗でしか別のミラーへ移らない）。S043 が、やり直しの前に `/etc/apt/apt-mirrors.txt` の先頭へ別のミラーを足す形にし、`openfoam` だけ 5 回・`timeout-minutes` 40 にした（**CI では未実行**）。→ その後、S044 を含む run 44458511976 で 12 ジョブすべて成功したが、この run ではミラーの切り替えは走らず（ログに「取得元を」が 0 件。Ubuntu のミラーが速く、やり直しが起きなかった）、**S043 の効果は確かめられていない**（→ その後、S045 のマージの run 44459563568 で切り替えが動いた。下の S045）。S042 の変更は同じ run に含まれ、12 ジョブ成功。
- **2026-11-19 の CI と S044（取得したスクリプトの確認）**: main e89f091（S042・S043）の run 44457222808 は、1 回目も再実行（attempt 2）も 11 ジョブ成功（1 回目: `openfoam` 116 秒・`precice` 97 秒・`openmodelica` 242 秒・`browser` 200 秒・`buildings`・`core`・`lang`・`rust`・`fmi`・`protocols`・`rumoca`）、`precice-openfoam` だけ failure。「OpenFOAM v2606 を入れる」で `curl -fsSL https://dl.openfoam.com/add-debian-repo.sh | sudo bash` が HTTP 200 の HTML（`<!DOCTYPE html>`）を受け取り、root の bash に流して exit 2（2 回とも同じ step・同じエラー）。1 回目の約 6 分後と再実行と同じ時刻に、親が手元から同じ URL を取ると、HTTP 200・`application/x-sh`・`#!/bin/bash` の正しいスクリプトが返った（再実行の時刻には 3 回とも）。**一時的とは言い切れず、runner からの取得にだけ HTML が返っている可能性がある。原因は【未確認】**（スクリプトが使う鍵 `https://dl.openfoam.com/pubkey.gpg` と apt のリポジトリ `https://dl.openfoam.com/repos/deb` も同じホスト）。この run では S043 のミラーの切り替えは走らず（ログに「取得元を」が 0 件）、効果は未確認。S044 が、`ci.yml` の step を、スクリプトをファイルに取り、先頭が `#!` のシェルスクリプトと確かめてから `sudo bash` で動かす形にした。違えば 15 秒おきに 3 回まで取り直し、毎回 HTTP の状態・content-type・最終 URL を出し、それでも違えば受け取った先頭 20 行を出して失敗する。**取り直しで直るとは限らない。今回の一番の目的は、次の run のログで何のページが返っているかを見て判断すること**。スクリプトの内容の SHA-256 固定は、公式の更新で落ちるので入れていない。→ main 222c1d4（S044 のマージ）の run 44458511976 は、1 回目の試行で 12 ジョブすべて成功した（`openfoam` 176 秒・`precice-openfoam` 184 秒・`openmodelica` 98 秒・`precice` 96 秒・`browser` 94 秒・`lang` 62 秒・`buildings` 58 秒・`fmi` 41 秒・`rust` 36 秒・`protocols` 31 秒・`core` 13 秒・`rumoca` 6 秒）。S044 の新しい step は 1 回目の取得で `HTTP 200 type=application/x-sh` を受け取り、スクリプトを実行できた（HTML は返らなかった）。`scripts/apt-install.sh` は 7 つの step すべてで通った。**確かめられていないこと**: 取り直しと HTML の診断の出力（HTML が返らなかったので走っていない）、S043 のミラーの切り替え。run 44457222808 で runner に HTML が返った原因は【未確認】のまま。
- **2026-11-19 の終わりの状態（S045）**: S030〜S044 の 15 セッションを main に取り込んだrun 44458511976（main 222c1d4）で、**12 ジョブすべてが 1 回目の試行で成功した**。その前に全ジョブ成功を確かめたのは run 42474954787（2026-11-08、S029）だった。今日の run は 6 回（44449999172: 10 成功・2 件が止まり親が取り消し、44451724135: 11 成功・`precice` が 10 分で打ち切り、44454478529: 11 成功・`openfoam` が遅いミラーで時間切れ、44457222808: 2 回の試行とも 11 成功・`precice-openfoam` が HTML を受け取り failure、44458511976: 12 成功、44459563568: 12 成功・ミラーの切り替えが動いた）。先の 4 回の失敗は、いずれもパッケージ・スクリプトの取得（apt のインストールの step、Ubuntu のミラー、`dl.openfoam.com`）で起きた。この run では S043 のミラーの切り替えも S044 の取り直しと HTML の診断も走らなかった。→ その後、S045 のマージ（main e3d7e9e）の **run 44459563568 が、1 回目の試行で 12 ジョブすべて成功**し（最後に全ジョブが成功した run）、`openfoam`（1/5 回目）と `precice`（1/3 回目）で 1 回目の取得が時間切れになって **S043 のミラーの切り替えが実際に動き**、2 回目で通った（`openfoam` 426 秒、`precice` 256 秒、`precice-openfoam` 333 秒）。切り替え前の `/etc/apt/apt-mirrors.txt` の 1 行目は、`openfoam` の runner で `http://azure.archive.ubuntu.com/ubuntu/`、`precice` の runner で `http://us-east-2.ec2.archive.ubuntu.com/ubuntu/` だった。**確かめられていないこと**: S044 の取り直しと HTML の診断は走っていない（HTML が返らなかった）。run 44457222808 で HTML が返った原因は【未確認】で、再発すればログに状態と先頭 20 行が残る。core の試験は 122 件（S044 の統合時と同じ。S045 は試験を足していない）。1 日の全体は [S045 の解説書](../sessions/S045-day-wrap/解説書.md)。
- **今日のセッション記録**: 午前に一度 `log/sessions/` に写したが、`--check` が 0 件でも、親が漏洩検査のために打った検索コマンドの中に機械の名前とメールアドレスの断片が残っていたので、push の前に取りやめた。S038・S041 の規則と `redact-extra.txt` で作り直し、`--check` と、環境から読んだログイン名・機械の名前・メールアドレスでの検索がどちらも 0 件であることを確かめてから、親がコミットした（S041 の締めまでを S041 で、その後を S045 で）。
- **2026-11-19 午後のユーザーの判断（S045 の「判断待ち」6 件への回答）**（S046、[ADR-0006](../adr/0006-subagent-defaults-author-email-python-allow.md)）。原文: 「1. メールは非公開　2. 不許可にせよ　3. 持ち越し　4. そのまま　5. 規定をSonnet/highに書き換えて　- 本編の作業プランを考え、サブエージェントで作業を続けて」
  1. 指摘 2（作者メール）→ **非公開にする**。リポジトリの `git config user.email` を GitHub の noreply アドレスに変えた（親。全 worktree に効く。ユーザー全体の設定は変えていない）。S046 以降のコミットはこのアドレス。CLAUDE.md の 1・5 節と `/finish-session` の漏洩検査（`git log main..HEAD --format=%ae`）に反映した。**過去の履歴（177 + 今日のコミット）の個人のメールは書き換えていない**。GitHub 側の設定（「Keep my email addresses private」「Block command line pushes that expose my email」）は、親の `gh` のトークンに `user` の権限が無く変えられなかった。所有者が画面で入れる。
  2. 指摘 6（`Bash(/usr/bin/python3 -I -)`）→ **不許可**。`.claude/settings.json` で `permissions.allow` から外し、`permissions.deny` に入れた（親が編集、S046 でコミット）。
  3. `doc/reports/REQUIREMENTS.md:6` と 4. ADR-0005 の【未確認】（ライセンス）→ **持ち越し**。変えていない。
  5. 本文で書き手の意図が要るもの（演習 13、「契約」の語など）→ **そのまま**。変えない。判断待ちから外した。
  6. 運用（監査・レビューの既定）→ **Sonnet / high に書き換える**。CLAUDE.md の 6 節（S046）。それまでは Opus / medium。
  - 本編（`book/` の教材本文）の作業の計画を立て、サブエージェントで続ける → 計画は S047 が `doc/plan/book.md` に書く（まだ無いので、パスの文字で書く）。
- **残る判断待ち（2026-11-19 午後の時点、所有者へ）**: (a) ライセンスの【未確認】（ADR-0005、`doc/reports/REQUIREMENTS.md:6`。持ち越し）、(b) GitHub 側のメールの設定（所有者の作業）、(c) 履歴に残る個人のメール（書き換えていない。するなら force push が要り、運用の決まり「履歴の書き換え・force push をしない」を変える判断が先に要る）。
  - 判断ではなく次の作業（CI の候補）: OpenFOAM Foundation の鍵（`ci.yml:235` の `trusted.gpg.d`）と ESI のスクリプトの指紋照合（公式が指紋を公開しておらず【未確認】。公開されたら Foundation の鍵は `signed-by` に）、`openfoam12` の `--no-install-recommends`（教材のケースが推奨パッケージを要るか未確認）、ESI のスクリプトの SHA-256 の固定（公式の更新で落ちるので今は入れない）。指摘 9 の残りの動く tag の固定。
- **2026-11-26〜12-02 の S047〜S052（本編の再構築と図解スキル）**: S047 は本編の計画（[book.md](book.md)。36 章、パッケージ P0〜P15）。S048 は全体監査（`validate_repository.py` が `log/local/` を読む誤りを直す。core 122→124）。S049 は本編の骨格 P0（SVG の共通部品、図のバイト照合。core 124→137）。S050 は 10 章（室温制御）を組み直し、CI の 127 回を解析解で再現。S051 は 09 章（管路の流れと圧力損失）を組み直し、14.6223 kg/s を計算（手元の OpenModelica 1.27.2 で 14.6235 kg/s）。S052（2026-12-02）は図解の外部スキル `frontend-slides`・`visual-explainer` を部分・パッチつきで `.claude/skills/` に入れ、`excalidraw-diagram-skill` はライセンスが無いので入れない（出どころと範囲は [.claude/skills/README.md](../../.claude/skills/README.md)）。main 5c79ed0 の CI は run 46836655745: 12 ジョブすべて成功（2026-12-02、親が `gh run view` で確認。S048〜S051 の 22 コミットを初めて CI に通した）。 S053（2026-12-02）は章ごとの marimo ノートブックの骨格（`src/marimo/`、[README](../../src/marimo/README.md)）。09 章・10 章に `ch09_pipe_flow.py`・`ch10_room_control.py` と図解 HTML を 1 枚ずつ作り、CI に `marimo` ジョブを足して 13 ジョブにした（CI で未実行）。S052 のマージ（main 2bb2f40）の CI は run 46841525415、結果は12 ジョブすべて成功（2026-12-02、親が `gh run view` で確認）。 S054（2026-12-02）は図解の道具立て（Node 24.23.0・`playwright-core` 1.64.1・visual-explainer のレンダラ、Excalidraw の自前の書き出し。`mise run explainers:build`・`check`・`excalidraw`）。09・10 章の図解を `.src.html` から作り直した。CI に Node は入れていない（S053 の CI は run 46846018446、結果は 13 ジョブすべて成功（2026-12-02、親が `gh run view` で確認。`marimo` ジョブと `openmodelica` の notebook の step を初めて CI に通した））。

## 1. 現状（S001 で確認）

| 項目 | 状態 |
| --- | --- |
| 追跡ファイル | 265 件。`docs/` 40、`examples/` 62、`slides/` 41、`exercises/` 36、`reports/` 28、`tests/` 26、`scripts/` 11 |
| 教材 | 日本語 36 章（`docs/chapters/`）、384 枚の HTML（`slides/chapters/`、`scripts/build_slides.py` が生成）、演習 36 |
| コード | Python（`examples/{python,controls,openfoam,ssp}`、`scripts/`）、Rust 1 crate（`examples/rust`、FMI2 raw FFI）、C の FMU（`examples/fmi/thermal-native`）、Modelica（`examples/modelica`、`fmi/ThermalPlant.mo`、`rumoca/Decay.mo`） |
| 試験 | `tests/validation_groups.json` で core 17 ファイル（46 件）/ fmi 4 / ssp 2 / protocols 1 に分類。ブラウザ試験は Playwright |
| 外部ツール | OpenFOAM は ASCII field adapter と合成 fixture のみ（実 CFD 未実行）。MuJoCo / preCICE / FlowDesigner / Isaac Sim&Lab / ESP32 は**無し**（監査で再確認） |
| Git | ローカル `main` を作成済み（S001）。`origin/main` という紛らわしいローカルブランチと、prunable だった `asari300/flatworm` の worktree は削除済み、主 checkout の未コミット `README.md` 差分は破棄済み（いずれもユーザー判断、S002 時点）。`rebuild/terra` は作業履歴 |
| 運用 | CLAUDE.md・ADR・セッション文書・作業記録・worktree 規約が無い。`.git-worktree/` は `.gitignore` 済みで空 |
| 機械 | WSL、16 コア、RAM 7.9 GB、swap 16 GB。S001 開始時 load average 27 |

## 2. 目標の構造

GlobeMode の `src/<言語>/`・`doc/`・`log/` を採り、教材は `book/` に分ける（`doc` と `docs` の混在を避ける。[ADR-0001](../adr/0001-directory-layout.md)）。

```text
CLAUDE.md                    作業ルール（GlobeMode 準拠）
README.md HANDOFF.md FILES.md CONTRIBUTING.md THIRD_PARTY_NOTICES.md
book/                        教材の本文（旧 docs/ と exercises/。S002・S004 で実施済み）
  chapters/ exercises/ glossary.md index.md references.md
slides/                      生成済み HTML・共通 CSS/JS・Mermaid（変更なし）
catalog/                     ライブラリカタログ（変更なし）
src/
  Python/                    旧 examples/{python,controls,openfoam/*.py,ssp}（S004 で実施済み。パッケージ化はしていない）
    examples/ controls/ openfoam/ ssp/    ssp/ は build_ssp.py が自分のフォルダの SystemStructure.ssd と resources/ を読むので一緒に置いた（src/SSP/ は作らない）
  Rust/fmi-feedthrough/      旧 examples/rust
  C/thermal-fmu/             旧 examples/fmi/thermal-native（C 製 1R1C FMU）
  Modelica/                  ModelicaLearningJP/ ThermalPlant/（旧 fmi/ThermalPlant.mo, export.mos）external/（旧 modelica-external）rumoca/
  OpenFOAM/                  solid-slab/ fixtures/（ケースと fixture。コードは Python/openfoam）
  Julia/ Gleam/ Elixir/ Zig/ Go/   新規。各 1 例と README。ロジックは Python/Rust/C に置き、薄く呼ぶ
scripts/                     生成・検証・引き継ぎ（パスを更新）
tests/                       そのまま。import 先だけ更新
data/                        合成 CSV/SVG。data/fmi/ に旧 examples/fmi/feedthrough_* を移した
handoff/                     manifest / patch（そのまま）
doc/                         開発文書（GlobeMode 流）
  plan/rebuild.md            この文書
  adr/                       設計判断
  sessions/SNNN-<topic>/     セッションのスライドと解説書
  audit/                     監査報告
  research/                  調査（旧 reports/sources-*.json, research-*.md）
  reports/                   検証報告（旧 reports/ の残り。STATUS・validation・REQUIREMENTS、ui-evidence/）
  setup/                     旧 docs/setup/hostinger.md（S004 で book/setup/ から移動）
log/work/ log/sessions/ log/review/
```

迷った点と決め方:

- `docs/` を `book/` に改名する（S002 で実施）。`doc/`（開発）と `docs/`（教材）の並立は読む人が迷う。
- `tests/` はルートに残す。pytest の慣例で、`validation_groups.json` と `validate_all.py` の変更を最小にできる。
- `reports/` は `doc/reports/` と `doc/research/` に分ける。時点別の報告（`core-followup.md` など）は監査の整理案を見て統合する。
- 新言語は「動く 1 例」まで。GlobeMode と同じく、業務ロジックは置かない。

## 3. 外部ツール連携の再考

| ツール | 現状 | 方針（S006 で確定。ADR-0002） |
| --- | --- | --- |
| OpenFOAM | ASCII field adapter + driver、`solid-slab` を CI で実行（S011） | adapter を 1 本に統合（S005）。実 CFD は CI の `openfoam` ジョブ（Foundation 12）。adapter との連成は次 |
| preCICE | `src/Python/precice/`（S010） | 連成の標準の道。C 製熱 FMU を `fmiprecice` で、`pyprecice` のヒーターとつなぎ、CI で実行（手元の導入はユーザーの判断） |
| MuJoCo | 無し | 今は採らない（使い道が決まるまで） |
| FlowDesigner | 無し | 保留。結果ファイルの実物か仕様をもらってから |
| Isaac Sim / Lab | 無し | 今は採らない（RTX の GPU が要り、この機械に無い） |
| ESP32 | 無し | Modbus RTU の読み取り専用のスレーブ 1 例（Rust、esp-hal）。書き込みは作らない |

判断は [ADR-0002](../adr/0002-external-integrations.md)、事実と出典は [doc/research/integrations-2026-11-08.md](../research/integrations-2026-11-08.md)。

## 4. セッションの計画

| S | 内容 | 担当 | 完了条件 |
| --- | --- | --- | --- |
| S001 | 現状確認、計画、CLAUDE.md、ADR-0001、`main` 作成、worktree、全体監査 | 親 + 監査（Opus/medium, `ponytail-audit`） | この文書と `doc/audit/` の報告がコミットされる |
| S002 | `docs/` → `book/` の改名（ユーザー指示 2026-11-08）。参照の更新、`build_slides.py` の再生成、manifest の再生成 | Sonnet/high 1 本 | core 46 件が改名の前後で同数、`validate_repository.py` 0 errors、相対リンク切れ 0 |
| S003 | エージェント基盤の移植: `start-session` / `finish-session` / `session-docs` スキル、`check_docs.py`、セッション記録フック、`.claude/settings.json` | Sonnet/high 1 本 | `python3 -I .claude/skills/session-docs/check_docs.py` が通る |
| S004 | 移動前の片付け（監査 4・10: 実行場所に依存する FMI 試験 2 本、古い写し `controls/local.py` の削除。監査 8 の OpenFOAM adapter 統合は S005）→ 構造の移動: `git mv` で `src/`・`book/exercises/`・`doc/` へ（`docs/` → `book/` は S002 で済み）。`scripts/`・`tests/`・`slides/` のパス更新。`validate_all.py` core 42 件（local.py の試験 4 件を除く）、`build_slides.py`、`validate_repository.py` 0 errors | Sonnet/high 1 本（直列。load を見て） | 試験の件数が移動前と同じ |
| S005 | [監査](../audit/2026-11-08-ponytail-audit.md)の指摘の修正（監査 8: OpenFOAM adapter 4 本を `field_adapter.py` に統合。Must 2 件: BACnet loopback の固定ポート、`handoff.py` の root 外実行。Should 10 件）。必ず失敗する試験で再現してから | Sonnet/high、範囲を分けて最大 2 本 | 指摘ごとに試験 1 件 |
| S006 | 連携の調査と [ADR-0002](../adr/0002-external-integrations.md)（preCICE / MuJoCo / FlowDesigner / Isaac / ESP32） | 親（サブエージェント 1 体の制約のため） | `doc/research/` に URL と確認日、ADR |
| S007 | `src/{Julia,Gleam,Elixir,Zig,Go}/` の最小例（`data/basics` の陽的オイラー法を再現）、`mise.toml`・`mise.lock`、GitHub Actions の `ci.yml`（core・lang）。[ADR-0003](../adr/0003-toolchain-and-ci.md) | 親（サブエージェント 1 体の制約のため） | 5 言語が CSV とビット単位で一致、CI が緑 |
| S008 | ESP32 の Modbus RTU 読み取り専用スレーブ（`src/Rust/esp32-modbus`、no_std、ホストで試験、ESP32-C3 の target でビルド）、CI の rust ジョブ | 親（サブエージェント 1 体の制約のため） | 単体試験と no_std ビルドが CI で緑 |
| S009 | CI の拡張: rust ジョブに fmi-feedthrough（実 FMU の試験を含む）、fmi ジョブ（FMI・SSP の群）、protocols ジョブ（Python 3.12）。`mise run fmi:test` | 親 | 5 ジョブが CI で緑 |
| S010 | preCICE の連成例: 熱 FMU を `fmiprecice`、比例制御のヒーターを `pyprecice` で serial-explicit。CI の `precice` ジョブで実行し、解析的な定常値と比べる | 親 | CI で連成が通り、定常値と一致 |
| S011 | OpenFOAM の実 CFD: `solid-slab` を CI（Foundation 12、apt）で解き、解析解と独立の 1 次元モデルと比べる | 親 | CI で完走し、定常で 0.01 K 以内 |
| S012 | OpenModelica: 8 モデルの検査・実行と Modelica 由来の FMU を CI（OpenModelica 1.27.2、apt）で回し、解析解・方程式版と比べる | 親 | CI で 8 件の検査と照合、FMU の照合が通る |
| S013 | 入口の文書の現状合わせ: README・HANDOFF・FILES・STATUS を main の現状（構成、mise、CI の 7 ジョブ、検証済みの範囲）に合わせる | Sonnet/high 1 本 | 数字がすべて出典つき、`mise run check`、リンク切れ 0 |
| S014 | OpenModelica の FMU の積分法: `--fmiFlags=s:cvode` で作った FMU と既定（陽的オイラー）を CI で比べる | 親 | CVODE 版が刻み 10 s で解析解と 1e-3 K 以内 |
| S015 | OpenFOAM の連成と収束: `run_field.py` + `field_adapter.py` を CI の OpenFOAM 12 で回し（収支・向き・独立モデル）、`solid-slab` の格子（20→40→80）と刻みの収束を見る | Sonnet/high 1 本 | CI で連成が通り、収支のずれ 1e-3 以下、空間の比 3.7〜4.3、時間の比 1.9〜2.1 |
| S016 | 監査 13: 熱 FMU の変数番号を名前で引き、Modelica 由来の FMU（既定・CVODE）でも PID 閉ループを回して C 製と比べる | 親 | 失敗する CI で再現してから直し、CI で通る |
| S017 | CVODE 版の FMU の閉ループに残る差の診断: 入力を切り替える開ループで刻みごとの誤差を見る | 親 | 誤差の入り方を数字で示し、原因の推定を記録 |
| S018 | preCICE の連成の Room を Modelica 由来の FMU（既定・CVODE）にも替えて CI で回す | 親 | 3 つの FMU とも定常値と一致 |
| S019 | 教材本文の事実の更新: `book/` と CONTRIBUTING.md・hostinger.md の古いコマンド・パス（`.venv-integration` など）を今の手順に、CI で実行済みになった「未実行」を結果に（推敲はしない）。今も未実行のものは残す | Sonnet/high 1 本 | 本文と演習の数字が出典（run の ID、作業記録）と一致、`build_slides.py` 384 枚、リンク切れ 0 |
| S020 | preCICE の OpenFOAM adapter: 実 CFD（固体の熱伝導）と熱 FMU を adapter で連成し CI で実行（系統と版の選択は [ADR-0004](../adr/0004-precice-openfoam-esi.md)） | Sonnet/high 1 本 | CI で adapter がビルドでき、連成が完走し、収支・独立モデルと一致 |
| S021 | スライドの UI の試験（Playwright、7 件）を CI の `browser` ジョブに。Playwright の版を `requirements-browser.txt` で固定 | 親 | CI で 7 件合格 |
| S022 | 今日のコードの自己レビュー（`ponytail-review`）と指摘の修正（連成の駆動部が片方の失敗で 10 分待つ、照合の定数の重複） | 親 | 指摘ごとに試験か CI で確かめる |
| S023 | Julia・Go・Zig から C 製の熱 FMU の共有ライブラリを直接呼ぶ例（教材の資産を他の言語から使う） | 親 | CI の lang で解析解と 1e-9 K 以内 |
| S024 | Elixir・Gleam から C の NIF 経由で熱 FMU を呼ぶ（5 言語すべてで教材の FMU を使える） | 親 | CI の lang で解析解と 1e-9 K 以内 |
| S025 | 外部ライブラリ Buildings（`Buildings.Examples.SimpleHouse`）を CI の OpenModelica で実行、時間が残れば Rumoca（`Decay.mo`）も CI で実行（版を固定、基準は結果を見る前に決める） | Sonnet/high 1 本 | CI で SimpleHouse が 1 日実行でき物理の基準を満たす。Rumoca が解析解と一致 |
| S026 | 締め: 計画の冒頭に到達点と判断待ちをまとめ、README の `precice` の行を S018 に合わせる。取りやめた試み（mise の `fetch_from_github: false`）を記録 | 親 | 文書の検査が通る |
| S027 | ユーザーの判断の反映: ライセンスを Apache-2.0（`LICENSE`、ADR-0005、各文書とマニフェスト）、yomiyasu を外す、運用（管理役・1 件ずつ・並行なし）を CLAUDE.md に、HANDOFF の remote の記述 | Sonnet/high 1 本 | `LICENSE` と ADR、「未決定」の記述が無い、`mise run check` と `rust:test` が通る |
| S028 | 監査 9 の PID の統合: `hvac_capstone` の内蔵 PID を `extended.PID` に寄せる（教材の数値が変わってよい。ユーザーの判断） | Sonnet/high 1 本（次に渡す） | 本文・演習・`data/hvac/` の数値が新しい結果と一致、試験が通る |
| S029 | 小さな修正: `fetch_reference_fmu.py` の `download()` が、読み取りの途中の `TimeoutError` と `ConnectionError` も取り直す（CI の `fmi` が落ちた事実から） | Sonnet/high 1 本 | 失敗する試験が通り、CI が通る |
| S030 | yomiyasu（日本語の推敲）を章・演習・入口の文書に必要最小限で当てる（ユーザーの 2026-11-19 の指示）。7 人のワーカーを持ち分で分けて並列に走らせ、統合役が検査・事実の直し・文書を行う | Sonnet/high 7 本（並列）+ 統合役 | 意味・数値・見出し・コード・リンクが変わらない、`build_slides.py` が 36 章 384 枚のまま、`mise run check` が通る |
| S031 | 全体監査（`ponytail-audit`。ユーザーの指示で Sonnet / high）。コードは変えない | Sonnet/high 1 本 | 報告が `doc/audit/` にコミットされる |
| S032 | 監査 1: セッション記録の伏せ字の穴（環境変数・JSON・Bearer・秘密鍵）と `finish-session` の `LEAK` | Sonnet/high（並列） | 作り物の値 11 形が消える試験が通る |
| S033 | 監査 3・4・7・13: OpenFOAM の検査の NaN、`precice-slab/run.py` の待ち、ZeroDivisionError、`heater.py` のパス | Sonnet/high（並列） | 失敗する試験 8 件が通る |
| S034 | 監査 5・8: 本文のコマンドの import と試験件数 | Sonnet/high（並列） | `tests/test_book_commands.py` が通る |
| S035 | 監査 9・10: CI の `timeout-minutes`・pipefail・OpenModelica の鍵の指紋 | Sonnet/high（並列） | `tests/test_ci_workflow.py` が通り、CI の 12 ジョブが緑のまま（CI 未確認） |
| S036 | 監査 11・12: 試験の一時フォルダ、`check_docs.py` の試験と空白入りリンク | Sonnet/high（並列） | `tests/test_check_docs.py` が通る |
| S037 | 統合: S031 の文書、索引・計画・README の更新、`validate_repository.py` の除外の試験、全体の検査と manifest | Sonnet/high（統合役） | `mise run check`・`lang:test`・`check_docs.py` が通る |
| S038 | セッション記録の伏せ字に機械の名前（`<host>`）と利用者固有の語（`redact-extra.txt`）を足す | Sonnet/high 1 本 | 6 試験（作り物の値）が通り、既存 3 試験と合わせて 9 件 |
| S039 | 設計判断（ADR）・手順・現状報告に yomiyasu を必要最小限で当てる。STATUS の事実の食い違いを直す | Sonnet/high 1 本 | 意味が変わらず、`check_docs.py`・`validate_repository.py` が通る |
| S040 | 今日の S032〜S037 の差分の `ponytail-review`。再現できた指摘だけ直す | Sonnet/high 1 本 | 報告が `log/review/` にコミットされる |
| S041 | レビューの残りの修正（伏せ字の遅さ・引用符内の空白、`check_docs.py` の href、CI の apt 取得の止まり）、事実の食い違い、共有ファイルと全体の検査 | Sonnet/high（統合役） | `mise run check`・`lang:test`・`check_docs.py` が通る。CI は push 後 |
| S042 | S030・S039 の「書き手に確かめたい点」のうち、事実で確かめられるものだけを直す。本文のコマンドを実行して数値を照合 | Sonnet/high 1 本 | 直した文ごとに根拠、`build_slides.py` が 384 枚のまま、`mise run check` が通る |
| S043 | CI の `openfoam` の apt の取得（run 44454478529）。やり直しの前に取得元のミラーを替える。回数と上限の見直し | Sonnet/high 1 本 | `tests/test_ci_workflow.py` の合成の試験（直す前に落ちる）、`mise run check`。CI は push 後 |
| S044 | CI の `precice-openfoam`（run 44457222808）。外部のスクリプトの取得で HTML を受け取り root の bash に流した。取得して先頭を確かめてから動かし、違えば状態・先頭 20 行をログに出す（取り直しで直るとは限らない） | Sonnet/high 1 本 | `tests/test_ci_workflow.py` の静的な検査と偽の curl の試験（直す前に落ちる）、`mise run check`。CI は push 後 |
| S045 | 今日（2026-11-19）の締め。S044 を含む run 44458511976 の結果を計画・README・STATUS・作業記録に事実どおり書き、S030〜S045 の表・CI の 5 回の run・判断待ちを 1 枚にまとめる。コードは変えない | Sonnet/high 1 本 | `mise run check`・`validate_repository.py`・`check_docs.py` が通り、CI の欄が run の ID と一致 |
| S046 | 2026-11-19 午後のユーザーの判断（作者メールを noreply に、任意の Python の許可を deny に、監査・レビューの既定を Sonnet / high に）を CLAUDE.md・finish-session・計画・ADR-0006 に反映。コードは変えない | Sonnet/high 1 本 | `mise run check`・`validate_repository.py`・`check_docs.py` が通り、コミットの作者メールが noreply |
| S047 | 本編の作業計画 [book.md](book.md)。36 章の棚卸し、章の型、作業パッケージ P0〜P15（第 1a 波は骨格 P0、第 1b 波は 7 体）、品質の約束。本文は変えない | Sonnet / high | 完了 |
| S052 | 図解の外部スキルを監査のうえ部分導入する。`frontend-slides`・`visual-explainer`（Google Fonts の埋め込みを消す）を `.claude/skills/` に、`excalidraw-diagram-skill` はコミットしない。置き場所 `book/figures/explainers/` と外部 URL の検査（`check_docs.py`）、CLAUDE.md の運用（CPU 60%・サブエージェント 1 体）。本文は変えない | Sonnet/high 1 本 | `tests/test_check_docs.py` と `check_docs.py`・`validate_repository.py` が通り、manifest が verify を通る |
| S053 | 章ごとの marimo ノートブックの骨格。`src/marimo/chNN_<slug>.py`（スライド・解説へのリンク・図・対話・`.mo` の実行）を 09・10 章で作り、図解 HTML 1 枚ずつ、`requirements-marimo.txt`・`mise run marimo:check`・CI の `marimo` ジョブ・`tests/test_marimo_notebooks.py`。本文は演習の節に 1 行だけ足す。計画（book.md・章のテンプレート・引き継ぎの雛形）に「章ごとにノートブックと図解 1 枚」を足す | Sonnet/high 1 本 | core の新しい試験が通り、手元で 2 本がスクリプトとして動き、CI の `marimo` ジョブと `openmodelica` の最後の step が通る（CI は親が確認） |
| S054 | 図解の道具立て。ユーザーの判断 13 件（2026-12-02）を実現する。Node 24.23.0（`mise.toml`・`mise.lock`）、`playwright-core` 1.64.1（`.claude/skills/visual-explainer/package.json`）、レンダラ `kit/render.mjs` で 09・10 章の図解を `.src.html` から作り直し（CLI の model と `--open` を止める 2 行のパッチ）、Excalidraw の図を 1 枚ずつ（自前の `scripts/render_excalidraw.py`、0.18.1 固定）。`explainers:build`・`check`・`excalidraw`、CLAUDE.md・スキルの制限・THIRD_PARTY_NOTICES を直す。README の枚数 384→389 | Sonnet/high 1 本 | 手元で 2 本の描画の検査が通り、同じ入力から同じ出力になり、核の新しい試験が通る（CI は親が確認） |
| S055 | 本編 P3 の 14 章（蒸気サイクルの収支と ClaRa）。章を型に組み直し、`fig_rankine_balance.py`・図 2 枚・演習 6 問・marimo ノート（実行できる `.mo` が無いと明記）・図解と Excalidraw。比エンタルピーは与えた値で、物性ライブラリは入れない。15 章は S056 | Sonnet/high 1 本 | `build_figures.py --check` 差 0、型・ノートの試験、`validate_repository.py`・`check_docs.py` が通り、図解の描画の検査が通る（CI は親が確認） |
| S056 | 本編 P3 の 15 章（VCLib と VCLibPy：ヒートポンプの COP）。章を型に組み直し、`fig_heat_pump_cop.py`・図 2 枚・演習 6 問・marimo ノート（実行できる `.mo` が無いと明記）・図解と Excalidraw。冷媒の物性は載せず、eta_II=0.4 などは演習用の仮定と明記。S055 の後始末 1 件。P3 がそろう | Sonnet/high 1 本 | `build_figures.py --check` 差 0、型・ノートの試験、`validate_repository.py`・`check_docs.py` が通り、図解の描画の検査（ライトとダーク）が通る（CI は親が確認） |
| S057 | 本編 P4 の 28 章（PID・オンオフ・1 ステップ MPC：同一プラントでの比較）。章を型に組み直し、`fig_controls_step.py`・図 2 枚・演習 6 問・marimo ノート（`# no-mo:`）・図解と Excalidraw。制御則は `extended.py` を import して書き直さない。スライド枚数の記載を 397 に。P4 がそろう | Sonnet/high 1 本 | `build_figures.py --check` 差 0、型・ノートの試験、`validate_repository.py`・`check_docs.py` が通り、図解の描画の検査（ライトとダーク）が通る（CI は親が確認） |
| S058 | 本編 P5 の 33 章（検証・推定・感度・不確かさ：一室の利得と 1R1C の同定）。章を型に組み直し、`fig_identification.py`・図 4 枚・演習 6 問・marimo ノート（`# no-mo:`）・図解と Excalidraw。`estimate_gain` は `learning.py` を import して書き直さない。スライド枚数の記載を 400 に。CLAUDE.md の yomiyasu の版を 3.4.1 に。P5 がそろう | Sonnet/high 1 本 | `build_figures.py --check` 差 0、型・ノートの試験、`validate_repository.py`・`check_docs.py` が通り、図解の描画の検査（ライトとダーク）が通る（CI は親が確認） |
| S059 | 本編 P6 の 05 章（ODE・DAEと数値計算）。章を型に組み直し、`fig_numerics.py`（`basics.simulate` を import。図ごとの関数で、08 章が足せる形）・図 2 枚・演習 6 問と発展 1 問・marimo ノート（RC の `.mo` を実行、CI の記録 2.72e-6 V と照合）・図解と Excalidraw。スライド枚数の記載を 404 に。08 章は S060、01 章は S061 | Sonnet/high 1 本 | `build_figures.py --check` 差 0、型・ノートの試験、`validate_repository.py`・`check_docs.py` が通り、図解の描画の検査（ライトとダーク）が通る（CI は親が確認） |
| S060 | CI の `precice-openfoam`（run 44463295341 の deb 6 個の取得失敗）。ESI の deb のキャッシュ（`actions/cache/restore`・`save` v6、保存は入れた後だけ）と、取得失敗時の `partial/` の診断（`APT_FAIL_HOOK`）。やり直しは足さない。CLAUDE.md の同時の上限を 3 体に | Sonnet/high 1 本 | `tests/test_ci_workflow.py` の静的な検査とスクリプトの合成の試験（先に失敗させる）。CI は push 後（1 回目 = 外れて保存、2 回目 = 当たる。親が確認） |
| 随時 | README / HANDOFF / FILES の現状合わせ、manifest の再生成 | 親 | `scripts/handoff.py verify` |

サブエージェントの決まりは [CLAUDE.md](../../CLAUDE.md) の「6. 管理役とサブエージェント」。

## 5. 進捗

| 日付 | S | 状態 | 成果 | 残り |
| --- | --- | --- | --- | --- |
| 2026-11-08 | S001 | 完了（main にマージ・push） | `main` ブランチ作成、worktree `.git-worktree/s001-rebuild-plan`、この計画、CLAUDE.md、ADR-0001、[監査報告](../audit/2026-11-08-ponytail-audit.md)（Must 2 / Should 10 / Nice 2、約 180 行削減可） | main への `--no-ff` マージと push（主 checkout の README 差分の扱いをユーザーが決めてから） |
| 2026-11-08 | S002 | 完了（main にマージ・push） | `docs/` → `book/`（`git mv`、40 ファイル）。参照 55 箇所（37 ファイル）を更新。`build_slides.py` と `build_catalog.py` の再生成は差分なし。core 46 件（前後同数）、`validate_repository.py` 0 errors、相対リンク切れ 0 件。[セッション文書](../sessions/S002-docs-to-book/解説書.md) | main への `--no-ff` マージと push |
| 2026-11-08 | S003 | 完了（main にマージ・push） | 3 スキル（start / finish / session-docs）、セッション記録のフック、`.claude/settings.json`、CLAUDE.md の 1・5 節。core 46/0/0、リンク切れ 0、render の問題 0 | セッション記録を `log/sessions/` にコミットするかはユーザーの判断待ち |
| 2026-11-08 | S004 | 完了（main にマージ・push） | 片付け: FMI 試験 2 本を ROOT 基準にし、`controls/local.py` と試験 4 件を削除（core 46 → 42）。移動: `examples/` `exercises/` `reports/` を 126 ファイル `git mv`（`src/{Python,Rust,C,Modelica,OpenFOAM}`、`book/exercises/`、`doc/{reports,research,setup}/`、`data/fmi/`）。core 42・fmi 9・ssp 5・protocols 7・Rust は移動の前後で同じ、`validate_repository.py` 0 errors、相対リンク切れ 0。[セッション文書](../sessions/S004-src-layout/解説書.md) | main への `--no-ff` マージと push |
| 2026-11-08 | S005 | 完了（main にマージ・push、CI run 42458773915 で 7 ジョブ成功） | 監査 Must 2 件（BACnet のポート 0、`handoff.py` の root 固定）と 3・5・6・7・8・11・12・14、9 の一部、小さな指摘 3 件を直した（失敗する試験で再現してから、1 件 1 コミット）。OpenFOAM の交換は `field_adapter.py` 1 本（CFD 内向き正、時刻は終了時刻）。core 42 → 45、protocols 7 → 8、fmi 9・ssp 5 は同じ、Rust 5 → 3（玩具 main.rs の 2 件を削除）。[セッション文書](../sessions/S005-audit-fixes/解説書.md) | 9 の PID 統合（数値が変わる）、13 の変数番号。CI に fmi・protocols・browser の job |
| 2026-11-08 | S006 | 完了（main にマージ・push） | 調査記録 `doc/research/integrations-2026-11-08.md`、ADR-0002。preCICE を連成の標準に、ESP32 は Modbus RTU 読み取り専用、FlowDesigner 保留、MuJoCo・Isaac は今は採らない | 最小例は S008。この機械に OpenFOAM・preCICE・GPU・シリアル無し |
| 2026-11-08 | S007 | 完了（main にマージ・push） | 5 言語の例、`mise.toml`・`mise.lock`（49 件）、`ci.yml`（core・lang）、`validate_all.py --lang`、ADR-0003。手元で core 46/0/0、lang 1/0/0、5 言語の最大差 0.0 | CI run 42456943240 は core・lang とも成功。Rust・FMI ジョブは S004 の後 |
| 2026-11-08 | S008 | 完了（main にマージ・push） | `src/Rust/esp32-modbus`（単体試験 7 件、riscv32imc の no_std ビルド）、CI の rust ジョブ、`mise run rust:test` | 実機（基板・RS-485）での確認、esp-hal の `main` |
| 2026-11-08 | S009 | 完了（main にマージ・push） | CI に rust（fmi-feedthrough と実 FMU）・fmi（FMI 9・SSP 5）・protocols（7）の各ジョブ、`mise run fmi:test`。手元で core 42、FMI 9、SSP 5、protocols 7、Rust 実 FMU 1 | CI run 42457703276 で 5 ジョブ成功 |
| 2026-11-08 | S010 | 完了（main にマージ・push） | `src/Python/precice/`（設定 XML、室の設定、ヒーター、`run.py`）、CI の `precice` ジョブ。run 42457940336 で 362 行、T_end 297.316666667 K、解析値との差 5.68e-14 K | 手元での実行（preCICE 本体の導入はユーザーの判断）、OpenFOAM の adapter との連成 |
| 2026-11-08 | S011 | 完了（main にマージ・push） | CI の `openfoam` ジョブ、`src/OpenFOAM/solid-slab/check.py` と core 試験 3 件。run 42458286935: 100 s で解析解との差 0.1124 K・1 次元モデルとの差 4.9e-4 K、定常で 0.001 K | 格子と刻みの収束、adapter との連成 |
| 2026-11-08 | S012 | 完了（main にマージ・push） | CI の `openmodelica` ジョブ、`src/Modelica/verify.mos`・`verify_results.py`、core 試験 2 件。run 42459071712: checkModel 8 件、解析解との差 RC 2.7e-6・ばね 1.2e-5・熱 3.6e-4 K、部品版と方程式版 0〜4e-4、FMU は陽的オイラーと 5.68e-14 K で一致（刻み 10 s で解析解と 0.96 K、1 s で 0.0924 K） | FMU の積分法の比較、Modelica 由来 FMU での閉ループ |
| 2026-11-08 | S013 | 完了（main にマージ・push、236b72e） | README（構成・mise・CI の 7 ジョブ・検証済みの範囲を実行した/合成 fixture/loopback/未実行に分け、英語の要約とバッジ）、HANDOFF（worktree + mise + CI）、FILES（リンク先はすべて追跡ファイル）、STATUS（先頭に再構築後の表）。core 48 件、リンク切れ 0。数字の出典は CI run 42458773915・42457940336・42458286935 と作業記録。[セッション文書](../sessions/S013-readme-refresh/解説書.md) | S012（OpenModelica）の結果の反映 |
| 2026-11-08 | S014 | 完了（main にマージ・push） | `verify.mos` に CVODE 版の FMU、`verify_results.py` に照合。run 42459651986: CVODE 版は刻み 10 s で解析解と 5.79e-4 K（既定のオイラー版は 0.96 K） | Modelica 由来 FMU での閉ループ・preCICE 連成 |
| 2026-11-08 | S015 | 完了（main にマージ・push） | CI run 42460522590（feature ブランチ、8 ジョブ成功）: 連成 3000 s で収支のずれ 9.7e-6、0D は 302.793333 K まで単調上昇、独立モデルとの差 7.5e-5 K。収束は空間の比 3.970・3.910、時間の比 2.002・2.001。実ツールで分かったこと: 再開した foamRun は開始時刻の wallHeatFlux を書き直す。[セッション文書](../sessions/S015-openfoam-coupling/解説書.md) | 複数面のパッチでの面の並び順、preCICE の OpenFOAM adapter |
| 2026-11-08 | S016 | 完了（main にマージ・push） | `ThermalFMU` が変数番号を名前で引き、Modelica 由来の FMU を受け付ける。`ThermalPlant.mo` に初期温度 `T0`。run 42460560782: 閉ループの C 製との差はオイラー版 0.0239 K（オイラー法の閉ループと差 0）、CVODE 版 0.0127 K | CVODE 版の 0.0127 K の原因、Modelica 由来 FMU での preCICE |
| 2026-11-08 | S017 | 完了（main にマージ・push） | `verify_results.py` に診断（合否に入れない）。run 42460846215: CVODE 版は切り替え前 3e-4 K 以下、切り替えの刻みで −0.042 K、以後 0.903 倍ずつ減衰（植物の係数 0.905）。既定版は陽的オイラーの誤差の形 | 原因の確定（OpenModelica の FMU の実装を読む） |
| 2026-11-08 | S018 | 完了（main にマージ・push） | `openmodelica` から `precice` へ FMU を artifact で渡し、`run.py` が FMU のパスを受ける。run 42461793763: C 製・Modelica 既定・CVODE とも定常値との差 5.68e-14 K。Modelica の FMU は入力 TEnv が既定 0 K だったので設定で明示 | なし |
| 2026-11-08 | S019 | 完了（main にマージ・push） | 本文・演習 34 か所（古いパス・コマンド 10、OpenModelica 17、OpenFOAM・preCICE 7）、CONTRIBUTING.md 4 か所、hostinger.md を過去の記録に。`.venv-integration` の残り 0、36 章 384 枚を再生成、リンク切れ 0。数字は S010〜S016 の run ID と作業記録から。[セッション文書](../sessions/S019-book-facts/解説書.md) | 外部ライブラリ（Buildings）・OMPython・Rumoca・BOPTEST・実機は未実行のまま |
| 2026-11-08 | S020 | 完了（main にマージ・push） | [ADR-0004](../adr/0004-precice-openfoam-esi.md)。`src/OpenFOAM/precice-slab/`、CI の `precice-openfoam` ジョブ。run 42463173336: adapter v1.4.0 が ESI の OpenFOAM v2606 でビルドでき、2000 窓を完走、室温 308.944657 K、独立モデルとの差 9.9e-12 K（室）・5.1e-10 K（固体）、固体の収支 4.8e-11。参考ジョブ（run 42463390822）で Foundation 12 の apt ではビルドのヘッダが無く止まることを確認。[セッション文書](../sessions/S020-precice-openfoam/解説書.md) | 複数面のパッチでの面の並び順、Foundation 12 をソースから入れてのビルド |
| 2026-11-08 | S021 | 完了（main にマージ・push） | CI の `browser` ジョブ（Playwright 1.64.1、Chromium、Noto CJK）、`requirements-browser.txt`、`mise run browser:test`。run 42462334376: 9 ジョブ成功、ブラウザ 7/7 | 実プリンタ・実モバイル・OS clipboard |
| 2026-11-08 | S022 | 完了（main にマージ・push） | 指摘 3 件（採用 2・保留 1）。`run.py` の `wait_both`（core 3 件）、`verify_results.py` の定数を 1 か所に。run 42463028651: 9 ジョブ成功、数値は不変 | 独立のレビュアーでの見直し |
| 2026-11-08 | S023 | 完了（main にマージ・push） | `src/Julia/thermal_fmu.jl`（ccall）、`src/Go/thermal_fmu/`（cgo の dlopen）、`src/Zig/thermal_fmu.zig`（直接リンク）、`tests/test_lang_fmu.py`（lang）。run 42463518569: 3 言語とも 60 刻みで解析解と 1e-9 K 以内、最終 343.02606239116665 K | Elixir・Gleam からの呼び出し（NIF が要る） |
| 2026-11-08 | S024 | 完了（main にマージ・push） | `src/C/thermal-fmu-nif`（NIF）、`thermal_fmu_nif.erl`、`src/Elixir/thermal_fmu.exs`、`src/Gleam/thermal_fmu/`、`tests/test_lang_fmu.py` に 2 言語。手元で 5 言語とも最終 343.02606239116665 K。CI run 42465532762 の lang で 5 言語とも合格（同じ run の precice は github.com の 504） | Modelica 由来の FMU への同じ呼び方 |
| 2026-11-08 | S025 | 完了（main にマージ・push） | CI の `buildings`・`rumoca` ジョブ（12 ジョブ、run 42466555449 の 2 回目の試行で全成功。1 回目は github.com の 504）。Buildings v12.1.0（commit 固定、MSL 4.0.0）の SimpleHouse: checkModel 成功、1 日を 12 秒、室温 19.84〜22.00 ℃、暖房はヒステリシスどおり、壁の収支 C ΔT 1.403e7 J と積分 1.405e7 J。Rumoca v0.10.4（SHA-256 固定）: Decay.mo の解析解との差 1.9e-7。最初の run で放熱器の Q_flow の符号の想定が逆だったと分かり直した（閾値は不変）。[セッション文書](../sessions/S025-buildings-rumoca/解説書.md) | 年間・他の Buildings のクラス・参照結果との比較、Rumoca の大きなモデル |
| 2026-11-08 | S026 | 完了（main にマージ・push） | 計画の 0 節（到達点と判断待ち）、README の `precice` の行、ADR-0003 の付記（mise-action の `fetch_from_github: false` は github.com の 504 を避けられなかった、run 42467004656） | なし |
| 2026-11-08 | S027 | 完了（main にマージ・push） | ライセンスを Apache-2.0 に（`LICENSE` は apache.org の全文、SHA-256 `cfc7749b…`。[ADR-0005](../adr/0005-license-apache-2.md)。GPL・LGPL・BSD・MIT の第三者のものは元のまま。GPL 由来のファイルを含むことの扱いなどは【未確認】）。README・HANDOFF・CONTRIBUTING・THIRD_PARTY_NOTICES・Cargo.toml・gleam.toml を直した。yomiyasu を外し、CLAUDE.md の 6 節を管理役と 1 件ずつに。[セッション文書](../sessions/S027-decisions/解説書.md) | S028（PID の統合） |
| 2026-11-08 | S028 | 完了（main にマージ・push） | 監査 9 の PID: `extended.PID` に `out_max` を足し、`hvac_capstone` の内蔵の PID を消した。違いは `tests/test_pid_unify.py`（直す前に失敗）で示した（初回の微分のキック 0.8 kW、飽和の出力）。PID の電力量 46.6288 → 46.5742 kWh、逸脱 67.9816 → 68.3044 K h（他の 2 方式は同じ）。CI run 42473292270 で 12 ジョブ成功。[セッション文書](../sessions/S028-pid-unify/解説書.md) | — |
| 2026-11-08 | S029 | 完了（main にマージ・push） | `download()` が読み取りの途中の `TimeoutError`・`ConnectionError` も取り直す（main の run 42472901473 の `fmi` が `response.read()` のタイムアウトで落ちた）。試験 3 件を足し、直す前に 2 件が落ちることを確認。ADR-0003 に 1 行。main の run 42474954787 で 12 ジョブ成功。[セッション文書](../sessions/S029-fetch-timeout/解説書.md) | — |
| 2026-11-19 | S030 | 完了（main の 2826227 にマージ・push）。CI: run 44449999172 は 10 ジョブ成功、`openfoam` と `precice` がインストールの step で 17〜18 分止まり、親が取り消した（cancelled。この版の ci.yml に timeout は無かった） | 章 14・演習 9・README・HANDOFF・book/index.md の 1〜数行ずつを推敲（記録は `doc/yomiyasu/`）。事実の直し: README の古い記述 2、08 章の「静的確認のみ」と CI 実行済みの食い違い、34 章の演習の文。コードブロックの前後の空行を足し、スライドは 384 枚のまま不変。CLAUDE.md の 6 節を並列可に。書き手に確かめたい点は解説書の「次回」。[セッション文書](../sessions/S030-yomiyasu-book/解説書.md) | 書き手の確認 |
| 2026-11-19 | S031 | 完了（main にマージ） | 監査 13 件（高 1・中 5・低 7、再現済み 8）。前回の指摘 14 件と小さな 4 件はすべて直っていた。[監査報告](../audit/2026-11-19-ponytail-audit.md)、[セッション文書](../sessions/S031-audit/解説書.md) | 指摘 2・6 の判断 |
| 2026-11-19 | S032 | 完了（main にマージ） | 監査 1。`REDACTIONS` の汎用の規則を直し（先頭の `\b` を外す）、Bearer と秘密鍵の規則を足した。作り物の値 11 形のうち、直す前は 10 形が残り `leftovers` も空だった。直した後は漏れ 0、hook の試験 3 件。`finish-session` の `LEAK` に同じ 3 形（`grep -niE`）。公開済みの 2026-11-08 の記録に新しい検査をかけて 0 件。[セッション文書](../sessions/S032-redaction-holes/解説書.md) | 8 文字未満・空白入りの値は対象外 |
| 2026-11-19 | S033 | 完了（main にマージ）。CI: run 44451724135 で `openfoam`・`precice-openfoam` が成功 | 監査 3・4・7・13。`field_adapter.numbers()` で NaN・inf を `ValueError` にし（3 つの検査と `coupling.jsonl` も）、`precice-slab/run.py` が `wait_both` を使い、`drift_ratio()` で ZeroDivisionError を避け、`heater.py` の設定パスをファイル基準に。失敗する試験 8 件（直す前に全部落ちた）。[セッション文書](../sessions/S033-openfoam-checks/解説書.md) | 実 OpenFOAM・実 preCICE の run で、実 `room.csv` が `number()` を通ること |
| 2026-11-19 | S034 | 完了（main にマージ） | 監査 5・8。第 8 章と演習 5 の import を `cd src/Python/examples && python3 -c 'import basics; …'` に（本文の数値と一致）、`tests/test_book_commands.py`（2 件）を足した。README・STATUS の試験件数に日付を付けた。[セッション文書](../sessions/S034-book-commands/解説書.md) | 件数は S037 で 109 に更新 |
| 2026-11-19 | S035 | 完了（main にマージ）。CI: run 44451724135 で `openmodelica`・`buildings`（鍵の指紋の照合）が成功し、`timeout-minutes: 10` が `precice` の停止を 10 分で切った | 監査 9（一部）・10。全 12 ジョブに `timeout-minutes`（10〜30 分）、パイプのある 8 step に `shell: bash`（pipefail）、OpenModelica の apt 鍵の指紋の照合（2 ジョブ）。`tests/test_ci_workflow.py` 3 件。直す前の ci.yml には 22 件の指摘。actionlint 警告 0。[セッション文書](../sessions/S035-ci-hardening/解説書.md) | `precice` は apt の取得の停止で cancelled（S041 が手当て、CI で未確認）。OpenFOAM の鍵の指紋【未確認】、Foundation の `signed-by`、動く tag の固定 |
| 2026-11-19 | S036 | 完了（main にマージ） | 監査 11・12。`dir=ROOT` の 5 か所を外し（再発を数える試験）、`check_docs.py` が空白入りのリンクを切れとして報告する。`tests/test_check_docs.py` 4 件。[セッション文書](../sessions/S036-test-hygiene/解説書.md) | `check_docs.py` は `book/` を見ない |
| 2026-11-19 | S037 | 完了（main にマージ） | 統合。S031 のセッション文書、索引・計画・README・STATUS の更新、解説書の監査報告をリンクに、`validate_repository.py` の `log/sessions/` 除外の試験 1 件。`mise run check` は core 109 件合格・FAIL 0・SKIP 0、`lang:test` 2 件 OK。組み合わせで落ちたものは無し。[セッション文書](../sessions/S037-audit-wrap/解説書.md) | 判断待ち 2 点（指摘 2・6）。CI: main ca46385 の run 44451724135 は 11 ジョブ成功、`precice` が cancelled（「libprecice 3.4.1 を入れる」の apt の取得で 10 分、同じ deb の `precice-openfoam` は 77 秒で成功）、全体の結論は cancelled |
| 2026-11-19 | S038 | 完了（main にマージ） | `_host_names()`（ホスト名・WSL のディストリビューション名・Windows の機械名を `<host>`）、`\\wsl.localhost\<名前>\` の規則、`log/local/redact-extra.txt`（コミットしない）。作り物の値の試験 6 件を足し、直す前に 4 件が落ちた。9 件が通る。[セッション文書](../sessions/S038-redact-host/解説書.md) | 3 文字のホスト名は他の語の一部も消す。`redact-extra.txt` は書かないと効かない |
| 2026-11-19 | S039 | 完了（main にマージ） | ADR・STATUS の読点 4 件（残りの lint 候補は意味を担う語として残した）、STATUS の事実 2 件（ブラウザ試験は CI に入った、12 ジョブ）。[セッション文書](../sessions/S039-yomiyasu-docs/解説書.md) | 書き手に確かめたい点（S041 で FILES・STATUS の 2 点は直した。REQUIREMENTS は判断待ち） |
| 2026-11-19 | S040 | 完了（main にマージ） | S032〜S037 の差分をレビュー。指摘 6 件（採用 1: `test_ci_workflow.py` の `- run:` で始まる step を読み飛ばす穴、保留 5）。変異 8 通りで新しい試験が落ちることを確認。run 44451724135 の `precice` の停止を調べた。[報告](../../log/review/2026-11-19-s040-review.md)、[セッション文書](../sessions/S040-review/解説書.md) | 指摘 3・4・6 と `precice` の手当ては S041 |
| 2026-11-19 | S041 | 完了（main にマージ） | 指摘 3（メールの規則: 20,000 字で 0.49 秒 → 0.02 秒）と 4（引用符内の空白）を失敗する試験で再現して直した。指摘 6（HTML の href の空白）も直した。CI の `apt-get install` は `scripts/apt-install.sh`（取得だけ `sudo timeout -k` で切って 3 回までやり直す）を通す形にし、5 ジョブの `timeout-minutes` を延ばした（静的な試験 2 件）。FILES の ADR の一覧、STATUS の見出しを直した。`mise run check` は core 113 件合格・FAIL 0・SKIP 0。[セッション文書](../sessions/S041-review-wrap/解説書.md) | **CI（run 44454478529）: 11 ジョブ成功、`openfoam` は遅いミラーで取得が 3 回とも時間切れになり failure、`precice` は成功**（手当ては動いたが同じミラーを叩くだけで、S043 が直す）。指摘 5（Foundation の鍵の `signed-by`）。判断待ち（指摘 2・6、REQUIREMENTS） |
| 2026-11-19 | S042 | 完了（main にマージ）。CI: run 44457222808（main e89f091）は 2 回の試行とも 11 ジョブ成功、`precice-openfoam` が ESI のスクリプトの取得で HTML を受け取り failure（S044）。S044 を含む run 44458511976（main 222c1d4）で 12 ジョブ成功 | S030・S039 の確かめたい点のうち 9 件を直した（21 章の述語、12 章の主語、15 章の COP の分母、32 章の「代わりに」、演習 24・33、20・23・24・25 章のヒント、README 29 行、ADR-0004 18 行）。本文のコマンド 5 本を実行して数値と一致（食い違い 0）。`mise run check` は core 113 件合格・FAIL 0・SKIP 0。[セッション文書](../sessions/S042-book-open-points/解説書.md) | 演習 13 の問いと解答のずれ、「契約」の語など書き手の判断は残した。CI は S043 の push と同じ run で確かめる。判断待ち（指摘 2・6、REQUIREMENTS） |
| 2026-11-19 | S043 | 完了（main にマージ）。CI: run 44457222808 は 2 回の試行とも `openfoam` を含む 11 ジョブ成功、`precice-openfoam` だけ failure（S044 の原因）。S043 のミラーの切り替えは走らず、効果は未確認（S042 も同じ run）。S044 を含む run 44458511976 で 12 ジョブ成功したが、そこでもミラーの切り替えは走らず（「取得元を」が 0 件）、効果は未確認のまま | `scripts/apt-install.sh` が、取得が失敗または時間切れのたびに `/etc/apt/apt-mirrors.txt` の先頭へ別のミラー（archive.ubuntu.com、azure.archive.ubuntu.com の順）を priority:1 で足し、`apt-get update`（60 秒まで）してやり直す。回数は `APT_TRIES`（既定 3、`openfoam` は 5）、`openfoam` の `timeout-minutes` は 30→40。ミラーの一覧の形は runner-images の `configure-apt-sources.sh` で確認（ログの 152 B と一致）。偽の sudo・timeout・apt-get の合成の試験（直す前に 2 件が落ちる）。実際の runner・apt・ミラーでは未実行。[セッション文書](../sessions/S043-apt-mirror-fallback/解説書.md) | runner の実機の `apt-mirrors.txt` の中身【未確認】。`openfoam12` の `--no-install-recommends` は未検討。判断待ち（指摘 2・6、REQUIREMENTS） |
| 2026-11-19 | S044 | 完了（main の 222c1d4 にマージ）。CI: run 44458511976（main 222c1d4）は 1 回目の試行で 12 ジョブすべて成功。新しい step は 1 回目の取得で `HTTP 200 type=application/x-sh` を受け取りスクリプトを実行できた（HTML は返らず）。`apt-install.sh` は 7 つの step で通った | `ci.yml` の「OpenFOAM v2606 を入れる」を、`add-debian-repo.sh` をファイルに取り、先頭が `#!` のシェルスクリプトと確かめてから `sudo bash` で動かす形に（違えば 15 秒おきに 3 回まで取り直し、毎回 HTTP の状態・content-type・最終 URL を出し、それでも違えば先頭 20 行を出して失敗）。静的な検査（`curl ... \| sudo bash` などの形が無いこと）と、step の断片を偽の curl（HTML / スクリプト）で動かす試験 3 件（直す前に 4 件が落ちる）。取り直しと HTML の診断の出力は、HTML が返らなかったので実 CI では走っていない（偽の curl の合成の試験のみ）。[セッション文書](../sessions/S044-esi-script-check/解説書.md) | HTML が返った原因【未確認】（再実行でも再発。取り直しで直るとは限らない。次の run のログで中身を見て判断）。スクリプトの SHA-256 固定は未導入（公式の更新で落ちる）。S043 のミラーの切り替えは実 CI で未確認 |
| 2026-11-19 | S045 | 完了（feature ブランチにコミット。main へのマージ・push は親） | 計画 0 節の到達点と判断待ち（6 件）を今日の終わりの状態に。README・STATUS の CI の行、S042〜S044 の作業記録の CI の欄を run 44458511976 の事実に合わせた。セッション文書 `doc/sessions/S045-day-wrap/`（S030〜S045 の表、CI の 5 回の run、判断待ち、次回の候補）。コードは変えていない。[セッション文書](../sessions/S045-day-wrap/解説書.md) | CI: S045 のマージ（main e3d7e9e）の run 44459563568 は 1 回目の試行で 12 ジョブすべて成功。`openfoam` と `precice` で 1 回目の取得が時間切れになり、S043 のミラーの切り替えが動いて 2 回目で通った（`openfoam` 426 秒、`precice` 256 秒、`precice-openfoam` 333 秒）。今日のセッション記録の `log/sessions/` へのコミットは親 |
| 2026-11-19 | S046 | 完了（main にマージ・push） | ユーザーの判断 6 件への回答を反映。CLAUDE.md の 1 節（作者メール）・5 節（漏洩検査）・6 節（監査・レビューを Sonnet / high）、`.claude/skills/finish-session`、`.claude/settings.json`（親が編集）、[ADR-0006](../adr/0006-subagent-defaults-author-email-python-allow.md)、計画の 0 節（run 44459563568 の結果、判断待ちの書き直し）、README・STATUS の CI の行。コードは変えていない。本編の計画は `doc/plan/book.md`（S047）。[セッション文書](../sessions/S046-decisions-1119/解説書.md) | CI: 親が追記。履歴の個人のメールと GitHub 側のメールの設定は残る |
| 2026-11-19 | S047 | 完了（main にマージ・push） | 本編の計画 [book.md](book.md)。棚卸し: 36 章 48,662 字（平均 1,352 字）、画像の埋め込み 0、mermaid 36、演習 92 問、他章へのリンク 1 行。パッケージ 16 個、波 1a・1b・2・3・4。`validate_repository.py` 0 errors、リンク切れ 0。`mise run check` は S047 では未実行（load average 24。別のリポジトリの作業による）。[セッション文書](../sessions/S047-book-plan/解説書.md) | 第 1 波（P0 骨格から）は未着手。所有者の判断 7 点は book.md の 8 節 |
| 2026-11-26 | S048 | 完了（main にマージ） | 全体監査。`validate_repository.py` が `log/local/` を読んで手元の `mise run check` が 13 件で落ちていたのを直し、セッションの 3 点セットと索引の検査を足した（core 122→124 件）。47 セッションの保存（スライド・解説書・作業記録・索引・`log/sessions/` の S 番号）を確認。[セッション文書](../sessions/S048-audit-pass/解説書.md) | 本編の P0 は次。CI と push はネットワークのある環境で未確認 |
| 2026-11-26 | S049 | 完了（main にマージ） | 本編の骨格 P0。`svgplot.py`（4 種類の図、40 KB 上限、400 点への間引き）、`build_figures.py`（`--check` のバイト比較）、`test_book_figures.py`（8 件）、`test_book_shape.py`（5 件、章末マーカー式）、章の型の雛形と引き継ぎの雛形、`slides.css` の `img`、core に 2 本を登録（124→137）。[セッション文書](../sessions/S049-book-p0/解説書.md) | 第 1b 波（P1〜P7）は未着手。他のモデルのレビューは同時実行の上限で未実施 |
| 2026-11-26 | S050 | 完了（main にマージ） | 本編 P1。10 章を 11 の H2 に組み直し、`fig_room_control.py`（イベント間の解析解）、図 3 枚と CSV、演習 10 の 5 問、`P1.md`。`svgplot` の空の `stroke-dasharray` を修正。[セッション文書](../sessions/S050-book-p1/解説書.md) | CI の 127 回・帯と一致。手元の OpenModelica 1.27.2 + MSL 4.1.0 でも 127 回（10000 秒以降 115 回）を再現。S012 の run ID と切替回数の数え方は【未確認】。第 1b 波の P2 は S051 |
| 2026-11-26 | S051 | 完了（`feature/s051-book-p2`。マージは親） | 本編 P2。09 章を 12 の H2 に組み直し、Darcy-Weisbach と Colebrook の Python モジュール、`pressure_flow.svg` と CSV 209 行、演習 5 問、`P2.md`。MSL 4.0.0 の物性・粗さで 14.6223 kg/s、手元の OpenModelica 1.27.2 + MSL 4.0.0 で 14.6235 kg/s（差 0.01% 未満）。CI の 14.6 kg/s は丸めで、run ID は【未確認】。2026-12-02 に仕上げ（まとめの 1.75 乗を 3.87 倍に直し、OMC を再実行） | 他モデルのレビューは未実施。第 1b 波の P3 以降は未着手 |
| 2026-12-02 | S052 | 完了（`feature/s052-diagram-skills`。マージは親） | 図解スキル。`frontend-slides`（4 ファイル）と `visual-explainer`（34 ファイル、Google Fonts の埋め込みと plan の読み込みを消すパッチ）を `.claude/skills/` に入れ、excalidraw は無視。`check_docs.py` に図解 HTML の外部 URL 検査を足した。[セッション文書](../sessions/S052-diagram-skills/解説書.md) | CI: 親が追記。Node が `mise.toml` に無くレンダラは未使用。判断待ちは解説書の「次回」 |
| 2026-12-02 | S053 | 完了（`feature/s053-marimo-skeleton`。マージは親） | marimo の骨格。`src/marimo/ch09_pipe_flow.py`・`ch10_room_control.py`、`_common.py`、README、図解 HTML 2 枚、`marimo` ジョブ（13 ジョブ目）、`tests/test_marimo_notebooks.py`（core +11 件）。手元の omc 1.27.2 で FluidCircuit 14.6235 kg/s（Python と 0.008%）と RoomControl 切替 127 回を再現（実行した、教材の数値の根拠にはしない）。[セッション文書](../sessions/S053-marimo-skeleton/解説書.md) | CI は親が追記（`marimo` ジョブと `openmodelica` の追加 step は CI で未実行）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S054 | 完了（`feature/s054-explainer-toolchain`。マージは親） | 図解の道具立て。Node 24.23.0・`playwright-core` 1.64.1・レンダラ（パッチ 2 行）、09・10 章の図解を `.src.html` から作り直し、Excalidraw の図 2 枚（`@excalidraw/excalidraw@0.18.1`）、`explainers:build`・`check`・`excalidraw`。手元で描画の検査が 2 本とも通り、同じ入力から同じ出力（実行した）。核の試験 +4 件。[セッション文書](../sessions/S054-explainer-toolchain/解説書.md) | CI は親が追記（Node・Chromium は CI に無い）。S053 の CI は run 46846018446、結果は 13 ジョブすべて成功（2026-12-02、親が `gh run view` で確認。`marimo` ジョブと `openmodelica` の notebook の step を初めて CI に通した）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S055 | 完了（`feature/s055-book-p3-ch14`。マージは親） | 本編 P3 の 14 章。H2 11→13、収支（ボイラ 6180 = 正味 1980 + 復水器 4200 kW、効率 32.04%）と抽気（出力 200 kW 減・建物へ 1200 kW）、図 2 枚、演習 6 問、ノートと図解（390 px で幅に収まる）。比エンタルピーは与えた値。ClaRa は実行していない（CI に無い）。核の試験は 53 件 OK（手元）。[セッション文書](../sessions/S055-book-p3-ch14/解説書.md) | CI は親が追記。15 章は S056。判断待ちは解説書の「次回」 |
| 2026-12-02 | S056 | 完了（`feature/s056-book-p3-ch15`。マージは親） | 本編 P3 の 15 章。H2 11→14、COP 3 と 2.4（補機あり）、カルノー COP 18.38 に対する固定 COP=3 の 16.32%、図 2 枚、演習 6 問、ノートと図解（ライトとダークを目で見た）。冷媒の物性なし。VCLib・VCLibPy は実行していない。核の試験は 53 件 OK（手元）。[セッション文書](../sessions/S056-book-p3-ch15/解説書.md) | CI は親が追記。S055 の CI は run 46856504455（main 0740ce9）。次は P4（28 章）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S057 | 完了（`feature/s057-book-p4-ch28`。マージは親） | 本編 P4 の 28 章。H2 11→14、P 制御の偏差 2.143 K、積分を止める PID 0.77 K と止めない PID 7.95 K の行き過ぎ、サーモスタット 124 回と 1 ステップ MPC 8457 回の切替、図 2 枚、演習 6 問、ノートと図解（ライトとダークを目で見た）。実 Modelica・実機は扱わない。核の試験は 53 件 OK（手元）。[セッション文書](../sessions/S057-book-p4-ch28/解説書.md) | CI は親が追記。次は P5（33 章）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S058 | 完了（`feature/s058-book-p5-ch33`。マージは親） | 本編 P5 の 33 章。H2 11→14、利得の誤差（最悪の和 10〜12 %、二乗和 0.0589）、損失を無視した窓の偏り（最小は 1500 s の 10.2 %）、同定 G 100.69・C 992891 と 1000 回の標準偏差 0.77 %・1.18 %、感度、保存則の残差、図 4 枚、演習 6 問、ノートと図解（ライトの 390 の全体とダークを目で見た）。合成データで実測ではない。実 Modelica・実機は扱わない。スライド 400 枚。[セッション文書](../sessions/S058-book-p5-ch33/解説書.md) | CI は親が追記。次は P6（01・05・08 章）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S059 | 完了（`feature/s059-book-p6-ch05`。マージは親） | 本編 P6 の 05 章。H2 9→13、RC の最大誤差 0.00371 V（dt = 0.02 s）・0.00185 V（0.01 s）と `dt/(2e)`、`der(x)=-1000*x` の安定の限界 0.002 s、dt = 0.02 s の増幅率 -19（陽）と 0.0476（陰）、CI の RC 2.72e-6 V との比較（手元の omc も 2.7187e-6 V。根拠にしない）、図 2 枚、演習 6 問と発展 1 問、ノート（`.mo` の RC）と図解（ライトの 390 の全体とダークを目で見た）。スライド 404 枚。[セッション文書](../sessions/S059-book-p6-ch05/解説書.md) | CI は親が追記。次は S060（08 章）、S061（01 章）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S060 | 完了（`feature/s060-ci-openfoam-cache`。マージは親） | ESI の deb のキャッシュと取得失敗時の診断。`restore` → 入れる → `save`（v6、入れた後だけ）、キーは `esi-debs-v1-ubuntu-24.04-<OpenFOAM の版>`、deb 6 個約 78 MB。`partial/` の診断を `APT_FAIL_HOOK` で毎回の失敗後に出す。やり直しは足さない。`tests.test_ci_workflow` 26 件 OK（手元、合成）。apt・実キャッシュは未実行。[セッション文書](../sessions/S060-ci-openfoam-cache/解説書.md) | CI は親が追記（1 回目 = 外れて保存、2 回目 = 当たる）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S061 | 完了（`feature/s061-book-p7-ch36`。マージは親） | 本編 P7 の 36 章（32 章は未着手）。H2 は 18 のまま型の順に、必要熱量 9.70 kW と上限 6 kW、R の掃引（R = 3 で MPC 38.21 kWh・14.10 K h）、目的関数 J の λ による入れ替わり、既存の PID 46.57 kWh・最大残差 5.3e-15 kWh は `data/hvac/` と一致、図 3 枚、演習 10 問、ノートと図解（ライトの 390 の全体とダークを目で見た）。合成の 1 室で実測ではない。熱 FMU は記録の再読み。実 Modelica・実機は扱わない。[セッション文書](../sessions/S061-book-p7-ch36/解説書.md) | CI は親が追記。次は 32 章（P7 の残り）。判断待ちは解説書の「次回」 |
| 2026-12-02 | S062 | 完了（`feature/s062-book-p6-ch08`。マージは親） | 本編 P6 の 08 章。H2 9→14、ばねの収支の残差 0.0464 J（dt = 0.01 s）→ 0.00876 J（0.002 s）と 5.29 倍の 1 次の収束、熱の収支は丸め誤差 2.56e-9 J で誤差を測れないこと、dt = 0.1 s でエネルギーが保たれ 0.2 s で 3.79 J に増えること、CI の記録（ばね 1.19e-5 m・熱 3.58e-4 K）との比較、図 3 枚、演習 6 問と発展 1 問、ノート（`.mo` の `SpringMass`・`HeatCapacity`）と図解（ライトの 390 の全体とダークを目で見た）。スライド 409 枚（08 章は 9→14）。[セッション文書](../sessions/S062-book-p6-ch08/解説書.md) | CI は親が追記。01 章は後続。判断待ちは解説書の「次回」 |
| 2026-12-02 | S063 | 完了（`feature/s063-book-p6-ch01`。マージは親） | 本編 P6 の 01 章。H2 9→13、`basics.svg` の読み方（青が Euler、赤が解析解、最大の差 0.00371 V は図の縦で約 0.7 px）、t = 1 s の 0.63583・0.63212 V、章の地図、演習 5 問と発展 1 問、ノート（`# no-mo:`）と図解（ライトの 390 の全体とダークを目で見た）。新しい図のモジュールは無し。スライド 408 枚。[セッション文書](../sessions/S063-book-p6-ch01/解説書.md) | CI は親が追記。判断待ちは解説書の「次回」 |
| 2026-12-02 | S064 | 完了（`feature/s064-book-p7-ch32`。マージは親） | 本編 P7 の 32 章。H2 12→14、閉ループを熱 FMU・変換・PID に分け、記録（360 行、10 s 刻み、3600 s、82.0 W、終点 293.051902 K）を読む。PID を記録の温度だけで再実行して一致、年齢 10 s は 82.0 W・11 s は 0.0 W、K のまま渡すと 0.0 W。壁時計に合わせた遅れ（停止 25 s で 15・5・0 s、12 s/刻みで 60 s に上限超え、仮定の条件）。`fig_integration_clock.py`・図 1 枚・演習 6 問と発展 1 問・ノート（`# no-mo:`）・図解と Excalidraw。01 章の章の地図に 08・32・36 章を追加（作業中の記述を削除）。スライド 408→410 枚。[セッション文書](../sessions/S064-book-p7-ch32/解説書.md) | CI は親が追記。判断待ちは解説書の「次回」 |

## 6. 主 checkout 側の片付け（S002 時点で解決済み）

- ローカルブランチ `origin/main`、prunable な worktree `asari300/flatworm` は削除済み。主 checkout の未コミット `README.md` 差分は破棄済み（いずれもユーザー判断）。
