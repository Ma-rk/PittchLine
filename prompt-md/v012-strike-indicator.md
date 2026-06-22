# v12 — 스트라이크 표시 / 궤적 가늘게

## 직전(v11) 대비 추가/변경
- **스트라이크 판정 + 시각 표시**: 스트존을 통과한 구질의 도착점에 구질 색 고리 마커(`circle-open`)를 띄워 "이 공은 스트라이크"임을 표시.
  - **판정 기준**(MLB "공 일부라도 존 통과" 규칙과 동일): 궤적이 스트존 평면(y=FD)과 만나는 점(= `flyDir`이 보간하는 도착점 `arr`)에서 스트존 사각형까지의 최단거리 ≤ 공 반지름이면 스트라이크. 점이 사각형 안이면 거리 0, 밖이면 가장 가까운 변까지의 거리.
    ```
    dx = max(zx0 - x, 0, x - zx1)
    dz = max(zz0 - z, 0, z - zz1)
    strike = hypot(dx, dz) <= R
    ```
  - 판정엔 시각용 굵기가 아니라 **실제 물리 반지름**(`PHYS.r` = 0.0365m)을 사용.
  - 판정은 좌/우투 **미러 적용 전 도착점**으로 수행(스트존이 좌우대칭이라 결과 동일).
  - 표시는 `구질 on` && `스트라이크`일 때만 보임 → 구질 토글과 연동.
- **궤적을 더 가늘게**: 튜브 반지름 0.045 → 0.024(약 절반), 끝점 공 0.06 → 0.05. 입체감은 유지하되 과한 굵기를 완화. 두 값을 `TUBE_R`/`BALL_R` 상수로 분리해 조절 용이.

## 구현 메모
- `_page_template.html`
  - `isStrike(arr)` 추가(도착점-사각형 거리 ≤ R). 이제 안 쓰는 `integrate()` 래퍼 제거 → `computeAll`이 `flyDir`을 직접 호출해 `pts`와 `arr`을 함께 사용.
  - `state.strikeOn`(구질별 스트라이크 여부) 추가. `computeAll`이 매 재계산마다 갱신하고, 마커 위치 restyle + `refreshVisible()`로 가시성 반영.
  - `currentVisible()`에 스트라이크 마커 가시성 추가(`pitchOn && strikeOn`).
  - `TUBE_R`/`BALL_R` 상수 도입.
- `make_plots.py`
  - 구질별 스트라이크 마커 placeholder 트레이스(`Scatter3d`, circle-open) 추가, `strike_idx` 수집.
  - `_meta`에 `strikeIdx`, `zone`(스트존 사각형 x/z 범위, field_traces sx/sz와 동일) 추가.
  - 출력 파일명 `pittch-line-v012-strike-indicator.html`로 갱신.
