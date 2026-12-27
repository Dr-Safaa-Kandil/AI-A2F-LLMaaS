"""
AR: اختبار دخاني شامل (End-to-End Smoke Test) لطبقة الاستدلال والتقارير والحوكمة في مشروع AI-A2F-Proj (DEC-03).
    نشأت فكرة المشروع استجابة لدعوات هاكاثون إمباكت (ITIDA / IMPACT Hackathon في 15-16 ديسمبر 2026)،
    وأُعيد توظيف الجهد كمشروع بحثي تدريبي مستقل بدون أي استخدام لبيانات سيادية مصرية.
    يتحقق السكربت من: وجود كتلة provenance في العقد، حظر البيانات السيادية المصرية، تطابق مفاتيح ar/en،
    توليد التقرير ثنائي اللغة، التعديل الجزئي للخبير، وإخراج نسخ الطباعة.

EN: End-to-end smoke test for the reasoning, RAG, reporting, and governance layer of AI-A2F-Proj (DEC-03).
    Originated from Impact Hackathon invitations (ITIDA, Dec 15-16, 2026) and repurposed into an independent
    R&D/training project with zero use of Egyptian sovereign data.
    Verifies provenance presence, Egyptian sovereign data blocking, AR/EN key parity, bilingual report generation,
    expert section editing, and print-brief exports.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

try:
    from llm.document_rag_pipeline import DocumentRAGPipeline, seed_peer_country_demo_data
except ImportError:
    from document_rag_pipeline import DocumentRAGPipeline, seed_peer_country_demo_data

try:
    from llm.llm_service_client import RemoteModelClient
except ImportError:
    from llm_service_client import RemoteModelClient

try:
    from ui.report_generator import ReportGenerator
except ImportError:
    from report_generator import ReportGenerator

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_existing_file(filename: str, *subdirs: str) -> Path:
    """يبحث عن الملف في جذر المشروع ثم المجلدات الفرعية المحتملة."""
    candidates = [PROJECT_ROOT / filename]
    for sub in subdirs:
        candidates.append(PROJECT_ROOT / sub / filename)
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return PROJECT_ROOT / filename


def _load_json_if_exists(path: Path) -> Dict[str, Any]:
    """
    AR: يقرأ ملف JSON إن وُجد، وإلا يعيد قاموساً فارغاً.
    EN: Loads a JSON file if present; otherwise returns an empty dict.
    """
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def verify_provenance_and_i18n_parity(base_dir: Path) -> None:
    """
    AR: يتحقق من وجود كتلة provenance في العقد الحتمي وتطابق مفاتيح ar/en في عقد الواجهة.
    EN: Verifies provenance fields in dar_1100_verified_contract.json and AR/EN key parity in ui_contract_i18n.json.
    """
    contract_path = _resolve_existing_file("dar_1100_verified_contract.json", "engine", "contracts")
    if not contract_path.exists():
        contract_path = base_dir / "dar_1100_verified_contract.json"
    contract = _load_json_if_exists(contract_path)
    assert contract, f"Missing contract file: {contract_path}"
    provenance = contract.get("provenance", {})
    assert isinstance(provenance, dict) and provenance, "Missing 'provenance' block in contract."
    assert provenance.get("egypt_sovereign_data_used") is False, "egypt_sovereign_data_used must be False."

    i18n_path = _resolve_existing_file("ui_contract_i18n.json", "ui", "contracts")
    if not i18n_path.exists():
        i18n_path = base_dir / "ui_contract_i18n.json"
    i18n = _load_json_if_exists(i18n_path)
    if i18n:
        for section in ("header_meta", "kpi_labels", "status_badges", "tabs", "revenue_table_columns"):
            sec_map = i18n.get(section, {})
            for key, pair in sec_map.items():
                if isinstance(pair, dict):
                    assert "ar" in pair and "en" in pair, f"Missing ar/en key in {section}.{key}"


def verify_egypt_sovereign_block(rag: DocumentRAGPipeline) -> None:
    """
    AR: يتحقق من رفض أي استعلام أو إدخال يطلب بيانات سيادية مصرية.
    EN: Asserts that Egyptian sovereign requests are blocked by DocumentRAGPipeline.
    """
    blocked_triggered = False
    try:
        rag.retrieve_multi_track("test", country_code="EGY")
    except ValueError:
        blocked_triggered = True
    assert blocked_triggered, "Expected ValueError when requesting EGY sovereign context."


def main() -> None:
    """
    AR: ينفّذ الفحوصات الخمسة للاختبار الدخاني ويحفظ التقرير ونسخ الطباعة.
    EN: Executes all smoke checks and persists the bilingual report and print briefs.
    """
    base_dir = PROJECT_ROOT
    output_dir = PROJECT_ROOT / "evidence" if (PROJECT_ROOT / "evidence").exists() else base_dir

    print("=== 0. فحص provenance وحظر البيانات السيادية المصرية وتطابق ar/en ===")
    verify_provenance_and_i18n_parity(base_dir)
    print("OK: provenance verified & i18n keys aligned.")

    print("\n=== 1. فحص إعدادات العميل (OpenAI-compatible / Google AI Studio) ===")
    client = RemoteModelClient()
    print("Configured:", client.is_configured())
    print("Base URL:", client.config.base_url)
    print("Reasoning / Arabic Model:", client.config.reasoning_model)
    print("Embedding Model:", client.config.embedding_model)

    print("\n=== 2. اختبار التضمين الدلالي (Embeddings) ===")
    vectors = client.embed_texts(["تأثير ارتفاع أسعار الفائدة العالمية على خدمة الدين"])
    if vectors and len(vectors) > 0:
        print(f"نجح التضمين! طول المتجه (Dimension): {len(vectors[0])}")
    else:
        print("تعذّر التضمين الخارجي — سيعمل الاسترجاع المحلي كـ Fallback.")

    print("\n=== 3. تجهيز حزمة السياق (RAG Context Pack) ===")
    store_path = _resolve_existing_file("rag_knowledge_store.jsonl", "llm", "data")
    rag = DocumentRAGPipeline(knowledge_store_path=str(store_path))
    verify_egypt_sovereign_block(rag)
    seed_peer_country_demo_data(rag)
    topic = "تحليل تأثير ارتفاع أسعار الفائدة العالمية على خدمة الدين في دولة مناظرة"
    pack = rag.build_decision_compass_pack(
        research_topic=topic,
        country_code="MAR",
        benchmark_country_code="SAU",
    )
    print("عدد المقارنات الزمنية:", len(pack.get("temporal_comparisons", [])))
    print("عدد المصادر الموثّقة:", len(pack.get("verified_citations", [])))

    print("\n=== 4. توليد التقرير ثنائي اللغة والتحقق من تطابق الأقسام ===")
    overrides_path = _resolve_existing_file("expert_overrides.jsonl", "llm", "ui", "data")
    generator = ReportGenerator(client=client, overrides_path=overrides_path)
    report = generator.generate_bilingual_report(pack, deliverable_code="INT_RATE_RPT")
    assert set(report.sections_ar.keys()) == set(report.sections_en.keys()), "AR/EN report section keys mismatch!"
    print("وضع التوليد (Mode):", report.generation_mode)
    print("النموذج المستخدم (Model Used):", report.model_used)
    print("الأقسام العربية:", list(report.sections_ar.keys()))

    print("\n=== 5. اختبار التعديل الجزئي لقسم واحد (Human-in-the-Loop) ===")
    updated = generator.edit_section(
        report=report,
        section_key="executive_summary",
        instruction_ar="اختصر الملخص التنفيذي في جملتين واضحتين مع الحفاظ على الدقة.",
        user_note_ar="مراجعة أولية معتمدة.",
    )
    print("الملخص التنفيذي بعد التعديل (AR):\n", updated.sections_ar["executive_summary"])

    out_path = output_dir / "latest_bilingual_report.json"
    out_path.write_text(json.dumps(updated.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nتم حفظ التقرير الكامل في: {out_path.resolve()}")

    ent_brief = generator.render_print_brief(updated, audience="enterprise_board", lang="ar")
    min_brief = generator.render_print_brief(updated, audience="ministry_of_finance_mar_sau", lang="ar")
    (output_dir / "print_enterprise_ar.md").write_text(ent_brief, encoding="utf-8")
    (output_dir / "print_ministry_mar_sau_ar.md").write_text(min_brief, encoding="utf-8")
    print("تم حفظ نسختي الطباعة (المؤسسة ووزارة المالية).")


if __name__ == "__main__":
    main()