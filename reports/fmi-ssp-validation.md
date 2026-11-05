# FMI / SSP 検証記録

2026-11-05 10:30 UTC、作業先 `.git-worktree/rebuild-terra`。Rust 1.99.1、Cargo 1.99.1、Python 3.12.3、FMPy 0.3.26、lxml 6.1.3。Terra使用、effort実値未確認。

## 実行結果

- `python3 -m unittest tests.test_ssp_reference_archive -v`: 最初はbuilder不存在で失敗。実装後3 tests OK。型をRealからIntegerに変更する負例を追加した際、最初に不正を見逃すことを確認し、修正後に拒否。例専用の参照/型/接続/パラメータ検査であり、汎用SSP検証器ではない。
- `.venv-integration/bin/python examples/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/test-two-feedthrough.ssp`: SSD/SSV/SSMは公式SSP v2.0 XSDに合格。SSP実行器では未実行。
- `python3 scripts/fetch_reference_fmu.py`: キャッシュの両ZIPとFMUのSHA-256照合、抽出に成功。各スクリプト指定URLから別途HTTP取得した生データも下記SHA-256と一致。
- `cargo test --manifest-path examples/rust/Cargo.toml --locked`: オフライン4 tests OK、実FMU test 1 ignored。C模擬ライブラリのsetupエラーでfreeを確認。
- `REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path examples/rust/Cargo.toml --locked -- --ignored --nocapture`: 実FMU 1 test OK。
- `cargo run --quiet --manifest-path examples/rust/Cargo.toml --bin fmi2-feedthrough -- data/cache/fmi-ssp/feedthrough`: `t=1 output=2`。実FMUでinstantiate/setup/init/set/step/get/terminate/freeの正常経路。
- `REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv-integration/bin/python -m unittest tests.test_integration_fmu_runner -v`: 1 test OK、他型入力未指定の警告5件。
- `python3 -m unittest discover -s tests -v`: 24 tests OK、うち1 skipped（Python実FMU環境変数なし）。この実行時はSSPキャッシュあり。
- 20〜25章は各10節。XML3ファイルはZIPを展開せず直接閲覧可能。

## Python時刻比較の根拠

FMPy 0.3.26 `simulateCS`のFMI2経路を確認: 通信点t_nで線形補間入力をapply、値を保持し次の通信点へdoStep、その後サンプルする。入力がu(t)=tのreference Feedthroughでは `y(t_n)=t_(n-1)`（初期値0）。同一行時刻と比較し1e-12とした場合のREDは差0.004000000000000059で失敗。時刻を整合した独立期待値と1e-12で全501行が合格。0.004の許容差への事後緩和は採用しない。別masterやFMPy版にこの順序を一般化しない。

## ABIと配布条件

FMI 2 C ABIに対してcallbacksはrepr(C)、可変長loggerはC実装、Boolean/statusはint、value referenceはuint32、配列長はsize_t、realはdouble。Linux x86_64の対象実物で動作確認。信頼できないFMUはネイティブコードであり隔離なしに実行しない。setup失敗のfree試験は1経路であり全ての異常動作を証明しない。

参照FMU ZIP SHA256 `b6b4a195b9c0f6bdd3459cd949cbb35fc21ee2049d6dab4cb7a3ba7da63b1e97`、FMU `97efc93d9317a4f313a7075aac199107416015dfe394407ff341030861914f96`、SSP ZIP `18886b84f7e5814c5c8eed718b5527558d1c01d3153b51402029fb048126f133`。同梱FMUとXSDのライセンスはBSD 2-Clause、著作権表示・条件・免責全文は取得後のcache内各LICENSE参照。仕様書自体の条件とは区別する。

## 未検証・制約

SSP実行器でのシステム実行、OpenModelicaによる熱FMUの生成と解析解比較、別OS/CPUのABI、全異常時のfreeは未検証。一般的SSPの完全な意味検証や外部FMUの安全性を保証しない。スライドは担当範囲外で未再生成。
