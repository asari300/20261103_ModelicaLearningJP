// S126: 「ブラウザで動かす」島（<modelica-try-it>）の、ビルド時に決まる部分。ADR-0009。
// 外部のサイトは、読者がボタンを押したときだけ iframe で読み込む（src/scripts/try-it.js）。ここは何も読み込まない。
import fs from 'node:fs';
import path from 'node:path';

// 版をパスで固定する。1.28/ は毎日変わり、latest/ は master のビルド。1.28 の正式版が出たらここと book/start/browser.md を替える
export const PLAYGROUND = 'https://playground.openmodelica.org/v1.28.0-dev.beta.1/';
export const MODELICA_PACKAGE = 'src/Modelica/ModelicaLearningJP/package.mo';
// Markdown の中の目印。GitHub では見えない HTML コメントなので、Markdown 単体の表示は変わらない
export const MARKER = /^<!--\s*modelica-try-it:\s*([A-Za-z_]\w*)\s*-->$/;

const escapeAttr = (s) => s.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');

// package.mo の `  model NAME` から `  end NAME;` までを、字下げ 2 を外して返す（手で写さない）
export function extractModel(packageMo, name) {
  const lines = packageMo.split('\n');
  const start = lines.findIndex((l) => l === `  model ${name}` || l.startsWith(`  model ${name} `) || l.startsWith(`  model ${name}\r`));
  const end = lines.indexOf(`  end ${name};`, start);
  if (start < 0 || end < 0) throw new Error(`${MODELICA_PACKAGE} に model ${name} が無い`);
  return lines.slice(start, end + 1).map((l) => l.replace(/^ {2}/, '')).join('\n') + '\n';
}

// OpenModelica Playground のシミュレータが読む設定（simulator/index.html の loadConfig。title・defaultExample・examples[id, label, source]）
export function buildConfig(name, source) {
  const id = name.toLowerCase();
  return { title: 'ModelicaLearningJP', defaultExample: id, examples: [{ id, label: name, source }] };
}

// ?config= に data: URL で設定を渡す（公開サイトの JSON を取りに行かない。モデルは URL の中にあり、サーバへ送らない）
export function simulatorUrl(config) {
  const data = 'data:application/json,' + encodeURIComponent(JSON.stringify(config));
  return `${PLAYGROUND}simulator/index.html?config=${encodeURIComponent(data)}&id=${config.defaultExample}`;
}

export function tryItHtml(name, repoRoot) {
  const source = extractModel(fs.readFileSync(path.join(repoRoot, MODELICA_PACKAGE), 'utf8'), name);
  const url = escapeAttr(simulatorUrl(buildConfig(name, source)));
  return `<modelica-try-it data-model="${name}">
<p class="try-it-note">下のボタンを押すと、外部のサイト（<code>playground.openmodelica.org</code>）のページをこのページの中に読み込み、<code>${name}</code> を入れた状態で動かします。押すまでは外部へ接続しません。モデルは自分のブラウザの中で実行され、サーバへ送られません。初回は十数秒かかります。</p>
<p class="try-it-links"><a data-try-it-open href="${url}" target="_blank" rel="noopener noreferrer">新しいタブで開く（${name} を入れた状態）</a>。読み込めないときや JavaScript を使えないときは、このリンクか、上の手順を使ってください。</p>
</modelica-try-it>`;
}
