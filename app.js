(() => {
  // winelog: 판매처(이마트·GS25·세븐일레븐) × 월별 행사 가격을 와인·빈티지별로 모아 봄
  // 데이터: data/<행사>.js (행사별 상품), data/wines.js (같은 와인 묶음), events.js (판매처·행사 목록)
  const STORES = window.WINE_STORES, EVENTS = window.WINE_EVENTS;
  const load = (src) => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.append(s); });
  Promise.all([...EVENTS.map((e) => load(`data/${e.id}.js?v=15`)), load('data/wines.js?v=15')])
    .then(() => main(window.WINE_INDEX, window.WINE_DB));

  function main(WINES, DB) {
    const $ = (s) => document.querySelector(s);
    const won = (n) => n.toLocaleString('ko-KR') + '원';
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const EVM = Object.fromEntries(EVENTS.map((e) => [e.id, e]));
    const STORE = Object.fromEntries(STORES.map((s) => [s.id, s]));
    const mLabel = (m) => `${m.slice(2, 4)}.${m.slice(5, 7)}`; // '2026-11' -> '26.11'
    const LATEST = EVENTS.reduce((a, e) => (e.month > a ? e.month : a), '');

    // 같은 와인의 판매 기록 (data/wines.js: h = [행사, id, 상품명, 코너, 판매가, 할인가, 점포타입, 빈티지])
    const hBest = (h) => h[5] || h[4];
    // 목록 표시: 같은 판매처·같은 빈티지의 앞선 달 가격보다 오르면 ▲ 내리면 ▼
    function trendHTML(c) {
      const hs = WINES[c.k]?.h || [];
      const earlier = hs.filter((h) => EVM[h[0]].month < c.month);
      const low = c.low, vints = hs.filter((h) => h[0] === low._ev.id && h[1] === low.id).map((h) => h[7]);
      const same = earlier.filter((h) => EVM[h[0]].store === low._ev.store && vints.includes(h[7]));
      if (!same.length) return '';
      const pm = same.reduce((a, h) => (EVM[h[0]].month > a ? EVM[h[0]].month : a), '');
      const d = best(low) - Math.min(...same.filter((h) => EVM[h[0]].month === pm).map(hBest));
      if (!d) return '';
      const msg = `${mLabel(pm)}보다 ${won(Math.abs(d))} ${d > 0 ? '올랐어요' : '내렸어요'}`;
      return `<span class="trend ${d > 0 ? 'up' : 'down'}" title="${msg}" aria-label="${msg}">${d > 0 ? '▲' : '▼'}</span>`;
    }

    const FLAG = { 프랑스: 'fr', 이탈리아: 'it', 스페인: 'es', 포르투갈: 'pt', 독일: 'de', 오스트리아: 'at', 미국: 'us', 칠레: 'cl', 아르헨티나: 'ar', 호주: 'au', 뉴질랜드: 'nz', 남아공: 'za' };
    const flag = (co) => (FLAG[co] ? `<span class="fi fi-${FLAG[co]}" aria-hidden="true"></span>` : '');
    const COUNTRY_ORDER = ['프랑스', '이탈리아', '스페인', '포르투갈', '독일', '오스트리아', '미국', '칠레', '아르헨티나', '호주', '뉴질랜드', '남아공', '기타'];
    const TYPE_ORDER = ['레드', '화이트', '로제', '스파클링', '주정강화/디저트'];
    const typeLabel = (t) => (t === '주정강화/디저트' ? t : t + ' 와인');
    const typeTag = (w) => typeLabel(w.t);
    const PRICE = [
      { id: 'p1', label: '3만원 이하', min: 0, max: 30000 },
      { id: 'p2', label: '3만 ~ 5만원', min: 30001, max: 50000 },
      { id: 'p3', label: '5만 ~ 10만원', min: 50001, max: 100000 },
      { id: 'p4', label: '10만 ~ 30만원', min: 100001, max: 300000 },
      { id: 'p5', label: '30만원 초과', min: 300001, max: Infinity },
    ];
    const DD = {
      store: { title: '판매처', opts: () => STORES.map((x) => ({ v: x.id, label: x.name })), get: (c) => c.allStores },
      type: { title: '와인종류', opts: () => TYPE_ORDER.map((v) => ({ v, label: typeLabel(v) })), get: (w) => w.t },
      country: { title: '생산국', opts: () => COUNTRY_ORDER.map((v) => ({ v, label: v, pre: flag(v) })), get: (w) => w.co },
      price: { title: '가격대', opts: () => PRICE.map((p) => ({ v: p.id, label: p.label })), get: (w) => priceBucket(w) },
    };

    // 표기가 제각각인 와인 용어를 하나로 맞춰 검색되게 함
    const SYN = [
      [/샤르도네이|샤르도네|샤도네/g, '샤도네이'], [/카베르네|카버네|까버네/g, '까베르네'], [/쇼비뇽/g, '소비뇽'],
      [/샤토/g, '샤또'], [/시라즈/g, '쉬라즈'], [/피노 ?누아|피노 ?느와/g, '피노누아'], [/버건디/g, '부르고뉴'],
      [/카르메네르|까르미네르|카르미네르/g, '까르메네르'], [/키안티/g, '끼안티'],
    ];
    const norm = (s) => { s = s.toLowerCase(); for (const [re, to] of SYN) s = s.replace(re, to); return s.replace(/[\s,·\-()]/g, ''); };
    const best = (w) => w.c || w.p;
    const priceBucket = (w) => PRICE.find((p) => best(w) >= p.min && best(w) <= p.max).id;

    // 모든 행사 상품을 와인별로 모음
    const byK = new Map();
    for (const e of EVENTS) {
      const secs = Object.fromEntries(DB[e.id].sections.map((x) => [x.id, x]));
      for (const w of DB[e.id].items) {
        w._ev = e; w._sec = secs[w.s];
        w._h = norm([w.n, w.co, w.t, w.r, w.g, w._sec.label, STORE[e.store].name].join(' '));
        if (!byK.has(w.k)) byK.set(w.k, []);
        byK.get(w.k).push(w);
      }
    }
    // 목록 카드: 그 와인이 나온 가장 최근 달의 가장 싼 상품 (가격이 여럿이면 '~')
    function cardOf(k, offers) {
      const month = offers.reduce((a, w) => (w._ev.month > a ? w._ev.month : a), '');
      const shown = offers.filter((w) => w._ev.month === month);
      const low = shown.reduce((a, b) => (best(b) < best(a) ? b : a));
      return {
        k, low, month, n: WINES[k]?.n || low.n, co: low.co, t: low.t, p: low.p, c: low.c,
        multi: new Set(shown.map(best)).size > 1,
        stores: [...new Set(shown.map((w) => w._ev.store))],
        allStores: [...new Set(offers.map((w) => w._ev.store))],
        _h: offers.map((w) => w._h).join(' '),
      };
    }

    const state = {
      q: '',
      store: new Set(), type: new Set(), country: new Set(), price: new Set(),
      sort: 'priceAsc',
    };
    const CATALOG = !!$('#list'); // 전체 목록(index.html)
    const WINE = !!$('#wineEvents'); // 와인 상세(wine.html)

    // 드롭다운 필터
    const scrim = $('#scrim');
    let openDD = null;
    function closeDD() {
      if (!openDD) return;
      openDD.querySelector('.dd-panel').hidden = true;
      openDD.querySelector('.dd-btn').setAttribute('aria-expanded', 'false');
      openDD = null;
      scrim.hidden = true;
    }
    const isPhone = () => matchMedia('(max-width: 639px)').matches;
    function poolFor(skipKey) {
      // 다른 필터를 적용한 상태에서 각 옵션의 상품 수를 셈
      return filtered(skipKey);
    }
    function renderPanel(dd) {
      const key = dd.dataset.key, def = DD[key];
      const counts = {};
      for (const w of poolFor(key)) for (const k of [].concat(def.get(w))) counts[k] = (counts[k] || 0) + 1;
      const panel = dd.querySelector('.dd-panel');
      panel.dataset.title = def.title;
      panel.innerHTML = def.opts().filter((o) => counts[o.v] || state[key].has(o.v)).map((o) =>
        `<label class="opt"><input type="checkbox" value="${esc(o.v)}" ${state[key].has(o.v) ? 'checked' : ''}><span class="lbl">${o.pre || ''}${esc(o.label)}</span><small>${counts[o.v] || 0}</small></label>`
      ).join('') + `<div class="dd-foot">${state[key].size ? '<button data-clear>선택 해제</button>' : ''}<button data-close>닫기</button></div>`;
    }
    function renderDDButtons() {
      document.querySelectorAll('.dd').forEach((dd) => {
        const key = dd.dataset.key, n = state[key].size;
        dd.querySelector('.dd-btn span').innerHTML = DD[key].title + (n ? `<b>${n}</b>` : '');
      });
    }
    document.querySelectorAll('.dd').forEach((dd) => {
      const key = dd.dataset.key;
      dd.querySelector('.dd-btn').addEventListener('click', (e) => {
        e.stopPropagation();
        const was = openDD === dd;
        closeDD();
        if (was) return;
        renderPanel(dd);
        dd.querySelector('.dd-panel').hidden = false;
        dd.querySelector('.dd-btn').setAttribute('aria-expanded', 'true');
        openDD = dd;
        if (isPhone()) scrim.hidden = false;
      });
      const panel = dd.querySelector('.dd-panel');
      panel.addEventListener('click', (e) => e.stopPropagation());
      panel.addEventListener('change', (e) => {
        const v = e.target.value;
        e.target.checked ? state[key].add(v) : state[key].delete(v);
        refresh(); renderPanel(dd);
      });
      panel.addEventListener('click', (e) => {
        if (e.target.closest('[data-clear]')) { state[key].clear(); refresh(); renderPanel(dd); }
        if (e.target.closest('[data-close]')) closeDD();
      });
    });
    document.addEventListener('click', closeDD);
    scrim.addEventListener('click', closeDD);
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeDD(); });

    // 선택한 조건 태그
    function renderActive() {
      const pills = [];
      for (const key of Object.keys(DD)) {
        const opts = Object.fromEntries(DD[key].opts().map((o) => [o.v, o]));
        for (const v of state[key]) pills.push(`<span class="pill">${opts[v].pre || ''}${esc(opts[v].label)}<button data-key="${key}" data-v="${esc(v)}" aria-label="${esc(opts[v].label)} 해제">×</button></span>`);
      }
      if (state.q.trim()) pills.push(`<span class="pill">“${esc(state.q.trim())}”<button data-key="q" aria-label="검색어 지우기">×</button></span>`);
      const el = $('#active');
      el.hidden = !pills.length;
      el.innerHTML = pills.join('') + (pills.length > 1 ? '<button class="clear-all" data-all>전체 해제</button>' : '');
    }
    if (CATALOG) $('#active').addEventListener('click', (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      if (b.dataset.all !== undefined) { for (const k of Object.keys(DD)) state[k].clear(); state.q = ''; $('#q').value = ''; }
      else if (b.dataset.key === 'q') { state.q = ''; $('#q').value = ''; }
      else state[b.dataset.key].delete(b.dataset.v);
      refresh();
    });

    let qTimer;
    if (CATALOG) {
    $('#q').addEventListener('input', (e) => { clearTimeout(qTimer); qTimer = setTimeout(() => { state.q = e.target.value; refresh(); }, 120); });
    $('#sort').addEventListener('click', (e) => {
      const b = e.target.closest('button');
      if (!b) return;
      state.sort = b.dataset.v;
      $('#sort').querySelectorAll('button').forEach((x) => x.classList.toggle('on', x === b));
      render();
    });
    }

    function filtered(skipKey) {
      const words = state.q.trim().split(/\s+/).map(norm).filter(Boolean);
      const has = (key, c) => key === skipKey || !state[key].size || [].concat(DD[key].get(c)).some((v) => state[key].has(v));
      // 판매처를 고르면 그 판매처 가격만으로 카드를 만듦
      const pick = skipKey !== 'store' && state.store.size ? (w) => state.store.has(w._ev.store) : null;
      const out = [];
      for (const [k, all] of byK) {
        const offers = pick ? all.filter(pick) : all;
        if (!offers.length) continue;
        const c = cardOf(k, offers);
        if (has('store', c) && has('type', c) && has('country', c) && has('price', c) && words.every((x) => c._h.includes(x))) out.push(c);
      }
      return out;
    }
    function sorted(list) {
      const by = {
        priceAsc: (a, b) => best(a) - best(b),
        priceDesc: (a, b) => best(b) - best(a),
        name: (a, b) => a.n.localeCompare(b.n, 'ko'), // 가나다순 (숫자·영문 이름은 앞쪽)
      }[state.sort];
      return [...list].sort(by);
    }

    function itemHTML(c) {
      return `<li class="item${c.month < LATEST ? ' past' : ''}">
        <div class="item-main">
          <div class="kicker">${flag(c.co)}<span class="ttag t-${c.t}">${typeTag(c)}</span></div>
          <p class="name"><a href="wine.html?w=${c.k}">${esc(c.n)}</a></p>
          <div class="prices"><span class="price">${won(best(c))}${c.multi ? '~' : ''}</span>${trendHTML(c)}</div>
        </div>
      </li>`;
    }

    const PAGE = 90;
    let shown = PAGE, current = [];
    function render(keep) {
      if (WINE) return;
      current = sorted(filtered());
      if (!keep) shown = PAGE;
      $('#list').innerHTML = current.slice(0, shown).map((w) => itemHTML(w)).join('');
      $('#empty').hidden = current.length > 0;
      $('#summary').innerHTML = `와인 <b>${current.length.toLocaleString()}종</b>`;
    }
    function refresh() { if (CATALOG) { renderDDButtons(); renderActive(); } render(); }

    // 스크롤하면 더 불러오기
    if (CATALOG) new IntersectionObserver((es) => {
      if (es[0].isIntersecting && shown < current.length) { shown += PAGE; render(true); }
    }, { rootMargin: '800px' }).observe($('#empty'));

    // 와인 상세: wine.html?w=<와인 키> — 행사마다 어떤 빈티지·가격으로 나왔는지
    async function renderWine() {
      const k = new URLSearchParams(location.search).get('w'), x = WINES[k];
      if (!x) { $('#wineEmpty').hidden = false; return; }
      document.title = `${x.n} · winelog`;
      $('#wineHead').innerHTML = `<div class="kicker">${flag(x.co)}<span class="ttag t-${x.t}">${typeLabel(x.t)}</span></div>
        <h1>${esc(x.n)}</h1>
        <a class="ext-btn" href="https://www.google.com/search?q=${encodeURIComponent(x.n + ' 와인')}" target="_blank" rel="noopener">와인 정보 자세히 보기 <span aria-hidden="true">↗</span><span class="sr"> (새 창)</span></a>`;
      // 그래프 하나에 빈티지별 선을 겹쳐 그림 (점은 그 달의 가장 싼 값). 선택 상자로 빈티지 하나만 볼 수 있음
      const vints = [...new Set(x.h.map((h) => h[7]))].sort((p, q) => (q || '0').localeCompare(p || '0'));
      const vname = (v) => v || '빈티지 표기 없음';
      const COLORS = ['#7a1f2b', '#1f6fb2', '#2e7d4f', '#c26a00', '#6a4c93', '#0f7c80', '#8a8a8a', '#b03a6b'];
      const color = Object.fromEntries(vints.map((v, i) => [v, COLORS[i % COLORS.length]]));
      const m = (h) => EVM[h[0]].month, st = (h) => EVM[h[0]].store;
      const allMonths = [...new Set(x.h.map(m))].sort();
      const [y0, m0] = allMonths[0].split('-').map(Number), [y1, m1] = allMonths[allMonths.length - 1].split('-').map(Number);
      const span = (y1 - y0) * 12 + (m1 - m0);
      const idx = (mm) => { const [y, n] = mm.split('-').map(Number); return (y - y0) * 12 + (n - m0); };
      const where = (h) => `${mLabel(m(h))} · ${esc(STORE[st(h)].name)}`;
      $('#wineFlow').innerHTML = vints.length > 1 ? `<label class="vpick"><span>빈티지</span><select id="vintSel">
          <option value="*">전체 빈티지</option>${vints.map((v) => `<option value="${esc(v)}">${esc(vname(v))}</option>`).join('')}
        </select></label>` : '';
      const draw = (sel) => {
        const shown = sel === '*' ? vints : [sel];
        const rows = x.h.filter((h) => shown.includes(h[7]));
        // 요약 한 줄: 최근 가격, 기록 중 최저가, 최저가 대비
        const lm = rows.reduce((a, h) => (m(h) > a ? m(h) : a), '');
        const now = rows.filter((h) => m(h) === lm).reduce((p, q) => (hBest(q) < hBest(p) ? q : p));
        const low = rows.reduce((p, q) => (hBest(q) < hBest(p) || (hBest(q) === hBest(p) && m(q) > m(p)) ? q : p));
        const ratio = Math.round((hBest(now) / hBest(low)) * 100);
        const vtag = (h) => (shown.length > 1 && h[7] ? ` · ${esc(h[7])}` : '');
        const summary = `<p class="vsum">최근 <b>${won(hBest(now))}</b> <span>${where(now)}${vtag(now)}</span>
          · 최저 <b>${won(hBest(low))}</b> <span>${where(low)}${vtag(low)}</span>
          · 최저가 대비 <b class="${ratio > 100 ? 'up' : ''}">${ratio}%</b></p>`;
        // 그래프
        const lines = shown.map((v) => ({ v, pts: allMonths.map((mm) => {
          const hs = x.h.filter((h) => h[7] === v && m(h) === mm);
          return hs.length ? { mm, h: hs.reduce((p, q) => (hBest(q) < hBest(p) ? q : p)) } : null;
        }).filter(Boolean) }));
        const vals = lines.flatMap((l) => l.pts.map((p) => hBest(p.h))), lo = Math.min(...vals), hi = Math.max(...vals);
        const W = Math.max(300, Math.round($('#wineEvents').clientWidth) - 16), H = 230, P = W < 480 ? 40 : 56; // 화면 폭 그대로 그려 글자 크기 유지
        const sp = Math.max(hi - lo, hi * 0.3), mid = (hi + lo) / 2; // 작은 차이가 크게 보이지 않게
        const X = (mm) => (span ? P + (idx(mm) * (W - 2 * P)) / span : W / 2), Y = (val) => 40 + ((mid + sp / 2 - val) * (H - 88)) / sp;
        const one = lines.length === 1; // 빈티지 하나면 점마다 가격 글자
        const chart = `<div class="wchart"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="빈티지별 달 가격">
          ${[0, 1, 2].map((i) => `<line x1="${P / 2}" x2="${W - P / 2}" y1="${40 + i * (H - 88) / 2}" y2="${40 + i * (H - 88) / 2}" class="grid"/>`).join('')}
          ${lines.map((l) => `<g style="color:${color[l.v]}">
            ${l.pts.length > 1 ? `<polyline points="${l.pts.map((p) => `${X(p.mm)},${Y(hBest(p.h))}`).join(' ')}" fill="none" stroke="currentColor" stroke-width="2"/>` : ''}
            ${l.pts.map((p) => `<circle cx="${X(p.mm)}" cy="${Y(hBest(p.h))}" r="${p.h === low ? 6 : 4.5}" fill="currentColor"><title>${esc(vname(l.v))} · ${won(hBest(p.h))} · ${mLabel(p.mm)} ${esc(STORE[st(p.h)].name)}</title></circle>${one ? `<text x="${X(p.mm)}" y="${Y(hBest(p.h)) - 12}" text-anchor="middle" class="v">${won(hBest(p.h))}</text>` : ''}`).join('')}
          </g>`).join('')}
          ${allMonths.map((mm) => `<text x="${X(mm)}" y="${H - 6}" text-anchor="middle" class="l">${mm.slice(2, 4)}년 ${Number(mm.slice(5))}월</text>`).join('')}
        </svg>${lines.length > 1 ? `<p class="legend">${lines.map((l) => `<span><i style="background:${color[l.v]}"></i>${esc(vname(l.v))}</span>`).join('')}</p>` : ''}</div>`;
        // 판매 내역: 빈티지별, 최근 달 → 오래된 달, 같은 달은 싼 가격 먼저
        const history = `<div class="whist-wrap">${shown.map((v) => {
          const hs = x.h.filter((h) => h[7] === v).sort((p, q) => m(q).localeCompare(m(p)) || hBest(p) - hBest(q));
          return `<section class="vblock"><h2><i style="background:${color[v]}"></i>${esc(vname(v))}</h2><ul class="whist">${hs.map((h) => {
            const same = x.h.filter((y) => y[0] === h[0] && y[1] === h[1]).map((y) => y[7]); // '21/23' 처럼 묶어 나온 상품
            return `<li${h === low ? ' class="low"' : ''}>${h === low ? '<span class="lowmark">최저가</span>' : ''}
              <b>${won(hBest(h))}</b><span class="hm">${mLabel(m(h))}</span><span class="stag s-${st(h)}">${esc(STORE[st(h)].name)}</span>
              <small>${esc(h[3])}${same.length > 1 ? ` · ${same.map((y) => y.slice(2)).sort().join('/')} 묶음 표기` : ''}</small></li>`;
          }).join('')}</ul></section>`;
        }).join('')}</div>`;
        $('#wineEvents').innerHTML = summary + chart + history;
      };
      draw('*');
      $('#vintSel')?.addEventListener('change', (e) => draw(e.target.value));
    }

    if (CATALOG) {
      const q0 = new URLSearchParams(location.search).get('q');
      if (q0) { state.q = q0; $('#q').value = q0; }
    }
    if (WINE) renderWine();
    refresh();
  }
})();
