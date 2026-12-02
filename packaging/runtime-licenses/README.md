# Python 네이티브 의존성 고지

빌드 런타임은 uv가 설치한 CPython 3.12.16 Windows x64,
python-build-standalone `BUILD=20261026`로 제한한다. 현재 바이너리에서
OpenSSL 3.5.9와 zlib 1.3.2를 확인했다. 런타임 변경 시 이 목록을 재검토한다.

`LICENSE.bzip2.txt`, `LICENSE.libffi.txt`, `LICENSE.liblzma.txt`,
`LICENSE.mpdecimal.txt`, `LICENSE.tcl.txt`, `LICENSE.zlib.txt`,
`LICENSE.zlib-ng.txt`는 해당 런타임 공급자의 고지를 그대로 보존한다.
zlib와 zlib-ng 고지를 함께 동봉해 공급자의 호환 빌드 고지를 유지한다.
Tcl/Tk의 실제 배포 파일에 포함된 고지도 PyInstaller가 함께 수집한다.

원본: <https://github.com/astral-sh/python-build-standalone/tree/fa506e0858ac9f2cc5b289c137b888a2aa24d1ee>

`LICENSE.openssl-3.5.9.txt`는 OpenSSL 해당 릴리스의 라이선스 원문이다.
원본: <https://github.com/openssl/openssl/blob/openssl-3.5.9/LICENSE.txt>

`WINDOWS-CRT-NOTICE.txt`는 CPython의 Microsoft 런타임 배포 고지다.
원본: <https://github.com/python/cpython/blob/v3.12.16/PC/crtlicense.txt>

별도로 설치 런타임의 Python LICENSE, RiichiEnv LICENSE·THIRD_PARTY_NOTICES,
PyInstaller의 부트로더 예외·런타임 훅 고지와 contrib 고지를 복사한다.
패키지 버전·런타임 버전·입력 소스 SHA256은 ZIP의 build-info.json에 기록한다.
