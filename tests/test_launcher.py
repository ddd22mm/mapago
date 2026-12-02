import json
import socket
import tempfile
import unittest
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from mapago_tools.launcher import AlreadyRunning, InstanceLock, LocalRuntime, running_origin


class LauncherTests(unittest.TestCase):
    def test_lock_is_exclusive_and_released(self):
        with tempfile.TemporaryDirectory() as folder:
            first, second = InstanceLock(Path(folder)), InstanceLock(Path(folder))
            try:
                self.assertTrue(first.acquire())
                self.assertFalse(second.acquire())
                first.close()
                self.assertTrue(second.acquire())
            finally:
                first.close()
                second.close()

    def test_real_server_assets_duplicate_and_shutdown(self):
        with tempfile.TemporaryDirectory(prefix='마파고 실행 ') as folder:
            folder = Path(folder)
            runtime = LocalRuntime(folder, port=0)
            duplicate = LocalRuntime(folder, port=0)
            opener = build_opener(ProxyHandler({}))
            try:
                origin = runtime.start()
                self.assertEqual(running_origin(folder, timeout=0.2), origin)
                for asset in ('/', '/app.js', '/styles.css', '/api/rules'):
                    with opener.open(origin + asset, timeout=2) as response:
                        self.assertEqual(response.status, 200)
                        self.assertTrue(response.read())
                with self.assertRaises(AlreadyRunning):
                    duplicate.start()
                duplicate.close()
                self.assertEqual(running_origin(folder, timeout=0.2), origin)
                port = runtime.server.server_port
            finally:
                duplicate.close()
                runtime.close()
            self.assertFalse((folder / 'runtime.json').exists())
            with socket.socket() as connection:
                self.assertNotEqual(connection.connect_ex(('127.0.0.1', port)), 0)
            restarted = LocalRuntime(folder, port=0)
            try:
                self.assertTrue(restarted.start().startswith('http://127.0.0.1:'))
            finally:
                restarted.close()

    def test_busy_port_uses_another_port(self):
        with tempfile.TemporaryDirectory() as folder, socket.socket() as occupied:
            occupied.bind(('127.0.0.1', 0))
            occupied.listen()
            port = occupied.getsockname()[1]
            runtime = LocalRuntime(Path(folder), port=port)
            try:
                runtime.start()
                self.assertNotEqual(runtime.server.server_port, port)
            finally:
                runtime.close()

    def test_stale_or_external_address_is_not_reused(self):
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder) / 'runtime.json'
            for content in ('bad json', json.dumps({'origin': 'https://example.com'}),
                            json.dumps({'origin': 'http://127.0.0.1:1'})):
                state.write_text(content, encoding='utf-8')
                self.assertIsNone(running_origin(Path(folder), timeout=0.01))
