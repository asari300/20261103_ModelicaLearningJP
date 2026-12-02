"""Excalidraw の .excalidraw（JSON）を SVG に書き出す（S054）。

    .venv-browser/bin/python scripts/render_excalidraw.py book/figures/explainers/ch09-pipe-flow.excalidraw

- Chromium（Playwright）で、版を固定した @excalidraw/excalidraw の exportToSvg を呼ぶ。
  取得は手元の作業時だけで、esm.sh の固定 URL（下の ESM）を読む。教材の成果物（SVG・HTML）には外部の読み込みを残さない。
- 出力は同じフォルダの <名前>-diagram.svg。外部の @font-face を取り除き、フォントは system font の並びに置き換える。
- esm.sh には内容の照合（SRI）が無い。読むページはこのスクリプトが作る空のページで、esm.sh 以外へのリクエストは止める。
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

EXCALIDRAW = "0.18.1"  # npm の latest、MIT、2026-04-20 公開（確認日 2026-12-02。THIRD_PARTY_NOTICES.md）
REACT = "18.3.1"
ESM = f"https://esm.sh/@excalidraw/excalidraw@{EXCALIDRAW}?deps=react@{REACT},react-dom@{REACT}"
FONT = "'Liberation Sans', Helvetica, Arial, 'Hiragino Sans', 'Noto Sans CJK JP', 'Yu Gothic', Meiryo, sans-serif"
PAGE = """<!doctype html><meta charset="utf-8"><body><script type="module">
import { exportToSvg, restore } from "%s";
window.exportScene = async (scene) => {
  const data = restore(scene, null, null, { refreshDimensions: true });
  const svg = await exportToSvg({ elements: data.elements, appState: { ...data.appState, exportBackground: true, exportWithDarkMode: false }, files: data.files || {}, exportPadding: 24 });
  return new XMLSerializer().serializeToString(svg);
};
window.ready = true;
</script>""" % ESM


def clean(svg: str) -> str:
    svg = re.sub(r"<style\b[^>]*class=\"style-fonts\"[^>]*>.*?</style>", "", svg, flags=re.S)
    svg = re.sub(r'font-family="[^"]*"', f'font-family="{FONT}"', svg)
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
    return svg


def main(path: Path) -> int:
    scene = json.loads(path.read_text(encoding="utf-8"))
    out = path.with_name(path.stem + "-diagram.svg")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.on("console", lambda m: print("console:", m.type, m.text[:300], file=sys.stderr))
        page.on("pageerror", lambda e: print("pageerror:", e, file=sys.stderr))
        page.on("requestfailed", lambda r: print("requestfailed:", r.url, r.failure, file=sys.stderr))
        page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("https://esm.sh/", "about:", "data:")) else r.abort())
        page.set_content(PAGE)
        page.wait_for_function("window.ready === true", timeout=120000)
        svg = page.evaluate("s => window.exportScene(s)", scene)
        browser.close()
    svg = clean(svg)
    for bad in ("http://", "https://"):
        # xmlns の名前空間 URI だけは残る
        rest = svg.replace("http://www.w3.org/2000/svg", "").replace("http://www.w3.org/1999/xlink", "")
        if bad in rest:
            raise SystemExit(f"{out}: 外部 URL が残っている")
    out.write_text(svg + "\n", encoding="utf-8")
    print(f"wrote {out} ({len(svg)} bytes)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or not sys.argv[1].endswith(".excalidraw"):
        raise SystemExit(__doc__)
    sys.exit(main(Path(sys.argv[1])))
