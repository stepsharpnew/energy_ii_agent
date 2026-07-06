import json
import tempfile
import unittest
from pathlib import Path

from estimate.pipeline import EstimatePipeline


ROOT = Path(__file__).resolve().parents[1]


class PipelineTest(unittest.TestCase):
    def test_pipeline_runs_on_reference_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "out"

            result = EstimatePipeline().run(ROOT, output_dir)

            self.assertTrue(result["final"].exists())
            self.assertTrue(result["report"].exists())
            self.assertTrue(result["patch_log"].exists())
            self.assertTrue((result["normalized"] / "positions.json").exists())
            self.assertTrue((result["normalized"] / "facts.json").exists())

            positions = json.loads((result["normalized"] / "positions.json").read_text(encoding="utf-8"))
            sheets = json.loads((result["normalized"] / "workbook_sheets.json").read_text(encoding="utf-8"))
            facts = json.loads((result["normalized"] / "facts.json").read_text(encoding="utf-8"))
            patches = json.loads(result["patch_log"].read_text(encoding="utf-8"))
            report = result["report"].read_text(encoding="utf-8")

            self.assertEqual(len(positions), 107)
            self.assertEqual(len(sheets), 17)
            self.assertTrue(any("СИП" in fact["name"] or "Провод" in fact["name"] for fact in facts))
            self.assertTrue(any("опор" in fact["name"].lower() or "стойка" in fact["name"].lower() for fact in facts))
            self.assertTrue(any("зазем" in fact["name"].lower() for fact in facts))
            self.assertEqual(
                patches,
                [
                    {
                        "target_sheet": "ГЕО с 01.25",
                        "target_cell": "I5",
                        "old_value": None,
                        "new_value": 143.0,
                        "reason": "Update geodesy LЭП route length from normalized VLI facts.",
                        "source_refs": ["sobx:A_SMETA", "sobx:KA_COMMERCIAL_OFFER"],
                    }
                ],
            )
            self.assertIn("Auto-applied decisions: 1", report)
            self.assertIn("Needs review: 1", report)


if __name__ == "__main__":
    unittest.main()

