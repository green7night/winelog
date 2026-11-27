// 판매처와 행사 데이터. 행사는 최근 것이 앞에 오도록 (같은 달이면 판매처 순서대로)
// 새 행사는 data/<id>.js 를 만들고 여기에 추가. month 는 가격을 찍는 달 (이마트 장터는 열린 달)
window.WINE_STORES = [
  { id: 'emart', name: '이마트' },
  { id: 'gs25', name: 'GS25' },
  { id: 'seven', name: '세븐일레븐' },
  { id: 'terroir', name: '떼루아' },
];
window.WINE_EVENTS = [
  { id: '2611', store: 'emart', month: '2026-11', title: '이마트 와인장터', start: '2026-11-12', end: '2026-11-18', period: '2026. 11. 12 (목) – 11. 18 (수)' },
  { id: 'gs25-2611', store: 'gs25', month: '2026-11', title: 'GS25 11월 와인 행사', start: '2026-11-01', end: '2026-11-30', period: '2026. 11. 1 – 11. 30' },
  { id: 'seven-2611', store: 'seven', month: '2026-11', title: '세븐일레븐 11월 와인 행사', start: '2026-11-01', end: '2026-11-30', period: '2026. 11. 1 – 11. 30' },
  { id: 'terroir-2611', store: 'terroir', month: '2026-11', title: '떼루아 와인아울렛 블랙프라이데이', start: '2026-11-27', end: '2027-01-03', period: '2026. 11. 27 – 2027. 1. 3' },
  { id: '2605', store: 'emart', month: '2026-05', title: '이마트 와인장터', theme: '환율 브레이커', start: '2026-05-14', end: '2026-05-20', period: '2026. 5. 14 (목) – 5. 20 (수)' },
];
