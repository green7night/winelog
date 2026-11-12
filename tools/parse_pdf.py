"""리플렛 PDF 표 -> raw.json  (사용법: python3 tools/parse_pdf.py "pdf/wine-market-2605-*.pdf" tools/raw_2605.json)
파일명에 A/B/C 점포타입이 들어 있어야 함 (예: A.pdf, TalkFile_A ....pdf)"""
import fitz, sys, re, json, glob
NUM = re.compile(r'^([\d,]+)(\(각\))?$')
SKIP = ('상품명에 여러', '수량 별도', '판매일정', '일별초특가 상품 오른쪽', '이마트e/', '이마트 와인장터', 'MEMO', 'WINE', 'MARKET')
HDR = {'상품명', '장터', '판매가', '카드사', '적용가', '할인가', '준비수량'}
COL = {'판매가': 'price', '적용가': 'card', '할인가': 'card', '준비수량': 'qty'}


def heading(lines):
    """한 덩어리 제목 줄들 -> 코너 이름 ('■' 소제목 우선, 없으면 배너를 위에서부터 이어 붙임)"""
    sub = [t for y, t in lines if t.startswith('■')]
    ban = [t for y, t in lines if not t.startswith('■') and not t.startswith('총')]
    note = [t for y, t in lines if t.startswith('총')]
    return (sub[0].lstrip('■ ').strip() if sub else ' '.join(ban)), (note[0] if note else None)


def parse(path, ed):
    d = fitz.open(path); rows = []; stores = []
    for pi, p in enumerate(d):
        W = p.rect.width; halves = [(0, W / 2), (W / 2, W)] if W > 500 else [(0, W)]
        L = []
        for b in p.get_text('dict')['blocks']:
            for l in b.get('lines', []):
                t = ''.join(s['text'] for s in l['spans']).strip()
                if t: L.append((l['bbox'], max(s['size'] for s in l['spans']), t))
        if any('이마트 용산점' in t or '이마트 광교점' in t or t.startswith('이마트 ') and '점' in t and '/' in t for _, _, t in L):
            for _, _, t in L:
                stores += [s.strip().replace('이마트', '').strip() for s in t.split('/') if '점' in s]
            continue
        words = p.get_text('words')
        for hx0, hx1 in halves:
            H = [(b, sz, t) for b, sz, t in L if hx0 <= (b[0] + b[2]) / 2 < hx1]
            # 제목 줄을 세로 위치로 묶음: 한 반쪽에 코너가 둘 이상일 수 있음
            tl = sorted((b[1], t) for b, sz, t in H if sz >= 12 and not t.startswith(SKIP))
            blocks = []
            for y, t in tl:
                if blocks and y - blocks[-1][-1][0] < 45: blocks[-1].append((y, t))
                else: blocks.append([(y, t)])
            heads = [(blk[0][0], *heading(blk)) for blk in blocks]
            heads = [h for h in heads if h[1]]
            if not heads: continue
            cols = {t: (b[0] + b[2]) / 2 for b, sz, t in H if t in COL}
            if not cols: continue
            # 숫자는 단어 단위로 읽고, 가격 열 근처에 있는 것만 씀 (상품명 속 연도 제외)
            nums = []
            for x0, y0, x1, y1, t, *_ in words:
                m = NUM.match(t); xc = (x0 + x1) / 2
                if m and hx0 <= xc < hx1 and min(abs(cx - xc) for cx in cols.values()) < 25:
                    nums.append(((x0, y0, x1, y1), int(m.group(1).replace(',', ''))))
            names = [(b, t) for b, sz, t in H if sz < 9 and not NUM.match(t) and t not in HDR and not t.startswith(SKIP) and b[0] < hx0 + 80]
            groups = []
            for b, v in sorted(nums, key=lambda x: x[0][1]):
                yc = (b[1] + b[3]) / 2
                if groups and abs(groups[-1]['y'] - yc) < 4: groups[-1]['n'].append((b, v))
                else: groups.append({'y': yc, 'n': [(b, v)], 'names': []})
            for b, t in names:
                yc = (b[1] + b[3]) / 2
                g = min(groups, key=lambda g: abs(g['y'] - yc)) if groups else None
                if g is None or abs(g['y'] - yc) > 12: print('ORPHAN', ed, pi + 1, t, file=sys.stderr); continue
                g['names'].append((yc, t))
            for g in groups:
                if not g['names']: print('NONAME', ed, pi + 1, [v for _, v in g['n']], file=sys.stderr); continue
                above = [h for h in heads if h[0] < g['y']]
                _, section, note = above[-1] if above else heads[0]
                r = {'ed': ed, 'page': pi + 1, 'section': section, 'name': ' '.join(t for _, t in sorted(g['names']))}
                if note: r['note'] = note
                for b, v in g['n']:
                    xc = (b[0] + b[2]) / 2
                    r[COL[min(cols, key=lambda k: abs(cols[k] - xc))]] = v
                rows.append(r)
    return rows, stores


out = {'rows': [], 'stores': {}}
for f in sorted(glob.glob(sys.argv[1] if '*' in sys.argv[1] else sys.argv[1] + '/*.pdf')):
    ed = re.search(r'(?:^|[^A-Za-z])([ABC])(?=[^A-Za-z]|$)', f.split('/')[-1].rsplit('.', 1)[0]).group(1)
    r, s = parse(f, ed); out['rows'] += r; out['stores'][ed] = s
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
for ed in 'ABC': print(ed, sum(1 for r in out['rows'] if r['ed'] == ed), 'rows', len(out['stores'][ed]), 'stores')
