# Goal 05 검증 · 2026-12-20

[편집과 화면 비교](../../lighting.md) · [빌드 체크섬](artifacts.sha256)

## 기능과 회귀 검사

- [Godot 편집기](gui.log)에서 점광원을 새로 추가하고 위치와 반경, 환경 프리셋과 캐릭터 투영 플래그를 바꿨다. 저장 후 다시 열어 값을 검사했다. [레벨](levels.log)과 [파일 형식](format.log) 검사에서 반경 초과, 길이가 0인 방향, 잘못된 투영 플래그와 법선을 거부했다. DLV1과 DLV2에서도 등불 부두와 저장 복구 경로를 통과했다.
- [광량 격자](grid.log)의 월드 경계 512에서 두 구간으로 분리한 결과와 한 줄 전체 결과, 개별 점 계산을 비교했다. RGB565 입력을 바꾼 2,072,000개 표본에서 차이는 0이었다. 얇은 벽 뒤의 픽셀도 확인했다. PC32와 ARM926 해시는 모두 37f12581이다.
- [네이티브 검사](arm.log)에서 횃불을 38 월드 단위 옮겨 감쇠 격자 한 개만 재생성했다. 반경 안의 바닥 7,341픽셀이 변했고 두 원 밖은 변하지 않았다. 문 닫힘과 열림, 높이 36에서 그림자 소멸, 투영 끄기, 피격, 동적 광원 8개 중 4개와 1개 선택, 순간광 억제를 검사했다. PC와 ARM의 바닥 및 CPU 장면 해시가 일치했다.
- [ES](es.log)와 [CPU](cpu.log) 각각 75개 전장 × 카메라 5곳 × 품질 2개에서 컬링 전후 픽셀 차이 0개였다. [GLES 재생](play.log), [전투 이벤트 해시](audit.log), [ASan과 UBSan](san.log)에서 세 직업이 엔딩에 도달했다. [마법사 교차 재생](replay.log)은 새 저장 공간에서 PC와 ARM 모두 73,163틱을 통과했고 로그 전체와 최종 체크포인트가 일치했다.
- [클린 빌드](clean.log) 결과 SD 패키지 9개 항목이 모두 바이트 단위로 일치했다. 조명은 기존 levels.bin에 함께 들어간다.

## 재현 명령

```bash
cd ~/works/caanoo-projects/caanoo-diablo
make test-editor-levels test-levels test-light test-light-arm
python3 tests/light-format.py
make light-gallery
python3 tools/light-gallery.py
WICK_LIGHT_GRID=1 make test-visibility
make test test-rig-audit test-sanitize
bash tests/physics-replay.sh mage
bash tests/clean-build.sh

cd ~/works/caanoo
gcc -m32 -O2 tests/light-grid.c -o build/light-grid
./build/light-grid
source env.sh
"$CC" --sysroot="$SYSROOT" -std=gnu99 -mcpu=arm926ej-s -msoft-float -O2 tests/light-grid.c -o build/light-grid.arm
"${QEMU_ARM:-qemu-arm}" -cpu arm926 -L "$SYSROOT" build/light-grid.arm
```

## 비용과 제한

[최종 PC32 ES 측정](final.log)은 Mesa 22.3.6 llvmpipe에서 같은 카메라 경로를 순회했다. 동적 후보 8개와 정적 광원 1개, 적 8개를 배치했다. 15회 예열 후 모드마다 151프레임을 교대로 측정했다. 바닥부터 HUD와 픽셀 읽기까지 포함하며 기기 화면 전송과 입력 대기는 제외한다.

| 경로 | p50 ms | p95 ms | p99 ms | 50ms 초과 |
|---|---:|---:|---:|---:|
| 끔 | 12.554 | 15.308 | 20.427 | 0 |
| 정적 | 13.236 | 16.232 | 16.981 | 0 |
| 동적 포함 | 13.338 | 17.214 | 21.758 | 0 |

동적 포함과 끔의 p95 차이는 1.906ms다. [이전 시험](stats.log)에서는 같은 비교가 0.894ms였다. 최대 RSS 80,412KiB는 호스트의 소프트웨어 GL 드라이버도 포함한다. 조명 작업 공간은 격자, 색 표, 임시 메시, 법선 및 카탈로그 확장분을 합쳐 207,236바이트다. 전체 게임 RSS와 구분한다.

[CPU 부분 시험 3회](repeat.log)는 고정 카메라에서 바닥 캐시 복사, 조명, 접촉 그림자와 적 8개 메시의 면 색 계산까지 201번씩 실행했다. 각 묶음은 PC32 다음 ARM926 QEMU 순이다. 이 장면은 정적 발판 하나와 동적 횃불 두 개를 사용한다. ARM의 p95 차이는 각각 5.262, 4.998, 4.614ms로 초기 4ms 목표를 초과했다. 전체 렌더링을 포함한 PC ES 측정과 실행 환경과 범위가 다르다. 실제 카누의 프레임 시간, GPU와 RSS는 미측정이다.
