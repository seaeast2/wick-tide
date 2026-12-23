# Wick Tide 스켈레탈 애니메이션 사용법

![세 직업의 네이티브 재생 화면](vault-motion.gif)

## Godot에서 포즈 확인하기

![Player의 Inspector에서 포즈 설정](rig-editor.png)

```bash
cd ~/works/caanoo-projects/caanoo-diablo
make editor
```

1. `levels/stage_076.tscn`을 열고 **Player**를 선택한다. F로 초점을 맞추고 휠로 거리를 조절한다.
2. **Preview Class**에서 전사·마법사·궁수를 선택한다. **Preview Action**과 **Preview Percent**는 편집기 한 장면을 확인하는 용도다. **Clip Set**은 실행 시 사용하는 동작 모음이다. Auto는 현재 직업, Legacy는 이전 절차적 포즈를 쓴다.
3. 저장하고 **Project → Tools → Dumlet 3D → Play Current Level**을 실행한다. 이때만 Preview Class로 시작한다. 일반 캠페인은 선택한 직업을 유지한다. Clip Set 변경은 해당 전장의 실제 게임에도 반영된다. 미리보기 저장 파일은 `build/preview.sav`다.
4. 키프레임을 고치려면 `rigs/keeper.tscn`을 열고 **AnimationPlayer**에서 `warrior_walk` 또는 `warrior_attack`을 재생한다. Rig 아래 Model0은 전사, Model46은 마법사, Model47은 궁수다. 원하는 메시만 보이게 바꿔 확인한다. 장착 무기는 네이티브 실행 시 현재 장비에 따라 붙는다.
5. 저장 후 `make level-run STAGE=76` 또는 `make pc package`를 실행한다. `build/rig.bin`은 자동 재생성된다. `make test-motion`은 OpenGL ES에서 세 직업을 한 화면에 그려 이동 주기가 반복되는지 검사한다.

## 제작 규약

| 항목 | DSK1 규약 |
|---|---|
| 공간 | Y 위, 캐릭터 정면 +Z, 키 1단위. Q7 원본 모델에서 키 128을 기준으로 한다. 장면 아래 Skeleton3D와 그 아래 각 메시의 로컬 변환은 항등이어야 한다. |
| 본 | 1~32개, 단일 루트, 부모 우선 순서. 반사나 비균일 스케일은 미리 베이크한다. Hand, Shield, String 세 본이 무기, 방패, 활시위의 위치와 방향을 제공한다. |
| 모델 | Model 뒤에 정수 ID를 붙인다. `assets/tide.mesh`의 같은 번호 메시와 Q7 좌표가 일치해야 한다. 겹쳐진 정점의 가중치가 다르면 실패한다. 영향을 많이 주는 2개만 남기고 합계를 255로 맞춘다. 변환 로그에서 버려진 최대 비중을 확인한다. |
| 동작 | AnimationPlayer 하나에 `warrior`, `mage`, `archer` 접두사와 `idle`, `walk`, `attack`, `skill`, `hit`, `die`, `dash`를 밑줄로 잇는다. 예를 들어 `archer_skill`이다. 대기와 이동은 선형 반복, 나머지는 마지막 프레임에서 멈춘다. |
| 트랙 | Skeleton3D 본에 대한 위치와 회전만 허용한다. 수평 루트 이동은 기존 게임이 처리한다. 게임 틱당 한 프레임, 최대 240프레임이다. 위치는 Q10, 부호를 맞춘 단위 쿼터니언은 Q14다. 정지 트랙은 생략하거나 한 키로 저장한다. |

애니메이션 시간은 렌더된 프레임 수와 독립적이다. 우선순위는 사망, 회피, 피격, 기술, 공격, 이동, 대기 순이다. 기본 공격은 기존 판정이 즉시 발생하므로 처음 보이는 틱에 접촉 자세를 둔다. 공격과 기술 전환을 담당하는 타이머는 각각 6틱과 11틱이다. 실제 표시 시간은 같은 틱의 타이머 감소와 상태 중단에 따라 짧아질 수 있다. 원거리 적의 걷기 포즈는 10Hz로 갱신한다. 효과 표시와 공격 판정은 기존 20Hz를 따른다.

## GAssetVault 동작 교체

| 원본 | 적용 위치 |
|---|---|
| Synty Base Locomotion의 Idle Standing, Run F, Sprint F | 세 직업의 대기, 이동, 돌진. 전사와 마법사는 Masc, 궁수는 Femn을 사용한다. 적도 전사의 이동과 돌진을 공유한다. |
| Simple Fantasy의 Animations_Melee | 전사 기본 공격과 기술. 30Hz 원본에서 826~846, 858~891 프레임을 재배치했다. |
| Simple Fantasy의 Animations_Static | 마법사 기본 공격. 1084~1106 프레임에서 한 팔을 뻗는 동작을 사용한다. |

궁수 사격과 기술, 마법사 기술, 세 직업의 피격과 사망은 기존 키를 유지했다. 121본과 21본 원본에서 어깨, 손, 골반, 발 등의 위치를 읽고 팔꿈치와 무릎을 한 관절씩으로 단순화했다. 무기 끝은 손목 회전으로 보정한다. 아래 GIF 생성 옵션은 전투 중보다 캐릭터를 크게 그린다.

일반 빌드는 저장된 장면만 사용한다. 원본부터 다시 만들 때에는 MCP가 설치된 Python과 GAssetVault의 동기화된 인덱스가 필요하다. [입력 목록](../rigs/motion.json)은 에셋 ID와 변환된 GLB의 SHA-256을 기록한다. 원본과 작업 중간 파일은 배포 ZIP에서 제외된다.

```bash
cd ~/works/caanoo-projects/caanoo-diablo
export GASSET_VAULT_DATA_DIR="$PWD/build/motion/index"
mkdir -p "$GASSET_VAULT_DATA_DIR"
gasset-vault sync pull-index
PY="$HOME/works/GAssetVault/build/linux-venv/bin/python"
"$PY" tools/fetch_motion.py
~/works/caanoo/build/godot/Godot_v4.4.1-stable_linux.x86_64 --headless --path "$PWD" --script "$PWD/tools/retarget.gd"
```

[변환 도구](../tools/retarget.gd)는 기존 장면에서 12개 동작만 교체해 `build/motion/keeper.tscn`에 쓴다. 편집한 키를 유지하려면 결과를 검토한 후 필요한 클립만 옮긴다. 전체 적용과 검증은 아래와 같이 한다.

```bash
cp -p rigs/keeper.tscn "build/motion/backup-$(date +%s).tscn"
cp build/motion/keeper.tscn rigs/keeper.tscn
make test-motion test-layers test test-arm
# Pillow 설치 환경에서 미리보기 저장
MOTION_GIF="$PWD/build/motion/preview.gif" make test-motion
```

다른 FBX를 추가할 때에는 원본 뼈 이름을 `sample()`에서 연결하고 `bake()`에서 클립과 프레임을 지정한다. 현재 변환기는 두 팩의 좌표축과 단일 테이크를 전제로 한다. 다른 스켈레톤은 기준 자세와 축을 먼저 확인한다.

## 캐릭터 메시 정밀도와 LOD

![왼쪽은 이전 메시, 오른쪽은 Q7 정밀도로 다시 구운 메시](mesh-detail.png)

위는 세 직업을 확대해서 같은 자세로 그린 비교 화면이고 아래는 마지막 보스전이다. 왼쪽은 기존 버전, 오른쪽은 현재 버전이다.

[메시 변환기](../tools/bake.py)는 정규화한 정점을 격자에 반올림하고 같은 좌표를 합친다. 중복된 면과 정점이 겹친 삼각형은 제외한다. 플레이어와 보스에 쓰던 18칸과 14칸 격자를 128칸으로 바꾸어 Q7 좌표의 정밀도를 모두 사용한다. 일반 적 네 종류도 128칸으로 복원했다.

| 모델 | 원본 삼각형 | 이전 | 현재 기본 메시 |
|---|---:|---:|---:|
| 전사 | 1455 | 754 | 1453 |
| 마법사 | 1210 | 610 | 1183 |
| 궁수 | 1032 | 569 | 1024 |
| 일반 적 4종 합계 | 5524 | 1886 | 5498 |
| 보스 5종 합계 | 6516 | 2560 | 6490 |

Studio의 `runtime/iso/lod.py`는 별도로 격자 기반 후보와 인접 면의 평면 오차에 따라 모서리를 접은 후보를 비교한다. 관절 가중치와 경계 등을 고려하고 렌더링 검사에 통과한 후보만 선택한다. 전투 중 플레이어는 기본 메시를 유지한다. 보스는 최대 한 단계, 일반 적은 최대 두 단계까지 낮출 수 있다.

`tools/bake.py`에서 캐릭터 정점 구성을 바꾸면 Godot 편집기를 닫고 아래 절차를 수행한다. 기존 장면은 백업한다. 이 도구는 0~9, 46, 47번 모델의 가중치를 다시 계산하므로 손으로 수정한 가중치는 별도로 보존한다. 애니메이션과 소켓은 유지된다.

```bash
export STUDIO="$HOME/works/caanoo"
godot="$STUDIO/build/godot/Godot_v4.4.1-stable_linux.x86_64"
mkdir -p build
cp -p rigs/keeper.tscn "build/keeper-$(date +%s).tscn"
"$godot" --headless --path "$PWD" --script "$STUDIO/runtime/iso/scene.gd" -- meshes res://assets/tide.mesh
"$godot" --headless --path "$PWD" --script "$PWD/tools/refresh_skin.gd" && cp build/keeper.tscn rigs/keeper.tscn
make package test-motion test-layers
```
