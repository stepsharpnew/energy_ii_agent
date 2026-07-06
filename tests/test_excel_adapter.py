import unittest
from pathlib import Path

from estimate.adapters.excel import ExcelAdapter
from estimate.models import WorkbookPatch


ROOT = Path(__file__).resolve().parents[1]
WORKBOOK = ROOT / "ССР ПИР общ 5593 С609004-355745 Бережки Пономарёв 29.06.xlsx"


class ExcelAdapterTest(unittest.TestCase):
    def test_excel_inspects_all_reference_sheets(self) -> None:
        info = ExcelAdapter().inspect(WORKBOOK)

        self.assertEqual(len(info.sheets), 17)
        self.assertGreaterEqual(
            {sheet.name for sheet in info.sheets},
            {
                "ПИР с 11.23",
                "ГЕО с 01.25",
                "Сметы",
                "Конъюнктурный анализ",
                "ССР тек",
            },
        )

    def test_excel_applies_only_allowed_patch(self) -> None:
        import tempfile

        adapter = ExcelAdapter()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "final.xlsx"
            adapter.apply_patches(
                WORKBOOK,
                output,
                [
                    WorkbookPatch(
                        target_sheet="ГЕО с 01.25",
                        target_cell="I5",
                        old_value=None,
                        new_value=143,
                        reason="test patch",
                    )
                ],
            )

            self.assertTrue(output.exists())
            self.assertEqual(adapter.read_cell(output, "ГЕО с 01.25", "I5"), "143")

    def test_excel_rejects_forbidden_sheet(self) -> None:
        import tempfile

        adapter = ExcelAdapter()
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "final.xlsx"
            with self.assertRaisesRegex(ValueError, "forbidden sheet"):
                adapter.apply_patches(
                    WORKBOOK,
                    output,
                    [
                        WorkbookPatch(
                            target_sheet="ССР тек",
                            target_cell="B1",
                            old_value=None,
                            new_value="forbidden",
                            reason="test patch",
                        )
                    ],
                )


if __name__ == "__main__":
    unittest.main()

