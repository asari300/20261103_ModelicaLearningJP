# S105 `existing-code-fixes`

| | |
| --- | --- |
| 日付 | 2026-12-03 |
| ブランチ | `feature/s105-existing-code-fixes` |
| worktree | `.git-worktree/s105-existing-code-fixes` |
| Phase | 本編 第 4 波（全体の読み直しの後の直し、4 回目） |
| セッション文書 | `doc/sessions/S105-existing-code-fixes/` |
| セッション記録 | `log/sessions/` は親が扱う |

## 依頼

所有者の判断（2026-12-03）「既存コードの後始末は直す」。`open-points-index.md` の問い 6 と、wave1b・wave2・wave3 の群 h の全件を、失敗する試験で再現してから直す。直したコードを事実として書いていた本文・演習・図解・ノート・図のモジュールを合わせる。教材の数値は変えない。S104（MSL の版）と S106（`references.md`・出典台帳）の持ち分には触らない。

## 決めたこと

- FMI 2.0.5 の配布元（`2_1_common_api.adoc`、`4_2_co-simulation_api.adoc`）を `curl` で読み、`fmi2Terminate` は `fmi2Error`・`fmi2Fatal` の後は不可、`fmi2FreeInstance` は `fmi2Fatal` の後だけ不可、と確かめた（確認日 2026-12-03）。
- Rust の出力不一致は、status が成功のままなので終了の擬似コードに合わせて `terminate` してから戻す。行を増やさず、55 行・`unsafe` 8・戻る場所 8 を保った。
- `0x7FFF` と下限 -273 は、仕様書の本文が未取得で、二次情報（XKNX・Qt）による。弾く側に倒した。
- `estimate_gain` の符号、start=output・end=input、`encode_int16` の置き場所、hvac の SVG の `<title>`ほかは直さない（理由は解説書 3 節）。

## やったこと

- コード: `src/Python/controls/{fmu_bridge,adapters,modbus_loopback}.py`、`src/Python/ssp/build_ssp.py`、`src/Modelica/{model_counts,verify_results}.py`、`src/Rust/fmi-feedthrough/src/bin/fmi2-feedthrough.rs`、`src/Rust/fmi-feedthrough/tests/fmi_shutdown.rs`（新規）。
- 試験: `tests/test_existing_code_fixes.py`（新規、core に登録）、`tests/test_ch06_package_structure.py` の注釈。
- 図のモジュール: `fig_rust_fmi_order.py`、`fig_register_encoding.py`、`fig_sha256_example.py`。`data/rust-fmi-order/ownership_order.svg` の凡例の 1 行が変わった。
- 本文・演習: 23・29・31・35 章、演習 23・31・35、図解 23・31・35（`.src.html` と生成した `.html`）、ノート 23・31、`slides/chapters/` の 4 章。
- 文書: 解説書、スライド、`doc/sessions/README.md`・`doc/plan/rebuild.md`・`open-points-index.md` の各 1 行。

## 検証

- `tests.test_existing_code_fixes`: 直す前は 15 件中 失敗 8・エラー 2、直した後は 15 件 OK（手元で実行）。
- `scripts/validate_all.py`: `CORE: PASS=268 FAIL=0 SKIP=0 EXPECTED_FAIL=0`、終了コード 0（最初の 1 回は図の本文の照合（`fmi2-feedthrough.rs:51` が本文に無い）で 1 件落ちた。演習 23 に戻して直した）。
- `build_figures.py --check`: 23 モジュール、120 ファイル、差 0・エラー 0。
- `build_slides.py`: 36 章・486 枚（前と同じ）。`build_catalog.py build`: 差分なし。
- 字数（`inventory.py`）: 23 章 3495 → 3495、29 章 5460 → 5460、31 章 3979 → 3935、35 章 3452 → 3434。
- `sh scripts/explainers.sh build`: 変わった HTML は ch23・ch31・ch35 の 3 本。
- `mise run marimo:check`: 36 本を実行、`tests.marimo_strict` 3 件 OK、終了コード 0。
- `rustfmt`（構文のみ）: `fmi2-feedthrough.rs` と `fmi_shutdown.rs` が構文として読めた。**cargo は回していない。手元では未コンパイル**（型・借用の確認は CI の `rust` ジョブ）。
- 実 FMU の `fmu_bridge.py`（FMPy が `.venv` に無い）: 未実行。偽の FMU（モック）で 4 通りだけ。CI の `fmi` ジョブに任せる。
- `validate_repository.py`: 0 errors。`check_docs.py`: 文書 444 件・相対リンク 1243 件・切れ 0 件。manifest: 最後のコミットで作り直し、`verify` を通した。
- `--protocols`: `.venv-protocols` が無く作らず、CI の `protocols` ジョブに任せる（Modbus の loopback は core の `tests.test_modbus_loopback` と新しい試験が実ソケットで通った）。
- セッション記録の `--check`・漏洩検査: 親が行う。
- CI の結果: S105 自身の CI は、マージ後に親が確かめる（Rust は、親が 2026-12-03 に手元で `cargo test --locked` を回し、fmi-feedthrough の 7 件が通り 1 件が ignored（参照 FMU が要る）であることを確認した）

## 残したこと

- `rust` ジョブ（`fmi_shutdown.rs` のコンパイルと 4 件、`fmi2-feedthrough.rs` の変更）、`fmi` ジョブ（実 FMU の `fmu_bridge.py`）、`protocols` ジョブ、`core` の図の照合を、親が CI で見る。
- 判断待ちは解説書 7 節（hvac の SVG、`estimate_gain` の符号、`encode_int16` の置き場所、KNX 03.07.02 の取得、実 FMU の経路）。
