# リポジトリ品質監査 2026-11-19

監査: ponytail-audit / モデル Claude Sonnet 5.5 / 日付 2026-11-19 / 対象コミット 7bcadf5（`main`、S029 のマージ直後）

対象: worktree `.git-worktree/s031-audit`（branch `feature/s031-audit`）。コードは変えていない。`book/` の日本語の文章は別の作業で推敲中なので対象外とし、本文の数値とコードの出力の食い違いだけを見た。

## このリポジトリは何か

What this repo does: 建築設備・熱流体を題材に、Modelica・FMI・SSP・制御を学ぶ日本語教材。Markdown 36 章を HTML スライド（384 枚）にする生成スクリプトと、Python・Rust・C・Modelica・OpenFOAM ケースの小さな実装例、5 言語（Julia・Zig・Go・Elixir・Gleam）からの C 製熱 FMU 呼び出し、試験、引き継ぎスクリプト、GitHub Actions の 12 ジョブがある。実設備にはつながず、通信は loopback（自分の機械の中だけの通信）か mock（偽物の相手）だけ。

想定した負荷: 1 人が手元（WSL、RAM 8 GB）で script と試験を回し、worktree が複数あって並行することがある。CI は `main` への push で回る。リポジトリは public なので、「公開してはいけないものが入らないか」を最も重く見た。

規模: 追跡ファイル 438 件。Python・Rust・C・Go・Zig・Julia・Elixir・Gleam・Erlang のコードは約 6,300 行（`src/`・`scripts/`・`tests/`・`.claude/` の `wc -l`、FMI のヘッダと生成物を除く）。小さく、主要なコードは全部読めた。

## 実行した検査（重い検査は回していない）

- `.venv/bin/python -m unittest`（13 ファイル）: 48 件 OK（`test_pid_unify`・`test_controls_extended`・`test_controls_learning`・`test_openfoam_*` 4 本・`test_modelica_verify_results`・`test_fetch_retry`・`test_precice_wait_both`・`test_cfd_coupling`・`test_modbus_loopback`・`test_adapter_acceptance`）。`python3 .claude/hooks/test_save_session_log.py` は 1 件 OK。
- `scripts/validate_repository.py`: 0 件。`build_catalog.py build --check`: 一致。`scripts/handoff.py verify`: 435 件一致。
- `git archive HEAD` の写しで `build_slides.py` を回し直し、`slides/` と差が無いこと（36 章・384 枚）を確かめた。
- `data/hvac/*`・`data/basics/*` は、`hvac_capstone.py`・`basics.py`・`parameter_sweep.py` を回し直した結果と一致した。
- 本文の数値: 第 5・8 章（RC 最大誤差 0.00371、ばね 0.00742、熱 3.68e-5、エネルギー残差 0.00876 と 2.56e-9）と第 36 章（PID 46.57、ヒステリシス 48.00、MPC 47.86 kWh）、第 32 章（293.051902 K、354647.194924 J。C 製 FMU の厳密更新を純 Python で再現）は、コードの出力と一致した。
- 追跡ファイルと履歴の秘密検査: トークン形式（`ghp_`・`github_pat_`・`AKIA`・`sk-`・秘密鍵）、私的 IP、ホスト名、`/home/<ログイン名>` を `git grep` と `git log -G` で探した。現在のファイルには 0 件。履歴には指摘 2 がある。
- 回していないもの: `mise run check`・`mise run lang:test`・cargo・FMI/SSP/protocols/lang の群（FMPy などが `.venv` に無い）・ブラウザ試験・CI。

## 前回の監査（2026-11-08）の指摘の現状

前回の 14 件と小さな指摘 4 件は、すべて直っている。確かめた場所を付ける。

| 前回 | 内容 | 現状 | 確かめた場所 |
| --- | --- | --- | --- |
| 1 | BACnet の固定ポート | 直った | `src/Python/controls/protocol_loopback.py:50-52`（ポート 0）、`tests/test_protocol_loopback.py` の `test_bacnet_loopback_does_not_need_fixed_ports` |
| 2 | handoff が cwd 依存 | 直った | `scripts/handoff.py:91`（`os.chdir`）、`tests/test_handoff.py:56` |
| 3 | `validate_integrations.py` が skip を成功扱い | 削除済み | `ls scripts` に無い |
| 4 | FMI 試験 2 本が cwd 依存 | 直った | `tests/test_integration_fmu_runner.py`・`tests/test_controls_fmu_bridge.py` が `ROOT` 基準 |
| 5 | 熱 FMU 試験が 5 回ビルド | 直った | `tests/test_thermal_native_fmi.py:14-17`（`setUpClass` で 1 回、一時フォルダ） |
| 6 | Rust の NaN 試験が空振り | 直った | `src/Rust/fmi-feedthrough/tests/nan_output.rs`（C ソースを直接持ち、`wrong output NaN` を確かめる） |
| 7 | スライドで矢印キーが効かなくなる | 直った | `slides/assets/slides.js:31`（`button,a` を外した） |
| 8 | OpenFOAM の交換コードが 4 つ | ほぼ直った | `boundary.py`・`file_adapter.py` は削除済み。`field_adapter.py:1-9` が規約を 1 つに決めている。`coupling.py` は残るが、第 26 章と `FILES.md:50` が「交換相手のいない surrogate」と明記している（教材として意図的） |
| 9 | 規則の写し | 直った | slug は `validate_repository.py:10` が import、PID は `hvac_capstone.py:23` が `extended.PID` を使う（S028）、priority mock は `adapters.py` に 1 つ |
| 10 | `local.py` | 削除済み | ファイルが無い |
| 11 | 古いスライドが残る | 直った | `build_slides.py:79-82`（削除）、`validate_repository.py` が章と HTML の集合の差を見る |
| 12 | 試験が `data/cache` に書く | 直った | `tests/test_ssp_reference_archive.py:27-33`（一時フォルダ） |
| 13 | valueReference の直書き | 直った | `thermal_closed_loop.py:43`（名前で引く） |
| 14 | README のパスと HANDOFF の番号 | 直った | README に存在しないパスは無い |
| 小 4 件 | cache 破損、出力先の既定値、`p` が None、凡例 | 直った | `fetch_reference_fmu.py:27-34`、`environment.py:23`、`basics.py:55`、`tests/test_protocol_loopback.py` |

前回の「消せる・まとめられる」候補（`src/Rust` の分割、`protocol_loopback.py` の分割など）で残っているのは、`protocol_loopback.py` が BACnet と KNX を 1 ファイルに持つこと（189 行、途中で import）だけ。害は無いので今回は指摘にしていない。

## 指摘（重要な順）

指摘は 13 件。重さは 高 1、中 5、低 7。再現できたもの（実際に動かして確かめた）は 8 件、読んで論証しただけのものは 5 件。

### Must fix（必ず直す）

1. **セッション記録の伏せ字が、よくある形の秘密を消さない**（再現済み、重さ 高）（`.claude/hooks/save_session_log.py:82-83`、`.claude/hooks/test_save_session_log.py:16-22`、`.claude/skills/finish-session/SKILL.md:63`）
   - **What this is:** Stop・SessionEnd のフックが、セッションの記録を伏せ字にして `log/local/` に書く。`finish-session` がそれを `log/sessions/` にコピーして、public のリポジトリにコミットする。`--check` と SKILL の `LEAK` が取りこぼしを検査する。
   - **Problem:** 汎用の規則 `\b(api[_-]?key|secret|token|password|passwd)\b(\s*[:=]…` は、`GH_TOKEN=…` や `OPENAI_API_KEY=…` を消さない（`_` は語の一部なので、`token` の前に語の境界が無い）。`"password": "…"` の形（JSON）も、`Authorization: Bearer …` も、`-----BEGIN … PRIVATE KEY-----` も消さない。`--check`（`leftovers`）は同じ規則を使うので、取りこぼしても「0 件」と出る。SKILL の `LEAK`（63 行）も `gh[opusr]_…`・`sk-…` などの接頭辞だけを見るので、同じ穴がある。試験は GitHub のトークン 5 種類だけ。再現:

     ```text
     $ python3 - <<'E'   # .claude/hooks を import して redact / leftovers を呼ぶ
     'export GH_TOKEN=abcdefgh12345678'            -> そのまま残る、leftovers は []
     'OPENAI_API_KEY=abcdefgh12345678'             -> そのまま残る、leftovers は []
     '{"password": "hunter2hunter2"}'              -> そのまま残る、leftovers は []
     'curl -H "Authorization: Bearer abcdefghijklmnop1234"' -> そのまま残る
     '-----BEGIN OPENSSH PRIVATE KEY-----'         -> そのまま残る
     'api_key = abcdefgh12345678'                  -> 'api_key = <redacted>'（これは消える）
     ```

     今の `log/sessions/` は空（まだコミットが無い）ので、まだ漏れてはいない。ただしコミットすると取り消せない（履歴が残る）。
   - **Fix:** 汎用の規則の先頭の `\b` を外し、名前の前後に英数字と `_` を許す: `(?i)([A-Za-z0-9_]*(?:api[_-]?key|secret|token|password|passwd)[A-Za-z0-9_]*["']?\s*[:=]\s*["']?)([^\s"']{8,})` → `\1<redacted>`。`Bearer\s+[A-Za-z0-9._~+/=-]{16,}` と `-----BEGIN [A-Z ]*PRIVATE KEY-----` の規則を足す。SKILL の `LEAK` にも同じ 3 つを足す。
   - **失敗する試験の案:** `.claude/hooks/test_save_session_log.py` に、上の 5 行を入れて「秘密の部分が `redact()` の出力に残らない」「`leftovers(元の文)` が空でない」を確かめる。今は 5 行とも落ちる。
   - **If we skip it:** 長い作業の記録に、環境変数の形で貼られたトークンがあると、検査をすり抜けて public の履歴に入る。

2. **public の履歴に、個人のメールアドレスとローカルのログイン名が残っている**（再現済み、重さ 中）（履歴。ファイルではない）
   - **What this is:** コミットには作者のメールアドレスが入る。`origin/main` は public。
   - **Problem:** `origin/main` の 177 コミットすべての作者メールが、同じ 1 つの個人のメールアドレス（GitHub の noreply 形式ではない）になっている。さらに、最初の S001 のコミット（`dbb264e`）に、ローカルのログイン名を含む `/home/<ログイン名>/…` の絶対パスが入り、次のコミット（`3fd95b8`）で消したが履歴には残る。`CLAUDE.md` と SKILL の漏洩検査は「差分の `+` 行」だけを見るので、コミットのメタデータ（作者メール）は検査の外にある。再現:

     ```text
     $ git log origin/main --format=%ae | sed 's/.*@//' | sort | uniq -c
         177 <同じ 1 つのドメイン>
     $ git log origin/main --format=%h -S"$(whoami)"
     3fd95b8 dbb264e
     ```

   - **Fix:** 履歴の書き換えと force push は禁止の運用なので、書き換えるかどうかは所有者が決める（既に公開済みで、clone された可能性がある）。コードでできる最小の対策は 2 つ。(a) このリポジトリ（と他のリポジトリ）の `git config user.email` を GitHub の noreply アドレス（`<数字>+<GitHubのログイン名>@users.noreply.github.com`）にする。(b) GitHub の設定「Keep my email addresses private」と「Block command line pushes that expose my email」を有効にする。
   - **失敗する試験の案:** `finish-session` の「5. 漏洩を検査してからコミットする」に `git log main..HEAD --format=%ae | grep -vi noreply && echo 止める` を足す。今の設定では止まる。
   - **If we skip it:** 今後のコミットも個人のアドレスを公開し続ける。履歴にあるログイン名と合わせて、個人の特定とスパムの材料になる。

3. **OpenFOAM の結果の検査が、NaN を見逃して「合格」にする**（再現済み、重さ 中）（`src/OpenFOAM/solid-slab/check.py:75-79`、`check_coupling.py:78,81,96`、`convergence.py:43`、`src/OpenFOAM/precice-slab/check.py:90,94,100,112`）
   - **What this is:** CI の `openfoam`・`precice-openfoam` ジョブで、実 OpenFOAM が書いた T の場を解析解や独立モデルと比べる検査。「実 CFD の成功」を根拠にする、このリポジトリの要の検査。
   - **Problem:** `max(abs(a - b) for …)` は、系列の途中に NaN があると NaN を無視する（`nan > x` が偽なので、それまでの最大値のまま）。先頭が NaN のときだけ NaN になって落ちる。そのため、20 セルの 1 つが NaN でも `check.py` は 0（合格）を返す。ソルバが発散して `nan` を書いても、`FOAM_SIGFPE` が効かない環境では素通りする。`numbers()` は `float('nan')` を通す（`field_adapter.number()` は NUMBER の正規表現で NaN を弾くが、検査側は使っていない）。再現:

     ```text
     # fv_1d の解（検査に合格する値）の 7 番目のセルだけを nan にした T を作り、check.main() を呼ぶ
     clean          -> t=100 s max|T-analytic|=0.1126 K max|T-fv1d|=0 K   exit 0
     nan in cell 7  -> t=100 s max|T-analytic|=0.1126 K max|T-fv1d|=0 K   exit 0   ← 通ってしまう
     nan in cell 0  -> max|T-analytic|=nan K                                exit 1
     ```

   - **Fix:** 場を読む所で止める。`numbers()`（`check_coupling.py:33` と `precice-slab/check.py:45` に同じ 7 行が 2 つある）を `field_adapter.py` に 1 つだけ置き、`number()` を通して有限でない値を `ValueError` にする。`solid-slab/check.py:37` の `float(v) for v in …split()` も同じ関数にする。2 つの写しが 1 つになって約 7 行減る。
   - **失敗する試験の案:** `tests/test_openfoam_slab_check.py` に、上の「nan in cell 7」の T を一時フォルダに書いて `check.main()` が 1 を返すことを確かめる試験を足す。今は 0 を返して落ちる。`check_coupling`・`precice-slab/check` にも、`T` に `nan` を 1 つ入れた場で同じ試験を足す。
   - **If we skip it:** 実 CFD が壊れた結果を CI が合格と報告する。「実 CFD の成功を他で代用しない」という約束の根拠が弱くなる。

4. **`precice-slab/run.py` は、片方が失敗しても 30 分待ち、残りを止めない**（再現済み、重さ 中）（`src/OpenFOAM/precice-slab/run.py:41-44`）
   - **What this is:** preCICE で熱 FMU（`fmiprecice`）と OpenFOAM（`laplacianFoam`）を同時に起動し、終わりを待つ driver。CI の `precice-openfoam` ジョブが使う。
   - **Problem:** `codes = [p.wait(timeout=1800) for p in (room, foam)]` は順番に待つ。`room` がすぐ失敗しても、`foam` は相手の接続を待ち続けるので、`foam.wait` が 1800 秒（30 分）ブロックする。時間切れの `TimeoutExpired` は `except (OSError, ValueError, CalledProcessError)` ではなく、プロセスも止めない（孤児になる）。同じ問題は `src/Python/precice/run.py:24-37` の `wait_both`（S022、試験あり）で直してあるのに、こちらには使われていない。再現（偽の `blockMesh`・`fmiprecice`（すぐ exit 1）・`laplacianFoam`（25 秒 sleep）を PATH の先頭に置いた）:

     ```text
     $ PATH=$S/bin:$PATH timeout 12 python3 src/OpenFOAM/precice-slab/run.py $S/pslab
     exit=124 after 12 s          ← 12 秒たっても終わらず、timeout が殺した
     $ pgrep -a sleep
     376279 sleep 15              ← 偽の laplacianFoam が孤児として生き残っている
     ```

   - **Fix:** `src/Python/precice/run.py` の `wait_both` を使う（同じ形の関数を `src/OpenFOAM/precice-slab/run.py` に import するか、共有の場所へ移す）。`codes = wait_both(room, foam, timeout=1800)`、`killed` なら 1 を返す。
   - **失敗する試験の案:** `tests/test_precice_wait_both.py` を真似て、偽の実行ファイルを PATH に置き、`run.py` の `main([...])` が 10 秒以内に 1 を返し、子プロセスが残らないことを確かめる。今は返ってこない。
   - **If we skip it:** CI で preCICE の起動に失敗すると、30 分（`timeout-minutes` が無いので、さらに長く）課金時間を使い、原因のログも見づらい。手元で回すと孤児の OpenFOAM が残る。

5. **本文のコマンドが動かない（import の道筋が古い）**（再現済み、重さ 中）（`book/chapters/08-basic-models.md:30,39,41`、`book/exercises/05.md:10`）
   - **What this is:** 第 8 章と演習 5 が、`python3 -c 'from examples.python.basics import compare_spring_and_heat; …'` と `from examples.python.basics import simulate` の実行を学習者に指示している。
   - **Problem:** S004 で `examples/python/` を `src/Python/examples/` に移したので、`examples` というパッケージは無い。`validate_repository.py` が見るのは Markdown のリンクだけで、コードの中のパスは見ない。再現:

     ```text
     $ python3 -c "from examples.python.basics import compare_spring_and_heat"
     ModuleNotFoundError: No module named 'examples'
     ```

     数値そのもの（0.00742、3.68e-5、0.00876、2.56e-9、演習の 0.01 s が 0.02 s より小さい）は、`cd src/Python/examples && python3 -c 'import basics; …'` で実行して本文と一致した。
   - **Fix:** 4 か所を `cd src/Python/examples && python3 -c 'import basics; print(basics.compare_spring_and_heat())'` の形にする。章の本文は別の作業が推敲中なので、その作業とぶつからないよう、置換だけを小さくする。
   - **失敗する試験の案:** `tests/test_repository_validation.py` に、`book/` の Markdown を `from examples` / `import examples` で検索して 0 件を期待する試験を足す。今は 4 件で落ちる。
   - **If we skip it:** 学習者が最初の数値確認で `ModuleNotFoundError` に当たる。

### Should fix（直すべき）

6. **公開の設定ファイルが、任意の Python を無確認で実行させる**（論証のみ、重さ 中）（`.claude/settings.json:5`）
   - **What this is:** プロジェクトの許可リストにある `Bash(/usr/bin/python3 -I -)`。
   - **Problem:** `python3 -I -` は標準入力のコードをそのまま実行するので、この許可は「任意のコードを確認なしで実行する」と同じ意味になる。このファイルはコミットされ、public で、clone した人全員に効く。本文やレビューの文章に埋め込まれた指示（プロンプトインジェクション）に従ってコードを出しても、確認の画面が出ない。許可リストの他の項目（`git status`・`git log`・`--check` など）は読み取り専用で、これだけ性質が違う。
   - **Fix:** その 1 行を `.claude/settings.json` から消す。必要なら `.claude/settings.local.json`（`.gitignore` 済み）に自分だけの許可として置く。
   - **失敗する試験の案:** `tests/test_tooling.py` に、`.claude/settings.json` の `permissions.allow` に `python3 -I -`・`bash -c`・`sh -c` を含む項目が無いことを確かめる試験を足す。今は落ちる。
   - **If we skip it:** 第三者が clone して Claude Code で開くと、許可の確認なしに任意のコードが走る入口になる。

7. **検査 script が、データが空のとき「FAIL」ではなく ZeroDivisionError で落ちる**（再現済み、重さ 低）（`src/OpenFOAM/precice-slab/check.py:140`、`src/OpenFOAM/solid-slab/check_coupling.py:138`）
   - **What this is:** 検査の結果を表示する `main()`。判定する `verdict()` は `hot_in == 0` を `inf` で扱って FAIL にするが、その前の `print` が `res["drift"] / abs(res["hot_in"])` を直接割る。
   - **Problem:** 行が 1 本だけの `room.csv`（`windows = 0`）で `ZeroDivisionError` の traceback が出て、FAIL の説明が出ない。再現:

     ```text
     $ printf 'time,Q,T\n0,0,293.15\n' > case/room.csv; python3 src/OpenFOAM/precice-slab/check.py case
     ZeroDivisionError: division by zero      （check.py:140）
     ```

     `check_coupling.py:138` は同じ式だが、再現していない（論証のみ）。
   - **Fix:** `print` の割り算を `res["drift"] / abs(res["hot_in"]) if res["hot_in"] else float("inf")` にする（`verdict()` と同じ扱い）。
   - **失敗する試験の案:** `tests/test_openfoam_precice_check.py` に、行 1 本の `room.csv` で `check.main()` が例外を出さず 1 を返すことを確かめる試験を足す。
   - **If we skip it:** 実行が途中で止まった結果を調べるとき、何が足りないかの説明が出ない。

8. **README と STATUS の試験件数が古い**（再現済み（数えた）、重さ 低）（`README.md:48,94`、`doc/reports/STATUS.md:11`）
   - **What this is:** 「`mise run check`: core 48件」「core の試験 48件合格・FAIL 0・SKIP 0」と書いてある。
   - **Problem:** `validation_groups.json` の core 25 ファイルを、`unittest` の loader で数えると 90 件（今回は収集しただけで全部は実行していない。実行したのは 13 ファイルの 48 件）。S013 の時点の数字が、その後の S014〜S029 の追加の後も「現状」の表に残っている。FMI 9・SSP 5・protocols 8 は今の収集数と一致した。
   - **Fix:** 件数を書かず「`mise run check` の出力を見る」にするか、書き換えるなら「S013 時点」と日付を付ける。
   - **失敗する試験の案:** 文書の数字なので試験は不要。件数を文書に書かない方針にする。
   - **If we skip it:** 「実行した 48 件」を信じた人が、今の件数と合わず混乱する。数字の報告を重んじるこのリポジトリでは信用を下げる。

9. **CI が、署名鍵の指紋を確かめずに外部のリポジトリを信頼する**（論証のみ、重さ 低）（`.github/workflows/ci.yml:156,200,282,351`）
   - **What this is:** OpenFOAM（ESI）は `curl … add-debian-repo.sh | sudo bash`（156 行）、OpenFOAM Foundation は `wget … gpg.key > /etc/apt/trusted.gpg.d/openfoam.asc`（200 行）、OpenModelica は `openmodelica.asc` を取って keyring にする（282・351 行）。
   - **Problem:** どれも取ってきた鍵やスクリプトを、指紋の確認なしで信頼する。他の取得（libprecice の deb、Rumoca、Reference FMU）は SHA-256 を固定しているので、ここだけ強度が違う。200 行は鍵を apt 全体の信頼領域に置く（`signed-by` で絞っていない）。`actions/*@vN`・`jdx/mise-action@v5`・`erlef/setup-beam@v1` も動く tag。ただし `permissions: contents: read` なので、秘密は渡っていない。
   - **Fix:** 鍵の指紋を変数に固定し、`gpg --show-keys --with-colons | grep -q "fpr:::::::::$FPR:"` で確かめてから keyring に入れる。OpenFOAM Foundation の鍵も `signed-by=` の keyring に絞る。
   - **失敗する試験の案:** CI の設定なので単体試験は書けない。わざと違う指紋を入れてジョブが落ちることを `workflow_dispatch` で 1 回確かめる。
   - **If we skip it:** 配布元が乗っ取られたとき、CI の runner で任意のコードが走る（影響は runner 内に限られる）。

10. **CI の `omc … | tee` が終了コードを隠し、ジョブに時間制限が無い**（論証のみ、重さ 低）（`.github/workflows/ci.yml:307,360`、全ジョブ）
    - **What this is:** `omc src/Modelica/verify.mos | tee …`（360 行）と `time omc … | tee …`（307 行）。
    - **Problem:** `shell` を指定していない `run` は `bash -e {0}`（`pipefail` なし）で動くので、パイプの終了コードは `tee` のもの。`omc` が落ちても次の手順に進む（その後の `verify_*.py` が出力ファイルの無さで落ちるので、最終的には赤になる。理由が遠回りになる）。`timeout-minutes` が 12 ジョブのどれにも無く（`grep -c timeout-minutes` が 0）、`precice-openfoam` は最大 30 分 × 2 を待つので、止まったときの既定の上限は 6 時間。
    - **Fix:** 該当の `run:` に `shell: bash`（`-eo pipefail` が付く）を足し、各ジョブに `timeout-minutes: 45` 程度を付ける。
    - **失敗する試験の案:** 単体試験は書けない。`omc` の代わりに `false | tee` を 1 行入れたジョブが、今は緑になることを確かめる。
    - **If we skip it:** CI が止まったときに最長 6 時間待つ。`omc` の異常が原因のわかりにくい失敗になる。

11. **試験が作業ツリーの中に一時フォルダを作る**（論証のみ、重さ 低）（`tests/test_handoff.py:19,57`、`tests/test_tooling.py:13,49,59`）
    - **What this is:** `tempfile.TemporaryDirectory(dir=ROOT)` で、リポジトリのルートの直下に一時フォルダを作る試験が 5 か所ある。
    - **Problem:** 試験が途中で kill されると、`tmpXXXXXXXX/` が追跡されない形で残る。`.gitignore` に無く、`finish-session` は `git add -A` でコミットするので、そのまま混入し得る。`handoff.py` の manifest にも入る。
    - **Fix:** `dir=ROOT` を外す（git を使う試験は `git init` するだけなので一時フォルダの場所は関係ない）。外せない理由があるなら `.gitignore` に `tmp*/` を足す。
    - **失敗する試験の案:** 試験の前後で `git status --porcelain` の出力が同じことを確かめる補助試験（途中で落とした場合を含める）。
    - **If we skip it:** 並行作業中に誰かが試験を止めると、次のコミットに一時ファイルが紛れる。

### Nice to have（できれば）

12. **ドキュメント検査 `check_docs.py` に試験が無く、空白を含むリンクは見ない**（再現済み（部分）、重さ 低）（`.claude/skills/session-docs/check_docs.py:32`）
    - **What this is:** CI の `core` ジョブがセッション文書のスライドとリンクを検査する 198 行の script。
    - **Problem:** 一時の木で確かめると、壊れたリンク・存在しない見出し・`<style>`・飛んだ slide id は正しく拾った。一方で `[x](a (1).md)` のようにリンク先に空白を含む行は、正規表現 `[^)\s]+` に合わず、数にも入らずに見逃す。この script を守る試験が `tests/` にも `.claude/` にも無い（`grep check_docs` が 0 件）。
    - **Fix:** 見逃しを許す規則なら、その旨を docstring に書く。リンク先に空白を使わない規則を `CLAUDE.md` に 1 行足す。
    - **失敗する試験の案:** `tests/test_check_docs.py` を新規に作り、一時の木（壊れたリンク 1 つ、存在しない見出し 1 つ、`<style>` 1 つ）で終了コード 1 と 3 つのメッセージを確かめる。
    - **If we skip it:** チェッカーが壊れても、正常な文書が通るだけなので誰も気づかない。

13. **`heater.py` の preCICE 設定のパスが cwd 基準**（論証のみ、重さ 低）（`src/Python/precice/heater.py:12`）
    - **What this is:** `precice.Participant('Heater', 'src/Python/precice/precice-config.xml', 0, 1)`。
    - **Problem:** リポジトリの根から起動しないと設定ファイルが見つからない。`run.py` は `cwd=ROOT` を渡すので今は動く。`heater.py` を単独で試すと失敗する。
    - **Fix:** `str(Path(__file__).with_name('precice-config.xml'))` にする。
    - **失敗する試験の案:** preCICE が手元に無いので試験にできない（CI の `precice` ジョブが通れば足りる）。
    - **If we skip it:** 単独で動かしたときだけ原因の見えにくい失敗になる。

（このほかに小さな点が 2 つある。どれも 1 人が手元で使う範囲では害が小さいので、番号は付けなかった。(a) `extended.PID` は `mode='manual'` から `auto` に戻るとき、積分項が手動の前のまま残る（バンプレス切替なし。教材として明記されていない）。(b) `adapters.float_registers` は 1e39 のような大きな値で `OverflowError` を出し、他の検査の `ValueError` と型が違う。）

## 削除・統合・分割の候補

- **統合:** `numbers()`（`src/OpenFOAM/solid-slab/check_coupling.py:33-39` と `src/OpenFOAM/precice-slab/check.py:45-50` が同一）を `src/Python/openfoam/field_adapter.py` に 1 つ置く（指摘 3 と同じ変更）。約 -7 行。
- **削除:** 無い。前回の削除候補（`local.py`・`boundary.py`・`file_adapter.py`・`validate_integrations.py`）はすべて削除済み。
- **分割:** `src/Python/controls/protocol_loopback.py`（BACnet と KNX が 1 ファイル、途中の 65-73 行で import）。依存も試験も別だが、動いていて害が無いので優先度は低い。
- 依存の追加・削除は不要。

## 次のセッションで直す順

1 件ずつ独立に直せる単位にした。上から順に。

| 順 | 指摘 | 直す所 | 先に書く失敗する試験 | 目安 |
| --- | --- | --- | --- | --- |
| 1 | 1 伏せ字の穴 | `.claude/hooks/save_session_log.py` の `REDACTIONS`、`SKILL.md` の `LEAK` | `test_save_session_log.py` に 5 行の秘密 | 小 |
| 2 | 2 コミットのメールとログイン名 | `git config user.email`（全リポジトリ）、GitHub の設定、`finish-session` の検査に 1 行。履歴は所有者が決める | `git log main..HEAD --format=%ae` が noreply だけ | 小（設定）＋判断 |
| 3 | 3 NaN の見逃し | `field_adapter.py` に `scalars()`、3 つの検査 script が使う | `nan` を 1 セルに入れた T で 1 を返す（3 本） | 小 |
| 4 | 4 `precice-slab/run.py` の待ち | `wait_both` を使う | 偽の実行ファイルで 10 秒以内に 1 を返す | 小 |
| 5 | 5 本文の古い import | 第 8 章 3 か所と演習 5 の 1 か所 | `book/` に `from examples` が 0 件 | 小 |
| 6 | 6 `python3 -I -` の許可 | `.claude/settings.json:5` を消す | 許可リストに任意実行の形が無い | 小 |
| 7 | 7 ZeroDivisionError と 8 件数 | `check.py:140`・`check_coupling.py:138`、README・STATUS の数字 | 行 1 本の `room.csv` で 1 を返す | 小 |
| 8 | 9・10 CI の鍵と pipefail・timeout | `ci.yml` | `workflow_dispatch` で 1 回確かめる | 中 |

指摘 11・12・13 は、触るついでに直す。

## Verdict / Lean / Not checked

- **Verdict:** 健全。前回の指摘は全部直り、検査もよく書けている。最初に直すのは 1（伏せ字の穴。`log/sessions/` に最初のコミットをする前に）と 2（これからの全コミットのメール）。実 CFD の検査が NaN を通す 3 が次。
- **Lean:** -7 行、-0 依存（`numbers()` の写しの統合）。
- **Not checked:**
  - 試験は 13 ファイル・48 件と hook の 1 件だけ回した。core の残り（`mise run check` 相当）・`lang:test`・cargo・FMI/SSP/protocols/lang の群・ブラウザ試験は回していない（FMPy・BACpypes3・Playwright が `.venv` に無い、または重い）。CI の実行結果は見ていない。
  - 指摘 4 の再現で `src/C/thermal-fmu/build.py` が一度だけ `cc` を呼んだ（`git archive` の写しの中。この worktree の `data/cache` には書いていない）。
  - 読んでいない・浅くしか読んでいない所: `tests/browser_ui.py`、`slides/assets/slides.css`・`mermaid.min.js`、`catalog/libraries.json` の中身、`src/Modelica/**/*.mo` の方程式、OpenFOAM のケースの辞書ファイル、SSP の XML、`doc/` 配下の文書（`doc/sessions/` の個別セッション文書を含む）、`book/` の本文（5・8・32・36 章の数値の照合を除く）。
  - 【未確認】`FOAM_SIGFPE` が CI の OpenFOAM で有効かどうか（有効なら実際の発散は solver が先に止まるが、指摘 3 の検査側の穴は残る）。
  - 【未確認】GitHub Actions の既定の `run` が `pipefail` なしで動くこと（公式の説明から論証した。実行では確かめていない）。
  - 【未確認】`dbb264e` を含む履歴を、第三者がすでに取得したかどうか。
