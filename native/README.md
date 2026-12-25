# Legacy Wick Tide Module

이 디렉터리는 **Wick Tide(쿼터뷰 액션 RPG)** 전용으로 작성되었던 코드들을 범용 엔진 코어([`runtime/iso/studio/`](../))에서 분리해 모아 둔 곳입니다.

| 파일 | 내용 |
|---|---|
| `terrain.inc` | 쿼터뷰 고정 각도용 `floorZ[]`/`floorStep[]` 바닥 타일 및 지형 테이블 |
| `ground.inc` | Wick Tide 지면/타일 쿼드(`groundRects`, `groundMaterials`) |
| `shade.inc` | Wick Tide 접촉 그림자(`contactShade`) |
| `contacts.inc` | Wick Tide 플레이어·적 충돌/공격 판정 도우미 |
| `actors.inc` | Wick Tide 적 슬롯(`mob[8]`) 및 경비/봉인문 도우미 |

## 범용 게임에서 비활성화하는 방법
- `beginView(x, z, tick, theme, tintRGB, flags)` 호출 시 **`flags`에 비트 1(`2`)을 설정**하면 `drawGround()`, `contactShade()`, `missileShadows()`를 건너뛰고 `tintRGB` 단색 배경으로만 화면을 지웁니다.
- 예: `beginView(x, z, tick, 0, 0x2E578F, 3)` (`1` = 원근, `2` = 커스텀 단색 배경)
