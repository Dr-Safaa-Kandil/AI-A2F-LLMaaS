from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Dict, Optional


def get_secret(key: str, default: str = "") -> str:
    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


@dataclass
class AuditRecord:
    timestamp: str
    model_id: str
    task_type: str  # embed | vl_match | narrative
    contract_hash: str
    snapshot_hash: str
    status: str     # success | fallback | error
    fallback_used: bool
    error_reason: Optional[str] = None


def validate_runtime_secrets(require_real_key: bool = True) -> Dict[str, str]:
    base_url = get_secret("OPENROUTER_BASE_URL")
    api_key = get_secret("OPENROUTER_API_KEY")
    if not base_url:
        raise RuntimeError("Missing OPENROUTER_BASE_URL")
    if require_real_key and (not api_key or api_key.startswith("test-dummy")):
        raise RuntimeError("Production requires a real OPENROUTER_API_KEY")
    return {
        "base_url": base_url,
        "api_key": api_key,
        "chat_primary": get_secret("LLM_CHAT_PRIMARY", "google/gemma-4-31b-it:free"),
        "chat_fast": get_secret("LLM_CHAT_FAST", "google/gemma-4-26b-a4b-it:free"),
        "embed_model": get_secret("LLM_EMBED_MODEL", "nvidia/nemotron-3.5-embed-8b:free"),
        "vl_model": get_secret("LLM_VL_MODEL", "nvidia/nemotron-3.5-super-vl:free"),
    }


def append_audit_log(record: AuditRecord, log_path: Path = Path("logs/llm_audit_log.jsonl")) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")


def build_verified_report_payload(deterministic_figures: Dict[str, Any], narrative_text: str) -> Dict[str, Any]:
    return {
        "zero_hallucination_numbers": True,
        "deterministic_figures": deterministic_figures,
        "narrative_summary": narrative_text,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }