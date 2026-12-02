import tempfile
import unittest
from pathlib import Path

from mapago_tools.development import SourceWatch
from scripts.mapago_entry import DevelopmentFinder


class DevelopmentTests(unittest.TestCase):
    def test_change_detection_is_debounced_and_classifies_web_and_python(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'web').mkdir()
            (root / 'mapago_tools').mkdir()
            page = root / 'web' / 'app.js'
            code = root / 'mapago_tools' / 'example.py'
            page.write_text('old')
            code.write_text('value = 1')
            watcher = SourceWatch(root)
            self.assertIsNone(watcher.poll())
            page.write_text('new')
            self.assertIsNone(watcher.poll())
            self.assertEqual(watcher.poll(), 'web')
            self.assertIsNone(watcher.poll())
            code.write_text('value = 2')
            self.assertIsNone(watcher.poll())
            self.assertEqual(watcher.poll(), 'python')

    def test_source_import_reads_current_bytes_even_same_size_and_timestamp(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'mapago_tools').mkdir()
            file = root / 'mapago_tools' / 'fresh.py'
            file.write_text('value = 1')
            finder = DevelopmentFinder(root)
            spec = finder.find_spec('mapago_tools.fresh', [str(file.parent)])
            self.assertIn('value', spec.loader.get_code(spec.name).co_names)
            file.write_text('value = 2')
            namespace = {}
            exec(spec.loader.get_code(spec.name), namespace)
            self.assertEqual(namespace['value'], 2)
            self.assertIsNone(finder.find_spec('riichienv', None))
