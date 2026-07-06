from __future__ import annotations

import json
import shutil
from dataclasses import asdict
from pathlib import Path
from typing import Any

from estimate.adapters.excel import ExcelAdapter
from estimate.adapters.pdf import PdfAdapter
from estimate.adapters.sobx import SobxAdapter
from estimate.llm import make_llm_client
from estimate.models import BundleFiles, ReviewIssue, dataclass_to_dict
from estimate.report import write_review_report
from estimate.strategies.vli_04_simple import Vli04SimpleStrategy


class EstimatePipeline:
    def __init__(self) -> None:
        self.sobx_adapter = SobxAdapter()
        self.excel_adapter = ExcelAdapter()
        self.pdf_adapter = PdfAdapter()
        self.strategy = Vli04SimpleStrategy()

    def run(self, input_dir: Path, output_dir: Path) -> dict[str, Path]:
        bundle = self._discover(input_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        normalized_dir = output_dir / "normalized"
        normalized_dir.mkdir(parents=True, exist_ok=True)

        sobx = self.sobx_adapter.load(bundle.sobx)
        workbook = self.excel_adapter.inspect(bundle.workbook)
        pdfs = [self.pdf_adapter.extract(path) for path in bundle.pdfs]
        llm = make_llm_client()

        facts = self.strategy.extract_facts(sobx, pdfs, llm)
        decisions, patches = self.strategy.decide(sobx, workbook, facts, llm)
        issues = self._validate(workbook, patches)

        final_path = output_dir / "final.xlsx"
        self.excel_adapter.apply_patches(bundle.workbook, final_path, patches)

        self._write_json(normalized_dir / "positions.json", [dataclass_to_dict(item) for item in sobx.positions])
        self._write_json(normalized_dir / "commercial_offers.json", sobx.commercial_offers)
        self._write_json(normalized_dir / "workbook_sheets.json", [dataclass_to_dict(item) for item in workbook.sheets])
        self._write_json(normalized_dir / "pdfs.json", [self._pdf_to_dict(item) for item in pdfs])
        self._write_json(normalized_dir / "facts.json", [dataclass_to_dict(item) for item in facts])
        self._write_json(output_dir / "patch_log.json", [dataclass_to_dict(item) for item in patches])
        self._write_json(output_dir / "decisions.json", [dataclass_to_dict(item) for item in decisions])

        report_path = output_dir / "review_report.md"
        write_review_report(report_path, facts, decisions, patches, issues)

        return {
            "final": final_path,
            "report": report_path,
            "patch_log": output_dir / "patch_log.json",
            "normalized": normalized_dir,
        }

    def _discover(self, input_dir: Path) -> BundleFiles:
        sobx_files = sorted(input_dir.glob("*.sobx"))
        workbook_files = sorted(input_dir.glob("*.xlsx"))
        pdf_files = sorted(input_dir.glob("*.pdf"))

        if len(sobx_files) != 1:
            raise FileNotFoundError(f"Expected exactly one .sobx file in {input_dir}, found {len(sobx_files)}")
        if len(workbook_files) != 1:
            raise FileNotFoundError(f"Expected exactly one .xlsx file in {input_dir}, found {len(workbook_files)}")
        if not pdf_files:
            raise FileNotFoundError(f"Expected at least one .pdf file in {input_dir}")

        return BundleFiles(input_dir=input_dir, sobx=sobx_files[0], workbook=workbook_files[0], pdfs=pdf_files)

    def _validate(self, workbook: Any, patches: list[Any]) -> list[ReviewIssue]:
        sheet_names = {sheet.name for sheet in workbook.sheets}
        issues: list[ReviewIssue] = []
        for patch in patches:
            if patch.target_sheet not in sheet_names:
                issues.append(
                    ReviewIssue(
                        status="error",
                        severity="error",
                        message=f"Target sheet does not exist: {patch.target_sheet}",
                        suggested_action="Check strategy target sheet names.",
                    )
                )
            elif patch.target_sheet not in self.excel_adapter.allowed_sheets:
                issues.append(
                    ReviewIssue(
                        status="error",
                        severity="error",
                        message=f"Patch attempts to modify forbidden sheet: {patch.target_sheet}",
                        suggested_action="Move the target to an allowed input sheet.",
                    )
                )
        return issues

    @staticmethod
    def _write_json(path: Path, payload: Any) -> None:
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def _pdf_to_dict(pdf: Any) -> dict[str, Any]:
        return {
            "path": str(pdf.path),
            "pages": pdf.pages,
            "quality": pdf.quality,
            "extraction_method": pdf.extraction_method,
            "text_preview": pdf.text[:500],
        }

    @staticmethod
    def copy_inputs(input_dir: Path, output_dir: Path) -> None:
        archive_dir = output_dir / "inputs"
        archive_dir.mkdir(parents=True, exist_ok=True)
        for path in input_dir.iterdir():
            if path.is_file() and path.suffix.lower() in {".sobx", ".xlsx", ".pdf"}:
                shutil.copy2(path, archive_dir / path.name)

