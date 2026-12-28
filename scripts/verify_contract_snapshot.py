import argparse
import hashlib
import json
from pathlib import Path
import sys


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify report schema and submission snapshot.")
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Optional path to write verification summary JSON.",
    )
    args = parser.parse_args()

    schema_path = Path("contracts/report_schema_dec03.json")
    ui_contract_path = Path("contracts/ui_contract_i18n.json")
    snapshot_dir = Path("submission_snapshot")

    if not schema_path.exists():
        print(f"MISSING SCHEMA: {schema_path}")
        return 2

    if not snapshot_dir.exists():
        print(f"MISSING SNAPSHOT DIR: {snapshot_dir}")
        return 2

    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    assert schema.get("zero_hallucination_numbers") is True, (
        "zero_hallucination_numbers must be true in contracts/report_schema_dec03.json"
    )

    ui_contract = {}
    ui_contract_hash = None
    if ui_contract_path.exists():
        ui_contract = json.loads(ui_contract_path.read_text(encoding="utf-8"))
        ui_contract_hash = sha256_file(ui_contract_path)

    snapshot_files = sorted(snapshot_dir.glob("*.json"))
    assert snapshot_files, "No snapshot JSON files found in submission_snapshot/"

    expected_currency = schema.get("currency") or ui_contract.get("currency")
    required_keys = set(schema.get("required_keys", []))
    schema_hash = sha256_file(schema_path)

    verified_snapshots = []
    for snap_file in snapshot_files:
        snap = json.loads(snap_file.read_text(encoding="utf-8"))

        if expected_currency and "currency" in snap:
            assert snap.get("currency") == expected_currency, (
                f"Currency mismatch in {snap_file.name}: {snap.get('currency')} != {expected_currency}"
            )

        if required_keys:
            missing = required_keys - set(snap.keys())
            assert not missing, f"Missing keys in {snap_file.name}: {missing}"

        if "zero_hallucination_numbers" in snap:
            assert snap.get("zero_hallucination_numbers") is True, (
                f"zero_hallucination_numbers must be true in {snap_file.name}"
            )

        verified_snapshots.append(
            {
                "file": snap_file.name,
                "sha256": sha256_file(snap_file),
            }
        )

    summary = {
        "status": "PASSED",
        "schema_sha256": schema_hash,
        "ui_contract_sha256": ui_contract_hash,
        "snapshots_count": len(verified_snapshots),
        "snapshots": verified_snapshots,
    }

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Schema & snapshot verification PASSED (schema_sha256={schema_hash[:12]}...)")
    return 0


if __name__ == "__main__":
    sys.exit(main())