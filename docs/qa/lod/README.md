# Wick Tide · 자동 LOD 검증

[제작 방법과 화면 비교](../../lod.md) · [게임 변환 보고서](conversion.json) · [정적 돌기둥 GLB](pillar.json)

## 원본 고정과 자동 선택

PC32에서 Mesa 22.3.6 llvmpipe, OpenGL ES-CM 1.1, 320×240으로 측정했다. 75개 전장에서 각각 다섯 시점을 잡고 위치와 시간을 고정해 그리는 순서를 번갈아 바꿨다. [375쌍의 측정 결과](visual.log)는 호스트에서 한 차례 측정한 값이다. 실기 GPU와 SD 카드의 속도는 확인하지 못했다.

| 항목 | 원본 고정 | 자동 |
|---|---:|---:|
| 그리기 제출 | 19,391 | 19,391 |
| 전체 삼각형 | 3,111,306 | 2,589,918 |
| 원거리 삼각형 | 982,558 | 521,177 |
| 렌더 시간 중앙값 | 10.746 ms | 9.562 ms |
| p95 | 15.546 ms | 15.138 ms |
| p99 | 26.405 ms | 21.315 ms |

전체 삼각형은 16.8%, 투영 크기 28px 이하인 뱅크 모델의 삼각형은 47.0% 감소했다. 자동 선택에 따라 달라진 픽셀은 한 화면에서 최대 942개였다. 기존 수동 간소화 모드와의 성능 비교는 별도로 측정해야 한다.

## 컬링과 안정성

- [CPU](cpu.log)와 [GLES](gles.log)에서 일반·간소화 각각 2,250시점의 컬링 전후 픽셀 차이는 0이었다. 일반 모드에서 원거리 삼각형은 6,675,770개에서 3,366,918개로 줄었다. 파생 면과 법선 캐시의 최대 사용량은 16,488바이트, 한도는 96KiB다. 전체 프로세스 메모리와 구분한다.
- [변환 검사](format.log)와 [GLB 재실행](glb2.log), [Godot 편집](gui.log), [레벨 검사](levels.log)를 통과했다. [PC32와 QEMU ARM926](arm.log)의 76개 파생 메시 해시는 동일하고 전환 경계 왕복 중 불필요한 교체는 없었다.
- [세 직업 전투 기록](audit.log), [엔딩](play.log), [메모리 오류 검사](san.log), [PC와 ARM 전사 재생](replay.log)을 확인했다. 전사는 양쪽 모두 67,671틱에 75보스를 통과했다.
- [깨끗한 디렉터리에서 재빌드](clean.log)한 SD 패키지의 10개 항목이 각각 일치했다. 추가 파일은 118,209바이트이고 배포 ZIP은 348,066바이트다. [파일 해시](artifacts.sha256)는 프로젝트 루트 기준이다.

## 재현

기본 개발 도구와 QEMU ARM, GLES 미리보기 환경, Pillow가 필요하다.

```bash
make pc package test-lod test-lod-arm
make test-editor-levels test-levels test-rig-audit test-sanitize test test-camera-grid
bash tests/physics-replay.sh replay
bash tests/clean-build.sh
make lod-gallery
python3 tools/lod-gallery.py
```
