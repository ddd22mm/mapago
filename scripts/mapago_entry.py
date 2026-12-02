"""Use bundled code by default; workspace builds explicitly opt into local sources."""

import json
import sys
from importlib.machinery import SourceFileLoader
from importlib.util import spec_from_file_location
from pathlib import Path


class DevelopmentLoader(SourceFileLoader):
    def get_code(self, fullname):
        # Ignore timestamp-based pyc caches during rapid edits of equal length.
        return compile(self.get_data(self.path), self.path, 'exec')


class DevelopmentFinder:
    def __init__(self, root):
        self.root = root

    def find_spec(self, fullname, path, target=None):
        if fullname != 'mapago_tools' and not fullname.startswith('mapago_tools.'):
            return None
        file = self.root.joinpath(*fullname.split('.'))
        file = file / '__init__.py' if file.is_dir() else file.with_suffix('.py')
        if not file.is_file():
            raise ModuleNotFoundError(f'개발 소스에서 모듈을 찾지 못했습니다: {fullname}')
        return spec_from_file_location(fullname, file, loader=DevelopmentLoader(fullname, str(file)))


def configure_development():
    if not getattr(sys, 'frozen', False):
        return
    config = Path(sys.executable).parent / 'mapago-development.json'
    if config.is_file():
        root = Path(json.loads(config.read_text(encoding='utf-8'))['source_root']).resolve()
        if not all((root / path).is_file() for path in ('mapago_tools/__init__.py', 'web/index.html', 'pyproject.toml')):
            raise RuntimeError('개발 소스 폴더가 없습니다. 설정 파일을 제거하면 내장 버전으로 실행합니다.')
        sys._mapago_source_root = root
        sys.meta_path.insert(0, DevelopmentFinder(root))

if __name__ == '__main__':
    configure_development()
    from mapago_tools.launcher import main
    main()
