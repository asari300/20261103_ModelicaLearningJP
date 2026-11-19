# ADR-0006 サブエージェントの既定を Sonnet / high にそろえる、作者メールを noreply にする、任意の Python の許可を外す

- 状態: Accepted（2026-11-19、S046。ユーザーの判断）

## 背景

2026-11-19 の S031（全体監査）で、2 件が運用の判断として所有者に残った（[監査報告](../audit/2026-11-19-ponytail-audit.md)の指摘 2 と 6）。S045 の報告の「判断待ち」6 件に、ユーザーが午後に答えた。そのうち運用に関わる 3 点をこの ADR にまとめる。

- **監査・レビューのモデル**: CLAUDE.md の 6 節の既定は、実装が Sonnet / high、監査とレビューが Opus / medium だった。2026-11-19 はユーザーの指示（サブエージェントは Sonnet / high で）で、監査（S031）もレビュー（S040）も Sonnet / high で回した。結果は次のとおり。
  - S031: 指摘 13 件（高 1・中 5・低 7）。再現済み 8、論証のみ 5。11 件を S032〜S036 で直した（残りは判断待ちの 2 件）。
  - S040: S032〜S037 の差分（23 ファイル）に指摘 6 件、採用 1。新しい試験が落ちるかを、実装を元に戻す変異 8 通りで確かめた。
  - Opus の監査との比較はしていないので、Opus に比べた見落としの率は不明（S031 の解説書にも書いた）。
- **コミットの作者メール**: 監査の指摘 2。public のリポジトリの履歴に、作者の個人のメールアドレスが全コミット（監査時点で 177 件）に入っている。履歴の書き換えと force push は禁止の運用。
- **任意の Python の許可**: 監査の指摘 6。`.claude/settings.json` の `permissions.allow` にあった `Bash(/usr/bin/python3 -I -)` は、標準入力から渡した任意のコードを確認なしで実行できる。公開の設定ファイルに入っている。

## 決定

1. **サブエージェントの既定は、実装・監査・レビューとも Sonnet / effort high**。CLAUDE.md の 6 節の監査・レビューの行を Opus / medium から Sonnet / high に書き換えた。「読んで論証しただけの指摘は、失敗する試験で再現してから直す」は残す。
2. **コミットの作者メールは GitHub の noreply アドレス**（`<数字のID>+<ログイン>@users.noreply.github.com` の形）。このリポジトリの `git config user.email` を変えた（リポジトリの設定。全 worktree に効く。ユーザー全体の設定は変えていない）。S046 以降のコミットはこのアドレスで作られる。CLAUDE.md の 1 節に書き、`/finish-session` の漏洩検査に `git log main..HEAD --format=%ae | sort -u` が `users.noreply.github.com` のものだけであることの確認を足した。アドレスそのもの・数字の ID は、リポジトリの文書に書かない。
3. **`Bash(/usr/bin/python3 -I -)` は不許可**。`.claude/settings.json` の `permissions.allow` から外し、`permissions.deny` に入れた。必要な Python は、ファイルにして実行する（許可の確認が出る）。

## 結果

- 3 点とも S046 で反映した（`CLAUDE.md`、`.claude/skills/finish-session/SKILL.md`、`.claude/settings.json`、[計画](../plan/rebuild.md)の 0 節）。
- 残ること（この決定では解決していない）:
  - **履歴に残る個人のメール**（177 コミットと、S046 より前の今日のコミット）。書き換えていない。直すには履歴の書き換えと force push が要り、CLAUDE.md の「履歴の書き換え・force push をしない」を変える判断が先に要る。public になってからの日数、clone や fork が既にある可能性があり、書き換えても消えない可能性がある【未確認】。
  - **GitHub 側の設定**（「Keep my email addresses private」「Block command line pushes that expose my email」）。親の `gh` のトークンに `user` の権限が無く変えられなかった。所有者が GitHub の画面で入れる。入れるまでは、手元の設定を間違えると個人のメールで push できる。
  - Sonnet / high の監査・レビューが Opus / medium より見落とすかは、比較していないので不明。見落としが疑われたら、この ADR を Superseded にして既定を戻す。
- 関連: 判断待ちのうち、ライセンスの【未確認】（ADR-0005、`doc/reports/REQUIREMENTS.md:6`）は持ち越し、本文で書き手の意図が要るもの（演習 13、「契約」の語など）は「そのまま」で判断待ちから外した。どちらもコードや運用の文書は変えていない。
