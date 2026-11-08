# ライブラリ・周辺技術調査の検証記録

- 実施：2026-11-05 UTC。実モデル：ランタイム表示 `gpt-6.1-terra`。effort：環境変数から取得できず未確認。
- 一次資料：公式 README、`package.mo`、公式サイト、公開元 GitHub API を HTTP 取得し、URL と確認日を [担当引用台帳](sources-research.json) に記録。Crossref メタデータと Google Patents は補助資料であり、官庁公報とは区別する。取得時点のブランチ本文であり、全 URL が固定コミットではない。
- 建物ライブラリ：公式 IBPSA README は Buildings・AixLib へのコード統合を説明。開発版 `package.mo` は Buildings 15.0.0 / Modelica 4.1.0、IBPSA 4.0.0 / Modelica 4.1.0、AixLib 3.0.1 / Modelica 4.0.0、SDF 0.4.4、Modelica_DeviceDrivers 2.1.1 を宣言。宣言の読取であり、固定リリースでのロード成功ではない。Buildings README の安定リリース記載は 14.0.0。
- VCLib は RWTH X-HD の Modelica 動的サイクル、VCLibPy は独立した Python 定常設計用フレームワーク。AixLib への統合は README 上の予定であり、統合完了とは主張しない。
- 共有チャット：指定 URL に HTTP 200 を得たが返った HTML はアプリのシェルで、要求された会話本文は含まれない。ブラウザは Xvnc 等不足で起動できず、本文は取得できなかった。FOSSEE の教材・flowsheet 個別ページは urllib タイムアウト。抽出サービスも search-only 設定により利用不可。

## 実行済み

- 先行 RED：`python3 -m unittest discover -s tests -p test_catalog.py -v` は実装とデータの不存在により失敗。3件中2失敗・1エラー。
- GREEN：同コマンド 3件成功。必須フィールド・ID重複、検索ヒット、検索不一致、生成済みファイルの再現性を対象とする。
- `python3 scripts/build_catalog.py build --check`：成功。`search VCLibPy`：終了コード0。
- 担当13章の節数、引用IDと台帳URLの一致、章内相対リンクを Python で検査：13章、全章8節以上、エラー0。
- 例の計算は Python で 200 kW、COP 3、流量 4 kg/s、exp(-1)=0.36787944117144233 を確認。

## 静的確認・未実施

- Modelica / Rumoca / 外部ライブラリの実機能：`omc` と `rumoca` コマンドが見つからず未実行。Cargo は存在するが大規模ビルドは未実施。Decay.mo は静的な教材入力であり、IR生成・シミュレーション成功は主張しない。
- catalog のテストは実ツール互換性、外部依存、ライセンスの完全性、数学モデルの正しさを検証しない。FMI・FMU書出し、BOPTEST、EnergyPlus、HIL、MPC は未実行。
- ClaRa の版・配布条件・例、各 IDE の一次年表、国内の実際の Modelica 製品採用と日本の特許公報、海外特許の官庁公報、実在 FMU 配布経路、広い分野の個別ライブラリは追加調査が必要。これらを補わずに網羅完了としない。
- HTML 生成・ブラウザ目視は担当外。共通 `THIRD_PARTY_NOTICES.md` は親担当に委ねる。外部配布物や未確認条件の外部モデルは同梱していない。
