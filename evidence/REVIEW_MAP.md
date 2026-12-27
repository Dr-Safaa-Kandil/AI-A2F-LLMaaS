# REVIEW MAP — DEC-03 (Decision Compass)

| Criterion | Primary Artifact(s) | Verification |
| :--- | :--- | :--- |
| Deterministic Accounting & Zero Hallucination | `engine\dar_smart_cities_1100_engine.py`, `engine\run_dar_1100.py` | `pytest tests\test_dar_smart_cities_1100_engine.py` |
| Financial Statements & Warehouse Integration | `engine\storage_adapter.py`, `engine\dar_smart_cities_1100_fx_public_finance_warehouse.csv` | `pytest tests\test_financial_statements.py` |
| Pre-Ingestion MDM & Bilingual Master COA | `engine\sector_coa_bilingual_master.json`, `engine\mdm_validation_rules.json` | `pytest tests\test_mdm_coa_alignment.py` |
| Report Schema & Partial Edits (HITL) | `contracts\report_schema_dec03.json`, `ui\report_generator.py`, `llm\expert_overrides.jsonl` | `python tests\smoke_test_rag_report.py` |
| Provenance, IPR & Access Dates | `evidence\PROVENANCE_ORIGIN.md`, `evidence\source_access_log.md`, `evidence\AUDIT_CHECKLIST.md` | Manual audit review |