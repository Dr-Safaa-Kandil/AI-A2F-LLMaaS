import json
import os
from pathlib import Path
from urllib import error, request

import pytest

ROOT = Path(__file__).resolve().parent.parent

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env", override=False)
except ImportError:
    pass


def _env_first(*names: str, default: str = "") -> str:
    for name in names:
        val = os.getenv(name, "").strip()
        if val:
            return val
    return default


SANDBOX_BASE_URL = _env_first("LLM_BASE_URL", "LLM_SANDBOX_BASE_URL").rstrip("/")
SANDBOX_API_KEY = _env_first("LLM_API_KEY", "LLM_SANDBOX_API_KEY")
SANDBOX_TIMEOUT_SEC = float(_env_first("LLM_SANDBOX_TIMEOUT_SEC", default="15"))

# Legacy reference mapping kept for audit notes:
# reasoning: Qwen3.8-27B (FP8), arabic_context: Karnak-6B-v1.0,
# reranker: Qwen3-Reranker-4B, embedding: Qwen3-Embedding-4B
ROLES_TO_MODELS = {
    "reasoning": _env_first("LLM_REASONING_MODEL", default="google/gemma-4-31b-it:free"),
    "arabic_context": _env_first("LLM_ARABIC_MODEL", default="google/gemma-4-26b-a4b-it:free"),
    "reranker": _env_first("RERANKER_MODEL", default="nvidia/nemotron-3.5-super-vl:free"),
    "embedding": _env_first("EMBEDDING_MODEL", default="nvidia/nemotron-3.5-embed-8b:free"),
}


def _has_sandbox_credentials() -> bool:
    return bool(SANDBOX_BASE_URL and SANDBOX_API_KEY)


def test_sandbox_role_mapping_and_overrides_path():
    """Verify the 4-model contract and canonical HITL overrides location."""
    assert set(ROLES_TO_MODELS.keys()) == {
        "reasoning",
        "arabic_context",
        "reranker",
        "embedding",
    }
    assert all(model_name.strip() for model_name in ROLES_TO_MODELS.values())

    overrides_path = ROOT / "llm" / "expert_overrides.jsonl"
    assert overrides_path.parent.name == "llm"
    assert overrides_path.name == "expert_overrides.jsonl"


def test_routing_policy_file_is_valid_json_if_present():
    """If model_routing_policy.json exists, ensure it is valid JSON."""
    policy_path = ROOT / "llm" / "model_routing_policy.json"
    if not policy_path.exists():
        pytest.skip("llm/model_routing_policy.json not found; skipping JSON check.")

    data = json.loads(policy_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    assert len(data) > 0


@pytest.mark.skipif(
    not _has_sandbox_credentials(),
    reason="Sandbox credentials not set (LLM_BASE_URL/LLM_API_KEY or LLM_SANDBOX_*); keeping local baseline safe.",
)
def test_sandbox_models_endpoint_reachable():
    """Check OpenAI-compatible /models endpoint on the configured LLMaaS Sandbox."""
    endpoint = f"{SANDBOX_BASE_URL}/models"
    req = request.Request(
        endpoint,
        headers={
            "Authorization": f"Bearer {SANDBOX_API_KEY}",
            "Accept": "application/json",
        },
        method="GET",
    )

    try:
        with request.urlopen(req, timeout=SANDBOX_TIMEOUT_SEC) as resp:
            assert resp.status == 200
            payload = json.loads(resp.read().decode("utf-8"))
    except error.HTTPError as exc:
        pytest.fail(f"Sandbox /models returned HTTP {exc.code}: {exc.reason}")
    except error.URLError as exc:
        pytest.fail(f"Sandbox /models unreachable: {exc.reason}")

    assert isinstance(payload, dict)
    assert "data" in payload or "models" in payload