"""편의점 월별 행사 가격표(tools/cvs/<판매처>_<월>.json) -> 기존 와인과 연결
사용법: python3 tools/cvs_match.py seven 2611   (결과: tools/cvs/<판매처>_<월>.match.json, 확인할 후보 출력)

연결 순서
1. tools/aliases.json 에 '<판매처>:<상품코드>' 가 있으면 그 와인 (다음 달부터는 대부분 여기서 끝남)
2. 상품명 정리(수입사 접두어·750ml·빈티지 제거) 후 이름 키가 기존 와인과 같으면 연결
3. 비슷한 이름 후보는 확인 목록으로 (에이전트/사람이 판정해 aliases.json 에 기록)
"""
import json, re, sys, os, difflib

T = os.path.dirname(os.path.abspath(__file__))
sys.argv, args = sys.argv[:1], sys.argv[1:]
exec(open(T + '/build_data.py').read().split('cls = {}')[0])  # norm, display, vintage, wid, EVENTS

STORE_NAMES = {'seven': '세븐일레븐', 'gs25': 'GS25'}
CVS_SPELL = [('까쇼', '까베르네소비뇽'), ('쇼블', '소비뇽블랑'), ('샤도', '샤도네이'), ('패러덕스', '패러독스')]


def clean(name):
    """편의점 상품명 -> (와인 이름, 빈티지, 용량)"""
    s = re.sub(r'^[^)]{1,8}\)', '', name.strip())  # 수입사 접두어: CSR) 신세계) 특화) ...
    size = ''
    m = re.search(r'(\d+(?:\.\d+)?)\s*(ml|l)(?![a-z])', s, re.I)
    if m:
        v = float(m.group(1)) * (1000 if m.group(2).lower() == 'l' else 1)
        if v != 750: size = m.group(0)
        s = s[:m.start()] + s[m.end():]
    vint = ''
    m = re.search(r'[_(]((?:19|20)\d{2})\)?|((?:19|20)\d{2})(?=\D*$)|(?<=[^\d\s])(\d{2})(?:빈)?$', s.strip())
    if m:
        vint = next(g for g in m.groups() if g)
        s = s[:m.start()] + s[m.end():]
    s = re.sub(r'\((?:한정|패키지|잔패키지|[^)]*에디션)\)', '', s)
    return re.sub(r'\s+', ' ', s.replace('_', ' ')).strip(), vint, size


def key_of(name, size):
    k = norm(name + (' ' + size if size else ''))
    for a, b in CVS_SPELL: k = k.replace(a, b)
    return k


if __name__ == '__main__':
    store, month = args
    rows = json.load(open(f'{T}/cvs/{store}_{month}.json'))['rows']
    aliases = json.load(open(T + '/aliases.json')) if os.path.exists(T + '/aliases.json') else {}
    merge = json.load(open(T + '/wine_merge.json'))
    # 기존 와인: 이름 키 -> wid
    known = {}
    for ev in EVENTS:
        for r in json.load(open(f'{T}/raw_{ev}.json'))['rows']:
            k = norm(r['name']); k = merge.get(k, k)
            known.setdefault(k, r['name'])
    known_norm = {}
    for k in known:
        kk = k
        for a, b in CVS_SPELL: kk = kk.replace(a, b)
        known_norm.setdefault(kk, k)
    out, todo = [], []
    for r in rows:
        if r.get('spirit'): continue
        name, vint, size = clean(r['name'])
        k = key_of(name, size)
        hit = aliases.get(f"{store}:{r['code']}") or (known_norm.get(k) and known_norm[k])
        how = 'alias' if f"{store}:{r['code']}" in aliases else ('name' if hit else '')
        o = {**r, 'clean': name, 'vint': vint, 'size': size, 'key': k, 'wine': hit or '', 'how': how}
        if not hit:
            cands = sorted(((difflib.SequenceMatcher(None, k, kk).ratio(), kk) for kk in known_norm), reverse=True)[:3]
            o['cands'] = [{'key': known_norm[kk], 'name': known[known_norm[kk]], 'score': round(sc, 2)} for sc, kk in cands if sc >= 0.6]
            todo.append(o)
        out.append(o)
    json.dump(out, open(f'{T}/cvs/{store}_{month}.match.json', 'w'), ensure_ascii=False, indent=1)
    n = len(out); a = sum(1 for o in out if o['how'] == 'alias'); b = sum(1 for o in out if o['how'] == 'name')
    print(f'{STORE_NAMES[store]} {month}: 와인 {n}종 · 코드로 연결 {a} · 이름으로 연결 {b} · 확인 필요(후보 있음) {sum(1 for o in todo if o["cands"])} · 새 와인 후보 {sum(1 for o in todo if not o["cands"])}')
