"""Windows desktop launcher for the existing loopback game server."""

import json
import argparse
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

from mapago_tools.server import GameServer

if os.name == 'nt':
    import msvcrt
else:
    import fcntl


class AlreadyRunning(RuntimeError):
    pass


class InstanceLock:
    def __init__(self, directory):
        self.path = directory / 'launcher.lock'
        self.handle = None

    def acquire(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = self.path.open('a+b')
        if self.path.stat().st_size == 0:
            handle.write(b'0')
            handle.flush()
        handle.seek(0)
        try:
            if os.name == 'nt':
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self.handle = handle
        return True

    def close(self):
        if self.handle is not None:
            self.handle.close()  # Windows releases the byte lock on close or process exit.
            self.handle = None


def running_origin(directory, timeout=5):
    """Only reuse a live server whose random instance marker matches the state file."""
    deadline = time.monotonic() + timeout
    opener = build_opener(ProxyHandler({}))
    while True:
        try:
            state = json.loads((directory / 'runtime.json').read_text(encoding='utf-8'))
            origin = state['origin']
            if not re.fullmatch(r'http://127\.0\.0\.1:[0-9]{1,5}', origin):
                return None
            if not isinstance(state.get('instance'), str) or not re.fullmatch(r'[0-9a-f]{32}', state['instance']):
                return None
            with opener.open(origin + '/', timeout=1) as response:
                if (response.geturl() == origin + '/' and response.status == 200
                        and response.headers.get('X-Mapago-Instance') == state['instance']):
                    return origin
        except (OSError, ValueError, KeyError, TypeError, URLError):
            pass
        if time.monotonic() >= deadline:
            return None
        time.sleep(0.05)


class LocalRuntime:
    def __init__(self, directory, port=8765):
        self.directory = directory
        self.port = port
        self.lock = InstanceLock(directory)
        self.server = None
        self.thread = None

    def start(self):
        if not self.lock.acquire():
            raise AlreadyRunning('마파고가 이미 실행 중입니다.')
        try:
            (self.directory / 'runtime.json').unlink(missing_ok=True)
            try:
                self.server = GameServer(self.port)
            except OSError as exc:
                if getattr(exc, 'winerror', None) not in (10048, 10013) and exc.errno != 98:
                    raise
                self.server = GameServer(0)
            self.server.launcher_instance = secrets.token_hex(16)
            self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
            self.thread.start()
            state = {'origin': self.server.origin, 'instance': self.server.launcher_instance}
            temporary = self.directory / 'runtime.tmp'
            temporary.write_text(json.dumps(state), encoding='utf-8')
            temporary.replace(self.directory / 'runtime.json')
            if running_origin(self.directory) != self.server.origin:
                raise RuntimeError('대국 서버 준비를 확인하지 못했습니다.')
            return self.server.origin
        except Exception:
            self.close()
            raise

    def close(self):
        if self.server is not None:
            if self.thread is not None and self.thread.is_alive():
                self.server.shutdown()
                self.thread.join(timeout=5)
            self.server.server_close()
            self.server = None
        if self.lock.handle is not None:
            try:
                (self.directory / 'runtime.json').unlink(missing_ok=True)
            finally:
                self.lock.close()


def main():
    import tkinter as tk
    from tkinter import messagebox, ttk

    parser = argparse.ArgumentParser(description='마파고 실행기')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    root = tk.Tk()
    root.withdraw()
    directory = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local')) / 'Mapago'
    runtime = LocalRuntime(directory, port=args.port)
    source_root = getattr(sys, '_mapago_source_root', None)
    restart = False
    restart_port = None
    try:
        try:
            origin = runtime.start()
        except AlreadyRunning:
            origin = running_origin(directory)
            if not origin:
                messagebox.showerror('마파고', '다른 실행기가 준비 중이거나 종료 중입니다. 잠시 후 다시 실행해 주세요.', parent=root)
            elif not webbrowser.open(origin):
                messagebox.showinfo('마파고', f'실행 중인 대국 주소입니다.\n{origin}', parent=root)
            return
        root.title('마파고 실행 중')
        root.resizable(False, False)
        frame = ttk.Frame(root, padding=22)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='마파고', font=('Malgun Gothic', 16, 'bold')).pack(anchor='w')
        from mapago_tools.updates import RELEASES_URL, check_latest, current_version
        installed_version = current_version()
        version_text = tk.StringVar(value=f'현재 버전 {installed_version} · 최신 배포 확인 중')
        ttk.Label(frame, textvariable=version_text).pack(anchor='w', pady=(8, 4))
        release_url = RELEASES_URL
        results = queue.Queue()

        def open_github():
            try:
                if webbrowser.open(release_url):
                    return
            except OSError:
                pass
            messagebox.showinfo('마파고 업데이트', f'브라우저에서 다음 주소를 여세요.\n{release_url}', parent=root)

        def poll_update():
            nonlocal release_url
            try:
                result = results.get_nowait()
            except queue.Empty:
                root.after(100, poll_update)
                return
            release_url = result['url']
            latest = result['latest'] or '확인되지 않음'
            version_text.set(f'현재 버전 {installed_version} · 최신 배포 {latest}\n{result["message"]}')
            github_button.configure(text='업데이트 · GitHub 열기' if result['status'] == 'update' else 'GitHub 배포 페이지 열기')
            check_button.configure(state='normal')

        def check_updates():
            check_button.configure(state='disabled')
            version_text.set(f'현재 버전 {installed_version} · 최신 배포 확인 중')
            threading.Thread(target=lambda: results.put(check_latest(installed_version)), daemon=True).start()
            root.after(100, poll_update)

        github_button = ttk.Button(frame, text='GitHub 배포 페이지 열기', command=open_github)
        github_button.pack(fill='x', pady=3)
        check_button = ttk.Button(frame, text='버전 다시 확인', command=check_updates)
        check_button.pack(fill='x', pady=3)
        ttk.Label(frame, text='이 창이 열려 있는 동안 대국 서버가 실행됩니다.').pack(anchor='w', pady=(10, 6))
        address = ttk.Entry(frame, width=43)
        address.insert(0, origin)
        address.configure(state='readonly')
        address.pack(fill='x', pady=4)
        status = tk.StringVar(value='브라우저에서 대국을 시작하세요.')
        ttk.Label(frame, textvariable=status).pack(anchor='w', pady=6)
        if source_root:
            from mapago_tools.development import SourceWatch
            watcher = SourceWatch(source_root)
            runtime.server.development_revision = secrets.token_hex(16)
            ttk.Label(frame, text='개발 모드 · 소스 자동 반영\nPython 변경 시 대국이 초기화됩니다.').pack(anchor='w', pady=6)

            def watch_sources():
                nonlocal restart, restart_port
                try:
                    change = watcher.poll()
                    if change == 'python':
                        watcher.check_syntax()
                        restart, restart_port = True, runtime.server.server_port
                        root.destroy()
                        return
                    if change == 'web':
                        runtime.server.development_revision = secrets.token_hex(16)
                        status.set('웹 화면 수정 반영 · 브라우저를 새로고침합니다.')
                except (OSError, SyntaxError) as exc:
                    status.set(f'소스 수정 대기 · {type(exc).__name__}')
                root.after(750, watch_sources)

            root.after(750, watch_sources)

        def open_browser():
            try:
                if not webbrowser.open(origin):
                    status.set('브라우저 주소창에 위 주소를 입력해 주세요.')
            except OSError:
                status.set('브라우저 주소창에 위 주소를 입력해 주세요.')

        def stop():
            if messagebox.askyesno('마파고 종료', '서버를 종료할까요? 진행 중인 대국은 사라집니다.', parent=root):
                root.destroy()

        ttk.Button(frame, text='대국 화면 열기', command=open_browser).pack(fill='x', pady=4)
        ttk.Button(frame, text='마파고 종료', command=stop).pack(fill='x', pady=4)
        root.protocol('WM_DELETE_WINDOW', stop)
        root.deiconify()
        root.after(100, check_updates)
        if not args.no_browser:
            root.after(100, open_browser)
        root.mainloop()
    except Exception as exc:
        messagebox.showerror('마파고 실행 오류', f'실행하지 못했습니다.\n{type(exc).__name__}: {exc}', parent=root)
    finally:
        runtime.close()
        try:
            root.destroy()
        except tk.TclError:
            pass
    if restart:
        subprocess.Popen([sys.executable, '--no-browser', '--port', str(restart_port)],
                         env={**os.environ, 'PYINSTALLER_RESET_ENVIRONMENT': '1'},
                         creationflags=subprocess.CREATE_NO_WINDOW)


if __name__ == '__main__':
    main()
