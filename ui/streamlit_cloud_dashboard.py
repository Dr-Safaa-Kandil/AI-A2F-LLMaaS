"""
AR: لوحة عرض تفاعلية ثنائية اللغة لمشروع AI-A2F-Proj (من المحاسبة الذكية إلى المالية العامة — المسار الموازي VDW).
    نموذج بحث وتطوير تطبيقي ذكي للانتقال من البيانات المحاسبية إلى تقارير تفاعلية في المالية العامة.
    التوثيق مزدوج اللغة (عربي / إنجليزي) لدعم قراءة د. صفاء بالعربية ومراجعة م. نسرين خالد بالإنجليزية.

EN: Bilingual interactive Streamlit dashboard for AI-A2F-Proj (Accounting to Public Finance — VDW parallel track).
    An applied intelligent R&D prototype for transitioning accounting data into interactive reports in public finance.
    Bilingual AR/EN documentation supports Dr. Safaa Kandil (AR) and Eng. Nesreen Khaled (EN).
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

# ==============================================================================
# 1. Paths & Configuration Constants / المسارات والثوابت الأساسية
# ==============================================================================

UI_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = UI_DIR.parent


def _resolve_file(filename: str, *candidates_dirs: Path) -> Path:
    """
    AR: يبحث عن ملف ضمن قائمة مجلدات مرشحة ويعيد أول مسار موجود، أو المسار الافتراضي الأول.
    EN: Resolves a file across candidate directories and returns the first existing path or fallback.
    """
    for d in candidates_dirs:
        p = d / filename
        if p.exists():
            return p
    return candidates_dirs[0] / filename


CONTRACT_PATH = _resolve_file(
    "dar_1100_verified_contract.json",
    PROJECT_ROOT / "engine",
    PROJECT_ROOT / "contracts",
    PROJECT_ROOT / "submission_snapshot",
    PROJECT_ROOT,
    UI_DIR,
)
I18N_PATH = _resolve_file(
    "ui_contract_i18n.json",
    PROJECT_ROOT / "contracts",
    PROJECT_ROOT,
    UI_DIR,
    PROJECT_ROOT / "engine",
)
OVERRIDES_PATH = _resolve_file(
    "expert_overrides.jsonl",
    PROJECT_ROOT / "llm",
    PROJECT_ROOT,
    UI_DIR,
)
THEME_TOKENS_PATH = UI_DIR / "theme_tokens_VDW.json"

CONTEXT_LABELS: dict[str, dict[str, str]] = {
    "EGY": {
        "ar": "جمهورية مصر العربية — الجنيه المصري (EGP)",
        "en": "Arab Republic of Egypt — Egyptian Pound (EGP)",
        "unit_ar": "ج.م",
        "unit_en": "EGP",
    },
    "SAU": {
        "ar": "المملكة العربية السعودية — الريال السعودي (SAR)",
        "en": "Kingdom of Saudi Arabia — Saudi Riyal (SAR)",
        "unit_ar": "ر.س",
        "unit_en": "SAR",
    },
    "MAR": {
        "ar": "المملكة المغربية — الدرهم المغربي (MAD)",
        "en": "Kingdom of Morocco — Moroccan Dirham (MAD)",
        "unit_ar": "د.م",
        "unit_en": "MAD",
    },
    "MULTI_FX": {
        "ar": "سياق متعدد العملات / الصرف الأجنبي — (MULTI_FX)",
        "en": "Multi-Currency / FX Context — (MULTI_FX)",
        "unit_ar": "FX",
        "unit_en": "FX",
    },
}

INDICATOR_REGISTRY: dict[str, dict[str, Any]] = {
    "FX_SHOCK": {
        "title_ar": "صدمة سعر الصرف (%)",
        "title_en": "FX Shock Simulation (%)",
        "brief_ar": "يقيس أثر تغير سعر الصرف الفوري مقارنةً بسعر الأساس المعتمد على البنود المعرضة للعملات الأجنبية.",
        "brief_en": "Measures sensitivity of FX-exposed items to spot exchange-rate shifts relative to baseline.",
        "formula_ar": "الأثر التقديري = إجمالي الانكشاف الأجنبي × (نسبة الصدمة ÷ 100)",
        "formula_en": "Estimated Impact = Total FX Exposure × (Shock % / 100)",
        "baseline": 20.0,
        "min_val": 0.0,
        "max_val": 60.0,
        "step": 1.0,
        "warn_delta": 15.0,
        "unit": "%",
    },
    "INT_RATE": {
        "title_ar": "معدل الفائدة السنوي (%)",
        "title_en": "Annual Interest Rate (%)",
        "brief_ar": "يقدّر أثر تعديل معدل الفائدة على خدمة الدين وتكلفة التمويل في سيناريوهات الموازنة.",
        "brief_en": "Estimates debt-service and financing cost sensitivity under revised interest-rate assumptions.",
        "formula_ar": "الأثر التقديري = صافي الانكشاف المرجعي × (المعدل المقترح − معدل الأساس) ÷ 100",
        "formula_en": "Estimated Impact = Reference Exposure × (Proposed Rate − Baseline Rate) / 100",
        "baseline": 18.0,
        "min_val": 0.0,
        "max_val": 40.0,
        "step": 0.25,
        "warn_delta": 5.0,
        "unit": "%",
    },
}


# ==============================================================================
# 2. Data Loading, Formatting & I18N Helpers / تحميل البيانات والتنسيق والترجمة
# ==============================================================================


@st.cache_data(show_spinner=False)
def _load_json_cached(path_str: str, mtime_ns: int) -> dict[str, Any]:
    """
    AR: يحمّل ملف JSON مع التخزين المؤقت المرتبط بزمن آخر تعديل للملف.
    EN: Loads a JSON file using Streamlit cache keyed by file modification time.
    """
    _ = mtime_ns
    path = Path(path_str)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _load_json(path: Path) -> dict[str, Any]:
    """
    AR: واجهة آمنة لقراءة ملف JSON وإرجاع قاموس فارغ عند عدم وجوده.
    EN: Safe wrapper to read a JSON file and return an empty dict if missing.
    """
    if not path.exists():
        return {}
    try:
        mtime_ns = path.stat().st_mtime_ns
    except OSError:
        mtime_ns = 0
    return _load_json_cached(str(path), mtime_ns)


def _format_timestamp_minute(raw_ts: Any) -> str:
    """
    AR: يحوّل الطابع الزمني إلى صيغة مقروءة حتى الدقيقة (YYYY-MM-DD HH:MM) دون ثوانٍ أو ميكروثانية.
    EN: Formats a timestamp into human-readable minute precision (YYYY-MM-DD HH:MM) without seconds.
    """
    text = str(raw_ts or "").strip()
    if not text or text == "N/A":
        return "N/A"
    normalized = text.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(normalized)
        return dt.strftime("%Y-%m-%d %H:%M")
    except ValueError:
        cleaned = text.replace("T", " ")
        return cleaned[:16] if len(cleaned) >= 16 else cleaned


def _get_runtime_mode() -> str:
    """
    AR: يحدد بيئة التشغيل الحالية (سحابية Streamlit Cloud أو محلية).
    EN: Detects the current runtime environment (Streamlit Cloud or local host).
    """
    if os.getenv("STREAMLIT_SHARING_MODE") or os.getenv("HOSTNAME", "").startswith("streamlit"):
        return "Streamlit Cloud (PaaS)"
    return "Local Host (Fallback Ready)"


def _has_openrouter_key() -> bool:
    """
    AR: يتحقق من توفر مفتاح OpenRouter في أسرار Streamlit أو متغيرات البيئة.
    EN: Checks whether OPENROUTER_API_KEY exists in Streamlit secrets or environment variables.
    """
    try:
        if "OPENROUTER_API_KEY" in st.secrets and str(st.secrets["OPENROUTER_API_KEY"]).strip():
            return True
    except Exception:
        pass
    return bool(os.getenv("OPENROUTER_API_KEY", "").strip())


def _to_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    """
    AR: يحوّل قيمة رقمية أو نصية إلى Decimal بدقة محاسبية دون كسور عائمة.
    EN: Converts a value to Decimal for deterministic accounting arithmetic.
    """
    if value is None or value == "":
        return default
    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError):
        return default


def _format_num(value: Decimal, decimals: int = 2) -> str:
    """
    AR: ينسّق رقم Decimal بفواصل آلاف وعدد محدد من الخانات العشرية.
    EN: Formats a Decimal value with thousands separators and fixed decimals.
    """
    fmt = f"{{:,.{decimals}f}}"
    return fmt.format(value)


def _tr(i18n: dict[str, Any], lang: str, section: str, key: str, fallback: str = "") -> str:
    """
    AR: يسترجع نصاً مترجماً من قاموس ui_contract_i18n.json مع قيمة بديلة آمنة.
    EN: Retrieves a localized string from i18n dictionary with a safe fallback.
    """
    node = i18n.get(section, {}).get(key, {})
    if isinstance(node, dict):
        return str(node.get(lang) or node.get("en") or node.get("ar") or fallback)
    return fallback


def _get_currency_label(i18n: dict[str, Any], context_code: str, lang: str) -> str:
    """
    AR: يعيد رمز العملة المختصر حسب السياق الجغرافي واللغة.
    EN: Returns the currency unit label for the active jurisdiction and language.
    """
    if context_code in CONTEXT_LABELS:
        return CONTEXT_LABELS[context_code]["unit_ar" if lang == "ar" else "unit_en"]
    ctx = i18n.get("currency_contexts", {}).get(context_code, {})
    if isinstance(ctx, dict):
        return str(ctx.get(lang) or ctx.get("iso") or "EGP")
    return "ج.م" if lang == "ar" else "EGP"


def _get_context_label(i18n: dict[str, Any], context_code: str, lang: str) -> str:
    """
    AR: يعيد الاسم الكامل للسياق الجغرافي والعملة باللغة المحددة.
    EN: Returns the full jurisdiction and currency label in the selected language.
    """
    if context_code in CONTEXT_LABELS:
        return CONTEXT_LABELS[context_code][lang]
    ctx = i18n.get("currency_contexts", {}).get(context_code, {})
    if isinstance(ctx, dict):
        return str(ctx.get(f"label_{lang}", context_code))
    return context_code


# ==============================================================================
# 3. Contract Extractors & Overrides Persistence / استخراج القوائم وسجل المراجعة
# ==============================================================================


def _extract_revenue_map(contract: dict[str, Any]) -> dict[str, Decimal]:
    """
    AR: يستخرج جدول الإيرادات المنفصلة من العقد المحاسبي المعتمد.
    EN: Extracts the separate revenues schedule from the verified contract.
    """
    verified = contract.get("verified_metrics", {})
    fs = verified.get("financial_statements", {})
    candidates = [
        fs.get("separate_revenues_schedule_egp"),
        contract.get("statutory_statements", {}).get("revenues_by_account"),
        verified.get("revenues_by_account"),
    ]
    for item in candidates:
        if isinstance(item, dict) and item:
            return {str(k): _to_decimal(v) for k, v in item.items()}
    return {}


def _extract_expense_map(contract: dict[str, Any]) -> dict[str, Decimal]:
    """
    AR: يستخرج جدول المصروفات المنفصلة من العقد المحاسبي المعتمد.
    EN: Extracts the separate expenses schedule from the verified contract.
    """
    verified = contract.get("verified_metrics", {})
    fs = verified.get("financial_statements", {})
    raw = fs.get("separate_expenses_schedule_egp", {})
    if isinstance(raw, dict) and raw:
        return {str(k): _to_decimal(v) for k, v in raw.items()}
    return {}


def _extract_quarterly_bs(contract: dict[str, Any]) -> list[dict[str, Any]]:
    """
    AR: يستخرج قائمة المركز المالي التراكمي للأرباع السنوية (Q1-Q4).
    EN: Extracts quarterly cumulative balance sheet rows (Q1-Q4).
    """
    fs = contract.get("verified_metrics", {}).get("financial_statements", {})
    qbs = fs.get("quarterly_balance_sheets", {})
    rows: list[dict[str, Any]] = []
    if isinstance(qbs, dict):
        for quarter, vals in qbs.items():
            if isinstance(vals, dict):
                rows.append({"quarter": quarter, **vals})
    return rows


def _extract_budget_variance(contract: dict[str, Any]) -> list[dict[str, Any]]:
    """
    AR: يستخرج تقرير الرقابة على الموازنة والانحرافات.
    EN: Extracts the budget control and variance report rows.
    """
    fs = contract.get("verified_metrics", {}).get("financial_statements", {})
    items = fs.get("budget_control_variance_report", [])
    return items if isinstance(items, list) else []


def _extract_fx_clusters(contract: dict[str, Any]) -> list[dict[str, Any]]:
    """
    AR: يستخرج مؤشرات الانكشاف للعملات الأجنبية حسب العناقيد التحليلية.
    EN: Extracts FX-exposed amounts grouped by analytical clusters.
    """
    clusters = contract.get("verified_metrics", {}).get("cluster_indicators", {})
    rows: list[dict[str, Any]] = []
    if isinstance(clusters, dict) and clusters:
        for name, info in clusters.items():
            if isinstance(info, dict):
                rows.append(
                    {
                        "cluster": name,
                        "exposure_egp": _to_decimal(info.get("fx_exposed_egp")),
                    }
                )
    return rows


def _append_expert_override(entry: dict[str, Any]) -> tuple[bool, str]:
    """
    AR: يحفظ سيناريو مراجعة بشرية في الجلسة وملف JSONL المستقل دون تعديل العقد الأصلي.
    EN: Appends a human-reviewed scenario to session state and JSONL overlay without altering contract data.
    """
    session_list: list[dict[str, Any]] = st.session_state.setdefault("session_overrides", [])
    session_list.insert(0, entry)
    try:
        OVERRIDES_PATH.parent.mkdir(parents=True, exist_ok=True)
        with OVERRIDES_PATH.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return True, "disk"
    except OSError:
        return False, "session_only"


def _load_expert_overrides(limit: int = 20) -> list[dict[str, Any]]:
    """
    AR: يقرأ أحدث سيناريوهات المراجعة البشرية من الجلسة والملف المستقل مع منع التكرار.
    EN: Loads recent expert override scenarios from session and disk, deduplicating by timestamp.
    """
    records: list[dict[str, Any]] = []
    seen_ts: set[str] = set()

    for item in st.session_state.get("session_overrides", []):
        if isinstance(item, dict):
            ts = str(item.get("ts", ""))
            if ts:
                seen_ts.add(ts)
            records.append(item)

    if OVERRIDES_PATH.exists():
        try:
            lines = [ln.strip() for ln in OVERRIDES_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
            for ln in reversed(lines[-limit:]):
                try:
                    obj = json.loads(ln)
                    if isinstance(obj, dict):
                        ts = str(obj.get("ts", ""))
                        if ts and ts in seen_ts:
                            continue
                        records.append(obj)
                except json.JSONDecodeError:
                    continue
        except OSError:
            pass

    return records[:limit]


# ==============================================================================
# 4. Rendering & Export Helpers / دوال العرض والتصدير والطباعة
# ==============================================================================


def _build_print_markdown(
    target: str,
    lang: str,
    context_code: str,
    currency_unit: str,
    contract: dict[str, Any],
    overrides: list[dict[str, Any]],
) -> str:
    """
    AR: يبني ملخصاً قابلاً للطباعة بصيغة Markdown لنسخة المؤسسة أو وزارة المالية.
    EN: Builds a printable Markdown brief for either Enterprise or Ministry of Finance targets.
    """
    verified = contract.get("verified_metrics", {})
    fs = verified.get("financial_statements", {})
    inc = fs.get("income_statement", {})
    cf = fs.get("cash_flow_statement_direct", {})
    tb = verified.get("trial_balance_status", {})
    generated_display = _format_timestamp_minute(datetime.now(timezone.utc).isoformat())

    title = (
        ("نسخة الطباعة — مجلس إدارة المؤسسة" if target == "enterprise" else "نسخة الطباعة — وزارة المالية (المرجع السيادي MAR/SAU)")
        if lang == "ar"
        else ("Print Brief — Enterprise Board" if target == "enterprise" else "Print Brief — Ministry of Finance (MAR/SAU Reference)")
    )
    lines = [
        f"# {title}",
        "- **Project:** AI-A2F-Proj (VDW)",
        f"- **Runtime:** `{_get_runtime_mode()}`",
        f"- **Context / Currency:** `{context_code}` ({currency_unit})",
        "- **Data Basis:** Synthetic / Research Benchmark (No Egyptian Sovereign Data)",
        f"- **Generated At:** `{generated_display}`",
        "",
        "## Key Verified Metrics (Immutable Layer 1)",
        f"- **Trial Balance Difference:** `{tb.get('difference_egp', '0.00')}` ({'Balanced' if tb.get('is_balanced', True) else 'Unbalanced'})",
        f"- **Net Income:** `{inc.get('net_profit_or_loss_egp', '0.00')}` {currency_unit} ({inc.get('result_status', 'PROFIT')})",
        f"- **Net Cash Flow:** `{cf.get('net_cash_flow_egp', '0.00')}` {currency_unit}",
    ]
    if overrides:
        lines.extend(["", "## Expert Overlay Notes (Non-Destructive)"])
        for ov in overrides[:5]:
            lines.append(
                f"- **[{ov.get('indicator_key', ov.get('section', 'general'))}]** "
                f"({ov.get('author', 'expert')}): {ov.get('note', '')}"
            )
    return "\n".join(lines)


def _apply_direction_css(lang: str) -> None:
    """
    AR: يطبق اتجاه الواجهة (RTL/LTR) وأنماط الطباعة والبطاقات الحاكمة.
    EN: Applies RTL/LTR layout direction, print media rules, and governance banner styling.
    """
    is_ar = lang == "ar"
    direction = "rtl" if is_ar else "ltr"
    align = "right" if is_ar else "left"
    tokens = _load_json(THEME_TOKENS_PATH)
    accent = str(tokens.get("accent_teal", "#0d9488"))
    st.markdown(
        f"""
        <style>
          .stApp, [data-testid="stHeader"], .block-container {{
            direction: {direction};
            text-align: {align};
          }}
          [data-testid="stMetricValue"] {{
            font-size: clamp(1.1rem, 2vw, 1.8rem);
            white-space: nowrap;
          }}
          .dec-gov-banner {{
            padding: 0.75rem 1rem;
            border-radius: 0.5rem;
            background: rgba(13, 148, 136, 0.09);
            border-inline-start: 4px solid {accent};
            margin-bottom: 0.75rem;
          }}
          .dec-meta-line {{
            font-size: 0.88rem;
            opacity: 0.85;
            margin-bottom: 1rem;
          }}
          @media print {{
            [data-testid="stSidebar"],
            [data-testid="stHeader"],
            [data-testid="stToolbar"],
            .stButton,
            .stDownloadButton {{
              display: none !important;
            }}
            .main .block-container {{
              max-width: 100% !important;
              padding: 0.5rem 1rem !important;
            }}
          }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_safe_dataframe(df: pd.DataFrame, lang: str = "ar") -> None:
    """
    AR: يعرض جدول البيانات مع مسار احتياطي آمن عند تعذر عمل PyArrow.
    EN: Renders a DataFrame with Markdown/JSON fallback when PyArrow is unavailable.
    """
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except Exception:
        if df.empty:
            st.info("لا توجد بيانات للعرض." if lang == "ar" else "No records to display.")
            return
        st.caption(
            "عرض جدولي احتياطي (تم تجاوز PyArrow بسبب توافق البيئة السحابية)."
            if lang == "ar"
            else "Fallback table view (PyArrow bypassed due to cloud runtime compatibility)."
        )
        try:
            st.markdown(df.to_markdown(index=False))
        except Exception:
            st.json(df.to_dict(orient="records"))


def _render_indicator_override_panel(
    indicator_key: str,
    reference_exposure: Decimal,
    context_code: str,
    currency_unit: str,
    lang: str,
) -> Decimal:
    """
    AR: يعرض لوحة محاكاة مؤشر محكومة علمياً وحفظ التعديلات في طبقة مستقلة.
    EN: Renders a guided indicator override panel that persists scenarios in an isolated layer.
    """
    spec = INDICATOR_REGISTRY[indicator_key]
    is_ar = lang == "ar"
    title = spec["title_ar"] if is_ar else spec["title_en"]
    brief = spec["brief_ar"] if is_ar else spec["brief_en"]
    formula = spec["formula_ar"] if is_ar else spec["formula_en"]
    baseline = Decimal(str(spec["baseline"]))

    with st.expander(f"{'ضبط مؤشر' if is_ar else 'Configure Indicator'}: {title}", expanded=False):
        st.info(
            f"**{'الشرح العلمي' if is_ar else 'Scientific Brief'}:** {brief}\n\n"
            f"**{'المعادلة' if is_ar else 'Formula'}:** `{formula}`"
        )
        m1, m2 = st.columns(2)
        m1.metric(
            "القيمة المعتمدة (للقراءة فقط)" if is_ar else "Verified Baseline (Read-Only)",
            f"{baseline:.2f}{spec['unit']}",
        )
        proposed = Decimal(
            str(
                st.number_input(
                    "القيمة المقترحة للمراجعة" if is_ar else "Proposed Review Value",
                    min_value=float(spec["min_val"]),
                    max_value=float(spec["max_val"]),
                    value=float(spec["baseline"]),
                    step=float(spec["step"]),
                    key=f"num_{indicator_key}",
                )
            )
        )
        delta = proposed - baseline
        estimated_impact = reference_exposure * (delta / Decimal("100"))
        st.caption(
            f"{'الفرق' if is_ar else 'Delta'}: **{delta:+.2f}{spec['unit']}** | "
            f"{'الأثر التقديري' if is_ar else 'Estimated Impact'}: **{_format_num(estimated_impact)} {currency_unit}**"
        )

        if abs(delta) >= Decimal(str(spec["warn_delta"])):
            st.warning(
                "تحذير علمي: الانحراف عن خط الأساس مرتفع؛ يُرجى توثيق المبرر المنهجي بدقة."
                if is_ar
                else "Scientific warning: Large deviation from baseline; document rationale carefully."
            )

        author = st.text_input(
            "المراجع / الخبير" if is_ar else "Reviewer / Author",
            value="د. صفاء قنديل" if is_ar else "Dr. Safaa Kandil",
            key=f"auth_{indicator_key}",
        )
        note = st.text_area("مبرر التعديل (إلزامي للحفظ)" if is_ar else "Rationale (Required to save)", key=f"note_{indicator_key}")
        confirmed = st.checkbox(
            "أقرّ بحفظ هذا التعديل في ملف سيناريوهات مستقل (expert_overrides.jsonl) دون تعديل العقد الأصلي."
            if is_ar
            else "I confirm saving to expert_overrides.jsonl without altering the verified contract.",
            key=f"conf_{indicator_key}",
        )

        if st.button("اعتماد وحفظ السيناريو" if is_ar else "Validate & Save Scenario", key=f"save_{indicator_key}"):
            if not note.strip():
                st.error("يرجى إدخال مبرر علمي قبل الحفظ." if is_ar else "Rationale is required before saving.")
            elif not confirmed:
                st.error("يرجى تفعيل مربع الإقرار أولاً." if is_ar else "Please check the confirmation box first.")
            else:
                saved_disk, mode = _append_expert_override(
                    {
                        "ts": datetime.now(timezone.utc).isoformat(),
                        "context": context_code,
                        "lang": lang,
                        "indicator_key": indicator_key,
                        "baseline_value": str(baseline),
                        "proposed_value": str(proposed),
                        "delta": str(delta),
                        "estimated_impact": str(estimated_impact),
                        "author": author.strip() or "expert",
                        "note": note.strip(),
                        "isolation_mode": "SEPARATED_SCENARIO_ONLY",
                    }
                )
                if saved_disk:
                    st.success(
                        "تم حفظ السيناريو في expert_overrides.jsonl دون المساس بالبيانات الأصلية."
                        if is_ar
                        else "Saved to expert_overrides.jsonl without modifying verified data."
                    )
                else:
                    st.warning(
                        f"تم حفظ السيناريو في جلسة التشغيل الحالية ({mode}) لأن نظام الملفات السحابي للقراءة فقط."
                        if is_ar
                        else f"Saved in active session ({mode}) because the cloud filesystem is read-only."
                    )
        return proposed


# ==============================================================================
# 5. Main Dashboard Entrypoint / نقطة تشغيل اللوحة الرئيسية
# ==============================================================================


def main() -> None:
    """
    AR: ينسّق تهيئة الصفحة، القوائم الجانبية، المؤشرات الحتمية، المحاكاة، والتصدير.
    EN: Orchestrates page setup, sidebar controls, verified KPIs, simulations, and exports.
    """
    st.set_page_config(page_title="AI-A2F-Proj | VDW Decision Compass", layout="wide")

    i18n = _load_json(I18N_PATH)
    contract = _load_json(CONTRACT_PATH)

    lang_options_map = i18n.get("language_selector", {}).get("options", {})
    lang = st.sidebar.radio(
        label=_tr(i18n, "ar", "language_selector", "label", "Language / اللغة"),
        options=["ar", "en"],
        index=0,
        format_func=lambda code: (
            lang_options_map.get(code, {}).get(code)
            if isinstance(lang_options_map.get(code), dict)
            else ("العربية" if code == "ar" else "English")
        ),
        key="a2f_lang",
    )

    supported_contexts = i18n.get("meta", {}).get("supported_contexts", ["EGY", "SAU", "MAR", "MULTI_FX"])
    saved_context = st.session_state.get("selected_context_code", "EGY")
    default_idx = supported_contexts.index(saved_context) if saved_context in supported_contexts else 0

    context_code = st.sidebar.selectbox(
        label=_tr(i18n, lang, "context_selector", "label", "Jurisdiction & Currency Context"),
        options=supported_contexts,
        index=default_idx,
        format_func=lambda c: _get_context_label(i18n, c, lang),
        key=f"a2f_context_{lang}",
    )
    st.session_state["selected_context_code"] = context_code

    board_mode = st.sidebar.radio(
        label="نوع اللوحة" if lang == "ar" else "Dashboard Mode",
        options=["enterprise_board", "policy_ews_board"],
        format_func=lambda k: _tr(i18n, lang, "dashboards_catalog", k, k),
        key="a2f_board_mode",
    )

    st.sidebar.caption(f"Runtime: `{_get_runtime_mode()}`")
    if not _has_openrouter_key():
        st.sidebar.caption(
            "LLM Key: Deterministic Fallback" if lang == "en" else "مفتاح LLM: وضع حتمي احتياطي"
        )

    _apply_direction_css(lang)

    if not contract:
        st.error(f"لم يتم العثور على ملف العقد الحتمي: `{CONTRACT_PATH}`")
        st.info(
            "تأكد من وجود `dar_1100_verified_contract.json` داخل المستودع (المحلي أو المرفوع على Streamlit Cloud)."
            if lang == "ar"
            else "Ensure `dar_1100_verified_contract.json` is present in the repository (local or Streamlit Cloud)."
        )
        st.stop()

    title_text = (
        "AI-A2F-Proj | من المحاسبة الذكية إلى المالية العامة (VDW)"
        if lang == "ar"
        else "AI-A2F-Proj | Accounting to Public Finance (VDW)"
    )
    st.title(title_text)

    gov_note = (
        "نموذج بحث وتطوير تطبيقي ذكي للانتقال من البيانات المحاسبية إلى تقارير تفاعلية في المالية العامة. "
        "توثيق مشترك: د. صفاء قنديل وم. نسرين خالد."
        if lang == "ar"
        else "An applied intelligent R&D prototype for transitioning accounting data into interactive reports in public finance. "
        "Co-documented by Dr. Safaa Kandil and Eng. Nesreen Khaled."
    )
    st.markdown(
        f'<div class="dec-gov-banner">{gov_note}</div>',
        unsafe_allow_html=True,
    )

    meta = contract.get("metadata", {})
    source_name = str(meta.get("source_warehouse") or "dar_smart_cities_1100_fx_public_finance_warehouse")
    accepted_tx = str(meta.get("accepted_transactions") or "1100")
    generated_at = _format_timestamp_minute(meta.get("generated_at") or "N/A")
    currency_unit = _get_currency_label(i18n, context_code, lang)

    st.markdown(
        f'<div class="dec-meta-line">'
        f'{_tr(i18n, lang, "header_meta", "source_label", "Source")}: {source_name} | '
        f'{_tr(i18n, lang, "header_meta", "accepted_tx_label", "Accepted TX")}: {accepted_tx} | '
        f'{_tr(i18n, lang, "header_meta", "generated_at_label", "Generated")}: {generated_at} | '
        f'Context: {_get_context_label(i18n, context_code, lang)}'
        f"</div>",
        unsafe_allow_html=True,
    )

    clusters_data = _extract_fx_clusters(contract)
    total_fx_exposure = sum((_to_decimal(x.get("exposure_egp")) for x in clusters_data), Decimal("0"))

    if board_mode == "policy_ews_board":
        st.subheader(_tr(i18n, lang, "dashboards_catalog", "policy_ews_board", "Sovereign Policy & EWS Board"))
        catalog = i18n.get("deliverables_catalog", {})
        if catalog:
            cat_rows = [
                {
                    "Code": code,
                    "Type": info.get("kind", ""),
                    "Jurisdictions": ", ".join(info.get("jurisdictions", [])),
                    "Title": info.get(lang, info.get("en", code)),
                }
                for code, info in catalog.items()
            ]
            _render_safe_dataframe(pd.DataFrame(cat_rows), lang=lang)
    else:
        verified = contract.get("verified_metrics", {})
        fs = verified.get("financial_statements", {})
        tb_status = verified.get("trial_balance_status", {})
        inc = fs.get("income_statement", {})
        cf = fs.get("cash_flow_statement_direct", {})

        is_balanced = bool(tb_status.get("is_balanced", True))
        variance_val = _to_decimal(tb_status.get("difference_egp"), Decimal("0.00"))
        net_income_val = _to_decimal(inc.get("net_profit_or_loss_egp"), Decimal("0.00"))
        net_cash_val = _to_decimal(cf.get("net_cash_flow_egp"), Decimal("0.00"))

        badge_balanced = _tr(i18n, lang, "status_badges", "balanced" if is_balanced else "unbalanced", "BALANCED")
        badge_profit = _tr(i18n, lang, "status_badges", "profit" if net_income_val >= 0 else "loss", "PROFIT")

        c1, c2, c3 = st.columns(3)
        c1.metric(
            label=_tr(i18n, lang, "kpi_labels", "trial_balance", "Trial Balance"),
            value=badge_balanced,
            delta=f"{_format_num(variance_val)} {currency_unit}",
        )
        c2.metric(
            label=_tr(i18n, lang, "kpi_labels", "net_income", "Net Income"),
            value=f"{_format_num(net_income_val)} {currency_unit}",
            delta=badge_profit,
        )
        c3.metric(
            label=_tr(i18n, lang, "kpi_labels", "net_cash_flow", "Net Cash Flow"),
            value=f"{_format_num(net_cash_val)} {currency_unit}",
        )

        tab_rev, tab_exp, tab_bs, tab_ctrl = st.tabs(
            [
                _tr(i18n, lang, "tabs", "separate_revenues", "Separate Revenues"),
                _tr(i18n, lang, "tabs", "separate_expenses", "Separate Expenses"),
                _tr(i18n, lang, "tabs", "cumulative_balance_sheet", "Cumulative Balance Sheet (Q1-Q4)"),
                _tr(i18n, lang, "tabs", "budget_control_variances", "Budget Control & Variances"),
            ]
        )

        with tab_rev:
            rev_map = _extract_revenue_map(contract)
            coa = i18n.get("accounts_coa", {})
            col_code = _tr(i18n, lang, "revenue_table_columns", "account_code", "Account Code")
            col_name = _tr(i18n, lang, "revenue_table_columns", "account_name", "Account Name")
            col_amt = f'{_tr(i18n, lang, "revenue_table_columns", "amount_egp", "Amount")} ({currency_unit})'
            rows = [
                {col_code: code, col_name: coa.get(code, {}).get(lang) or code, col_amt: _format_num(amt)}
                for code, amt in rev_map.items()
            ]
            rev_df = pd.DataFrame(rows)
            _render_safe_dataframe(rev_df, lang=lang)
            st.download_button(
                label="تصدير الإيرادات CSV (Excel)" if lang == "ar" else "Export Revenues CSV (Excel)",
                data=rev_df.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"VDW_revenues_{context_code}_{lang}.csv",
                mime="text/csv",
            )

        with tab_exp:
            exp_map = _extract_expense_map(contract)
            if exp_map:
                col_code = "رمز الحساب" if lang == "ar" else "Account Code"
                col_amt = f'{"القيمة" if lang == "ar" else "Amount"} ({currency_unit})'
                exp_df = pd.DataFrame([{col_code: k, col_amt: _format_num(v)} for k, v in exp_map.items()])
                _render_safe_dataframe(exp_df, lang=lang)
            else:
                st.info("لا توجد بيانات مصروفات منفصلة." if lang == "ar" else "No separate expenses schedule found.")

        with tab_bs:
            qbs_rows = _extract_quarterly_bs(contract)
            if qbs_rows:
                _render_safe_dataframe(pd.DataFrame(qbs_rows), lang=lang)
            else:
                st.info("لا توجد بيانات مركز مالي ربعي." if lang == "ar" else "No quarterly balance sheet found.")

        with tab_ctrl:
            ctrl_rows = _extract_budget_variance(contract)
            if ctrl_rows:
                _render_safe_dataframe(pd.DataFrame(ctrl_rows), lang=lang)
            else:
                st.info("لا توجد تقارير انحراف موازنة." if lang == "ar" else "No budget control variance report found.")

        st.divider()
        st.subheader("محاكاة صدمة الصرف وضبط المؤشرات المحكوم علمياً" if lang == "ar" else "FX Shock & Guided Indicator Controls")

        shock_pct = st.slider(
            label=_tr(i18n, lang, "fx_simulation", "slider_label", "FX Shock Simulation (%)"),
            min_value=0,
            max_value=50,
            value=20,
            step=1,
        )
        fx_cols = i18n.get("fx_simulation", {}).get("table_columns", {})
        c_cluster = fx_cols.get("cluster", {}).get(lang, "Cluster")
        c_exposure = f'{fx_cols.get("fx_exposure_egp", {}).get(lang, "FX Exposure")} ({currency_unit})'
        c_impact = f'{fx_cols.get("shock_impact_egp", {}).get(lang, "Simulated Shock Impact")} ({currency_unit})'
        clusters_i18n = i18n.get("clusters_i18n", {})
        factor = Decimal(shock_pct) / Decimal("100")

        fx_rows = [
            {
                c_cluster: clusters_i18n.get(str(item.get("cluster", "")), {}).get(lang) or str(item.get("cluster", "")),
                c_exposure: _format_num(_to_decimal(item.get("exposure_egp"))),
                c_impact: _format_num(_to_decimal(item.get("exposure_egp")) * factor),
            }
            for item in clusters_data
        ]
        fx_df = pd.DataFrame(fx_rows)
        _render_safe_dataframe(fx_df, lang=lang)

        _render_indicator_override_panel("FX_SHOCK", total_fx_exposure, context_code, currency_unit, lang)
        _render_indicator_override_panel("INT_RATE", total_fx_exposure, context_code, currency_unit, lang)

    st.divider()
    with st.expander(_tr(i18n, lang, "expert_overlay_and_print", "edit_section", "Expert Overlay & Print")):
        st.caption(_tr(i18n, lang, "expert_overlay_and_print", "overlay_disclaimer", ""))
        recent_overrides = _load_expert_overrides(limit=15)
        if recent_overrides:
            _render_safe_dataframe(pd.DataFrame(recent_overrides), lang=lang)

        p1, p2, p3 = st.columns(3)
        ent_md = _build_print_markdown("enterprise", lang, context_code, currency_unit, contract, recent_overrides)
        min_md = _build_print_markdown("ministry", lang, context_code, currency_unit, contract, recent_overrides)
        p1.download_button(
            label=_tr(i18n, lang, "expert_overlay_and_print", "print_enterprise", "Enterprise Print View"),
            data=ent_md.encode("utf-8-sig"),
            file_name=f"AI-A2F_enterprise_print_{context_code}_{lang}.md",
            mime="text/markdown",
        )
        p2.download_button(
            label=_tr(i18n, lang, "expert_overlay_and_print", "print_ministry", "Ministry of Finance Print View"),
            data=min_md.encode("utf-8-sig"),
            file_name=f"AI-A2F_ministry_print_{context_code}_{lang}.md",
            mime="text/markdown",
        )
        with p3:
            if st.button("طباعة / حفظ كـ PDF" if lang == "ar" else "Print / Save as PDF"):
                components.html("<script>window.parent.print();</script>", height=0)


if __name__ == "__main__":
    main()