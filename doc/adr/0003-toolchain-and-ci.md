# ADR-0003 道具の版は mise、試験は GitHub Actions

- 状態: Accepted（2026-11-08、S007）

## 背景

ユーザーは Python・Rust・Julia・Gleam・Elixir・Zig・Go からの利用を求め、2026-11-08 に「他の言語の取り扱いも GlobeMode や DL4mine（Colorful_DL4US）を参考に mise で構成、テストは GitHub Actions（public にした）」と指示した。それまで言語の版の指定は無く、Go と Gleam は mise に入っていても版が解決できなかった。CI も無かった。

## 決定

- 道具の版は `mise.toml` で固定し、`mise.lock`（`lockfile = true`）をコミットする。Python は mise に書かず、core は `scripts/setup.sh` の `.venv`、Playwright は uv の一時環境のまま。
- 各言語の例は「ロジックを持たない薄い例」とし、最初の 1 本は `data/basics/basics.csv` の陽的オイラー法の再現。照合は Python の試験 1 本（`tests/test_lang_examples.py`、群 `lang`）にまとめる。
- CI は `.github/workflows/ci.yml`。`main` への push と手動実行で回す（PR は使わない。GlobeMode と同じ）。ジョブは core（`mise run check` 相当）と lang（`mise run lang:test` 相当）。
- lang ジョブの BEAM（Erlang・Elixir・Gleam）は `erlef/setup-beam` で入れ、mise には `MISE_DISABLE_TOOLS` で使わせない。GlobeMode で mise の Erlang 27 が ubuntu-24.04 の glibc で動かなかったため。

## 結果

- 手元は `mise install` の後に `mise run check`・`mise run lang:test` で CI と同じ検査を回せる。
- Rust（`src/Rust`）と FMI・SSP・通信の群は、`src/` への移動（S004）の後に CI のジョブを足す。→ S009 で rust（esp32-modbus と fmi-feedthrough、実 FMU の試験を含む）・fmi（FMI と SSP の群）・protocols（Python 3.12 の別環境）を足した。参照 FMU は版と SHA-256 を固定して毎回取得する。
- 5 言語の出力は Python の CSV とビット単位で一致した（2026-11-08）。演算の順序を変えると一致しなくなるので、例を直すときは順序を保つ。
- S010・S011・S012 で、手元に入れない外部ツール（preCICE 3.4.1、OpenFOAM 12、OpenModelica 1.27.2）を CI のランナーに公式の配布物（版を固定）から入れて実行するジョブを足した。手元の機械を変えずに「未実行」を減らせる。重いジョブも 1〜2 分で終わる（2026-11-08）。
- 2026-11-08 の夕方、github.com のリリースの取得が HTTP 504 を返し続けた（preCICE の deb、Reference-FMUs、mise 本体、setup-beam）。`curl --retry` と `fetch_reference_fmu.py` の再試行（S020）を足し、落ちたら `gh run rerun --failed` で失敗したジョブだけ回し直す。S029: 読み取りの途中のタイムアウト（main の run 42472901473 の `fmi` で `response.read()` が `TimeoutError`）と切断（`ConnectionError`）も、`fetch_reference_fmu.py` は取り直すようにした（4xx は取り直さない。SHA-256 の照合はそのまま）。mise-action の `fetch_from_github: false` も試したが、チェックサムのファイルを github.com から取るので効かなかった（S026、run 42467004656）。続くようなら取得物を `actions/cache` に載せる。
- S035（2026-11-19、監査 2026-11-19 の指摘 9・10）: 全ジョブに `timeout-minutes`（10〜30 分）を付け、パイプ（`a | b`）のある step は `shell: bash`（`-eo pipefail`）で動かす。OpenModelica の apt 鍵は、公式の告知にある指紋と照合する（OpenFOAM の 2 つは公式が指紋を公開していないので照合しない【未確認】）。試験は `tests/test_ci_workflow.py`。詳細は [S035 の解説書](../sessions/S035-ci-hardening/解説書.md)。
