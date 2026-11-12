# 이마트 와인장터 (26.11.12 ~ 11.18)

이마트 와인장터 리플렛 PDF(A/B/C 점포타입) 3개를 한 페이지로 정리한 정적 사이트입니다.

- 검색: 와인 이름, 국가, 산지, 품종 (샤르도네/샤도네이처럼 표기가 다른 이름도 같이 찾음)
- 필터: 판매처, 와인종류, 생산국, 가격대 · 정렬: 낮은가격순, 높은가격순
- 여러 병 세트·와인잔 패키지는 가격 추적이 어려워 제외 (`tools/build_data.py` 의 `is_set`)
- 와인 상세 (`wine.html?w=<와인 키>`): 행사별 빈티지·가격 흐름
- 목록은 최신 장터 기준이고, 지난 장터에만 나왔던 와인도 함께 보여 줌

국가·종류·산지·품종은 리플렛에 없는 정보라 상품명으로 추정해 넣었습니다.

## 행사 데이터

행사마다 `data/<행사>.js`(리플렛 상품)가 있고, `data/wines.js`가 행사를 가로질러 같은 와인을 묶습니다(빈티지·평점 표기를 뺀 이름 기준, 자동으로 안 묶이는 것은 `tools/wine_merge.json`). 판매처와 행사 목록은 `events.js`입니다.

새 행사 추가:

```sh
cp <리플렛 A/B/C PDF> pdf/wine-market-<행사>-{A,B,C}.pdf
python3 tools/parse_pdf.py "pdf/wine-market-<행사>-*.pdf" tools/raw_<행사>.json  # PDF 표 → raw
# tools/build_data.py 의 EVENTS 에 코너 이름 추가, 새 와인은 tools/class_*.json 에 국가·종류 추정 추가
python3 tools/build_data.py                                                      # → data/*.js
# events.js 맨 앞에 행사 정보 추가
```
