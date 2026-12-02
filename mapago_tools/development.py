"""Local source watching for the explicitly configured development executable."""

import hashlib


class SourceWatch:
    def __init__(self, root):
        self.root = root
        self.current = self.snapshot()
        self.pending = None

    def snapshot(self):
        files = sorted((self.root / 'mapago_tools').rglob('*.py'))
        files += sorted(path for path in (self.root / 'web').rglob('*') if path.is_file())
        return {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in files}

    def poll(self):
        snapshot = self.snapshot()
        if snapshot == self.current:
            self.pending = None
            return None
        if snapshot != self.pending:
            self.pending = snapshot
            return None
        changed = {path for path in snapshot.keys() | self.current.keys()
                   if snapshot.get(path) != self.current.get(path)}
        self.current = snapshot
        self.pending = None
        return 'python' if any(path.suffix == '.py' for path in changed) else 'web'

    def check_syntax(self):
        for path in (self.root / 'mapago_tools').rglob('*.py'):
            compile(path.read_bytes(), str(path), 'exec')
