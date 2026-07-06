# Energo II Estimate Agent MVP

CLI MVP for modular estimate automation from a folder containing:

- one `.sobx` Smeta.ru file;
- one `.xlsx` workbook;
- one or more project/TKP/technical PDF files.

The first strategy pack is `vli_04_simple` for the current VLI-0.4 kV reference bundle. The pipeline is intentionally split into adapters, strategy packs, LLM contract, deterministic Excel patching, and report generation so future estimate types can be added without rewriting the core.

## Run

```bash
python3 -m estimate run . --out outputs/reference
```

Outputs:

- `final.xlsx` - copied workbook with safe patches applied only to allowed input sheets;
- `review_report.md` - summary of auto-applied and needs-review decisions;
- `patch_log.json` - atomic Excel changes;
- `decisions.json` - strategy decisions;
- `normalized/*.json` - parsed SOBX, workbook, PDF, and fact data.

## Test

```bash
python3 -m unittest discover -s tests -v
```

No mandatory third-party dependencies are required for the offline MVP tests. If `OPENAI_API_KEY` and the optional `openai` package are available, the LLM abstraction can use OpenAI; otherwise it falls back to a deterministic local heuristic client.

