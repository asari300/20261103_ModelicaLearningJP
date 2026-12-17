#!/usr/bin/env python3
"""S153・S154: marimo ノートブックを実ブラウザ（Chromium）で開き、入力部品を動かして出力が変わるかを確かめる。手元だけ。CI では回さない。

使い方（リポジトリの直下で。.venv-browser は `mise run browser:test` と同じ作り、.venv-marimo は `mise run marimo:check` と同じ作り）:

    .venv-browser/bin/python scripts/marimo_browser_check.py                         # src/marimo/dd_*.py をすべて
    .venv-browser/bin/python scripts/marimo_browser_check.py src/marimo/dd_solver_order.py --shots /tmp/shots --json /tmp/r.json
    .venv-browser/bin/python scripts/marimo_browser_check.py src/marimo/ch*.py --skip-label omc   # 章のノート。omc を起動するボタンは押さない（S154）
    .venv-browser/bin/python scripts/marimo_browser_check.py src/marimo/ch05_euler_stability.py --button-timeout 300   # omc を起動するボタンも押す。押したあとに増えた文字も出す（S158）

ノートごとに `marimo run --headless --host 127.0.0.1` を空きポートで 1 つだけ起動し（終われば PID を指定して止める）、次を確かめる。
  - 描画とセルの例外（サーバーのログの Traceback、ブラウザの console の内部エラー、pageerror）
  - ページに現れた入力部品（slider・dropdown・number・checkbox・multiselect・radio・text・run_button。mo.ui.array の中身も）を、名前を決め打ちせずに列挙して 1 つずつ動かし、
    ページの出力（本文の文字と SVG）が変わるか。slider は両端と中央、dropdown は全選択肢を試す。既定値に戻すと動かす前の出力に戻るか。
  - run_button は押して、出力が変わって落ち着くまでの秒数。ラベルに --skip-label の語を含むものは押さず、「押さなかった」として数える（外部の道具を起動するボタン用）
  - 図（幅・高さ 100 px 以上の SVG）に文字と系列（または棒・点）があるか（空でないことだけ）。スクリーンショットを --shots に撮る（図の所と、最初の部品の所。コミットしない）
トークンや URL は表示しない。不具合が 1 件でもあれば終了コード 1。
"""
import argparse
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MARIMO = Path(os.environ.get('MARIMO_VENV', ROOT / '.venv-marimo')) / 'bin' / 'marimo'

# ツールチップ（スライダーに触れると出る値の吹き出し）と aria-live の読み上げ領域は出力ではないので除く。SVG は属性の並びを揃えて文字にする（同じ図でも再描画で outerHTML の属性の並びが変わるため）
SNAPSHOT_JS = """() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {acceptNode: n =>
        n.parentElement.closest('[role=tooltip], [aria-live], [data-radix-popper-content-wrapper], script, style, svg') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT});
    const t = []; while (w.nextNode()) t.push(w.currentNode.textContent.trim());
    return t.join('|') + '\\u0000' + [...document.querySelectorAll('svg')]
    .filter(s => s.getBoundingClientRect().width >= 100)
    .map(s => [...s.querySelectorAll('*')].map(e => e.tagName + [...e.attributes].map(a => a.name + '=' + a.value).sort().join(' ') + e.textContent).join('|')).join('\\n'); }"""
# marimo-ui-element は shadow DOM の中（mo.ui.array の中身）にもあるので、Playwright の locator の evaluate_all で集める
WIDGETS_JS = """els => els.map(e => {
    const c = e.firstElementChild; let label = '';
    try { label = new DOMParser().parseFromString(JSON.parse(c.dataset.label || '""'), 'text/html').body.textContent; } catch (x) {}
    return {tag: c.tagName.toLowerCase().replace('marimo-', ''), label, data: {...c.dataset}};
})"""
CONTAINER_TAGS = ('dict',)  # mo.ui.array / dictionary の外枠。中身を別に動かすので、枠は数えない
CHARTS_JS = """() => [...document.querySelectorAll('svg')].map((s, idx) => {
    const r = s.getBoundingClientRect(), n = t => s.querySelectorAll(t).length;
    return {idx, w: Math.round(r.width), h: Math.round(r.height), role: s.getAttribute('role'),
            axes: [...s.querySelectorAll('line')].filter(l => l.getAttribute('stroke-width') === '1.5').length,
            texts: n('text'), data: n('polyline') + n('path') + n('circle') + Math.max(0, n('rect') - 1)};
}).filter(c => c.w >= 100 && c.h >= 100)"""
# Markdown が描画されず生の記法のまま出ている所（表の縦線が 4 本以上ある文字・表の行や、`` ` `` を含む文がコードブロックになったもの・見出しの #・太字の **）。code・pre の中は除く
RAW_MD_JS = """() => { const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {acceptNode: n =>
        n.parentElement.closest('code, pre, script, style, svg, [role=tooltip]') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT});
    const bad = []; while (w.nextNode()) { const t = w.currentNode.textContent;
        if ((t.match(/\\|/g) || []).length >= 4 || /(^|\\s)#{2,6}\\s/.test(t.trim().slice(0, 8)) || /\\*\\*[^*\\s][^*]*\\*\\*/.test(t)) bad.push(t.trim().slice(0, 50)); }
    for (const pre of document.querySelectorAll('pre')) if (pre.innerText.includes('`') || pre.innerText.split('\\n').filter(l => /^\\s*\\|.*\\|\\s*$/.test(l)).length >= 2) bad.push('(コードブロック) ' + pre.innerText.trim().slice(0, 40));
    return bad; }"""
RUNNING_JS = "() => !!document.querySelector('[data-testid=loading-indicator]')"


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class Server:
    """marimo run を 1 つ起動する。stop() は自分の Popen（PID）だけを止める。"""

    def __init__(self, notebook):
        self.port = free_port()
        self.log = tempfile.NamedTemporaryFile('w+b', prefix='marimo-run-', suffix='.log', delete=False)
        self.proc = subprocess.Popen([str(MARIMO), 'run', str(notebook), '--headless', '--host', '127.0.0.1', '--port', str(self.port)],
                                     cwd=ROOT, stdout=self.log, stderr=subprocess.STDOUT)
        self.url = f'http://127.0.0.1:{self.port}/'
        deadline = time.time() + 90
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError('marimo run exited: ' + self.read_from(0)[-400:])
            try:
                urllib.request.urlopen(self.url, timeout=2).read(1)
                return
            except OSError:
                time.sleep(0.3)
        raise RuntimeError('marimo run did not answer within 90 s')

    def read_from(self, offset):
        self.log.flush()
        return Path(self.log.name).read_bytes()[offset:].decode('utf-8', 'replace')

    def size(self):
        return len(Path(self.log.name).read_bytes())

    def stop(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(15)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(5)
        self.log.close()
        os.unlink(self.log.name)


class Session:
    def __init__(self, page, server):
        self.page, self.server = page, server
        self.errors, self.console = [], []
        self.log_offset = server.size()
        page.on('console', lambda m: self.console.append(m.text) if ('internal error' in m.text or m.type == 'error') else None)
        page.on('pageerror', lambda e: self.console.append('pageerror: ' + str(e)[:200]))

    def snapshot(self):
        return hashlib.sha1(self.page.evaluate(SNAPSHOT_JS).encode()).hexdigest()

    def settle(self, minimum=0.5):
        """操作の後、marimo の実行中の印（loading-indicator）が 6 回（約 0.7 秒）続けて消えるまで待つ。返り値は待った秒数。"""
        t0 = time.time()
        time.sleep(minimum)
        quiet = 0
        while quiet < 6 and time.time() - t0 < 180:
            quiet = 0 if self.page.evaluate(RUNNING_JS) else quiet + 1
            time.sleep(0.12)
        return time.time() - t0

    def check_raw_markdown(self, where):
        bad = self.page.evaluate(RAW_MD_JS)
        if bad:
            self.errors.append(f'{where}: Markdown が描画されず生の記法で出ている: {bad[0]!r}（ほか {len(bad) - 1} 件）')
        return bool(bad)

    def check_errors(self, where):
        """直前から今までの、サーバーの Traceback とブラウザの内部エラーを集める。"""
        new = self.server.read_from(self.log_offset)
        self.log_offset = self.server.size()
        msgs = [l for l in new.splitlines() if 'Traceback' in l or l.startswith('[E ') or 'Error:' in l]
        msgs += self.console
        self.console.clear()
        for m in msgs:
            self.errors.append(f'{where}: {m[:160]}')
        return bool(msgs)

    def widgets(self):
        return self.page.locator('marimo-ui-element').evaluate_all(WIDGETS_JS)

    def widget(self, i):
        return self.page.locator('marimo-ui-element').nth(i)


def slider_goto(sess, el, target):
    th = el.locator('[role=slider]').first
    th.focus()
    cur, step = float(th.get_attribute('aria-valuenow')), float(el.locator('marimo-slider').get_attribute('data-step') or 1)
    n = round((target - cur) / step)
    key = 'ArrowRight' if n > 0 else 'ArrowLeft'
    big = 'PageUp' if n > 0 else 'PageDown'
    for _ in range(abs(n) // 10):
        sess.page.keyboard.press(big)
    for _ in range(abs(n) % 10):
        sess.page.keyboard.press(key)
    return float(th.get_attribute('aria-valuenow'))


def try_widget(sess, i, w):
    """部品 i を動かして出力が変わるかを返す。{tried: [...], changed: bool, restored: bool, secs: 最大の再計算の秒数, n_widgets_after: ...}"""
    el, tag, data = sess.widget(i), w['tag'], w['data']
    base = base0 = sess.snapshot()
    res = {'tag': tag, 'label': w['label'][:40], 'tried': [], 'changed': False, 'restored': None, 'secs': 0.0}

    def step(desc, action):
        t0 = time.time()
        action()
        res['secs'] = max(res['secs'], sess.settle())
        err = sess.check_errors(f'{w["label"][:20]} -> {desc}')
        err = sess.check_raw_markdown(f'{w["label"][:20]} -> {desc}') or err
        diff = sess.snapshot() != base
        res['tried'].append(f'{desc}: ' + ('変化' if diff else '変化なし') + ('、例外' if err else ''))
        res['changed'] = res['changed'] or diff
        return t0

    if tag == 'slider':
        th = el.locator('[role=slider]').first
        lo, hi, now = float(th.get_attribute('aria-valuemin')), float(th.get_attribute('aria-valuemax')), float(th.get_attribute('aria-valuenow'))
        for target in (hi, lo, round((lo + hi) / 2 / float(data.get('step', 1))) * float(data.get('step', 1))):
            if abs(target - now) > 1e-12:
                step(f'{target:g}', lambda t=target: slider_goto(sess, el, t))
        slider_goto(sess, el, now)
    elif tag == 'dropdown':
        sel = el.locator('select')
        opts = sel.locator('option').all_inner_texts()
        now = sel.evaluate('s => s.selectedIndex')
        for k in [k for k in range(len(opts)) if k != now][:12]:
            step(opts[k][:24], lambda k=k: sel.select_option(index=k))
        sel.select_option(index=now)
    elif tag == 'number':
        inp = el.locator('input')
        now = float(inp.input_value().replace(',', ''))        # 157,000 のような桁区切り（S167）
        lo, hi, st = float(data.get('start', 'nan')), float(data.get('stop', 'nan')), float(data.get('step') or 1)
        target = now + st if now + st <= hi else now - st

        def setv(v):
            inp.fill(f'{v:g}')
            inp.press('Enter')
        step(f'{target:g}', lambda: setv(target))
        setv(now)
    elif tag == 'checkbox':
        box = el.locator('[role=checkbox], input[type=checkbox]').first
        step('反転', lambda: box.click(force=True))
        box.click(force=True)
    elif tag == 'multiselect':
        # 開いた選択肢の一覧が本文の文字に混ざるので、開いたあとで基準を取り直す。最後の選択肢を切り替えて、戻す
        el.locator('button').first.click(force=True)
        sess.settle(0.3)
        base_open = sess.snapshot()
        opts = sess.page.locator('[role=option]')
        last = opts.nth(opts.count() - 1)
        base = base_open
        step(f'「{last.inner_text()[:20]}」を切り替える', lambda: last.click(force=True))
        last.click(force=True)
        sess.page.keyboard.press('Escape')
    elif tag == 'radio':
        radios = el.locator('[role=radio]')  # Radix のボタン。aria-checked が選択の印
        now = next(k for k in range(radios.count()) if radios.nth(k).get_attribute('aria-checked') == 'true')
        for k in [k for k in range(radios.count()) if k != now][:12]:
            step(f'選択肢 {k}', lambda k=k: radios.nth(k).click(force=True))
        radios.nth(now).click(force=True)
    elif tag == 'text':
        inp = el.locator('input, textarea').first
        now = inp.input_value()

        def sett(v):
            inp.fill(v)
            inp.press('Enter')
            inp.blur()
        step('別の文字列', lambda: sett(now + 'x' if now else 'x'))
        sett(now)
    elif tag == 'button':
        res['tried'].append('button は run_button として別に押す')
        return None
    else:
        res['tried'].append(f'未対応の部品 {tag}')
        res['changed'] = None
        return res
    res['secs'] = max(res['secs'], sess.settle())
    sess.check_errors(f'{w["label"][:20]} -> 既定に戻す')
    res['restored'] = sess.snapshot() == base0
    return res


BUTTON_TIMEOUT = 180   # run_button を押してから出力が変わるまでの上限の秒数（--button-timeout）。omc を起動するボタン用に S158 で引数にした


def page_texts(sess):
    return sess.page.evaluate(SNAPSHOT_JS).split('\u0000')[0].split('|')


def press_button(sess, i, w, before):
    el = sess.widget(i)
    before_texts = page_texts(sess)
    t0 = time.time()
    el.locator('button').first.click(force=True)
    deadline = t0 + BUTTON_TIMEOUT
    changed = False
    while time.time() < deadline:
        if sess.snapshot() != before:
            changed = True
            break
        time.sleep(0.1)
    sess.settle(0.2)
    secs = time.time() - t0
    err = sess.check_errors(f'ボタン {w["label"][:20]}')
    err = sess.check_raw_markdown(f'ボタン {w["label"][:20]}') or err
    # 押したあとに増えた文字（omc の結果の数字を読み取るため。S158）
    added = [s for s in page_texts(sess) if s and s not in before_texts]
    return {'tag': 'button', 'label': w['label'][:40], 'changed': changed, 'secs': secs, 'error': err, 'added': added}


def check_notebook(browser, nb, shots, skip_labels=()):
    out = {'notebook': nb.name, 'errors': [], 'widgets': [], 'charts': [], 'load_secs': None, 'shot': None}
    server = Server(nb)
    page = browser.new_page(viewport={'width': 1280, 'height': 1000})
    try:
        sess = Session(page, server)
        t0 = time.time()
        page.goto(server.url, wait_until='domcontentloaded')
        try:
            page.wait_for_function('document.body.innerText.trim().length > 0', timeout=60000, polling=200)
        except PlaywrightTimeout:
            out['errors'].append('60 秒たっても何も描画されない')
            return out
        sess.settle(0.8)
        out['load_secs'] = round(time.time() - t0, 1)
        sess.check_errors('読み込み')
        sess.check_raw_markdown('読み込み')
        widgets = sess.widgets()
        out['n_widgets'] = sum(w['tag'] not in CONTAINER_TAGS for w in widgets)
        initial = sess.snapshot()
        charts = page.evaluate(CHARTS_JS)
        for c in charts:
            # 空でないこと（文字と系列がある）だけを見る。章の図には、行列・ビット図のように軸の無いものや、題の 1 文字列だけの素朴な折れ線もある（S154）。軸の本数は報告するだけ
            c['ok'] = c['w'] >= 100 and c['h'] >= 100 and c['texts'] >= 1 and c['data'] >= 1
        out['charts'] = charts
        if shots:  # 判定に落ちた図は、図だけの画像も撮って目で見る
            for c in [c for c in charts if not c['ok']]:
                page.locator('svg').nth(c['idx']).screenshot(path=str(Path(shots) / f'{nb.stem}-fig{c["idx"]}.png'), timeout=60000)
        page.evaluate("() => document.querySelector('svg[role=img]')?.scrollIntoView({block: 'center'})")
        if shots:
            shot = Path(shots) / (nb.stem + '.png')
            page.screenshot(path=str(shot), timeout=120000)
            out['shot'] = str(shot)
            if widgets:  # 部品のある所（表示の誤りが出やすい）の 1 枚も撮る
                # marimo-ui-element 自体は大きさが 0（display: contents）なので、中の操作する部品を表示に出す
                page.locator(', '.join(f'marimo-ui-element {t}' for t in ('select', '[role=slider]', '[role=checkbox]', '[role=radio]', 'input', 'button'))).filter(visible=True).first.evaluate("e => e.scrollIntoView({block: 'center'})")
                time.sleep(0.5)
                page.screenshot(path=str(shot.with_name(nb.stem + '-w.png')), timeout=120000)
        buttons = []
        for i, w in enumerate(widgets):
            if w['tag'] in CONTAINER_TAGS:
                continue
            if w['tag'] == 'button':
                buttons.append((i, w))
                continue
            r = try_widget(sess, i, w)
            if r:
                out['widgets'].append(r)
            if page.locator('marimo-ui-element').count() != len(widgets):
                out['errors'].append(f'{w["label"][:20]} を動かしたら部品の数が変わった')
                break
        out['restored_all'] = sess.snapshot() == initial
        for i, w in buttons:
            if any(word in w['label'] for word in skip_labels):
                out['widgets'].append({'tag': 'button', 'label': w['label'][:40], 'changed': None, 'skipped': True, 'secs': 0.0})
                continue
            before = sess.snapshot()
            r = press_button(sess, i, w, before)
            out['widgets'].append(r)
        out['errors'] += sess.errors
    finally:
        page.close()
        server.stop()
    return out


def report(results):
    defects = 0
    for r in results:
        print(f'\n== {r["notebook"]}: 部品 {r.get("n_widgets", "?")}、読み込み {r["load_secs"]} 秒、図 {len(r["charts"])} 枚')
        for w in r['widgets']:
            if w.get('skipped'):
                print(f'  [--] button 「{w["label"]}」 押さなかった（--skip-label）')
                continue
            bad = w['changed'] is not True or w.get('restored') is False or w.get('error')
            defects += bool(bad)
            tail = f'、{"所要" if w["tag"] == "button" else "再計算の最大"} {w["secs"]:.1f} 秒' + (f'、既定に戻すと元の出力: {w["restored"]}' if w.get('restored') is not None else '')
            print(f'  [{"NG" if bad else "ok"}] {w["tag"]} 「{w["label"]}」 変化: {w["changed"]}{tail}')
            if bad:
                for t in w.get('tried', []):
                    print(f'        {t}')
            for s in w.get('added', []):
                print(f'        + {s[:300]}')
        for c in r['charts']:
            if not c['ok']:
                defects += 1
            print(f'  [{"ok" if c["ok"] else "NG"}] 図 {c["w"]}x{c["h"]} 軸 {c["axes"]} 文字 {c["texts"]} 系列 {c["data"]}')
        for e in r['errors']:
            defects += 1
            print(f'  [NG] {e}')
        if r.get('restored_all') is False:
            defects += 1
            print('  [NG] 全部品を既定に戻しても最初の出力に戻らない')
        if r['shot']:
            print(f'  screenshot: {r["shot"]}')
    n = sum(len([w for w in r['widgets']]) for r in results)
    skipped = sum(1 for r in results for w in r['widgets'] if w.get('skipped'))
    print(f'\nノート {len(results)} 本、部品 {n}、変化を確かめた {sum(1 for r in results for w in r["widgets"] if w["changed"] is True)}、押さなかった {skipped}、不具合 {defects}')
    return defects


def main():
    global BUTTON_TIMEOUT
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('notebooks', nargs='*', type=Path)
    ap.add_argument('--shots', help='スクリーンショットの置き場（コミットしない場所）')
    ap.add_argument('--skip-label', action='append', default=[], help='run_button のラベルにこの語を含むものは押さない（繰り返し可。例: omc）')
    ap.add_argument('--json', help='結果の JSON')
    ap.add_argument('--button-timeout', type=int, default=BUTTON_TIMEOUT, help='run_button を押してから出力が変わるまで待つ秒数の上限（omc の実行用。既定 180）')
    a = ap.parse_args()
    BUTTON_TIMEOUT = a.button_timeout
    if not MARIMO.exists():
        sys.exit(f'{MARIMO} が無い。`uv venv -p 3.12 .venv-marimo && uv pip install -p .venv-marimo/bin/python -r requirements-marimo.txt`')
    notebooks = a.notebooks or sorted((ROOT / 'src/marimo').glob('dd_*.py'))
    if a.shots:
        Path(a.shots).mkdir(parents=True, exist_ok=True)
    results = []
    with sync_playwright() as p:
        # 既定の起動だと requestAnimationFrame が止まり、Playwright の「安定するまで待つ」が切れることがあった
        browser = p.chromium.launch(headless=True, args=['--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows', '--disable-background-timer-throttling'])
        try:
            for nb in notebooks:
                results.append(check_notebook(browser, Path(nb).resolve(), a.shots, a.skip_label))
        finally:
            browser.close()
    if a.json:
        Path(a.json).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding='utf-8')
    sys.exit(1 if report(results) else 0)


if __name__ == '__main__':
    main()
