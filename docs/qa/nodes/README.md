# 두 경비병의 맹세 · 검증 기록

[실행과 편집 방법](../../node-classes.md) · [PC32 성능](pc.log) · [ARM926 대조](oaths.log) · [배포물 해시](artifacts.sha256)

## 동작

- Godot 4.4.1에서 [복제·이름 변경·저장·재열기](finaleditor.log)와 [그래픽 편집기 검사](screen2.log)를 진행했다. HP와 기본값 복구, 불리언, 고정소수점, 대상 ID를 확인했다. [기존 2D 검사](2d.log)도 통과했다.
- [오류 주입](fault.log)에서 import 변경은 재컴파일되었다. 잘못된 필드명·타입, 없는 문, 중복 ID, 손상된 표를 거부했다. Amber의 공격 이벤트에서 무한 반복을 일으키자 파일과 행을 보고하고 Azure는 계속 동작했다.
- [실제 GLES 입력 재생](finalrun.log)에서 Amber가 19틱에 HP 1, 29틱에 0이 될 때까지 Azure는 HP 3을 유지했다. Azure는 76틱에 열쇠를 줬다. PC32와 QEMU ARM926의 전투 기록과 76번 구역에 도착한 저장 파일이 같았다. 별도 [전체 캠페인 대조](replay.log)와 [세 직업 기록](audit.log), [한국어 엔딩](play.log)을 확인했다.
- [ASan과 UBSan](san.log), [캐시 변경 후 추가 검사](santest.log), [독립 빌드의 SD ZIP 11개 항목 비교](finalclean.log)를 통과했다. 별도로 링크한 임베디드 VM 오브젝트는 일반 최적화 빌드다.

## 메모리와 시간

PC32에서 501번씩 일괄 fixed를 호출했다. RSS 증분은 해당 배치 생성 전과 호출 후의 차이로 할당기 재사용과 공유 프로그램 비용의 영향을 받는다. 100개는 하나의 프로그램을 공유한 VM 부하 시험이다. 편집 전장의 마커 한도는 32개다.

| 인스턴스 | RSS 증가 | 배치 전체 p95 |
|---:|---:|---:|
| 1 | 108 KiB | 4 µs |
| 10 | 536 KiB | 33 µs |
| 100 | 5,488 KiB | 495 µs |

생성·해제 100회 후 살아 있는 인스턴스는 0개였다. [32MiB 가상 주소 공간 제한](memory.log)에서 PC32 CPU 렌더러가 다음 구역까지 진행했고 최대 RSS는 9,208KiB였다. 카누에서 Linux와 GPU가 차지하는 메모리와 실기 프레임 시간은 측정하지 못했다.

[이전 96KiB 캐시](old-cache.log)와 [새 128KiB 캐시](new-cache.log)를 같은 375개 시점으로 비교했다. 파생 모델 읽기는 945회에서 18회로 줄었고 캐시 최대 사용량은 11,313바이트에서 25,758바이트로 늘었다. 이는 애플리케이션의 읽기 요청 수다. 물리 SD 접근 횟수와 실기 속도는 확인하지 못했다. [PC32와 ARM의 전체 모델 순회](cachearm.log)에서 76개 모두 117,585바이트에 들어갔다. [전장 초반 110프레임](frames.log)이 변경 전과 바이트 단위로 일치했다. 컬링 전후 [CPU](cpu.log)와 [GLES](gles.log)의 일반·간소화 각각 75시점 픽셀 차이는 0이었다.

## 재현

프로젝트 루트에서 실행한다. ARM 검사에는 qemu-arm 또는 QEMU_ARM 환경 변수가 필요하다.

```bash
make pc package test-nodes test-nodes-arm test-lod-arm
make test-editor-levels test-levels test-rig-audit test-sanitize test
bash tests/physics-replay.sh replay
bash tests/clean-build.sh
(ulimit -v 32768 && /usr/bin/time -f 'peak_kib=%M' ./build/wick --oaths)
make lod-gallery
```
