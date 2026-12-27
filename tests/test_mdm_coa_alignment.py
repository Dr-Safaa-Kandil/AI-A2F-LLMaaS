import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_json_file(*relative_parts: str) -> dict:
    """قراءة ملف JSON مرجعي مع التحقق من وجوده قبل التحليل."""
    target = ROOT.joinpath(*relative_parts)
    assert target.exists(), f"Missing required reference file: {target}"
    return json.loads(target.read_text(encoding="utf-8"))


def test_sector_coa_master_structure():
    data = _load_json_file("engine", "sector_coa_bilingual_master.json")
    assert set(data["languages"]) == {"ar", "en"}
    accounts = data["accounts"]
    assert isinstance(accounts, list) and len(accounts) >= 6
    required_keys = {
        "code",
        "name_ar",
        "name_en",
        "normal_balance",
        "statement",
        "gfs_economic_class",
    }
    for acc in accounts:
        assert required_keys.issubset(acc.keys())


def test_mdm_validation_rules_blocker_coverage():
    data = _load_json_file("engine", "mdm_validation_rules.json")
    rule_ids = {r["rule_id"] for r in data["rules"]}
    assert {"MDM-01", "MDM-02", "MDM-03", "MDM-05"}.issubset(rule_ids)


def test_dec03_report_schema_sections():
    data = _load_json_file("contracts", "report_schema_dec03.json")
    assert data["track"] == "DEC-03"
    assert isinstance(data["required_sections"], list)
    assert "sources_and_page_numbers" in data["required_sections"]
    assert data["governance"]["zero_hallucination_numbers"] is True