import unittest
from pathlib import Path

from estimate.adapters.sobx import SobxAdapter


ROOT = Path(__file__).resolve().parents[1]
SOBX = ROOT / "5593 С609004-355745 Бережки Пономарёв (ФСНБ-2022) 22.06.sobx"


class SobxAdapterTest(unittest.TestCase):
    def test_sobx_loads_positions_and_reference_tables(self) -> None:
        data = SobxAdapter().load(SOBX)

        self.assertEqual(len(data.tables), 51)
        self.assertEqual(len(data.positions), 107)
        self.assertEqual(len(data.commercial_offers), 48)
        self.assertEqual(data.positions[0].tab, "33-04-016-06")
        self.assertEqual(data.positions[0].unit, "ШТ")
        self.assertIn("Развозка конструкций", data.positions[0].name)

    def test_sobx_hex_double_decoder(self) -> None:
        adapter = SobxAdapter()

        self.assertEqual(round(adapter.decode_value("$407F8970A3D70A3D"), 2), 504.59)
        self.assertEqual(round(adapter.decode_value("$40CF6B1C28F5C28F"), 2), 16086.22)
        self.assertEqual(adapter.decode_value("not-a-double"), "not-a-double")


if __name__ == "__main__":
    unittest.main()

