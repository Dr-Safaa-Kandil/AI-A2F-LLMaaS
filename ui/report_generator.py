"""
AR: مولّد التقارير التحليلية ثنائية اللغة (عربي / إنجليزي) للطبقة الثانية في مشروع AI-A2F-Proj (DEC-03).
    نشأت فكرة المشروع استجابة لدعوات هاكاثون إمباكت (ITIDA / IMPACT Hackathon في 15-16 ديسمبر 2026)،
    وأُعيد توظيف الجهد كمشروع بحثي تدريبي مستقل بدون أي استخدام لبيانات سيادية مصرية،
    مع ربط مرجعي سيادي بالمغرب (MAR) والسعودية (SAU)، ودعم المخرجات الخمسة وطبقة تعديل الخبير والطباعة.

EN: Bilingual analytical report generator (AR/EN) for Layer 2 of AI-A2F-Proj (Accounting to Public Finance — DEC-03).
    Originated from Impact Hackathon invitations (ITIDA, Dec 15-16, 2026) and repurposed into an independent
    R&D/training project with zero use of Egyptian sovereign data, supporting MAR/SAU policy linkage,
    the five deliverables catalog, expert_overrides.jsonl persistence, and dual print-brief exports.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from llm.llm_service_client import RemoteModelClient
except ImportError:
    from llm_service_client import RemoteModelClient

try:
    from ui.overrides_path import get_overrides_path as _get_shared_overrides_path
except ImportError:
    try:
        from overrides_path import get_overrides_path as _get_shared_overrides_path
    except ImportError:
        _get_shared_overrides_path = None

# AR: المسار الافتراضي لطبقة تعديلات الخبير غير المدمّرة (موحّد مع overrides_path.py إن توفر).
# EN: Default path for the non-destructive expert overrides store (unified via overrides_path.py if available).
DEFAULT_OVERRIDES_PATH = (
    _get_shared_overrides_path()
    if callable(_get_shared_overrides_path)
    else Path(__file__).resolve().parent.parent / "llm" / "expert_overrides.jsonl"
)

# AR: فهرس المخرجات الخمسة المعتمدة في المشروع.
# EN: Catalog of the five core project deliverables.
DELIVERABLES_CATALOG: Dict[str, Dict[str, Any]] = {
    "INT_RATE_RPT": {
        "kind": "report",
        "ar": "تقرير تطورات أسعار الفائدة العالمية وانعكاساتها على المالية العامة",
        "en": "Global Interest Rates & Public Finance Impact Report",
    },
    "OIL_BUDGET_RPT": {
        "kind": "report",
        "ar": "تقرير تأثير ارتفاع أسعار النفط العالمية على الموازنة العامة",
        "en": "Oil Price Surge Impact on the General Budget Report",
    },
    "INT_RATE_EWS_DASH": {
        "kind": "dashboard",
        "ar": "لوحة الإنذار المبكر لمخاطر ارتفاع سعر الفائدة وخدمة الدين",
        "en": "Interest Rate Risk & Debt Service Early Warning Dashboard",
    },
    "OIL_BUDGET_DASH": {
        "kind": "dashboard",
        "ar": "لوحة أثر ارتفاع أسعار النفط على الموازنة العامة",
        "en": "Oil Price Surge Impact on the Budget Dashboard",
    },
    "EXT_DEBT_RPT": {
        "kind": "report",
        "ar": "تقرير مؤشرات استدامة الدين الخارجي (المغرب / السعودية)",
        "en": "External Debt Sustainability Indicators Report (MAR / SAU)",
    },
}

REPORT_SECTIONS_SCHEMA: List[Dict[str, str]] = [
    {"key": "title", "ar": "عنوان الموضوع", "en": "Topic Title"},
    {"key": "executive_summary", "ar": "الملخص التنفيذي", "en": "Executive Summary"},
    {"key": "latest_developments", "ar": "أهم التطورات الجديدة", "en": "Key Recent Developments"},
    {"key": "prior_studies", "ar": "ما ورد في الدراسات السابقة", "en": "Prior Studies & Estimates"},
    {"key": "temporal_comparison", "ar": "مقارنة التقديرات عبر الزمن", "en": "Temporal Comparison"},
    {"key": "fiscal_implications", "ar": "التداعيات على المالية العامة", "en": "Public Finance Implications"},
    {"key": "scenarios", "ar": "السيناريوهات المحتملة", "en": "Potential Scenarios"},
    {"key": "risks_opportunities", "ar": "المخاطر والفرص", "en": "Risks & Opportunities"},
    {"key": "knowledge_gaps", "ar": "الفجوات المعرفية", "en": "Knowledge Gaps"},
    {"key": "recommendations", "ar": "التوصيات والبدائل", "en": "Recommendations & Alternatives"},
    {"key": "citations", "ar": "قائمة المصادر والمراجع وأرقام الصفحات", "en": "Sources, References & Page Numbers"},
]


def _validate_target_country(country_code: str) -> None:
    """
    AR: يمنع تمرير سياق سيادي مصري كهدف للتقرير البحثي.
    EN: Prevents using Egyptian sovereign context as a policy report target.
    """
    code = (country_code or "").strip().upper()
    if code in {"EGY", "EGY_SOVEREIGN", "EGY_SOVEREIGN_RAW", "EGY_GOV", "EGY_MOF"}:
        raise ValueError("Egyptian sovereign data is excluded in AI-A2F-Proj reports (use MAR or SAU).")


@dataclass
class BilingualReport:
    """
    AR: بنية التقرير ثنائي اللغة مع دعم رمز المخرج وطبقة تعديلات الخبير.
    EN: Bilingual report structure supporting deliverable codes and expert override layers.
    """

    research_topic: str
    target_country: str
    benchmark_country: Optional[str]
    generation_mode: str
    model_used: Optional[str]
    sections_ar: Dict[str, str]
    sections_en: Dict[str, str]
    notes_ar: List[str]
    deliverable_code: str = "INT_RATE_RPT"
    egypt_sovereign_data_used: bool = False
    overrides_applied: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """
        AR: يحوّل التقرير إلى قاموس JSON قابل للتصدير أو الحفظ.
        EN: Serializes the bilingual report into a JSON-compatible dictionary.
        """
        return {
            "project_id": "AI-A2F-Proj",
            "deliverable_code": self.deliverable_code,
            "egypt_sovereign_data_used": self.egypt_sovereign_data_used,
            "research_topic": self.research_topic,
            "target_country": self.target_country,
            "benchmark_country": self.benchmark_country,
            "generation_mode": self.generation_mode,
            "model_used": self.model_used,
            "sections_ar": self.sections_ar,
            "sections_en": self.sections_en,
            "notes_ar": self.notes_ar,
            "overrides_applied": self.overrides_applied,
        }


class ReportGenerator:
    """
    AR: يولّد التقارير ثنائية اللغة مع Fallback حتمي، وطبقة expert_overrides.jsonl، ونسخ طباعة.
    EN: Generates bilingual reports with deterministic fallback, expert_overrides.jsonl logging, and print views.
    """

    def __init__(
        self,
        client: Optional[RemoteModelClient] = None,
        overrides_path: Optional[Path] = None,
    ) -> None:
        """
        AR: يهيئ مولّد التقارير بعميل النماذج ومسار ملف تعديلات الخبير.
        EN: Initializes the generator with a RemoteModelClient and expert overrides file path.
        """
        self.client = client or RemoteModelClient()
        self.overrides_path = Path(overrides_path) if overrides_path else DEFAULT_OVERRIDES_PATH

    def _append_override_record(self, record: Dict[str, Any]) -> None:
        """
        AR: يلحق سجل تعديل الخبير في ملف JSONL مستقل دون المساس بالأصل.
        EN: Appends an expert override entry to JSONL without mutating verified contract figures.
        """
        self.overrides_path.parent.mkdir(parents=True, exist_ok=True)
        with self.overrides_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def load_overrides_for_deliverable(self, deliverable_code: str) -> List[Dict[str, Any]]:
        """
        AR: يسترجع تعديلات الخبير المرتبطة بمخرج محدد من expert_overrides.jsonl.
        EN: Loads expert overrides matching a given deliverable code from JSONL.
        """
        if not self.overrides_path.exists():
            return []
        out: List[Dict[str, Any]] = []
        for line in self.overrides_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                if rec.get("deliverable_code") in (None, deliverable_code):
                    out.append(rec)
            except json.JSONDecodeError:
                continue
        return out

    @staticmethod
    def _format_citations_ar(citations: List[Dict[str, Any]]) -> str:
        """
        AR: ينسّق قائمة المصادر والمراجع بالعربية مع أرقام الصفحات وتاريخ الاطلاع.
        EN: Formats verified citations in Arabic including page numbers and access dates.
        """
        if not citations:
            return "لا توجد مصادر موثّقة مضافة بعد."
        lines = []
        for c in citations:
            lines.append(
                f"- [{c.get('doc_id')}] {c.get('title_ar')} | الجهة: {c.get('source_org')} | "
                f"صفحة: {c.get('page_number')} | تاريخ الاطلاع: {c.get('access_date')} | {c.get('source_url')}"
            )
        return "\n".join(lines)

    @staticmethod
    def _format_citations_en(citations: List[Dict[str, Any]]) -> str:
        """
        AR: ينسّق قائمة المصادر والمراجع بالإنجليزية مع أرقام الصفحات وتاريخ الاطلاع.
        EN: Formats verified citations in English including page numbers and access dates.
        """
        if not citations:
            return "No verified citations attached yet."
        lines = []
        for c in citations:
            lines.append(
                f"- [{c.get('doc_id')}] {c.get('title_en')} | Org: {c.get('source_org')} | "
                f"Page: {c.get('page_number')} | Accessed: {c.get('access_date')} | {c.get('source_url')}"
            )
        return "\n".join(lines)

    def _build_deterministic_draft(
        self,
        context_pack: Dict[str, Any],
        deliverable_code: str = "INT_RATE_RPT",
    ) -> BilingualReport:
        """
        AR: يبني مسودة تقرير منضبطة وموثّقة من حزمة السياق دون اختلاق أي أرقام.
        EN: Builds a deterministic, grounded draft report from the Context Pack with zero invented metrics.
        """
        topic = context_pack.get("research_topic", "تحليل مالي")
        country = context_pack.get("target_country", "MAR")
        _validate_target_country(country)
        benchmark = context_pack.get("benchmark_country")
        diffs = context_pack.get("temporal_comparisons", [])
        gaps = context_pack.get("knowledge_gaps", [])
        shocks = context_pack.get("scenario_parameters", {}).get("interest_rate_shocks_bps", [0, 100, 200, -50])
        citations = context_pack.get("verified_citations", [])
        deliv_info = DELIVERABLES_CATALOG.get(deliverable_code, DELIVERABLES_CATALOG["INT_RATE_RPT"])

        diff_lines_ar = []
        diff_lines_en = []
        for d in diffs:
            if d.get("status") == "compared":
                b, l = d["baseline"], d["latest"]
                diff_lines_ar.append(
                    f"- {d['metric_key']}: من {b['value']} ({b['period']}) إلى {l['value']} ({l['period']}) | الفارق: {d['delta']}"
                )
                diff_lines_en.append(
                    f"- {d['metric_key']}: from {b['value']} ({b['period']}) to {l['value']} ({l['period']}) | Delta: {d['delta']}"
                )

        gap_lines_ar = [g["message_ar"] for g in gaps] or ["لا توجد فجوات حرجة في المؤشرات المتتبعة."]
        gap_lines_en = [g["message_en"] for g in gaps] or ["No critical gaps in tracked indicators."]

        sections_ar = {
            "title": f"{topic} — {deliv_info['ar']}",
            "executive_summary": f"تقرير تحليلي أولي للدولة المناظرة ({country}) مقارنة بالمرجع ({benchmark or 'غير محدد'}) مع توثيق الفروق الزمنية والسيناريوهات.",
            "latest_developments": "تم تجميع التحديثات الخارجية والهيكلية من حزمة السياق الموثّقة دون اختلاق أرقام.",
            "prior_studies": "تم استرجاع التقديرات السابقة وهيكل الدين المرتبط بالموضوع عبر المسارات المتعددة.",
            "temporal_comparison": "\n".join(diff_lines_ar) or "لا تتوفر مقارنات زمنية كافية.",
            "fiscal_implications": "تعتمد حساسية خدمة الدين على نسبة الديون القابلة لإعادة التسعير وتوقيت التجديد.",
            "scenarios": "نقاط الصدمة المحددة للمحاكاة الكمية (نقطة أساس): " + ", ".join(str(s) for s in shocks),
            "risks_opportunities": "المخاطر: ارتفاع تكلفة التمويل. الفرص: تنويع الآجال وتحسين إدارة السيولة.",
            "knowledge_gaps": "\n".join(gap_lines_ar),
            "recommendations": "تفعيل المحرك الحتمي لحساب الأثر الدقيق لكل سيناريو ومراجعة النتائج بشرياً (Human-in-the-Loop).",
            "citations": self._format_citations_ar(citations),
        }

        sections_en = {
            "title": f"{topic} ({country}) — {deliv_info['en']}",
            "executive_summary": f"Initial analytical brief for peer economy ({country}) vs. benchmark ({benchmark or 'N/A'}) with temporal diffs and scenario hooks.",
            "latest_developments": "External and structural updates aggregated from the verified context pack without fabricating figures.",
            "prior_studies": "Prior estimates and debt structure retrieved via multi-track queries.",
            "temporal_comparison": "\n".join(diff_lines_en) or "Insufficient temporal comparisons.",
            "fiscal_implications": "Debt-service sensitivity depends on repricing share and rollover maturity profile.",
            "scenarios": "Shock points queued for deterministic simulation (bps): " + ", ".join(str(s) for s in shocks),
            "risks_opportunities": "Risks: higher refinancing costs. Opportunities: tenor diversification and cash management.",
            "knowledge_gaps": "\n".join(gap_lines_en),
            "recommendations": "Run the deterministic engine per scenario and apply Human-in-the-Loop verification.",
            "citations": self._format_citations_en(citations),
        }

        return BilingualReport(
            research_topic=topic,
            target_country=country,
            benchmark_country=benchmark,
            generation_mode="deterministic_fallback",
            model_used=None,
            sections_ar=sections_ar,
            sections_en=sections_en,
            notes_ar=["تم توليد المسودة محلياً لعدم توفر اتصال نشط بنقطة نهاية خارجية."],
            deliverable_code=deliverable_code,
        )

    def generate_bilingual_report(
        self,
        context_pack: Dict[str, Any],
        deliverable_code: str = "INT_RATE_RPT",
        apply_saved_overrides: bool = True,
    ) -> BilingualReport:
        """
        AR: يولّد تقريراً ثنائي اللغة عبر النموذج البعيد مع Fallback حتمي وإلحاق تعديلات الخبير المحفوظة.
        EN: Generates a bilingual report via the remote client with deterministic fallback and saved overrides.
        """
        base_report = self._build_deterministic_draft(context_pack, deliverable_code=deliverable_code)

        prompt = (
            "أنت محلل سياسات مالية عامة. أعد صياغة الأقسام التالية للتقرير بصيغة JSON صارمة "
            "بمفتاحين: sections_ar و sections_en بنفس المفاتيح تماماً دون اختلاق أي أرقام جديدة "
            "خارج context_pack مع الحفاظ على التوافق اللغوي بين العربية والإنجليزية:\n"
            + json.dumps(context_pack, ensure_ascii=False)
        )
        res = self.client.chat_completion(
            messages=[
                {"role": "system", "content": "Strict bilingual fiscal policy analyst. Zero fabricated numbers."},
                {"role": "user", "content": prompt},
            ],
            prefer_arabic=True,
            temperature=0.2,
            context_code=f"{base_report.target_country}_{deliverable_code}",
        )
        if not res.get("ok") or not res.get("content"):
            if res.get("error"):
                base_report.notes_ar.append(f"تنبيه الربط الخارجي: {res['error']}")
            report = base_report
        else:
            try:
                raw = res["content"].strip()
                if raw.startswith("```"):
                    raw = raw.strip("`").replace("json", "", 1).strip()
                parsed = json.loads(raw)
                ar_sec = {**base_report.sections_ar, **parsed.get("sections_ar", {})}
                en_sec = {**base_report.sections_en, **parsed.get("sections_en", {})}
                ar_sec["citations"] = base_report.sections_ar["citations"]
                en_sec["citations"] = base_report.sections_en["citations"]
                report = BilingualReport(
                    research_topic=base_report.research_topic,
                    target_country=base_report.target_country,
                    benchmark_country=base_report.benchmark_country,
                    generation_mode="remote_endpoint",
                    model_used=res.get("model_used"),
                    sections_ar=ar_sec,
                    sections_en=en_sec,
                    notes_ar=[f"تم التوليد عبر النموذج: {res.get('model_used')}"],
                    deliverable_code=deliverable_code,
                )
            except Exception:
                base_report.notes_ar.append("تعذّر تحليل JSON من النموذج الخارجي؛ تم الإبقاء على المسودة المنضبطة.")
                report = base_report

        if apply_saved_overrides:
            saved = self.load_overrides_for_deliverable(deliverable_code)
            for ov in saved:
                sec = ov.get("section_key")
                note = ov.get("user_note_ar") or ov.get("note")
                if sec and note:
                    report.sections_ar[sec] = f"{report.sections_ar.get(sec, '')}\n[ملاحظة خبير محفوظة]: {note}".strip()
                    report.sections_en[sec] = f"{report.sections_en.get(sec, '')}\n[Saved expert note]: {note}".strip()
                    report.overrides_applied.append(ov)
        return report

    def edit_section(
        self,
        report: BilingualReport,
        section_key: str,
        instruction_ar: str,
        user_note_ar: Optional[str] = None,
        author: str = "Dr. Safaa",
    ) -> BilingualReport:
        """
        AR: يعدّل أو يعيد صياغة فقرة محددة فقط ويسجّل التعديل في expert_overrides.jsonl دون فقد بقية التقرير.
        EN: Edits or regenerates a single section and persists the edit to expert_overrides.jsonl non-destructively.
        """
        _validate_target_country(report.target_country)
        current_ar = report.sections_ar.get(section_key, "")
        current_en = report.sections_en.get(section_key, "")

        res = self.client.chat_completion(
            messages=[
                {"role": "system", "content": "Edit only the requested section. Return JSON with ar and en keys."},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "section_key": section_key,
                            "instruction_ar": instruction_ar,
                            "user_note_ar": user_note_ar or "",
                            "current_ar": current_ar,
                            "current_en": current_en,
                        },
                        ensure_ascii=False,
                    ),
                },
            ],
            prefer_arabic=True,
            temperature=0.2,
            context_code=f"{report.target_country}_{report.deliverable_code}",
        )

        override_record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "deliverable_code": report.deliverable_code,
            "section_key": section_key,
            "instruction_ar": instruction_ar,
            "user_note_ar": user_note_ar or "",
            "author": author,
        }
        self._append_override_record(override_record)
        report.overrides_applied.append(override_record)

        if res.get("ok") and res.get("content"):
            try:
                raw = res["content"].strip()
                if raw.startswith("```"):
                    raw = raw.strip("`").replace("json", "", 1).strip()
                parsed = json.loads(raw)
                if "ar" in parsed:
                    report.sections_ar[section_key] = parsed["ar"]
                if "en" in parsed:
                    report.sections_en[section_key] = parsed["en"]
                report.notes_ar.append(f"تم تحديث القسم ({section_key}) عبر {res.get('model_used')}.")
                return report
            except Exception:
                pass

        if user_note_ar:
            report.sections_ar[section_key] = f"{current_ar}\n[ملاحظة مراجع]: {user_note_ar}".strip()
            report.sections_en[section_key] = f"{current_en}\n[Reviewer note]: {user_note_ar}".strip()
        report.notes_ar.append(f"تم إلحاق الملاحظة بالقسم ({section_key}) محلياً دون فقد بقية التقرير.")
        return report

    @staticmethod
    def render_print_brief(
        report: BilingualReport,
        audience: str = "enterprise_board",
        lang: str = "ar",
    ) -> str:
        """
        AR: يولّد نسخة Markdown جاهزة للطباعة لمجلس إدارة المؤسسة أو لوزارتي المالية (MAR / SAU).
        EN: Renders a print-ready Markdown brief for the Enterprise Board or Ministries of Finance (MAR/SAU).
        """
        sections = report.sections_ar if lang == "ar" else report.sections_en
        header = (
            ("نسخة الطباعة — مجلس إدارة المؤسسة" if audience == "enterprise_board" else "نسخة الطباعة — وزارة المالية (MAR / SAU)")
            if lang == "ar"
            else ("Print View — Enterprise Board" if audience == "enterprise_board" else "Print View — Ministry of Finance (MAR / SAU)")
        )
        lines = [
            f"# {header}",
            "- **Project:** AI-A2F-Proj (DEC-03)",
            f"- **Deliverable:** `{report.deliverable_code}`",
            f"- **Target / Benchmark:** `{report.target_country}` / `{report.benchmark_country or 'N/A'}`",
            "- **Egyptian Sovereign Data Used:** `False`",
            "",
        ]
        for item in REPORT_SECTIONS_SCHEMA:
            key = item["key"]
            heading = item["ar"] if lang == "ar" else item["en"]
            lines.append(f"## {heading}")
            lines.append(sections.get(key, ""))
            lines.append("")
        return "\n".join(lines).strip()