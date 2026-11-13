#!/usr/bin/env python3
"""Kiểm tra chất lượng ngân hàng câu hỏi data/questions.json.

Kiểm tra: schema, trường bắt buộc, options/answer khớp, id duy nhất,
câu hỏi trùng nhau (đã chuẩn hóa), số câu tối thiểu mỗi ô chủ đề × mức,
dấu tiếng Việt, chữ bị cấm của trò chơi cũ. Thoát mã 1 nếu có lỗi.

Chạy: python3 scripts/validate-questions.py
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / 'data/questions.json'
CONFIG = ROOT / 'data/config.json'
MIN_PER_CELL = 8
FORBIDDEN = ['olympia', 'dau an', 'dấu ấn', 'đảng', '1954', 'đánh và đấm', 'điện biên phủ', 'giơnevơ']

errors = []
warns = []

def fail(msg):
    errors.append(msg)

def norm(s):
    s = unicodedata.normalize('NFC', s).lower()
    s = re.sub(r'\s+', ' ', s).strip()
    return s

VIET_CHARS = set('áàảãạăắằẳẵặâấầẩẫậđéèẻẽẹêếềểễệíìỉĩịóòỏõọôốồổỗộơớờởỡợúùủũụưứừửữựýỳỷỹỵ'
                 'ÁÀẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸỴ')
def has_vietnamese(s):
    return any(ch in VIET_CHARS for ch in s)

try:
    bank = json.loads(BANK.read_text())
    config = json.loads(CONFIG.read_text())
except Exception as e:
    fail(f'Không đọc được JSON: {e}')
    print('\n'.join(errors)); sys.exit(1)

topic_ids = {t['id'] for t in config['topics']}
levels = {l['level'] for l in config['levels']}

ids = set()
texts = Counter()
required = ['id', 'topic', 'level', 'type', 'question', 'answer', 'explanation']

for q in bank:
    qid = q.get('id', '<thiếu id>')
    for f in required:
        if f not in q or q[f] in (None, ''):
            fail(f'{qid}: thiếu trường {f}')
    if q.get('id') in ids:
        fail(f'{qid}: id trùng lặp')
    ids.add(q.get('id'))
    if not re.fullmatch(r'[A-Z]{2}-L[1-4]-\d{2}', q.get('id', '')):
        fail(f'{qid}: id không đúng mẫu XX-Ln-NN')
    if q.get('topic') not in topic_ids:
        fail(f'{qid}: chủ đề lạ {q.get("topic")!r}')
    if q.get('level') not in levels:
        fail(f'{qid}: mức lạ {q.get("level")!r}')
    t = q.get('type')
    if t == 'mcq':
        opts = q.get('options') or {}
        if set(opts.keys()) != {'A', 'B', 'C', 'D'}:
            fail(f'{qid}: mcq phải có đủ 4 phương án A-D')
        if q.get('answer') not in opts:
            fail(f'{qid}: answer {q.get("answer")!r} không khớp options')
        if any(len(str(v).strip()) == 0 for v in opts.values()):
            fail(f'{qid}: có phương án rỗng')
    elif t == 'truefalse':
        opts = q.get('options') or {}
        if set(opts.values()) != {'Đúng', 'Sai'} or len(opts) != 2:
            fail(f'{qid}: truefalse phải có 2 options Đúng/Sai')
        if q.get('answer') not in opts or opts.get(q.get('answer')) is None:
            fail(f'{qid}: truefalse answer phải là A hoặc B')
    elif t == 'short':
        if q.get('options') is not None:
            fail(f'{qid}: short không được có options')
        if len(str(q.get('answer', ''))) > 60:
            warns.append(f'{qid}: đáp án short dài > 60 ký tự, khó chấm miệng')
    else:
        fail(f'{qid}: type lạ {t!r}')
    if len(str(q.get('explanation', '')).strip()) < 10:
        fail(f'{qid}: giải thích quá ngắn')
    body = norm(q.get('question', ''))
    if not body:
        fail(f'{qid}: câu hỏi rỗng')
    texts[body] += 1
    if not has_vietnamese(q.get('question', '')):
        warns.append(f'{qid}: câu hỏi không có dấu tiếng Việt')
    blob = norm(q.get('question', '') + ' ' + q.get('explanation', '') + ' ' + ' '.join(str(v) for v in (q.get('options') or {}).values()))
    for bad in FORBIDDEN:
        if bad in blob:
            fail(f'{qid}: chứa từ cấm của trò chơi cũ: {bad!r}')

for body, n in texts.items():
    if n > 1:
        fail(f'Câu hỏi trùng lặp ({n} lần): "{body[:70]}…"')

counts = Counter((q['topic'], q['level']) for q in bank if 'topic' in q and 'level' in q)
print(f'Tổng số câu: {len(bank)}')
print(f'{"chủ đề":<14}' + ''.join(f'L{l}:  ' for l in sorted(levels)))
ok_cells = True
for tp in sorted(topic_ids):
    row = ''.join(f'{counts.get((tp, l), 0):<4}' for l in sorted(levels))
    print(f'{tp:<14}{row}')
    for l in sorted(levels):
        if counts.get((tp, l), 0) < MIN_PER_CELL:
            fail(f'{tp} L{l}: chỉ {counts.get((tp, l), 0)} câu (tối thiểu {MIN_PER_CELL})')
            ok_cells = False

types = Counter(q.get('type') for q in bank)
print(f'Thể loại: {dict(types)}')
for w in warns:
    print(f'CẢNH BÁO: {w}')
if errors:
    print(f'\nLỖI ({len(errors)}):')
    for e in errors:
        print(f'  - {e}')
    sys.exit(1)
print('\nVALIDATION PASSED ✓' if ok_cells else '\nCó ô chưa đủ câu.')
