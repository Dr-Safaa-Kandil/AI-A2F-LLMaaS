# Architecture Summary — AI-A2F (DEC-03)

- **Layer 1 (Deterministic Engine & MDM):** Enforces double-entry balance, FX shock simulation, pre-ingestion validation rules (`engine\mdm_validation_rules.json`), and separation between enterprise ledger (`engine\dar_smart_cities_1100_engine.py`) and sector master COA (`engine\sector_coa_bilingual_master.json`).
- **Layer 2 (Grounded RAG & Open-Weight LLMaaS):** Interprets verified numbers with source-date attribution and fail-safe deterministic fallback (`llm\llm_service_client.py`, `llm\document_rag_pipeline.py`).
- **Human-in-the-Loop (HITL):** Persists non-destructive edits and scenario overrides in `llm\expert_overrides.jsonl` without altering the verified contract.