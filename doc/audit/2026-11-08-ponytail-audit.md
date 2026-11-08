# リポジトリ品質監査 2026-11-08

監査: ponytail-audit / モデル Claude Opus 5.5 / effort medium / 日付 2026-11-08 / 対象コミット fea2a99

対象: `/home/mermaidscandalous/monorepo/Chaos/20261103_ModelicaLearningJP/.git-worktree/s001-rebuild-plan`（branch `feature/s001-rebuild-plan`、HEAD = fea2a99）。コードは変えていない。試験は回していない（load average 27 のため。すべて読んで判断した）。

## このリポジトリは何か

What this repo does: 建築設備・熱流体を題材に、Modelica・FMI・SSP・制御を学ぶ日本語教材。Markdown 36 章を HTML スライド（384 枚）にする生成スクリプトと、Python/Rust/C の小さな実装例、試験、引き継ぎ用スクリプトがある。実設備にはつながず、通信は loopback（自分の機械の中だけで行う通信）か mock（偽物の相手）だけ。

想定した負荷: 1 人が手元で script と試験を回す。ただし同じリポジトリの worktree（同じ Git 履歴を別フォルダに展開したもの）が 3 つあり（`git worktree list` で確認）、試験を同時に回すことはあり得る、と考えた。

規模: Python/Rust/C/JS のコードは約 3,200 行（`wc -l` で確認）。小さく、全部読めた。

## 指摘（重要な順）

### Must fix（必ず直す）

1. **BACnet 試験が固定ポートを使い、同時実行で落ちる** (`examples/controls/protocol_loopback.py:44-47`)
   - **What this is:** BACnet（ビル設備の通信規格）の読み取りを、UDP ポート 47821 と 47822 で loopback 実行する例。PROTOCOLS 試験もこれを呼ぶ。
   - **Problem:** ポート番号が固定。worktree が 3 つあるので、2 つで同時に `--protocols` を回すと 2 つ目が「address already in use」で落ちる。コードの不具合ではないのに試験が赤くなる。
   - **Fix:** 起動前に `socket.bind(('127.0.0.1', 0))` で空きポートを 2 つ取り、`_app()` と `read_property()` に渡す。KNX 側（`_socket()`、69-73 行）はすでにポート 0 方式なので、それに合わせるだけ。
   - **If we skip it:** 並列作業のたびに PROTOCOLS が偶然落ち、「skip/失敗は成功と扱わない」方針の検証が信用できなくなる。

2. **`handoff.py` を root 以外から実行すると、黙って一部しか記録しない** (`scripts/handoff.py:43`, `:61`, `:69`)
   - **What this is:** 移行用に全ファイルの SHA-256 一覧（manifest）と patch を作る script。
   - **Problem:** `git ls-files` と `Path('handoff')` は今いるフォルダ基準。`cd docs && python3 ../scripts/handoff.py build --base HEAD` とすると、docs 配下だけの manifest が `docs/handoff/` にでき、終了コード 0 で終わる。移行時にファイル漏れに気づけない。
   - **Fix:** `main()` の最初で `os.chdir(git('rev-parse', '--show-toplevel').strip())` の 1 行を足す。
   - **If we skip it:** 移行先で「verify 成功」なのにファイルが足りない、という事故が起き得る。

### Should fix（直すべき）

3. **`validate_integrations.py` は skip を成功と数える** (`scripts/validate_integrations.py:4`)
   - **What this is:** `test_integration*.py` と Rust 試験をまとめて回す古い入口。
   - **Problem:** `test_integration_fmu_runner.py` は `REFERENCE_FMU` が無いと skip になるが、unittest は skip でも終了コード 0。README の「skip は成功と扱わない」に反する。今は `reports/integration-validation.md` からしか参照されていない（grep で確認）。
   - **Fix:** ファイルを削除する。`scripts/validate_all.py` と `cargo test` が同じことを正しく行う。
   - **If we skip it:** 誰かがこれを使うと、FMI 未実行のまま「合格」と記録される。

4. **FMI 試験 2 本が「今いるフォルダ」に依存する** (`tests/test_integration_fmu_runner.py:8`, `tests/test_controls_fmu_bridge.py:10`)
   - **What this is:** 公式 Feedthrough FMU を使う FMI group の試験。
   - **Problem:** `'examples/python/fmu_run.py'` などを相対パスで渡し、`cwd=ROOT` を付けていない。`validate_all.py` は chdir しない（`validate_all.sh` だけが `cd` する）。`cd tests && python3 ../scripts/validate_all.py --fmi` では FileNotFoundError になる。他の試験は全部 `ROOT` 基準なので、この 2 本だけ書き方が違う。
   - **Fix:** 両方の `subprocess.run` に `cwd=Path(__file__).resolve().parents[1]` を足す。`src/` へ移す時にも、この 2 本が最初に壊れる。
   - **If we skip it:** 実行場所しだいで FMI group が落ちる。原因がわかりにくい。

5. **熱 FMU 試験が同じファイルを 5 回作り直す** (`tests/test_thermal_native_fmi.py:14`, `:30`, `:44`, `:63`, `:77`)
   - **What this is:** C 製の熱 FMU を `cc` でビルドし、閉ループを試す。
   - **Problem:** 5 つの試験がそれぞれ `build.py` を呼び、毎回 `cc -O2` で同じ `data/cache/thermal-native/ThermalNative.fmu` を上書きする。遅いうえ、並列実行（pytest-xdist など）では、片方が書き込み中の zip をもう片方が読み、BadZipFile で落ちる。
   - **Fix:** `setUpClass` で 1 回だけビルドし、出力先を `tempfile.mkdtemp()` にする（`build.py` に出力パス引数を 1 つ足す）。
   - **If we skip it:** 混んだ機械では FMI group だけで数十秒余計にかかり、並列化すると偶然落ちる。

6. **Rust の NaN 試験は、守りたい検査が消えても通る** (`examples/rust/tests/nan_output.rs:9-16`)
   - **What this is:** FMU が NaN（数でない値）を返した時に、Rust 例がエラーにするかを確かめる試験。
   - **Problem:** もう 1 つの試験ファイルのソース文字列を `.replace()` で書き換えて mock FMU を作る。置換対象の文字列が少しでも変わると置換が何もせず、出力は 0.0 になる。それでも「wrong output」で失敗するので、試験は通ったまま NaN を確かめていない。
   - **Fix:** mock の C ソースをこのファイルに直接書き、`assert!(stderr.contains("wrong output NaN"))` で NaN そのものを確かめる。
   - **If we skip it:** `src/bin/fmi2-feedthrough.rs:50` の `!value.is_finite()` を誰かが消すと、NaN を見逃す。NaN と 2.0 の比較は false になるからだ。そして試験は赤くならない。

7. **スライドで「次へ」を押すと、矢印キーが効かなくなる** (`slides/assets/slides.js:31`, `:43`)
   - **What this is:** スライドのページ送りとキー操作。
   - **Problem:** keydown は、フォーカスが `button` や `a` にある時は無視する。「次へ」ボタンをクリックするとフォーカスがボタンに残る。目次で項目を選んでも、43 行目でフォーカスが目次ボタンへ戻る。どちらの後も、→キーを押しても進まない。`tests/browser_ui.py:164` は先に body をクリックしているので、この不具合が見えない。
   - **Fix:** 無視する対象から `button,a` を外し、`input,textarea,.mermaid` だけにする。ボタンは矢印キーを使わない。
   - **If we skip it:** キーボードで操作する利用者には、スライドが途中で動かなくなったように見える。

8. **OpenFOAM の交換コードが 4 つあり、符号と時刻の意味がそれぞれ違う** (`examples/openfoam/boundary.py:16`, `examples/openfoam/coupling.py:14-21`, `examples/openfoam/file_adapter.py:35`, `:42`, `:47`, `examples/openfoam/field_adapter.py:98`, `:114`, `:128`)
   - **What this is:** CFD（流体解析）の壁の熱流束を集中熱容量へ渡す adapter。
   - **Problem:** boundary は「CFD から外向き＝正、戻り値 (-q, q)」、file_adapter は「外向き＝そのまま外部側へ +」、field_adapter は「wallHeatFlux 正＝固体へ入る、だから -sum」。時刻も違う。file_adapter は `time_s` を開始時刻とみなして完全一致で比べ、`time_s + dt` を返す。field_adapter は終了時刻とみなして isclose で比べ、`time_s` をそのまま返す。coupling は書いた JSON を自分で読み戻すだけで、交換相手がいない。
   - **Fix:** field_adapter（実 OpenFOAM 形式を扱う唯一のもの）を残す。boundary と file_adapter の検査（単位・stale 拒否・原子的書込）は、その中にすでにある。coupling は 2 集中容量の教材として、章 26/33 の説明だけ残すか削除する。
   - **If we skip it:** `src/python/` へ移す時に別々の規約がそのまま残り、連成の符号を誤る原因になる。

9. **同じ規則の写しが複数あり、片方だけ直すと壊れる**
   - **What this is / Problem:** 次の組は同じ規則を 2 か所以上で持っている。
     - 見出し slug（見出しから作るリンク用の短い名前）の規則: `scripts/build_slides.py:36` と `scripts/validate_repository.py:44`。片方だけ変えると、検証は通るのにスライド内の章リンクがずれる。
     - PID 制御: `examples/controls/extended.py:5-26` と `examples/python/hvac_capstone.py:27-33`。anti-windup（積分の暴走止め）の境界が `0 <= raw <= 1` と `0 < raw < MAX_HEAT` で違う。
     - priority array（BACnet 風の優先度つき書込）: `examples/controls/learning.py:4-15` と `examples/controls/adapters.py:39-57`。
     - 温度レジスタの復号: `examples/controls/local.py:27-30` と `examples/controls/modbus_loopback.py:67`。
     - 熱交換 `q = h·A·ΔT`: `examples/controls/local.py:15-19`、`examples/openfoam/coupling.py:16`、`examples/rust/src/main.rs:1-5`。
   - **Fix:** 各組で 1 つを残して import する。slug は `build_slides.py` に関数として置き、`validate_repository.py` から import する。
   - **If we skip it:** `src/` へ移す時に写しが言語ごとに増える。

10. **`examples/controls/local.py` は他のファイルの古い版** (`examples/controls/local.py:1-47`)
    - **What this is:** Controller、熱交換、レジスタ符号化、MockLink の 4 つ。
    - **Problem:** 全部 `extended.py`（PID/RetryLink）と `modbus_loopback.py` に、より完全な形である。参照は `tests/test_integration_local.py` と古い報告だけ（grep で確認）。章からはリンクされていない。しかも試験は `from examples.controls.local import ...`（パッケージ import）で、`validate_all.py` が ROOT を sys.path に入れた時しか動かない。
    - **Fix:** `local.py` と `tests/test_integration_local.py` を削除し、`validation_groups.json` の core から 1 行消す。
    - **If we skip it:** 47 行と試験 1 本を、意味のないまま移し続ける。

11. **章を消したり名前を変えたりしても、古いスライドが残る** (`scripts/build_slides.py:19`, `scripts/validate_repository.py:66`)
    - **What this is:** HTML スライドの生成と、章数の検査。
    - **Problem:** 生成は上書きするだけで、元の章が無い HTML を消さない。検査は「36 以上」なので、古い HTML が残っていても通る。章番号を振り直すと、古い章が一覧に無いまま公開され続ける。
    - **Fix:** 生成の最後に、`output/'chapters'` の中で今回作っていない `*.html` を削除する。または検査を `chapters` と `decks` の stem 集合が等しいか、で比べる。
    - **If we skip it:** `src/` 構造へ移す時、章を再編すると古いページが紛れ込む。

12. **試験が作業ツリーの `data/cache` に書き込む** (`tests/test_ssp_reference_archive.py:27`)
    - **What this is:** SSP archive の生成と検証の試験。
    - **Problem:** 2 本目の試験だけ、一時フォルダでなく `ROOT/data/cache/fmi-ssp/test-two-feedthrough.ssp` に書く。1 本目（13-24 行）は tempfile を使っている。
    - **Fix:** 1 本目と同じく `tempfile.TemporaryDirectory()` を使う。
    - **If we skip it:** 並列実行で衝突する。cache の掃除で消してよいかもわかりにくい。

### Nice to have（できれば）

13. **熱 FMU の変数番号が直書き** (`examples/controls/thermal_closed_loop.py:41`, `:49`, `:53`)
    - **What this is:** Python 側から C 製 FMU の T/C/G/TEnv/Q を読み書きする部分。
    - **Problem:** valueReference（FMU 内の変数番号）0-4 を数字で書いている。`modelDescription.xml` で順番を変えると、別の変数に値を入れてしまう。試験のどこかで値の不一致として見つかるはずだが、原因は追いにくい。
    - **Fix:** `md.modelVariables` から名前で引く。2 行増えるだけ。
    - **If we skip it:** 今は一致しているので壊れない。将来の変更時の罠になる。

14. **文書が実際のパスと合っていない** (`README.md:21`, `README.md:29`, `HANDOFF.md:64-65`)
    - **What this is:** 作業場所と残作業の説明。
    - **Problem:** README は `/opt/data/.../.git-worktree/rebuild-terra` を作業場所としているが、実体は `/home/mermaidscandalous/monorepo/Chaos/20261103_ModelicaLearningJP` で、正本は main。HANDOFF の残作業は「1.」の次が「0.」になっている。
    - **Fix:** README の「現在の作業場所」節を、「clone 先の直下で実行する」の 1 文に置き換える。HANDOFF は 0 を先頭へ移す。
    - **If we skip it:** 次の担当者が存在しないパスへ `cd` する。

（このほかに小さな指摘が 4 件ある。`fetch_reference_fmu.py` は壊れた cache を自動で取り直さない。`environment.py` と `basics.py` の出力先の既定値が今いるフォルダ基準。`test_protocol_loopback.py:16` は依存が無い時 `p` が None のまま使って AttributeError になる。`hvac_capstone.py` の SVG 凡例が固定座標。どれも 1 人が手元で使う範囲では害が小さいので、番号は付けなかった。）

## 削除・統合・分割の候補（`src/<言語>/` 移行向け）

移行先は GlobeMode 流の `src/python/`、`src/rust/`、`src/modelica/`、`src/c/`、将来は `src/julia/`、`src/gleam/`、`src/elixir/`、`src/zig/`、`src/go/` という前提。

| 区分 | 対象 | 案 | 根拠 |
|---|---|---|---|
| 削除 | `scripts/validate_integrations.py` | 削除 | 指摘 3。参照は報告 1 件だけ |
| 削除 | `examples/controls/local.py` と `tests/test_integration_local.py` | 削除 | 指摘 10 |
| 削除 | `examples/openfoam/boundary.py` と `tests/test_openfoam_boundary.py` | field_adapter に統合して削除 | 指摘 8。参照は章 26 と FILES.md だけ |
| 統合 | `examples/openfoam/file_adapter.py`（JSON 版）と `field_adapter.py` | field_adapter 1 本に統合。JSON fixture 試験（`tests/test_adapter_acceptance.py:18-21`）は field fixture へ寄せる | 指摘 8 |
| 判断 | `examples/openfoam/coupling.py` | 2 集中容量の教材として `src/python/teaching/` に残すか、章の数式だけにして削除 | 交換相手のいない自己往復（`coupling.py:14-18`） |
| 統合 | `learning.MockPriority` と `adapters.MockAnalogOutput` | adapters 側に一本化 | 指摘 9 |
| 統合 | PID（`extended.PID` と `hvac_capstone` の内蔵版） | `extended.PID` に寄せ、hvac は出力上限を引数で渡す | 指摘 9 |
| 統合 | slug 規則 | `build_slides.py` の関数を `validate_repository.py` から import | 指摘 9 |
| 統合 | パス安全検査 `file_adapter._path` と `field_adapter.safe_path` | `safe_path`（`strict=True` の厳しい方）に一本化 | 2 つで resolve の厳しさが違う（`file_adapter.py:13`、`field_adapter.py:90`） |
| 分割 | `examples/controls/protocol_loopback.py`（182 行） | `bacnet_loopback.py` と `knx_loopback.py` に分ける。56 行目以降は途中で import しなおしている | 2 つの規格で依存も試験も別。行数ではなく役割で分ける |
| 分割 | `examples/rust/` | `src/main.rs`（熱交換 7 行）と `src/bin/fmi2-feedthrough.rs` は無関係。crate 名 `integration-heat` も中身と合わない。`src/rust/fmi2-feedthrough/` 1 crate にし、熱交換は削除するか Python 版へ寄せる | `Cargo.toml:2`、`main.rs:1-7` |
| 移動 | `examples/fmi/thermal-native/thermal.c` と `include/` | `src/c/thermal-native/`。`build.py` は `ROOT = HERE.parents[2]`（9 行）なので、深さが変わると出力先がずれる | 下表 |
| 報告整理 | `reports/` の時点別ファイル | 下記 | |

### reports/ の整理案

参照数は、`slides/` を除いて grep で数えた（自分自身は数えない）。

- **残す（正本）:** `STATUS.md`（6）、`validation.md`（47）、`REQUIREMENTS.md`（2）。
- **validation.md に統合してから削除してよい（参照 0〜2）:** `ui-validation.md`（0、`ui-final-validation.md` が上書き済み）、`acceptance-review.md`（0）、`core-validation.md` と `core-followup.md`（1）、`research-followup.md`（1）、`acceptance-fixes.md`（2）、`handoff-validation.md`（2）、`fmi-ssp-validation.md`（2）、`research-validation.md`（2）、`ui-final-validation.md`（2）。
- **残すが `reports/history/2026-11-0x/` へ移す（章からリンクされている）:** `controls-cfd-validation.md`（17）、`integration-validation.md`（14）、`thermal-closed-loop-validation.md`（7）、`protocol-loopback-validation.md`（6）、`openfoam-field-validation.md`（4）、`repro-capstone-validation.md`（3）。移すと章のリンクが切れる。`scripts/validate_repository.py` が検出するので、同じコミットで直す。
- `STATUS.md` の「前回保存時点」表は、新しい節と食い違っている（例: 「KNXnet/IP・BACnet通信…は未実装」と「BACnet/KNX UDP loopback 実装」）。表を 1 つにまとめる。

## 移動で壊れる依存（grep で確認したものだけ）

### ROOT 定数（`Path(__file__).resolve().parents[N]`）で深さを決めている所

`src/<言語>/` へ移すと深さが変わり、全部ずれる。

| ファイル:行 | 定義 | 参照先 |
|---|---|---|
| `scripts/build_slides.py:11`, `:78-79` | `parents[1]` | `docs/chapters`, `slides` |
| `scripts/build_catalog.py:8-9` | `parents[1]` | `catalog/libraries.json` |
| `scripts/fetch_reference_fmu.py:9-10` | `parents[1]` | `data/cache/fmi-ssp` |
| `scripts/validate_all.py:10-11`, `:30` | `parents[1]` と sys.path へ ROOT | `tests/`（`TESTS_DIR`） |
| `scripts/validate_repository.py:64-65`, `:83`, `:101` | `parents[1]` | `docs/chapters`, `slides/chapters`, `catalog/libraries.json` |
| `examples/ssp/build_ssp.py:9-11`, `:98` | `HERE.parents[1]` | `data/cache/fmi-ssp`、HERE の SSD/SSV/SSM |
| `examples/fmi/thermal-native/build.py:8-9`, `:14` | `HERE.parents[2]` | `data/cache/thermal-native/ThermalNative.fmu` |
| `examples/openfoam/run_field.py:23` | `__file__` の親 | `solid-slab/` |
| `tests/*.py` の多く（`test_adapter_acceptance.py:8`, `test_catalog.py:7-9`, `test_basics.py:8`, `test_ssp_units.py:10`, `test_thermal_native_fmi.py:8-9`, `test_openfoam_field.py:7-8`, `browser_ui.py:7` など） | `parents[1]` | 下の各パス |

### 試験・script が直に書いている相対パス

- `examples/controls/*`: `tests/test_adapter_acceptance.py:44,52,53,62`、`test_controls_extended.py:14ほか`、`test_controls_learning.py:5`、`test_modbus_loopback.py:5`、`test_modbus_fmu_integration.py:25-26`、`test_controls_fmu_bridge.py:10`（cwd 依存）、`test_thermal_native_fmi.py:9`、`test_protocol_loopback.py:7`（sys.path）
- `examples/openfoam/*`: `test_adapter_acceptance.py:18,21`、`test_openfoam_boundary.py:5`、`test_cfd_coupling.py:7`、`test_openfoam_field.py:8,15,26,54-55,70`
- `examples/python/*`: `test_basics.py:29`、`test_parameter_sweep.py:14`、`test_repro_capstone.py:52`、`test_integration_fmu_runner.py:8`（cwd 依存）
- `examples/fmi/*`: `test_integration_fmu_runner.py:8`（`feedthrough_input.csv`）、`test_thermal_native_fmi.py:14,30,44,63,77`
- `examples/ssp/build_ssp.py`: `test_ssp_units.py:17,42,68`、`test_ssp_reference_archive.py:15,22,28`、`test_ssp_offline.py:17`
- `data/cache/...`: `test_ssp_units.py:13,38,64`、`test_ssp_reference_archive.py:11,25,27`、`test_modbus_fmu_integration.py:7`、`test_thermal_native_fmi.py:15,29,43,62,76`
- `scripts/*`: `test_catalog.py:8`、`test_repository_validation.py:22,39`、`test_slides.py:17,31`、`test_repro_capstone.py:24,34,45`、`test_handoff.py:10`、`test_tooling.py:15,28,38`
- `slides/...`: `browser_ui.py:25,37,47,91,116,119-121,139,149,177,188`（`slides/chapters`, `slides/assets/*`, `reports/browser-artifacts`）
- `docs/chapters`, `slides/chapters`, `catalog/libraries.json`: `test_repository_validation.py:14-17,31-38`（一時ツリーにこの構造を作って検査する）
- `handoff/manifest.json`: `scripts/handoff.py:61,69`（cwd 基準）、`test_handoff.py:38,43,46,53`
- 既定の出力先が cwd 基準: `examples/python/basics.py:57`（`data/basics`）、`scripts/environment.py:24`（`reports/environment.json`）
- Modelica: `examples/modelica/ModelicaLearningJP/check.mos:5` は `loadFile("examples/modelica/ModelicaLearningJP/package.mo")`（root から実行が前提）。`examples/fmi/export.mos:1` は `loadFile("ThermalPlant.mo")`（同じフォルダから実行が前提）。`examples/modelica-external/buildings-simplehouse.mos:5` は `Buildings/Buildings/package.mo`。
- Rust: `examples/rust/build.rs:3` は `src/fmi_callbacks.c`（crate 内の相対パスなので、crate ごと動かせば無事）。

### 同じフォルダにあることを前提にしたモジュール import

移動すると ImportError になる。

- `examples/controls/thermal_closed_loop.py:10` と `fmu_bridge.py:6`: `from extended import ...`
- `examples/controls/protocol_loopback.py:66`: `from adapters import ...`
- `examples/python/parameter_sweep.py:6`: `from hvac_capstone import simulate`
- `examples/openfoam/run_field.py:9`: `from field_adapter import exchange`
- `tests/test_integration_local.py:2`: `from examples.controls.local import ...`（パッケージパス。`examples` という名前そのものに依存）

### 文書側のリンク

いずれも `scripts/validate_repository.py` が切れたリンクを検出する。

- `docs/` と `exercises/` から `../../examples/`、`../../reports/` などへの Markdown リンク: 約 130 本（`grep -oE '\]\((\.\./)+(examples|scripts|data|catalog|reports|tests)/'` で数えた）。うち examples 宛てが 73 本（docs/chapters では 26 章が examples へリンク）。
- 生成済み `slides/chapters/*.html` から同じ先へのリンク: 105 本。生成物なので、`build_slides.py` を再実行すれば直る。
- `FILES.md` の `(examples|scripts|data|tests|catalog|reports)/...` リンク: 59 本。

## 外部ツール連携の現状

`grep -ril`（`.git`・`handoff`・生成スライドを除く）で確認した。

| ツール | リポジトリにあるもの |
|---|---|
| MuJoCo | **無し**（言及も無い） |
| OpenFOAM | **有り（未実行）**。Foundation 12 用の固体スラブケース `examples/openfoam/solid-slab/`（blockMeshDict, controlDict, fvSchemes, fvSolution, 0/T, GPL 表記）。ASCII field adapter `field_adapter.py`。1 step ずつ動かす driver `run_field.py`（`foamRun`/`blockMesh` が無いと停止する）。代用品 `boundary.py`、`file_adapter.py`、`coupling.py`。章 26。合成 fixture で試験済み。実 CFD は一度も動いていない（STATUS、README の solid-slab 節） |
| preCICE | **無し** |
| FlowDesigner | **無し** |
| Isaac Sim / Isaac Lab | **無し** |
| ESP32 | **無し** |

（未追跡の `doc/`・`log/` も grep したが、どれも該当しなかった。）

## Verdict / Lean / Not checked

- **Verdict:** 教材としては健全。最初に直すのは 1（固定ポート）と 2（handoff の cwd）。`src/` 移行の前に 4・10・8 を片付けると、移す量と壊れる所が減る。
- **Lean:** 約 -180 行（`validate_integrations.py` 7、`local.py` と試験 77、`boundary.py` と試験 32、`file_adapter.py` の重複部分、`learning.MockPriority` 12、Rust `main.rs` 7、slug と PID の写し）。依存はもともと最小限で、減らせるものは無い（-0 dependencies）。報告 10 本は統合できる。
- **Not checked:**
  - 試験は 1 本も実行していない（負荷のため）。合否は reports の記載を信じた。
  - OpenModelica、OpenFOAM、BACpypes3、XKNX、FMPy、Playwright で実際に動くかは未確認。
  - `docs/chapters` は 26・36 章と、リンク数だけを見た。本文の正しさは読んでいない。
  - `slides/assets/slides.css`、`mermaid.min.js`、`catalog/libraries.json` の中身、`examples/modelica` の `.mo` 方程式、`examples/ssp/*.ssd` などの XML 本体は読んでいない。
  - 【未確認】`run_field.py` の `time_name`（`.12g`）が、OpenFOAM の実際の時刻フォルダ名と一致するか。
  - 【未確認】BACpypes3 の `NetworkPortObject` にポート 0 を渡せるか（指摘 1 は、空きポートを先に取って渡す案にしてある）。
