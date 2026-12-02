# Windows x64 one-folder bundle. Build through scripts/build_windows.py.
from pathlib import Path
from PyInstaller.utils.hooks import copy_metadata

root = Path(SPECPATH).parent
a = Analysis(
    [str(root / 'scripts' / 'mapago_entry.py')],
    pathex=[str(root)],
    datas=[(str(root / 'web'), 'web'), (str(root / 'pyproject.toml'), '.')] + copy_metadata('riichienv'),
    hiddenimports=[],
    excludes=['numpy', 'mahjong', 'zstandard', 'riichienv.visualizer'],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True, name='마파고',
    console=False, debug=False, strip=False, upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='마파고')
