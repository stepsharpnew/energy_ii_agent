from __future__ import annotations

from typing import Protocol

from estimate.adapters.excel import WorkbookInfo
from estimate.adapters.pdf import PdfDocument
from estimate.adapters.sobx import SobxData
from estimate.llm import LLMClient
from estimate.models import ExtractedFact, MatchDecision, WorkbookPatch


class EstimateStrategy(Protocol):
    name: str
    allowed_sheets: set[str]

    def extract_facts(self, sobx: SobxData, pdfs: list[PdfDocument], llm: LLMClient) -> list[ExtractedFact]:
        ...

    def decide(
        self,
        sobx: SobxData,
        workbook: WorkbookInfo,
        facts: list[ExtractedFact],
        llm: LLMClient,
    ) -> tuple[list[MatchDecision], list[WorkbookPatch]]:
        ...

