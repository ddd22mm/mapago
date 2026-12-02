# Windows exe 시험 배포 검증

검증일: 2026-12-02. Windows 11 x64(10.0.26300), CPython 3.12.16,
python-build-standalone 20261026, PyInstaller 6.22.3 / hooks 2026.10,
RiichiEnv 0.4.11. 실제 실행 파일은 콘솔 없는 폴더형이다.

## 구현과 선택

기존 Python 서버·웹 UI·엔진을 묶고 표준 Tk 실행 창에서 서버 수명을 관리한다.
별도 웹뷰·인터넷 서버·계정 없이 현재 로컬 대국을 유지하는 구성을 선택했다.
추가 GUI 프레임워크를 설치하지 않고 Python 런타임과 Tk를 함께 배포한다.
실행 잠금은 OS가 프로세스 종료 시 해제하는 파일 잠금이며,
기존 실행 주소를 재사용할 때 무작위 인스턴스 헤더와 실제 응답을 확인한다.
포트 충돌은 별도 포트로 우회한다. API의 Host/Origin 검증은 유지한다.

## 확인한 항목

- 전체 테스트 78개 통과. 실행기 4개는 실제 서버·Windows 잠금을 사용해
  독점 잠금·해제, 정적 자산·규칙 API, 중복 시작, 종료·재시작,
  포트 충돌, 잘못된 주소 파일 처리를 확인한다.
- ZIP을 한글·공백이 있는 별도 폴더에 실제 해제했다.
  작업 폴더를 Windows 디렉터리로, PATH를 Windows System32만으로 설정하고
  PYTHONHOME·PYTHONPATH·VIRTUAL_ENV·TCL_LIBRARY·TK_LIBRARY 없이 exe를 시작했다.
- 8765 점유 상태에서 다른 포트로 기동했다. 두 번째 exe는 정상 종료했고
  첫 프로세스·인스턴스 주소는 유지됐다.
- Chrome 1366×768에서 실제 exe 서버의 시작·타패·AI 진행을 확인했다.
  페이지 오류는 없었다. 같은 frozen 서버에서 실제 엔진으로 한 국을 끝내고
  좌석 복기 응답·엔진 버전 메타데이터·상대 손패 은닉을 확인했다.
- 실행 창 닫기와 네이티브 종료 확인의 Yes를 통해 프로세스·주소 파일·서버 종료를 확인했다.
- 종료 확인의 No는 대국 서버를 유지했다. 정상 재시작과 프로세스 강제 종료 후
  남은 주소 파일을 정리하고 새 인스턴스로 다시 실행하는 흐름도 확인했다.
- PyInstaller 분석 경고는 Windows에서 사용하지 않는 POSIX 모듈과 제외한
  RiichiEnv 자체 visualizer였다. 마파고는 자체 웹 자산을 사용한다.
- 독립 검토에서 네이티브 고지 누락을 찾아 보완했다. Python·OpenSSL·압축 라이브러리·
  Tcl/Tk·Microsoft 런타임 고지와 RiichiEnv·빌드 런타임 훅 고지를 동봉한다.
  재검토에서 차단 문제는 없었다.

## 산출물과 재현

`artifacts/windows/마파고/`와 `artifacts/windows/mapago-windows-x64.zip`을 생성한다.
ZIP SHA256은 옆의 `.zip.sha256` 파일을 따른다. `build-info.json`은 런타임·도구 버전,
소스 커밋과 dirty 여부, 모든 앱/웹/패키징 입력·잠금 파일 SHA256을 기록한다.
원본 패보·체크포인트·연구 폴더·시드·개인 정보는 배포 파일로 수집하지 않는다.
ZIP과 바이너리는 Git ignore 대상이다.

빌드 명령은 README를 따른다. 런타임 버전과 네이티브 고지 파일이 검토된 값과
다르거나 필수 고지가 없으면 빌드를 중단한다. 공식 근거:
[PyInstaller 폴더형](https://pyinstaller.org/en/stable/operating-mode.html#bundling-to-one-folder),
[자산 경로](https://pyinstaller.org/en/stable/runtime-information.html),
[런타임 공급자](https://github.com/astral-sh/python-build-standalone/tree/fa506e0858ac9f2cc5b289c137b888a2aa24d1ee).

## 남은 범위

현재 PC에는 개발 도구가 설치되어 있다. PATH를 제한한 테스트는 깨끗한 PC 검증과 같지 않다.
Python·Docker가 없는 Windows PC, 코드 서명·다운로드 신뢰 경고,
Windows ARM·Linux 배포, 모든 특수 행동의 브라우저 QA는 검증하지 않았다.
0단계 문서의 미완성 표시는 유지한다.
