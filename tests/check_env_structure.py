import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_PATH = PROJECT_ROOT / ".env"

EXPECTED_KEYS = {
    "LLM_BASE_URL",
    "LLM_API_KEY",
    "LLM_REASONING_MODEL",
    "LLM_ARABIC_MODEL",
    "EMBEDDING_MODEL",
    "RERANKER_MODEL",
}


def check_env(env_path: Path = DEFAULT_ENV_PATH) -> int:
    resolved_env_path = Path(env_path)
    if not resolved_env_path.is_absolute():
        resolved_env_path = PROJECT_ROOT / resolved_env_path

    if not resolved_env_path.exists():
        print(f"MISSING: {resolved_env_path} not found")
        return 1

    content = resolved_env_path.read_text(encoding="utf-8")
    if not content.strip():
        print(f"EMPTY: {resolved_env_path} has no content")
        return 1

    found_keys: set[str] = set()
    issues: list[str] = []

    for line_no, raw_line in enumerate(content.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        match = re.match(r"^([A-Z0-9_]+)\s*=\s*(.*)$", stripped)
        if not match:
            issues.append(f"Line {line_no}: invalid KEY=VALUE syntax")
            continue

        key, value = match.group(1), match.group(2)
        found_keys.add(key)

        if re.search(rf"^\s*{re.escape(key)}\s+=|{re.escape(key)}=\s+", raw_line):
            issues.append(f"Line {line_no} ({key}): extra whitespace around '='")

        single_q = len(re.findall(r"(?<!\\)'", value))
        double_q = len(re.findall(r'(?<!\\)"', value))
        if single_q % 2 != 0 or double_q % 2 != 0:
            issues.append(f"Line {line_no} ({key}): unmatched or broken quote")

        clean_val = value.strip().strip('"').strip("'")
        if not clean_val:
            issues.append(f"Line {line_no} ({key}): empty value")

    for missing in sorted(EXPECTED_KEYS - found_keys):
        issues.append(f"Missing expected variable: {missing}")

    print("Found keys (values hidden):", ", ".join(sorted(found_keys)))
    if issues:
        print("ISSUES FOUND:")
        for issue in issues:
            print(f" - {issue}")
        return 1

    print("OK: .env structure is valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(check_env())