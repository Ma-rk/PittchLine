# v2 — 웹페이지 전체화면 반응형

## 직전(v1) 대비 추가/변경
- **고정 크기 제거**: plotly에 하드코딩돼 있던 `width=950, height=700` → `autosize`.
- **뷰포트 전체 활용**: 그래프 div를 `width:100% / height:100vh`, 바깥 컨테이너 `100vh`, `html/body`의 margin·padding 제거.
- **창 리사이즈 추종**: `write_html`에 `responsive:true` 적용 → `window.resize`에 다시 그림. (이 옵션이 없으면 최초 로드 크기에 고정됨)
- **여백 최소화**: 플롯 margin을 거의 0(상단 제목용 48px만)으로 줄여 가용 영역 최대화.
