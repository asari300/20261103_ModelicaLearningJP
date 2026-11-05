# 受入レビュー対応（担当範囲）

## 実装・修正
- Rust FMI 2 Feedthrough出力の有限性を比較前に検査。成功ステータスでNaNを返すC mockの回帰を追加。章23の「FMUをロードしない」旧記述を修正。章20にFMI 2のguid/linux64/fmi2とFMI 3のinstantiationToken/platform tuple/fmi3の違いを追加。
- SSP例専用検査は、FMU変数とSSDコネクタ、および接続両端のReal単位属性を厳密な文字列で比較。両方未指定は許容するが単位不明であり、無次元とは扱わない。片側未指定、不一致は拒否。明示的な`1`の一致、K/s不一致、指定/未指定不一致を試験。章24は範囲を限定。
- `examples/openfoam/file_adapter.py` と `fixtures/flux.json`: 独自JSONの面熱流[W/m2]と面積[m2]を積分し0D陽Euler更新、温度境界JSONを原子的に保存。step/time、単位、有限性、相対パス・symlink脱出を検査。80 W×5 sで相手+400 J/CFD−400 J、300→304 Kのfixture試験。呼出側が時系列の単調性・再生防止と、信頼済みディレクトリの並行変更防止を担う。
- `examples/controls/adapters.py`: KNX DPT 9温度codec、型/単位付きpriority mock、FC03読値をK/degCへ変換して注入setterへ渡す写像。実loopbackとmock setterに加え、FMPyの公式Feedthrough FMUへの実信号結合を試験。FMUのunit属性は未指定で℃は試験上の仮定。
- 章26、29〜32と対応演習を実装・検証範囲に合わせた。章26のケースリンクもREADMEに修正。

## 実行結果
- `cargo test --manifest-path examples/rust/Cargo.toml --locked`: 5 passed、公式FMU 1 ignored。`REFERENCE_FMU_DIR="$PWD/data/cache/fmi-ssp/feedthrough" cargo test --manifest-path examples/rust/Cargo.toml --locked -- --ignored --nocapture`: 公式FMU 1 passed。
- `PYTHONDONTWRITEBYTECODE=1 REFERENCE_FMU="$PWD/data/cache/fmi-ssp/Feedthrough.fmu" .venv-integration/bin/python -m unittest discover -s tests -v`: 48 tests OK、skipなし。FMPy runnerは未指定入力5件のwarningを表示。
- `.venv-integration/bin/python examples/ssp/build_ssp.py --validate --xsd data/cache/fmi-ssp/test-two-feedthrough.ssp`: SSP例の参照とSSP 2.0 XSD valid。`.venv-integration/bin/python scripts/validate_repository.py`: 0 errors。
- TDD: Rust NaNおよびSSPの2種類の不一致は実装修正前に期待したアサーション失敗を確認し、修正後GREEN。adapter 4件は実装前にテストを作成・実行したが、そのREDは新規モジュール不在のFileNotFoundErrorであり、振る舞いのアサーション失敗を確認する厳密なREDではなかった。実装後にGREEN、fixture/結合/境界試験を追加した。厳密TDD完全達成とはしない。

## 未完・制約
- SSPは単位名の一致のみで、単位定義の次元/換算、SSVパラメータの単位整合、一般SSP全体には非対応。両方未指定で通過しても物理整合は証明されない。SSP実行器未検証。
- OpenFOAM固有field読取/書換やソルバ接続は未実装。人工JSONだけであり実CFD連成ではない。OpenFOAM未導入による実CFD実行は依存未検証。
- KNX telegram/KNXnet-IP、BACnet通信、実設備接続は未実装。BACnet模擬は標準完全実装ではない。FC03→FMUのメタデータ単位照合、鮮度/リプレイ管理、安全制御は未実装。設備FMU＋PID閉ループは未実装であり、OpenModelica未導入による生成実行未検証とは区別する。
- 信頼できないネイティブFMUの隔離、並行攻撃者に対するファイルシステムのTOCTOU対策は未実装。教材を実設備に接続しない。
- HTML再生成・handoff/manifest統合と本担当外のレビュー項目は親担当。Git操作はしていない。
