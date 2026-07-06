from __future__ import annotations

import copy
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

from estimate.models import WorkbookPatch, WorkbookSheet


MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
ET.register_namespace("", MAIN_NS)
ET.register_namespace("r", REL_NS)


@dataclass(frozen=True)
class WorkbookInfo:
    path: Path
    sheets: list[WorkbookSheet]


class ExcelAdapter:
    allowed_sheets = {
        "ПИР с 11.23",
        "ГЕО с 01.25",
        "Сметы",
        "Конъюнктурный анализ",
    }

    def inspect(self, path: Path) -> WorkbookInfo:
        with zipfile.ZipFile(path) as workbook:
            sheets = self._read_sheets(workbook)
        return WorkbookInfo(path=path, sheets=sheets)

    def read_cell(self, path: Path, sheet_name: str, cell_ref: str) -> Any:
        with zipfile.ZipFile(path) as workbook:
            sheets = {sheet.name: sheet for sheet in self._read_sheets(workbook)}
            sheet = sheets[sheet_name]
            shared_strings = self._read_shared_strings(workbook)
            root = ET.fromstring(workbook.read(sheet.path))
            cell = root.find(f".//{{{MAIN_NS}}}c[@r='{cell_ref}']")
            if cell is None:
                return None
            return self._cell_value(cell, shared_strings)

    def apply_patches(self, source: Path, destination: Path, patches: list[WorkbookPatch]) -> None:
        for patch in patches:
            if patch.target_sheet not in self.allowed_sheets:
                raise ValueError(f"Patch targets forbidden sheet: {patch.target_sheet}")
            if not self._valid_cell_ref(patch.target_cell):
                raise ValueError(f"Invalid Excel cell reference: {patch.target_cell}")

        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        if not patches:
            return

        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            with zipfile.ZipFile(destination) as workbook:
                workbook.extractall(temp_path)

            with zipfile.ZipFile(source) as workbook:
                sheets = {sheet.name: sheet for sheet in self._read_sheets(workbook)}

            patches_by_sheet: dict[str, list[WorkbookPatch]] = {}
            for patch in patches:
                patches_by_sheet.setdefault(patch.target_sheet, []).append(patch)

            for sheet_name, sheet_patches in patches_by_sheet.items():
                sheet = sheets[sheet_name]
                xml_path = temp_path / sheet.path
                root = ET.parse(xml_path)
                worksheet = root.getroot()
                for patch in sheet_patches:
                    self._set_cell(worksheet, patch.target_cell, patch.new_value)
                root.write(xml_path, encoding="utf-8", xml_declaration=True)

            self._zip_dir(temp_path, destination)

    def _read_sheets(self, workbook: zipfile.ZipFile) -> list[WorkbookSheet]:
        workbook_xml = ET.fromstring(workbook.read("xl/workbook.xml"))
        rels_xml = ET.fromstring(workbook.read("xl/_rels/workbook.xml.rels"))
        rels = {item.attrib["Id"]: item.attrib["Target"] for item in rels_xml}
        result: list[WorkbookSheet] = []

        for sheet in workbook_xml.find(f"{{{MAIN_NS}}}sheets") or []:
            name = sheet.attrib["name"]
            rel_id = sheet.attrib[f"{{{REL_NS}}}id"]
            target = rels[rel_id]
            path = f"xl/{target}" if not target.startswith("xl/") else target
            dimension = None
            try:
                worksheet = ET.fromstring(workbook.read(path))
                dimension_node = worksheet.find(f"{{{MAIN_NS}}}dimension")
                dimension = dimension_node.attrib.get("ref") if dimension_node is not None else None
            except KeyError:
                dimension = None
            result.append(WorkbookSheet(name=name, relationship_id=rel_id, path=path, dimension=dimension))
        return result

    def _read_shared_strings(self, workbook: zipfile.ZipFile) -> list[str]:
        try:
            root = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
        except KeyError:
            return []
        strings: list[str] = []
        for item in root.findall(f"{{{MAIN_NS}}}si"):
            strings.append("".join(text.text or "" for text in item.findall(f".//{{{MAIN_NS}}}t")))
        return strings

    def _cell_value(self, cell: ET.Element, shared_strings: list[str]) -> Any:
        formula = cell.find(f"{{{MAIN_NS}}}f")
        if formula is not None:
            return f"={formula.text or ''}"
        value = cell.find(f"{{{MAIN_NS}}}v")
        if value is None:
            return None
        if cell.attrib.get("t") == "s":
            return shared_strings[int(value.text or 0)]
        return value.text

    def _set_cell(self, worksheet: ET.Element, cell_ref: str, value: Any) -> None:
        sheet_data = worksheet.find(f"{{{MAIN_NS}}}sheetData")
        if sheet_data is None:
            sheet_data = ET.SubElement(worksheet, f"{{{MAIN_NS}}}sheetData")

        row_number = int(re.search(r"\d+", cell_ref).group(0))  # type: ignore[union-attr]
        row = sheet_data.find(f"{{{MAIN_NS}}}row[@r='{row_number}']")
        if row is None:
            row = ET.SubElement(sheet_data, f"{{{MAIN_NS}}}row", {"r": str(row_number)})

        cell = row.find(f"{{{MAIN_NS}}}c[@r='{cell_ref}']")
        if cell is None:
            cell = ET.SubElement(row, f"{{{MAIN_NS}}}c", {"r": cell_ref})

        for child in list(cell):
            if child.tag in {f"{{{MAIN_NS}}}v", f"{{{MAIN_NS}}}f", f"{{{MAIN_NS}}}is"}:
                cell.remove(child)

        if isinstance(value, (int, float)) and not isinstance(value, bool):
            cell.attrib.pop("t", None)
            node = ET.SubElement(cell, f"{{{MAIN_NS}}}v")
            node.text = str(value)
        else:
            cell.attrib["t"] = "inlineStr"
            inline = ET.SubElement(cell, f"{{{MAIN_NS}}}is")
            text = ET.SubElement(inline, f"{{{MAIN_NS}}}t")
            text.text = "" if value is None else str(value)

    @staticmethod
    def _valid_cell_ref(cell_ref: str) -> bool:
        return bool(re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,6}", cell_ref))

    @staticmethod
    def _zip_dir(source_dir: Path, destination: Path) -> None:
        tmp_zip = destination.with_suffix(destination.suffix + ".tmp")
        with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(source_dir.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(source_dir).as_posix())
        tmp_zip.replace(destination)

