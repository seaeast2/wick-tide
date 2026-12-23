# 다섯 지역의 배치와 전투 동선

![각 장의 첫 전장과 보스전](chapters.png)

왼쪽은 1·16·31·46·61 구역의 시작 지점이다. 오른쪽은 15·30·45·60·75 구역의 보스가 등장한 시점이다. PC의 OpenGL ES 1.1 플레이어에서 테스트용 Dumlet 스크립트로 촬영했다.

## Godot에서 수정하기

`make editor`로 열고 `levels/stage_045.tscn`을 선택한다. Citadel은 성채 모델, WestPillar와 EastPillar는 양쪽 화로, WestCover와 EastCover는 충돌 영역이다. 구조물을 움직이면 해당 Box와 Light도 옮긴다. FurnaceGlow는 보스의 윤곽을 밝히는 조명이다. 바닥은 Furnace와 Anvil의 Area와 Surface로 조절한다. 1 Godot 단위는 월드 16단위다.

일반 전장의 Landmark와 바닥 노드도 같은 방법으로 편집할 수 있다. `make level-run STAGE=45`로 렌더링과 조작을 확인한다. Godot 뷰포트에서는 장면 노드를 직접 편집하며, Dumlet으로 생성하는 주변 지역과 바닥 재질은 게임 실행 시 합쳐진다.

## Dumlet에서 수정하기

- [districts.dum](../scripts/districts.dum)의 surfaces에서 네 가지 바닥 재질을 설정한다. plaza는 중심부, causeway는 연결로, banks는 통행할 수 없는 사각형과 충돌을 함께 설정한다. 물, 용암, 구름은 경계 표시용이며 추가 피해는 없다. scenery는 주변 소품을 배치한다.
- [encounter.dum](../scripts/encounter.dum)의 다섯 Route 배열은 5열 3행의 물리 셀을 순서대로 방문한다. 셀 번호는 왼쪽 위가 0, 오른쪽 아래가 14다. 각 셀을 한 번씩 방문하고 연속한 두 셀은 한 변을 공유해야 한다. 해도와 출구가 같은 순서를 사용한다. 구역 사이의 이동은 자유롭다.
- 상자 획득 비트는 물리 셀 기준이다. 예전 저장에서 이어 하면 구역 번호와 장비는 유지되지만 이전에 방문했던 셀의 배치나 경로가 달라질 수 있다.
- 53~63번 모델은 [palette.py](../tools/palette.py)의 district_models에 등록했다. 기존 모델 번호와 스킨은 유지했다. 모델 슬롯 64개를 모두 사용하므로 새 모델은 기존 모델 교체 또는 엔진 한도 조정이 필요하다.

## 회귀 검사

```bash
make test-districts test-saves test-weapons test-localization
make test-visibility test-layers
make test test-arm
```

경로가 바뀌어 [새 입력 기록](../tests/replays/regions)을 만들고 기존 기록은 보존했다. 전사 63,765틱, 마법사 72,854틱, 궁수 64,534틱을 PC와 ARM 에뮬레이터에서 비교했다. 세 직업 모두 보스 75명과 공격 패턴 8개를 확인하고 두 결말에 도달했다. CPU와 ES 각각 375개 시점에서 컬링을 켜고 끈 화면의 픽셀 차이는 0이었다. 이후 45·60 구역에 조명을 추가하고 두 장면을 재촬영한 뒤 전체 구역 충돌 검사와 ARM 시작 검사를 다시 실행했다.

갤러리를 다시 만들려면 Pillow가 설치된 Python으로 `STUDIO=~/works/caanoo python3 tests/gallery.py`를 실행한다. PC에서 32비트 Mesa 경로는 `runtime/iso/content.mk`의 PREVIEW 환경을 사용한다. 출력은 `build/chapters.png`다.

## 웨이브 경계

[정면과 측면에서 본 막](wave-barrier.png)은 전투 중 현재 구역의 네 방향을 막는다. [ward.dum](../scripts/ward.dum)에서 지형용 0~23번 슬롯과 별개로 24~27번 벽을 등록한다. 중심에서 232단위에 있는 막과 플레이어의 반경 6을 고려하면 중심 좌표는 최대 226단위까지 이동할 수 있다. 충돌은 화면 표시와 독립적이며 적과 돌진에도 적용된다. 마지막 웨이브까지 끝나면 같은 틱에 네 벽을 제거한다. 상자와 표식은 그대로 유지되며, 별도의 스테이지 문은 기존 조건을 따른다.

`make test-ward`는 네 방향 돌진과 한 번에 128단위 이동, 웨이브 사이의 잠금, 해제 직후 이동, 지형 충돌 유지, 재입장 시 재잠금을 확인한다. CPU, ES, 스트리밍 ES에서 같은 위치의 막 표시 전후를 비교한다. [웨이브 경계 적용 후 입력 기록](../tests/replays/ward)은 비교용으로 보존한다. [직업·합성·추가 보스·속성탄 적용 기록](../tests/replays/balance)을 `make test`와 `make test-arm`에서 사용한다.
