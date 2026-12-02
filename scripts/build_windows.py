"""Build the Windows bundle and ZIP using locked build dependencies."""

import hashlib
import json
import platform
import shutil
import ssl
import struct
import subprocess
import sys
import tomllib
import zlib
from importlib.metadata import distribution, version
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def main():
    if (sys.platform != 'win32' or sys.version_info[:2] != (3, 12)
            or struct.calcsize('P') != 8 or platform.machine().lower() not in ('amd64', 'x86_64')):
        raise SystemExit('Build on Windows x64 with Python 3.12.')
    runtime_build = Path(sys.base_prefix) / 'BUILD'
    if (platform.python_version() != '3.12.16' or not runtime_build.is_file()
            or runtime_build.read_text().strip() != '20261026'):
        raise SystemExit('Use the reviewed uv Python 3.12.16 / python-build-standalone 20261026 runtime; review native notices before changing it.')
    native_notices = ROOT / 'packaging' / 'runtime-licenses'
    required = ('LICENSE.bzip2.txt', 'LICENSE.libffi.txt', 'LICENSE.liblzma.txt',
                'LICENSE.mpdecimal.txt', 'LICENSE.tcl.txt', 'LICENSE.zlib.txt',
                'LICENSE.zlib-ng.txt', 'LICENSE.openssl-3.5.9.txt', 'WINDOWS-CRT-NOTICE.txt')
    for filename in required:
        if not (native_notices / filename).is_file():
            raise SystemExit(f'Missing required native notice: {filename}')
    output = ROOT / 'artifacts' / 'windows'
    subprocess.run([
        sys.executable, '-m', 'PyInstaller', '--noconfirm',
        '--distpath', str(output), '--workpath', str(ROOT / '.research' / 'windows-build'),
        str(ROOT / 'packaging' / 'mapago.spec'),
    ], cwd=ROOT, check=True)
    bundle = output / '마파고'
    notices = bundle / 'licenses'
    notices.mkdir(exist_ok=True)
    shutil.copytree(native_notices, notices / 'python-native', dirs_exist_ok=True)
    for package in ('riichienv', 'pyinstaller', 'pyinstaller-hooks-contrib'):
        dist = distribution(package)
        for file in dist.files or []:
            if '.dist-info/licenses/' in file.as_posix():
                relative = file.as_posix().split('.dist-info/licenses/', 1)[1]
                target = notices / package / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(dist.locate_file(file), target)
    shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt', notices / 'PYTHON-LICENSE.txt')
    shutil.copyfile(ROOT / 'packaging' / 'WINDOWS-README.txt', bundle / '사용법.txt')
    sources = [ROOT / 'uv.lock', ROOT / 'pyproject.toml',
               ROOT / 'scripts' / 'build_windows.py', ROOT / 'scripts' / 'mapago_entry.py']
    for directory in ('mapago_tools', 'web', 'packaging'):
        sources.extend(path for path in (ROOT / directory).rglob('*')
                       if path.is_file() and '__pycache__' not in path.parts and path.suffix != '.pyc')
    metadata = {
        'app_version': tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['version'],
        'platform': 'windows-x64', 'python': platform.python_version(),
        'riichienv': version('riichienv'), 'pyinstaller': version('pyinstaller'),
        'source_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'source_dirty': bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT, text=True)),
        'python_build_standalone': runtime_build.read_text().strip(),
        'openssl': ssl.OPENSSL_VERSION, 'zlib': zlib.ZLIB_RUNTIME_VERSION,
        'source_sha256': {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                          for path in sorted(sources)},
    }
    (bundle / 'build-info.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    archive = Path(shutil.make_archive(str(output / 'mapago-windows-x64'), 'zip', output, bundle.name))
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(f'{checksum}  {archive.name}\n', encoding='ascii')
    # This PC's folder uses live source. Keep this absolute path out of the ZIP.
    (bundle / 'mapago-development.json').write_text(
        json.dumps({'source_root': str(ROOT)}, ensure_ascii=False) + '\n', encoding='utf-8')
    print(json.dumps({'zip': str(archive), 'bytes': archive.stat().st_size, 'sha256': checksum}, ensure_ascii=False))


if __name__ == '__main__':
    main()
