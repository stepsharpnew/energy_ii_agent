from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal


JsonDict = dict[str, Any]


@dataclass(frozen=True)
class EstimatePosition:
    id: int
    tab: str
    name: str
    unit: str
    quantity: float
    source: str = "sobx"
    smeta_type: int | None = None


@dataclass(frozen=True)
class ExtractedFact:
    id: str
    kind: str
    name: str
    quantity: float | None = None
    unit: str | None = None
    price: float | None = None
    source_file: str | None = None
    page: int | None = None
    evidence_text: str | None = None
    confidence: float = 0.0


@dataclass(frozen=True)
class MatchDecision:
    fact_id: str
    position_id: int | None
    target_sheet: str | None
    target_cell: str | None
    old_value: Any
    new_value: Any
    unit_conversion: str | None
    confidence: float
    rationale: str
    action: Literal["auto_apply", "needs_review", "skip"] = "needs_review"


@dataclass(frozen=True)
class WorkbookPatch:
    target_sheet: str
    target_cell: str
    old_value: Any
    new_value: Any
    reason: str
    source_refs: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ReviewIssue:
    status: Literal["ok", "needs_review", "missing_source", "unit_mismatch", "error"]
    severity: Literal["info", "warning", "error"]
    message: str
    source_refs: list[str] = field(default_factory=list)
    suggested_action: str | None = None


@dataclass(frozen=True)
class WorkbookSheet:
    name: str
    relationship_id: str
    path: str
    dimension: str | None


@dataclass(frozen=True)
class BundleFiles:
    input_dir: Path
    sobx: Path
    workbook: Path
    pdfs: list[Path]


def dataclass_to_dict(value: Any) -> JsonDict:
    result = asdict(value)
    for key, item in list(result.items()):
        if isinstance(item, Path):
            result[key] = str(item)
    return result

