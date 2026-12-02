# Windows Exe Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Python·Docker 별도 설치가 필요 없는 Windows x64 폴더형 ZIP을 만든다.
**Architecture:** 기존 GameServer와 웹 자산을 PyInstaller로 묶고 Tk 실행 창에서 수명과 브라우저를 관리한다.
**Tech Stack:** Python 3.12, 표준 tkinter/msvcrt, RiichiEnv 0.4.11, PyInstaller.
**Spec:** `docs/superpowers/specs/2026-12-02-windows-exe.md`

## Global Constraints

- 기존 엔진과 대국 기록 형식을 유지한다. 서버는 127.0.0.1 전용이다.
- 원본 데이터·모델 가중치·개인 정보는 포함하지 않는다.
- 현재 PC 실행과 깨끗한 Windows 검증을 구분한다.

## Review Focus

- 다른 프로그램이 8765를 사용하면 해당 프로그램을 열지 않고 별도 포트를 배정한다.
- 중복 실행이 기존 대국을 교체하지 않는다. 준비 중 중복 시작도 처리한다.
- 한글·공백 경로와 다른 작업 폴더에서 정적 자산과 패키지 메타데이터를 찾는다.
- 오류·브라우저 열기 실패를 화면에서 확인하고 수동 주소 접근이 가능하다.
- 종료·재시작과 프로세스 강제 종료 후에도 잠금이 풀리고 기존 주소를 오용하지 않는다.

## Task 1: 실행 수명과 UI

Files: `mapago_tools/launcher.py`, `tests/test_launcher.py`, `scripts/mapago_entry.py`.

- [x] 실제 서버와 파일 잠금으로 정상 기동·포트 충돌·중복 잠금·재시작 테스트를 먼저 작성하고 실패를 확인한다.
- [x] 잠금·서버 수명·주소 파일을 구현하고 Tk 실행 창과 브라우저 열기를 연결한다.
- [x] 테스트 및 전체 기존 회귀 검증을 실행한다.

## Task 2: 재현 가능한 배포와 검증

Files: `packaging/mapago.spec`, `scripts/build_windows.py`, `pyproject.toml`, `uv.lock`, README, Notion 0단계.

- [x] PyInstaller 공식 버전·자산 경로·라이선스 예외를 확인하고 빌드 그룹을 잠근다.
- [x] 웹 자산·네이티브 엔진·riichienv 메타데이터·런타임·고지를 수집해 ZIP과 SHA256을 생성한다.
- [x] ZIP을 한글·공백 경로에 해제해 실제 exe와 브라우저 대국·중복 실행·종료를 검증한다.
- [x] 독립 코드 검토 후 필요한 수정과 재검증을 수행한다.
- [x] 검증 범위와 남은 한계를 README·노션에 기록하고 커밋한다.
