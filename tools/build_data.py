"""raw_<행사>.json(PDF 파싱 결과) + class_*.json(국가/종류 추정) -> data/<행사>.js, data/wines.js
사용법: python3 tools/build_data.py

- data/<행사>.js : 행사별 리플렛 상품 (window.WINE_DB['2611'] = {...})
- data/wines.js  : 행사를 가로지르는 와인 목록. 같은 와인은 빈티지·표기 차이를 지운 이름으로 묶음
                   (tools/wine_merge.json 으로 자동으로 안 묶이는 것을 수동 연결)
"""
import json, glob, re, collections, os

T = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(T)

COMMON = [  # 두 행사에 공통인 코너
    ('보르도 와인', '보르도', ''),
    ('부르고뉴 와인', '부르고뉴', ''),
    ('유럽명품 와인', '유럽명품', ''),
    ('신대륙프리미엄 와인', '신대륙 프리미엄', ''),
    ('샴페인스파클링 와인', '샴페인·스파클링', ''),
    ('유명브랜드특가 와인', '유명브랜드 특가', ''),
    ('유명산지특가 와인', '유명산지 특가', ''),
    ('전점장터 와인', '전점장터', ''),
    ('와인그랩', '와인그랩', ''),
]
EVENTS = {  # 행사 id: (PDF 코너 제목, 표시 이름, 카드할인 라벨) — 리플렛 순서
    '2611': [
        ('일별초특가 11/12(목)', '일별초특가 11/12(목)', ''),
        ('11/12(목) 일별초특가 - 카드사 20%', '일별초특가 11/12(목) 카드20%', '카드'),
        ('일별초특가 11/13(금)', '일별초특가 11/13(금)', ''),
        ('11/13(금) 일별초특가 - 카드사 20%', '일별초특가 11/13(금) 카드20%', '카드'),
        ('인기와인(카드사20%)', '인기와인 카드20%', '카드'),
        ('화이트 스파클링(카드사30%)', '화이트·스파클링 카드30%', '카드'),
        ('단종 특가(카드사50%)', '단종 특가 카드50%', '카드'),
        ('토일월화수 특가(카드사 50%)', '토일월화수 특가 카드50%', '카드'),
        ('토일월화수 (2병 구매시 99,900원)', '토일월화수 2병 99,900원', ''),
        ('요일별 특가(토일) /카드사할인', '요일별 특가(토·일)', '카드'),
        ('요일별 특가(월화수) /카드사할인', '요일별 특가(월·화·수)', '카드'),
    ] + COMMON,
    '2605': [
        ('일별초특가 5/14(목)', '일별초특가 5/14(목)', ''),
        ('5/14(목) 일별초특가 - 카드사 20%', '일별초특가 5/14(목) 카드20%', '카드'),
        ('일별초특가 5/15(금)', '일별초특가 5/15(금)', ''),
        ('5/15(금) 일별초특가 - 카드사 20%', '일별초특가 5/15(금) 카드20%', '카드'),
        ('인기와인(카드사20%)', '인기와인 카드20%', '카드'),
        ('화이트스파클링(카드사30%)', '화이트·스파클링 카드30%', '카드'),
        ('토일월화수 (묶음) /카드사할인', '토일월화수 묶음 특가', '카드'),
        ('토일월화수 특가(카드사 50%)', '토일월화수 특가 카드50%', '카드'),
        ('토일월화수 (2병 구매시 99,900원)', '토일월화수 2병 99,900원', ''),
        ('요일별특가 (토일) /카드사할인', '요일별 특가(토·일)', '카드'),
        ('요일별특가 (월화수) /카드사할인', '요일별 특가(월·화·수)', '카드'),
    ] + COMMON + [
        ('와인그랩 (사전예약. 5/29부터픽업)', '와인그랩 사전예약(5/29 픽업)', ''),
    ],
}

SPELL = [('샤토', '샤또'), ('쇼비뇽', '소비뇽'), ('카베르네', '까베르네'), ('까버네', '까베르네'), ('카버네', '까베르네'),
         ('샤르도네', '샤도네이'), ('샤도네', '샤도네이'), ('샤도네이이', '샤도네이'), ('피노 누아', '피노누아'), ('멜롯', '메를로'),
         ('볼테', '볼떼'), ('쉬라즈', '쉬라즈'), ('스폐셜', '스페셜')]


def norm(name):
    """빈티지·평점·괄호·띄어쓰기·표기 차이를 지운 와인 이름"""
    s = re.sub(r'\((?:R\.?P|R,P|W\.?S|J\.?S|[\'’]?\d|※)[^)]*\)', '', name)  # (R.P 98), (19빈 R.P 91)
    s = re.sub(r'(?<![\d.])(?:19|20)\d{2}(?:\s*/\s*\d{2,4})*(?:빈)?|(?<![\d.])\d{2}(?:\s*[/,]\s*\d{2})+(?:빈)?', '', s)
    s = re.sub(r'(?<=[\s가-힣])\d{2}$', '', s.strip())  # 끝에 붙은 '21', '샤도네이23'
    s = re.sub(r'750\s*ml', '', s, flags=re.I)
    s = s.lower()
    for a, b in SPELL: s = s.replace(a, b)
    return re.sub(r'[\s,·\-./&\'’()]', '', s)


def display(name):
    s = re.sub(r'\s*\((?:R\.?P|R,P|W\.?S|J\.?S|[\'’]?\d|※)[^)]*\)', '', name)
    s = re.sub(r'\s*(?<![\d.])(?:19|20)\d{2}(?:\s*/\s*\d{2,4})*(?:빈)?|\s*(?<![\d.])\d{2}(?:\s*[/,]\s*\d{2})+(?:빈)?', '', s)
    s = re.sub(r'\s*750\s*ml', '', s, flags=re.I)
    return re.sub(r'(?:\s+|(?<=[가-힣]))\d{2}$', '', s.strip()).strip()


def vintages(name):
    """상품명에 적힌 빈티지 -> 연도 목록. '21/23' -> ['2021', '2023'], '2022' -> ['2022'], 없으면 []"""
    s = re.sub(r'\([^)]*\)', '', name)
    m = re.search(r'(?<![\d.])((?:19|20)\d{2}|\d{2})(?:\s*[/,]\s*(?:(?:19|20)\d{2}|\d{2}))+(?:빈)?|(?<![\d.])(?:19|20)\d{2}(?![\d.]|L|ml)', s)
    if not m: m = re.search(r'(?<=[\s가-힣])(\d{2})$', s.strip())
    if not m: return []
    out = []
    for y in re.findall(r'\d{2,4}', m.group(0)):
        if len(y) == 2: y = ('20' if int(y) <= 40 else '19') + y
        if y not in out: out.append(y)
    return sorted(out, reverse=True)


def is_set(name, kind=''):
    """단품만 가격을 추적: 여러 병 묶음('A + B', N종, N본입, 꼬프레, 세트)과 와인잔·골프백 등 패키지 상품은 제외
    (괄호 안 '+' 는 평점·빈티지 표기라 제외 안 함)"""
    return kind == '혼합' or '+' in re.sub(r'\([^)]*\)', '', name) or bool(re.search(r'세트|본입|\d+\s*종|꼬프레|패키지|골프백|리델잔', name))


def wid(key):
    h = 2166136261
    for ch in key:
        h ^= ord(ch); h = (h * 16777619) & 0xffffffff
    s, n = '', h
    while True:
        n, r = divmod(n, 36); s = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + s
        if not n: return s


cls = {}
for f in sorted(glob.glob(T + '/class_*.json')):
    cls.update(json.load(open(f)))
cls_norm = {}
for n, c in cls.items(): cls_norm.setdefault(norm(n), c)
merge = json.load(open(T + '/wine_merge.json')) if os.path.exists(T + '/wine_merge.json') else {}

wines = {}
cls_key = {}  # 와인 키(이름 키) -> 국가·종류 (편의점 상품이 이마트 와인과 같을 때 그대로 씀)
os.makedirs(ROOT + '/data', exist_ok=True)
for ev, SECTIONS in EVENTS.items():
    raw = json.load(open(f'{T}/raw_{ev}.json'))
    sid = {s[0]: f's{i}' for i, s in enumerate(SECTIONS)}
    label = {sid[a]: b for a, b, _ in SECTIONS}
    items, by_key, missing = [], {}, set()
    for r in raw['rows']:
        if is_set(r['name'], (cls.get(r['name']) or cls_norm.get(norm(r['name'])) or {}).get('type', '')): continue
        key = (r['section'], r['name'])
        if key not in by_key:
            c = cls.get(r['name']) or cls_norm.get(norm(r['name']))
            if not c: missing.add(r['name']); c = {'country': '기타', 'type': '레드'}
            k = norm(r['name']); k = merge.get(k, k)
            cls_key.setdefault(k, c)
            w = {'id': f"w{len(items)}", 'n': r['name'].strip(), 's': sid[r['section']], 'p': r['price'],
                 'c': r.get('card', 0), 'q': {}, 'e': '', 'co': c['country'], 't': c['type'],
                 'r': c.get('region', ''), 'g': c.get('grape', ''), 'k': wid(k)}
            by_key[key] = w; items.append(w)
        w = by_key[key]
        if r['ed'] not in w['e']: w['e'] += r['ed']
        if r.get('qty'): w['q'][r['ed']] = r['qty']
    if missing: print(ev, 'NO CLASS', len(missing), list(missing)[:5])
    order = {s: i for i, s in enumerate(sid.values())}
    items.sort(key=lambda w: order[w['s']])  # 안정 정렬: 코너 안에서는 리플렛 순서 유지
    data = {
        'sections': [{'id': sid[a], 'label': b, 'cardLabel': c or '할인가'} for a, b, c in SECTIONS],
        'stores': raw['stores'],
        'items': items,
    }
    open(f'{ROOT}/data/{ev}.js', 'w').write(f"(window.WINE_DB = window.WINE_DB || {{}})['{ev}'] = " + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    for w in items:
        x = wines.setdefault(w['k'], {'n': display(w['n']), 'co': w['co'], 't': w['t'], 'r': w['r'], 'g': w['g'], 'h': []})
        if wid(norm(w['n'])) == w['k'] and not x.get('_c'): x['n'], x['_c'] = display(w['n']), 1  # 대표 이름은 병합 대상 쪽 표기
        for v in vintages(w['n']) or ['']:  # '21/23' 은 2021, 2023 두 줄로 (가격은 같음)
            x['h'].append([ev, w['id'], w['n'], label[w['s']], w['p'], w['c'], w['e'], v])
    print(ev, len(items), 'items')

# 편의점 월별 행사: tools/cvs/<판매처>_<월>.match.json (cvs_match.py 결과) + decisions_<월>.json (에이전트 판정)
# 상품코드 -> 와인 키는 tools/aliases.json 에 모아 두어 다음 달부터는 코드로 바로 연결
CVS = [('gs25', '2611'), ('seven', '2611')]
aliases = json.load(open(T + '/aliases.json')) if os.path.exists(T + '/aliases.json') else {}
cls_cvs = json.load(open(T + '/class_cvs.json')) if os.path.exists(T + '/class_cvs.json') else {}
for store, month in CVS:
    ev = f'{store}-{month}'
    src = json.load(open(f'{T}/cvs/{store}_{month}.json'))
    rows = json.load(open(f'{T}/cvs/{store}_{month}.match.json'))
    dec = json.load(open(f'{T}/cvs/decisions_{month}.json')) if os.path.exists(f'{T}/cvs/decisions_{month}.json') else {}
    first_ko = {}  # 같은 영문명(새 와인)은 같은 키로
    for d in dec.values():
        if not d.get('key'): first_ko.setdefault(d['en'], d['ko'])
    secs, items, missing = {}, [], 0
    for o in rows:
        if is_set(o['name']): continue
        code = f"{store}:{o['code']}"
        d = dec.get(code, {})
        if code in aliases: k = aliases[code]
        elif o['how'] == 'name': k = o['wine']
        elif d.get('key'): k = d['key']
        elif d: k = norm(first_ko[d['en']])
        else: missing += 1; continue
        aliases[code] = k
        ko = d.get('ko') or (wines.get(wid(k)) or {}).get('n') or o['clean']
        c = cls_key.get(k) or cls_cvs.get(ko) or cls_cvs.get(first_ko.get(d.get('en'), '')) or {'country': '기타', 'type': '레드'}
        cond = o.get('cond') or (f"행사카드 결제 시 {o['discount']} 할인" if o.get('discount') else '행사가')
        sid = secs.setdefault(cond, f's{len(secs)}')
        name = ko + (' ' + o['vint'] if o.get('vint') else '') + (' ' + o['size'] if o.get('size') else '')
        sale = o.get('sale') or 0
        items.append({'id': f'w{len(items)}', 'n': name, 'raw': o['name'], 's': sid, 'p': o['price'], 'c': sale if sale and sale < o['price'] else 0,
                      'q': {}, 'e': '', 'co': c['country'], 't': c['type'], 'r': c.get('region', ''), 'g': c.get('grape', ''), 'k': wid(k)})
        cls_key.setdefault(k, c)
    data = {'sections': [{'id': v, 'label': l, 'cardLabel': '카드'} for l, v in secs.items()], 'stores': {}, 'items': items, 'source': src.get('source', '')}
    open(f'{ROOT}/data/{ev}.js', 'w').write(f"(window.WINE_DB = window.WINE_DB || {{}})['{ev}'] = " + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    label = {v: l for l, v in secs.items()}
    for w in items:
        x = wines.setdefault(w['k'], {'n': display(w['n']), 'co': w['co'], 't': w['t'], 'r': w['r'], 'g': w['g'], 'h': []})
        if wid(norm(w['n'])) == w['k'] and not x.get('_c'): x['n'], x['_c'] = display(w['n']), 1  # 대표 이름은 병합 대상 쪽 표기
        for v in vintages(w['n']) or ['']:
            x['h'].append([ev, w['id'], w['n'], label[w['s']], w['p'], w['c'], w['e'], v])
    print(ev, len(items), 'items', f'(연결 안 됨 {missing})' if missing else '')
json.dump(dict(sorted(aliases.items())), open(T + '/aliases.json', 'w'), ensure_ascii=False, indent=1)

# 와인숍 행사 페이지: tools/shops/<판매처>_<월>.json 에 단품만 손으로 옮겨 적음
# sections: {코너: [[상품명(빈티지 포함), 가격, 종류, (국가)], ...]}. 기존 와인과 이름이 다르면 wine_merge.json 으로 연결
SHOPS = [('terroir', '2611')]
SEC_COUNTRY = {'이탈리아·스페인': '이탈리아', '미국·호주': '미국'}
for store, month in SHOPS:
    ev = f'{store}-{month}'
    src = json.load(open(f'{T}/shops/{store}_{month}.json'))
    secs, items = {}, []
    for sec, rows in src['sections'].items():
        sid = secs.setdefault(sec, f's{len(secs)}')
        for r in rows:
            name, price, typ = r[:3]
            k = norm(name); k = merge.get(k, k)
            c = cls_key.get(k) or {'country': r[3] if len(r) > 3 else SEC_COUNTRY.get(sec, '프랑스'), 'type': typ}
            items.append({'id': f'w{len(items)}', 'n': name, 's': sid, 'p': price, 'c': 0, 'q': {}, 'e': '',
                          'co': c['country'], 't': c['type'], 'r': c.get('region', ''), 'g': c.get('grape', ''), 'k': wid(k)})
            cls_key.setdefault(k, c)
    data = {'sections': [{'id': v, 'label': l, 'cardLabel': '할인가'} for l, v in secs.items()], 'stores': {}, 'items': items, 'source': src.get('source', '')}
    open(f'{ROOT}/data/{ev}.js', 'w').write(f"(window.WINE_DB = window.WINE_DB || {{}})['{ev}'] = " + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
    label = {v: l for l, v in secs.items()}
    for w in items:
        x = wines.setdefault(w['k'], {'n': display(w['n']), 'co': w['co'], 't': w['t'], 'r': w['r'], 'g': w['g'], 'h': []})
        if wid(norm(w['n'])) == w['k'] and not x.get('_c'): x['n'], x['_c'] = display(w['n']), 1  # 대표 이름은 병합 대상 쪽 표기
        for v in vintages(w['n']) or ['']:
            x['h'].append([ev, w['id'], w['n'], label[w['s']], w['p'], w['c'], w['e'], v])
    print(ev, len(items), 'items')

for x in wines.values(): x.pop('_c', None)
open(f'{ROOT}/data/wines.js', 'w').write('window.WINE_INDEX = ' + json.dumps(wines, ensure_ascii=False, separators=(',', ':')) + ';\n')
evs = collections.Counter(len({h[0] for h in x['h']}) for x in wines.values())
print(len(wines), 'wines;', 'by number of events:', dict(evs))
