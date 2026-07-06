from __future__ import annotations

from pathlib import Path

from estimate.models import ExtractedFact, MatchDecision, ReviewIssue, WorkbookPatch


def write_review_report(
    path: Path,
    facts: list[ExtractedFact],
    decisions: list[MatchDecision],
    patches: list[WorkbookPatch],
    issues: list[ReviewIssue],
) -> None:
    auto = [decision for decision in decisions if decision.action == "auto_apply"]
    needs_review = [decision for decision in decisions if decision.action == "needs_review"]

    lines = [
        "# Estimate Automation Review",
        "",
        "## Summary",
        "",
        f"- Extracted facts: {len(facts)}",
        f"- Auto-applied decisions: {len(auto)}",
        f"- Needs review: {len(needs_review)}",
        f"- Workbook patches written: {len(patches)}",
        f"- Review issues: {len(issues)}",
        "",
        "## Auto-applied",
        "",
    ]
    if auto:
        for decision in auto:
            lines.append(
                f"- `{decision.target_sheet}!{decision.target_cell}` = `{decision.new_value}` "
                f"(confidence {decision.confidence:.2f}) - {decision.rationale}"
            )
    else:
        lines.append("- None")

    lines.extend(["", "## Needs Review", ""])
    if needs_review:
        for decision in needs_review:
            target = f"{decision.target_sheet}!{decision.target_cell}" if decision.target_sheet else "no target"
            lines.append(f"- `{target}` - {decision.rationale} (confidence {decision.confidence:.2f})")
    else:
        lines.append("- None")

    lines.extend(["", "## Issues", ""])
    if issues:
        for issue in issues:
            lines.append(f"- `{issue.severity}` `{issue.status}`: {issue.message}")
    else:
        lines.append("- No blocking issues found by deterministic checks.")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

