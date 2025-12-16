from pathlib import Path
import tempfile
import unittest

import yaml

from design_hub.workflows.create_pack import CreatePackResult, create_pack


class CreatePackWorkflowTests(unittest.TestCase):
    def test_create_pack_produces_valid_empty_pack(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir)
            result = create_pack(
                output_dir=output_dir,
                pack_id="sample_pack",
                title="Sample Pack",
                author="Test Author",
                description="   ",
                genre=None,
            )

            self.assertIsInstance(result, CreatePackResult)
            self.assertEqual((output_dir / "sample_pack").resolve(), result.pack_path)

            expected_files = ["pack.yaml", "rooms.yaml", "objects.yaml", "interactions.yaml", "responses.yaml"]
            for filename in expected_files:
                self.assertTrue(((output_dir / "sample_pack") / filename).exists())

            pack_data = yaml.safe_load((output_dir / "sample_pack" / "pack.yaml").read_text(encoding="utf-8"))
            self.assertEqual("draft", pack_data["identity"]["release_status"])
            self.assertEqual("sample_pack", pack_data["identity"]["pack_id"])
            self.assertEqual("Sample Pack", pack_data["identity"]["title"])
            self.assertEqual("Test Author", pack_data["identity"]["author"])
            self.assertEqual("", pack_data["start"]["starting_room"])
            self.assertEqual(0, pack_data["start"]["starting_score"])
            self.assertEqual(0, pack_data["start"]["max_score"])
            self.assertEqual("unknown", pack_data["meta"]["genre"])
            self.assertEqual("Sample Pack", pack_data["intro"]["title_text"])
            self.assertEqual("", pack_data["identity"]["description"])
            self.assertIn('version: "0.1.0"', (output_dir / "sample_pack" / "pack.yaml").read_text(encoding="utf-8"))

            module_map = pack_data["modules"]
            self.assertEqual("rooms.yaml", module_map["rooms"])
            self.assertEqual("objects.yaml", module_map["objects"])
            self.assertEqual("interactions.yaml", module_map["interactions"])
            self.assertEqual("responses.yaml", module_map["responses"])

            rooms_data = yaml.safe_load((output_dir / "sample_pack" / "rooms.yaml").read_text(encoding="utf-8"))
            self.assertEqual([], rooms_data["rooms"])

            objects_data = yaml.safe_load((output_dir / "sample_pack" / "objects.yaml").read_text(encoding="utf-8"))
            self.assertEqual([], objects_data["objects"])

            interactions_data = yaml.safe_load((output_dir / "sample_pack" / "interactions.yaml").read_text(encoding="utf-8"))
            self.assertEqual([], interactions_data["interactions"])

            responses_data = yaml.safe_load((output_dir / "sample_pack" / "responses.yaml").read_text(encoding="utf-8"))
            self.assertEqual({}, responses_data["responses"])

            created_names = [p.name for p in result.created_files]
            self.assertCountEqual(expected_files, created_names)


if __name__ == "__main__":
    unittest.main()
