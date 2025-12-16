from io import StringIO
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout

import yaml

from design_hub import cli
from design_hub.workflows.create_pack import create_pack


class ValidatePackCliTests(unittest.TestCase):
    def _run_cli(self, argv: list[str]) -> tuple[int, str]:
        buf = StringIO()
        with redirect_stdout(buf):
            code = cli.main(argv)
        return code, buf.getvalue()

    def test_validate_passes_on_fresh_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            pack_root = create_pack(
                output_dir=Path(tmpdir),
                pack_id="sample_pack",
                title="Sample Pack",
                author="Author",
                description="",
                genre="unknown",
            ).pack_path

            code, output = self._run_cli(["validate-pack", "--pack", str(pack_root)])
            self.assertEqual(0, code)
            self.assertIn("PASS", output)

    def test_validate_missing_pack_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            pack_root = Path(tmpdir) / "missing_pack"
            pack_root.mkdir()
            code, output = self._run_cli(["validate-pack", "--pack", str(pack_root)])
            self.assertEqual(1, code)
            self.assertIn("missing pack.yaml", output)

    def test_validate_invalid_yaml_module(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            pack_root = create_pack(
                output_dir=Path(tmpdir),
                pack_id="sample_pack",
                title="Sample Pack",
                author="Author",
                description="",
                genre="unknown",
            ).pack_path
            (pack_root / "rooms.yaml").write_text("rooms: [", encoding="utf-8")

            code, output = self._run_cli(["validate-pack", "--pack", str(pack_root)])
            self.assertEqual(1, code)
            self.assertIn("rooms.yaml", output)
            self.assertIn("invalid YAML", output)
            bullets = [line for line in output.splitlines() if line.startswith("- ")]
            self.assertEqual(1, len(bullets))

    def test_validate_missing_required_block_in_pack_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            pack_root = create_pack(
                output_dir=Path(tmpdir),
                pack_id="sample_pack",
                title="Sample Pack",
                author="Author",
                description="",
                genre="unknown",
            ).pack_path
            pack_data = yaml.safe_load((pack_root / "pack.yaml").read_text(encoding="utf-8"))
            pack_data.pop("intro", None)
            (pack_root / "pack.yaml").write_text(yaml.safe_dump(pack_data, sort_keys=False, indent=2), encoding="utf-8")

            code, output = self._run_cli(["validate-pack", "--pack", str(pack_root)])
            self.assertEqual(1, code)
            self.assertIn("intro", output)
            self.assertIn("missing required block", output)

    def test_validate_module_missing_required_top_level_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            pack_root = create_pack(
                output_dir=Path(tmpdir),
                pack_id="sample_pack",
                title="Sample Pack",
                author="Author",
                description="",
                genre="unknown",
            ).pack_path
            (pack_root / "rooms.yaml").write_text("{}", encoding="utf-8")

            code, output = self._run_cli(["validate-pack", "--pack", str(pack_root)])
            self.assertEqual(1, code)
            self.assertIn("rooms.yaml", output)
            self.assertIn("missing required top-level key", output)

    def test_validate_empty_module_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            pack_root = create_pack(
                output_dir=Path(tmpdir),
                pack_id="sample_pack",
                title="Sample Pack",
                author="Author",
                description="",
                genre="unknown",
            ).pack_path
            (pack_root / "objects.yaml").write_text("", encoding="utf-8")

            code, output = self._run_cli(["validate-pack", "--pack", str(pack_root)])
            self.assertEqual(1, code)
            self.assertIn("objects.yaml", output)
            self.assertIn("expected a mapping with top-level key 'objects'", output)


if __name__ == "__main__":
    unittest.main()
