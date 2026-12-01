# Windows Launcher Implementation Plan

**Goal:** 더블클릭으로 Docker 준비부터 대국 화면 열기까지 처리한다.
**Architecture:** CMD 진입점 세 개와 공통 PowerShell 스크립트. 기존 Compose 재사용.
**Tech Stack:** Windows PowerShell 5.1, Docker Desktop, Docker Compose.
**Spec:** ../specs/2026-12-01-windows-launcher-design.md

## Constraints and review focus

- 새 의존성 없음. 사용자 승인에 따라 현재 작업 폴더에서 구현한다.
- 시작 중복 호출, 포트 충돌, 한글/공백 경로, Docker 중지, 업데이트 실패를 확인한다.
- 가벼운 실행 스크립트이므로 별도 단위 테스트 대신 구문 검사와 실제 실행으로 검증한다.
- 종료는 mapago만 대상으로 하며 Docker Desktop은 종료하지 않는다.

## Tasks

- [x] CMD 진입점과 scripts/mapago.ps1 구현. 준비 대기/오류 안내/중복 실행/포트 설정 처리.
- [x] 구문 검사, 실제 Docker 자동 시작·서버 접속·중복 실행·종료·재시작 확인.
- [x] 기존 Python 테스트 실행. README와 기존 Notion 0단계 문서 갱신.

## Execution record

- 사용자 설계 및 구현 승인 완료. 추가 승인 없이 직접 실행한다.
- 작업 트리 시작 시 변경 없음. 커밋·푸시는 이번 요청에 포함되지 않아 수행하지 않는다.
- 검증: Windows Docker 29.9.2 / Compose v5.6.1. 꺼진 엔진 자동 시작,
  HTTP 200(8765/8766), 중복 시작 시 ID/StartedAt 유지, 종료/재시작,
  업데이트 빌드, 8767 충돌·잘못된 포트 오류 안내 확인.
- 다른 작업 폴더에서 한글/공백 junction 경유 CMD 실행 및 브라우저 열기 호출 성공.
  새 물리 경로의 독립 설치나 브라우저 수동 조작 완료를 뜻하지 않는다.
- Windows PowerShell의 네이티브 stderr가 엔진 점검을 중단하는 문제는
  Test-Engine 안에서만 ErrorActionPreference를 Continue로 설정해 수정했다.
- 한글 폴더명에서도 Compose가 동작하도록 프로젝트 이름을 mapago로 고정했다.
- 읽기 전용 독립 검토: 차단할 구현 오류 없음. 이후 프로젝트명 고정과 잠금 단순화 직접 검토.
- 전체 테스트: 53개 통과(190.852초). 구문 검사와 git diff --check 통과.
- Notion 0단계 및 루트 상태 갱신 완료. Linux/새 PC/이미지 없는 최초 빌드/
  실제 브라우저 한 국 조작은 미검증으로 기록했다.
- 후속 사용자 지시: 일반 사용자용 Windows 배포는 Docker/Python 별도 설치 없는
  exe + 필요 파일의 폴더형 ZIP을 우선 추진한다. Notion 0단계에 미완성 계획으로 저장.
  패키징 도구 선정, RiichiEnv 동봉 실험, 배포물 제작은 아직 수행하지 않는다.
- 후속 사용자 지시로 이번 실행기 변경의 커밋과 origin/main 푸시를 승인받았다.
