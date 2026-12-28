import hashlib
import json
from pathlib import Path
import pytest

from llm.audit_gateway import (
    AuditRecord,
    append_audit_log,
    build_verified_report_payload,
    validate_runtime_secrets,
)


def test_dummy_key_fails_production_guard(monkeypatch):
    monkeypatch.setenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-dummy-key")
    with pytest.raises(RuntimeError):
        validate_runtime_secrets(require_real_key=True)


def test_zero_hallucination_payload_keeps_deterministic_numbers():
    figures = {"revenue_total": 1250000.0, "currency": "EGP"}
    payload = build_verified_report_payload(figures, "ملخص سردي فقط.")
    assert payload["zero_hallucination_numbers"] is True
    assert payload["deterministic_figures"] == figures


def test_audit_record_writes_jsonl_line(tmp_path):
    log_file = tmp_path / "llm_audit_log.jsonl"
    rec = AuditRecord(
        timestamp="2026-12-28T09:00:00Z",
        model_id="nvidia/nemotron-3.5-embed-8b:free",
        task_type="embed",
        contract_hash="abc123",
        snapshot_hash="def456",
        status="fallback",
        fallback_used=True,
        error_reason="429 rate limit",
    )
    append_audit_log(rec, log_path=log_file)
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    parsed = json.loads(lines[0])
    assert parsed["fallback_used"] is True
    assert parsed["status"] == "fallback"


def test_contract_and_snapshot_alignment():
    schema_path = Path("contracts/report_schema_dec03.json")
    ui_contract_path = Path("contracts/ui_contract_i18n.json")
    snapshot_dir = Path("submission_snapshot")

    if not (schema_path.exists() and snapshot_dir.exists()):
        pytest.skip("report_schema_dec03.json or submission_snapshot directory not present yet.")

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert schema.get("zero_hallucination_numbers") is True

    ui_contract = (
        json.loads(ui_contract_path.read_text(encoding="utf-8"))
        if ui_contract_path.exists()
        else {}
    )

    expected_currency = schema.get("currency") or ui_contract.get("currency")
    required_keys = set(schema.get("required_keys", []))
    snapshot_files = sorted(snapshot_dir.glob("*.json"))
    assert snapshot_files

    for snap_file in snapshot_files:
        snap = json.loads(snap_file.read_text(encoding="utf-8"))
        if expected_currency and "currency" in snap:
            assert snap.get("currency") == expected_currency
        if required_keys:
            assert required_keys.issubset(set(snap.keys()))
        if "zero_hallucination_numbers" in snap:
            assert snap.get("zero_hallucination_numbers") is True

    digest = hashlib.sha256(schema_path.read_bytes()).hexdigest()
    assert len(digest) == 64