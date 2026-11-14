#!/usr/bin/env python3
"""Ghép preview/index.html từ static/style.css + static/fonts.css + static/app.js
và preview/pv.css + preview/pv.js. Bản preview tự chứa (mở bằng file:// vẫn chạy),
dùng đúng CSS/JS của app thật nên giao diện luôn khớp.

Chạy: python3 tools/build_preview.py
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(p):
    return (ROOT / p).read_text()

def inline_js(js):
    # Chống kết thúc thẻ <script> sớm.
    return js.replace('</script', '<\\/script')

style = read('static/style.css')
fonts = read('static/fonts.css')
fonts_for_file = fonts.replace("url('/static/fonts/", "url('../static/fonts/")  # file:// vẫn nạp được
app_js = read('static/app.js')
pv_css = read('preview/pv.css')
pv_js = read('preview/pv.js')

html = f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Đường lên đỉnh 12/2 — Bản thiết kế tĩnh</title>
<meta name="robots" content="noindex">
<style>{fonts_for_file}</style>
<style>{style}</style>
<style>{pv_css}</style>
</head><body data-topic="">
<header class="top"><a class="brand" href="#"><span class="flag">12/2</span><span>ĐƯỜNG LÊN ĐỈNH <b>12/2</b></span></a>
<div class="top-right"><span class="connection on" id="connection"><span class="dot"></span>BẢN THIẾT KẾ</span></div></header>
<main id="app"><p style="padding:20px">Đang mở bản thiết kế…</p></main>
<div class="toast" id="toast" role="status"></div>
<script>window.PV_MODE=true;</script>
<script>{inline_js(app_js)}</script>
<script>{inline_js(pv_js)}</script>
</body></html>
"""
out = ROOT / 'preview/index.html'
out.write_text(html)
print(f'-> {out} ({out.stat().st_size} bytes)')
