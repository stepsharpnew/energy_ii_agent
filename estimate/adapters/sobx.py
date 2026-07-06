from __future__ import annotations

import json
import math
import struct
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from estimate.models import EstimatePosition


@dataclass(frozen=True)
class SobxData:
    path: Path
    tables: dict[str, list[dict[str, Any]]]
    positions: list[EstimatePosition]
    commercial_offers: list[dict[str, Any]]


class SobxAdapter:
    """Read-only adapter for Smeta.ru .sobx archives."""

    encoding = "cp1251"

    def load(self, path: Path) -> SobxData:
        if not zipfile.is_zipfile(path):
            raise ValueError(f"SOBX file is not a ZIP archive: {path}")

        tables: dict[str, list[dict[str, Any]]] = {}
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                if name.lower().endswith(".json"):
                    tables[name] = self._read_table(archive, name)

        positions = self._build_positions(tables)
        commercial_offers = self._build_commercial_offers(tables)
        return SobxData(
            path=path,
            tables=tables,
            positions=positions,
            commercial_offers=commercial_offers,
        )

    def _read_table(self, archive: zipfile.ZipFile, name: str) -> list[dict[str, Any]]:
        payload = archive.read(name).decode(self.encoding)
        raw = json.JSONDecoder(strict=False).decode(payload)
        fields = [field["Name"] for field in raw.get("Fields", [])]
        rows = raw.get("Data", [])
        return [dict(zip(fields, [self.decode_value(value) for value in row])) for row in rows]

    @staticmethod
    def decode_value(value: Any) -> Any:
        if isinstance(value, str) and len(value) == 17 and value.startswith("$"):
            try:
                decoded = struct.unpack(">d", bytes.fromhex(value[1:]))[0]
            except (ValueError, struct.error):
                return value
            if math.isfinite(decoded):
                return decoded
        return value

    def _build_positions(self, tables: dict[str, list[dict[str, Any]]]) -> list[EstimatePosition]:
        smeta_name = self._find_one(tables, "A_SMETA_")
        if not smeta_name:
            return []

        names = {row.get("ID"): row.get("NAME", "") for row in tables.get("B_NNAME.json", [])}
        units = {row.get("ID"): row.get("NAME", "") for row in tables.get("B_EDIZM.json", [])}
        positions: list[EstimatePosition] = []

        for row in tables[smeta_name]:
            position_id = row.get("ID")
            if position_id is None:
                continue
            positions.append(
                EstimatePosition(
                    id=int(position_id),
                    tab=str(row.get("TAB") or ""),
                    name=str(names.get(row.get("NAME_ID")) or ""),
                    unit=str(units.get(row.get("ID_EDIZM")) or ""),
                    quantity=self._float_or_zero(row.get("KOLL")),
                    smeta_type=self._int_or_none(row.get("SMETATYPE")),
                )
            )
        return positions

    def _build_commercial_offers(self, tables: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
        offer_name = self._find_one(tables, "KA_COMMERCIAL_OFFER_")
        if not offer_name:
            return []

        names = {row.get("ID"): row.get("NAME", "") for row in tables.get("B_NNAME.json", [])}
        units = {row.get("ID"): row.get("NAME", "") for row in tables.get("B_EDIZM.json", [])}
        offers: list[dict[str, Any]] = []
        for row in tables[offer_name]:
            offers.append(
                {
                    **row,
                    "name": names.get(row.get("KA_NAME_ID"), ""),
                    "unit": units.get(row.get("KA_ID_EDIZM"), ""),
                    "price_with_nds": row.get("KA_CURR_CENA"),
                    "transport_price": row.get("KA_PEREVOZ_CENA"),
                    "nds": row.get("KA_NDS_VALUE"),
                }
            )
        return offers

    @staticmethod
    def _find_one(tables: dict[str, list[dict[str, Any]]], prefix: str) -> str | None:
        matches = sorted(name for name in tables if name.startswith(prefix))
        return matches[0] if matches else None

    @staticmethod
    def _float_or_zero(value: Any) -> float:
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _int_or_none(value: Any) -> int | None:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None
