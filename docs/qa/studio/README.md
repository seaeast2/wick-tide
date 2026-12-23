# Wick Tide · Studio 공통 플레이어 검증

2026-12-20 · 아래 화면은 최종 PC32 OpenGL ES 실행에서 캡처했다. 결말 이미지는 이야기의 마지막 선택을 보여 준다.

| 타이틀 | 장비 | 8번 전장 |
|---|---|---|
| ![제목](title-1.png) | ![인벤토리](inventory-1.png) | ![전투](compare-6.png) |

[첫 결말](ending-1.png) · [둘째 결말](ending-2.png) · [SHA-256](sha256.txt)

## 실기

카누 Dumlet Link로 최초 3개, 최적화 후 2개, 마지막에는 game.vm만 갱신했다. 아래는 사용자가 타이틀 Y에서 읽은 값이다. 앞 일곱 숫자는 Stream ES, Resident ES, Resident Low, CPU Draw, Still, Indexed Flat, Merged Flat 순서의 평균 밀리초다. CPU는 화면 전송을 제외한다.

| 시점 | 렌더링 7종 | 전체 틱 P95 / P99 | 50ms 초과 | 최대 RSS |
|---|---|---|---|---|
| 이관 직후 | 109 63 68 50 66 54 47 | 59 / 61ms | 11/120 | 6,100KiB |
| 그룹과 VM 최적화 | 미기록 | 50 / 60ms | 6/120 | 6,096KiB |
| 최종 | 104 59 58 48 57 52 40 | 50 / 59ms | 6/120 | 6,288KiB |

8번 전장에서 렌더링은 준비 2회 뒤 12회 평균이다. 전체 틱은 조작기를 읽고 고정된 이동·공격 입력으로 전투를 진행하며 그린 120회다. 대기 시간은 제외한다. 네이티브판의 38ms는 렌더링 평균이다. 75개 전장 전체의 실기 성능은 아직 측정하지 않았다.

## 재현

- `make test`와 `make test-arm`은 [PC32](pc.log), ARM926 에뮬레이션 [전사](qa-arm1.log), [마법사](qa-arm2.log), [궁수](qa-arm3.log)의 진행을 대조한다. tests/replays에 이관 전 자동 플레이의 매 틱 입력과 18개 상태 값을 little-endian int32로 보관했다. 각 직업이 75개 전장을 통과하고 공격 8개를 모두 경험했다. PC에서는 두 엔딩의 대사 영역을 비교한다. 마지막 입력은 -1이다.
- `make test-saves`는 [저장과 선택 전장](optional.log)을 검사한다. 개인 파일은 임시 복사본만 읽고 쓴다. WKT 1~5와 복구, 무기 장착, 76·77번 전장의 문과 보상, 80번 경비병 2명을 확인한다.
- `make test-layers test-visibility`로 [단독 PC 측정](isolated.log)과 CPU·ES 컬링 비교를 반복한다. Mesa llvmpipe와 QEMU의 시간 및 메모리는 실기 측정과 구분한다. CPU는 [32MiB 가상 주소 공간 제한](cpu32.log)에서도 시작 화면 12프레임을 실행했다.
- `make test-content`는 임시 프로젝트의 [보스 발사 각도](angle.log)만 수정한다. `make editor-check`는 [Godot 플러그인](editor.log)을 불러온다. [별도 제작 키트](kit.log)에서도 네이티브 소스 없이 같은 ZIP을 만들었다.

## 방향 화살표 배경 수정

위 체크섬과 실기 성능 표는 Goal 08 완료 시점의 기록이다. [화살표 수정 후 체크섬](pointer-sha256.txt)에서는 game.vm과 ZIP이 달라졌다. 실행 파일 두 개는 동일하다.

`make test-pointer`는 녹색 바탕에 빨간색 좌우 화살표와 흰색 원을 그린다. 화살표 주변 17×17 영역에는 녹색과 빨간색만 남아야 하며 원의 네 모서리는 녹색을 유지해야 한다. PC32에서 CPU, Mesa ES 상주 방식, ES 스트리밍 방식 모두 통과했다. 상주 방식에서 화살표 주변을 덮던 불필요한 픽셀은 왼쪽 146개, 오른쪽 148개에서 각각 0개가 됐다.
