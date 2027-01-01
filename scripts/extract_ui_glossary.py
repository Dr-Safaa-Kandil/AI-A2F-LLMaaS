import ast
import csv
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DASHBOARD = ROOT / "ui" / "streamlit_cloud_dashboard.py"
REPORT = ROOT / "ui" / "report_generator.py"
OUT_CSV = ROOT / "ui_glossary.csv"

AR_RE = re.compile(r"[\u0600-\u06FF]")

def load_i18n_dict(path: pathlib.Path) -> dict:
    """يحاول استخراج قاموس I18N أو i18n إن وُجد في الملف عبر AST."""
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    for node in tree.body:
        targets = []
        if isinstance(node, ast.Assign):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            val = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            targets = [node.target.id]
            val = node.value
        else:
            continue
        if any(t.lower() == "i18n" for t in targets) and val is not None:
            try:
                return ast.literal_eval(val)
            except Exception:
                pass
    return {}

def flatten_i18n(d: dict, prefix: str = "") -> list[tuple[str, str, str]]:
    rows = []
    for k, v in d.items():
        key = f"{prefix}.{k}" if prefix else str(k)
        if isinstance(v, dict):
            if "ar" in v or "en" in v:
                rows.append((key, str(v.get("en", "")), str(v.get("ar", ""))))
            else:
                rows.extend(flatten_i18n(v, key))
    return rows

def extract_direct_strings(path: pathlib.Path) -> list[tuple[str, int, str]]:
    if not path.exists():
        return []
    tree = ast.parse(path.read_text(encoding="utf-8-sig"))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            text = " ".join(node.value.split())
            if len(text) > 1 and AR_RE.search(text):
                found.append((path.name, node.lineno, text))
    return found

def main() -> None:
    rows = []

    if DASHBOARD.exists():
        i18n = load_i18n_dict(DASHBOARD)
        for key, en_txt, ar_txt in flatten_i18n(i18n):
            rows.append(["i18n", DASHBOARD.name, "", key, en_txt, ar_txt, "", ""])

    for p in (DASHBOARD, REPORT):
        for fname, line, text in extract_direct_strings(p):
            rows.append(["direct_ar", fname, line, "", "", text, "", ""])

    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "source", "file", "line", "key",
            "en_current", "ar_current", "ar_new", "notes"
        ])
        writer.writerows(rows)

    print(f"Done. Saved {len(rows)} rows to {OUT_CSV}")

if __name__ == "__main__":
    main()