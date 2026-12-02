# Windows exe 시험 배포 검증

## GitHub 배포 버전 확인 · 2026-12-02

현재 앱 버전은 pyproject.toml project.version을 읽는다. 배포 ZIP에 manifest를
포함하고 build-info.json에 app_version도 기록한다. GitHub latest Release의
vX.Y.Z/X.Y.Z 태그와 숫자로 비교한다. 낮으면 업데이트 필요, 같으면 최신,
높으면 앞선 개발 버전이다. 미배포와 네트워크 실패를 최신 상태로 표시하지 않는다.
대국과 무관한 백그라운드 스레드에서 조회하며 Tk 갱신은 메인 스레드 큐에서 수행한다.
버튼은 고정 저장소의 배포 페이지를 열고 실행 파일 다운로드·교체는 하지 않는다.

공개 GitHub API에서 저장소 조회 200·latest Release 404를 확인했다.
실제 v0.2.0 Release를 발행하지 않았으며, 새 버전 안내의 양성 경로는 통제한
릴리스 응답으로 검증했다. 실제 Tk 실행 창의 현재 0.1.0·최신 0.2.0·업데이트 필요
문구와 버튼 호출 주소 /releases/tag/v0.2.0을 확인했다. 실제 GitHub에 해당
미발행 태그가 존재하거나 다운로드 가능하다는 뜻은 아니다.

버전 비교·숫자 순서·앞선 개발 버전·잘못된 태그·draft/prerelease·404/403/오프라인·
고정 저장소 링크 테스트 5개 통과. 전체 85개 통과(47.242초).
독립 검토에서 차단 문제는 없었다. ZIP을 해제한 frozen exe의 별도 Python 경로 없는
기동·중복 실행·종료 취소·종료·재시작·강제 종료 복구도 재검증했다.
[GitHub 공식 Release API](https://docs.github.com/en/rest/releases/releases#get-the-latest-release)를 기준으로 구현했다.

## 이 PC의 개발 소스 자동 반영 · 2026-12-02

사용자 요청 범위는 이 PC 한정이다. 빌드 폴더의 exe에만 개발 설정을 두고,
앱 모듈과 웹 파일을 저장소에서 읽는다. 엔진·표준 라이브러리는 동봉 런타임을 쓴다.
ZIP 생성 후 설정을 기록하므로 배포 ZIP에는 절대 소스 경로나 개발 설정이 없다.

실제 frozen exe를 Python 경로 없이 기동한 상태에서 웹 HTML에 임시 속성을 넣어,
새로고침 조작 없이 브라우저 DOM에 나타나는 것을 확인했다. 웹 변경 뒤 대국 세션은 유지됐다.
Python 서버의 응답 헤더를 임시로 바꾼 뒤 재빌드 없이 해당 값이 실제 응답에 나타났고,
같은 포트로 자동 재시작·브라우저 자동 새로고침·기존 세션 초기화도 확인했다.
검증용 변경은 모두 원복했다. JS 페이지 오류는 없었다.
두 번 연속 같은 파일 상태를 확인한 뒤 적용해 저장 중간의 반복 반영을 줄인다.
문법 오류가 있으면 기존 서버를 유지하고 실행 창에 수정 대기를 표시한다.

변경 감지와 pyc 우회 테스트 2개 통과, 독립 검토에서 차단 문제 없음.
최종 전체 테스트 80개 통과(46.643초), JavaScript 구문·diff 검사 통과.
연속 재시작 중 종료되는 경우를 확인해 PyInstaller 재시작 환경을 명시적으로 초기화했다.
보완 후 실제 exe에서 Python 변경 3회와 원복의 연속 재시작을 확인했다.
[공식 재시작 안내](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html#using-sys-executable-to-spawn-subprocesses-that-outlive-the-application-process-implementing-application-restart)를 따랐다.
원격 배포 업데이트·새 의존성 자동 동봉·exe 진입 코드의 자동 교체는 범위 밖이다.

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
