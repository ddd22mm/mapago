"""Existing reports must be rejected before starting an expensive benchmark."""

import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

from mapago_tools import compare_imitation_policies, compare_mjsoul, evaluate


class ComparisonOutputTests(unittest.TestCase):
    def test_existing_output_fails_before_evaluation(self):
        for module in (compare_mjsoul, compare_imitation_policies, evaluate):
            with self.subTest(module=module.__name__), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "report.json"
                output.write_text("keep", encoding="utf-8")
                stderr = io.StringIO()
                with patch("sys.argv", [module.__name__, "--output", str(output)]), \
                        patch.object(module, "evaluate", side_effect=AssertionError("Benchmark started")) as run, \
                        redirect_stderr(stderr):
                    with self.assertRaises(SystemExit) as failure:
                        module.main()
                self.assertNotEqual(failure.exception.code, 0)
                self.assertIn("Output already exists", stderr.getvalue())
                run.assert_not_called()
                self.assertEqual(output.read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
