#!/usr/bin/env python3
"""Visual QA for preview states and longest real questions (NOT production game logic)."""
import argparse
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TOPICS = ('vietnam', 'hoahoc', 'tinhoc', 'nguvan', 'kinhphap')
SCREENS = ('lobby', 'board', 'level', *(f'q-{x}' for x in TOPICS), 'buzz', 'reveal', 'podium')
PHONES = ('p-waiting', 'p-armed', 'p-winner', 'p-late', 'p-locked')

class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)
    def log_message(self, *args):
        pass


def capture(page, selector, target):
    page.locator(selector).first.screenshot(path=str(target), animations='disabled', timeout=15000)


def run(preview, outdir, strict=True):
    outdir.mkdir(parents=True, exist_ok=True)
    bank = json.loads((ROOT / 'data/questions.json').read_text(encoding='utf-8'))
    longest = {}
    for topic in TOPICS:
        items = [q for q in bank if q.get('topic') == topic]
        if items:
            longest[topic] = max(items, key=lambda q: len(q['question']) + max((len(str(v)) for v in (q.get('options') or {}).values()), default=0))

    server = ThreadingHTTPServer(('127.0.0.1', 0), QuietHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/{preview}'
    problems, metrics = [], []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=['--no-sandbox'])
            for width, height in ((1920, 1080), (1366, 768), (1280, 720)):
                context = browser.new_context(viewport={'width':width,'height':height}, reduced_motion='reduce')
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda exc: errors.append(str(exc)))
                page.goto(url, wait_until='domcontentloaded', timeout=30000)
                page.evaluate('document.fonts.ready')
                # The preview switcher takes 210 px; screenshots should show
                # the real full-width projector without the design sidebar.
                page.add_style_tag(content=".pv-bar{display:none!important}.pv-preview .proj{left:0!important}")
                for view in SCREENS:
                    page.evaluate('(v) => document.querySelector("[data-pv="+JSON.stringify(v)+"]").click()', view)
                    page.wait_for_timeout(60)
                    capture(page, '.proj', outdir / f'projector_{width}x{height}_{view}.png')
                    if view == 'level':
                        # Exclude decorative flag, intentionally outside step 4.
                        staircase_overflow = page.evaluate('''() => [...document.querySelectorAll(".stair")].flatMap((el,i) => {
                            const p = el.getBoundingClientRect();
                            return [...el.querySelectorAll(".n,h3,.pts")].filter(n => {
                                const r = n.getBoundingClientRect();
                                return r.top < p.top - 2 || r.bottom > p.bottom + 2;
                            }).map(n => [i+1,n.className,n.textContent.trim()]);
                        })''')
                        if staircase_overflow:
                            problems.append(f'{width}x{height} / stairs outside cards: {staircase_overflow}')
                    if view.startswith('q-') and view[2:] in longest:
                        q = longest[view[2:]]
                        page.evaluate('q => { state.question = q; state.level = q.level; render(); }', q)
                        page.wait_for_timeout(40)
                        overflow = page.evaluate('''() => [...document.querySelectorAll(".q-text,.opts .opt,.qcard")].filter(n => n.scrollHeight > n.clientHeight + 3 || n.scrollWidth > n.clientWidth + 3).map(n => [n.className,n.scrollHeight,n.clientHeight,n.scrollWidth,n.clientWidth])''')
                        if overflow:
                            problems.append(f'{width}x{height} / {view} longest text: {overflow}')
                        capture(page, '.proj', outdir / f'projector_{width}x{height}_{view}_longest.png')
                metrics.append({'viewport':f'{width}x{height}','console_errors':errors})
                problems.extend(f'{width}x{height} JS: {e}' for e in errors)
                context.close()

            for width, height in ((360,640),(390,844),(412,915)):
                context = browser.new_context(viewport={'width':width,'height':height}, is_mobile=True, has_touch=True, reduced_motion='reduce')
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda exc: errors.append(str(exc)))
                page.goto(url, wait_until='domcontentloaded')
                page.add_style_tag(content=".pv-bar{display:none!important}.pv-phone-stage{inset:0!important}.pv-phone-frame{width:100vw!important;height:100dvh!important;border:0!important;border-radius:0!important;box-shadow:none!important}")
                for view in PHONES:
                    page.evaluate('(v) => document.querySelector("[data-pv="+JSON.stringify(v)+"]").click()', view)
                    page.wait_for_timeout(50)
                    capture(page, '.phone-root', outdir / f'phone_{width}x{height}_{view}.png')
                metrics.append({'viewport':f'{width}x{height} phone','console_errors':errors})
                problems.extend(f'{width}x{height} phone JS: {e}' for e in errors)
                context.close()

            for width, height in ((1366,768),(390,844)):
                context = browser.new_context(viewport={'width':width,'height':height}, reduced_motion='reduce')
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda exc: errors.append(str(exc)))
                page.goto(url, wait_until='domcontentloaded')
                page.add_style_tag(content=".pv-bar{display:none!important}.pv-preview .admin-wrap{margin-left:auto!important}")
                page.evaluate('document.querySelector(\'[data-pv="admin"]\').click()')
                page.wait_for_timeout(100)
                capture(page, '.admin-wrap', outdir / f'admin_{width}x{height}.png')
                metrics.append({'viewport':f'{width}x{height} admin','console_errors':errors})
                problems.extend(f'admin JS: {e}' for e in errors)
                context.close()
            browser.close()
    finally:
        server.shutdown()
    report = {'preview':preview, 'screenshots':len(list(outdir.glob('*.png'))), 'problems':problems, 'metrics':metrics}
    (outdir / 'qa-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if problems and strict:
        raise SystemExit(1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview', default='preview/index.html')
    parser.add_argument('--out', default='docs/ui-after')
    parser.add_argument('--baseline', action='store_true', help='Document prior failures without failing CI')
    args = parser.parse_args()
    run(args.preview, ROOT / args.out, strict=not args.baseline)
