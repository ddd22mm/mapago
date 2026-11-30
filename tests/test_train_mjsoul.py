"""Training integrity checks with synthetic games; these do not measure strength."""

import io
import json
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path

from mapago_tools.bots import LegalBot
from mapago_tools.match import MatchEngine, make_config

RESEARCH_AVAILABLE = all(find_spec(name) is not None for name in ("numpy", "zstandard"))
if RESEARCH_AVAILABLE:
    import zstandard
    from mapago_tools.train_mjsoul import train


@unittest.skipUnless(RESEARCH_AVAILABLE, "Install the research dependency group for training tests")
class TrainingValidationTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))

    @classmethod
    def setUpClass(cls):
        engine = MatchEngine(make_config(mode="kyoku", names=["first-legal"] * 4))
        bots = [LegalBot("first-legal", seat) for seat in range(4)]
        while not engine.env.done():
            engine.capture(0)
            engine.apply(engine.choose(bots))
        cls.game = zstandard.ZstdCompressor().compress(
            "\n".join(json.dumps(event) for event in engine.env.mjai_log).encode("utf-8"))

    def write_shards(self, root, empty_year=None):
        for year in range(2019, 2027):
            for rank in ("jade", "throne"):
                with tarfile.open(root / f"majsoul-{rank}-{year}.tar", "w") as archive:
                    if year != empty_year:
                        member = tarfile.TarInfo("synthetic.mjai.json.zst")
                        member.size = len(self.game)
                        archive.addfile(member, io.BytesIO(self.game))

    def test_synthetic_training_produces_loadable_model_and_report(self):
        from mapago_tools.mjsoul_model import ImitationBot

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.write_shards(root)
            model, report = root / "model.json", root / "report.json"
            result = train(root, per_shard=1, epochs=1, model_path=model, report_path=report)
            self.assertGreater(result["training_epochs"][0]["discard_decisions"], 0)
            self.assertGreater(result["heldout_2026"]["discard_decisions"], 0)
            self.assertEqual(json.loads(report.read_text(encoding="utf-8")), result)
            self.assertEqual(ImitationBot(model).name, "mjsoul-imitation-v1")

    def test_empty_validation_or_heldout_split_prevents_saving_outputs(self):
        for year in (2025, 2026):
            with self.subTest(year=year), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                self.write_shards(root, empty_year=year)
                model, report = root / "model.json", root / "report.json"
                with self.assertRaisesRegex(ValueError, "discard decisions"):
                    train(root, per_shard=1, epochs=1, model_path=model, report_path=report)
                self.assertFalse(model.exists())
                self.assertFalse(report.exists())

    def test_model_and_report_cannot_share_a_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "output.json"
            with self.assertRaisesRegex(ValueError, "paths must be different"):
                train(root / "missing-data", model_path=output, report_path=output)
            self.assertFalse(output.exists())

    def test_existing_outputs_fail_before_reading_dataset(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for existing in ("model", "report"):
                with self.subTest(existing=existing):
                    model = root / f"{existing}-model.json"
                    report = root / f"{existing}-report.json"
                    protected = model if existing == "model" else report
                    protected.write_text("keep", encoding="utf-8")
                    with self.assertRaises(FileExistsError):
                        train(root / "missing-data", model_path=model, report_path=report)
                    self.assertEqual(protected.read_text(encoding="utf-8"), "keep")
                    self.assertFalse((report if existing == "model" else model).exists())

    def test_invalid_training_sizes_fail_before_reading_dataset(self):
        for options in ({"epochs": 0}, {"per_shard": 0}, {"epochs": -1}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                train(Path("missing-data"), **options)

    def test_empty_or_unreplayable_data_never_creates_model_or_report(self):
        for invalid_game in (False, True):
            with self.subTest(invalid_game=invalid_game), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                for year in range(2019, 2027):
                    for rank in ("jade", "throne"):
                        with tarfile.open(root / f"majsoul-{rank}-{year}.tar", "w") as archive:
                            if invalid_game:
                                compressed = zstandard.ZstdCompressor().compress(b"invalid MJAI\n")
                                member = tarfile.TarInfo("synthetic.mjai.json.zst")
                                member.size = len(compressed)
                                archive.addfile(member, io.BytesIO(compressed))
                model, report = root / "model.json", root / "report.json"
                with self.assertRaisesRegex(ValueError, "discard decisions"):
                    train(root, per_shard=1, epochs=1, model_path=model, report_path=report)
                self.assertFalse(model.exists())
                self.assertFalse(report.exists())


if __name__ == "__main__":
    unittest.main()
