"""
AR: سكريبت تشغيل المحرك الحتمي على المستودع الكامل (1100 معاملة) لمشروع AI-A2F-Proj (DEC-03).
    نشأت فكرة المشروع استجابة لدعوات هاكاثون إمباكت (ITIDA / IMPACT Hackathon في 15-16 ديسمبر 2026)،
    وأُعيد توظيف الجهد كمشروع بحثي تدريبي مستقل بدون أي استخدام لبيانات سيادية مصرية،
    مع الإبقاء على خط الأساس (EGY) وربط مرجعي سيادي بالمغرب (MAR) والسعودية (SAU).
    الوظيفة: قراءة المستودع، التحقق من التوازن، عرض القوائم المالية الختامية،
    وإصدار عقد JSON المعتمد مع بيانات المنشأ والحوكمة للربط بطبقة الاسترجاع المعرفي (RAG).

EN: Deterministic engine runner for the full 1,100-transaction warehouse in AI-A2F-Proj (DEC-03).
    Originated from Impact Hackathon invitations (ITIDA, Dec 15-16, 2026) and repurposed into an independent
    R&D/training project with zero use of Egyptian sovereign data, preserving the EGY baseline while
    linking sovereign reference context to Morocco (MAR) and Saudi Arabia (SAU).
    Role: load warehouse, validate trial balance, print statutory statements, and export the verified JSON
    contract enriched with provenance and multi-entity governance metadata without altering verified metrics.
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict

from dar_smart_cities_1100_engine import (
    compute_trial_balance_and_indicators,
    export_verified_json_contract,
    load_and_validate_warehouse,
)

# AR: تحديد مسارات الملفات بالنسبة لمجلد السكربت لضمان استقرار التشغيل.
# EN: Resolve warehouse and output contract paths relative to this script directory.
BASE_DIR = Path(__file__).resolve().parent
WAREHOUSE_CSV = BASE_DIR / "dar_smart_cities_1100_fx_public_finance_warehouse.csv"
CONTRACT_JSON = BASE_DIR / "dar_1100_verified_contract.json"


def _attach_governance_metadata(contract_path: Path) -> None:
    """
    AR: يلحق كتل provenance وmulti_entity_governance وexpert_overlay_and_print_policy بعقد JSON
        دون تعديل أي رقم داخل verified_metrics.
    EN: Attaches provenance, multi_entity_governance, and expert_overlay_and_print_policy blocks
        to the exported JSON contract while keeping verified_metrics immutable.
    """
    if not contract_path.exists():
        return
    contract: Dict[str, Any] = json.loads(contract_path.read_text(encoding="utf-8"))

    contract.setdefault(
        "provenance",
        {
            "project_id": "AI-A2F-Proj",
            "origin_track": "DEC-03",
            "origin_type": "hackathon_invitation_repurposed_research",
            "inviting_senders": [
                "EgyptFwd@itida.org.eg",
                "impact-hackathon@itida.gov.eg",
            ],
            "invitation_dates": ["2026-12-15", "2026-12-16"],
            "submission_target_date": "2026-12-17",
            "egypt_sovereign_data_used": False,
            "target_sovereign_context": ["MAR", "SAU"],
            "legacy_baseline_kept": "EGY",
        },
    )
    contract.setdefault(
        "multi_entity_governance",
        {
            "group_name_ar": "مؤسسة دار للمدن الذكية",
            "group_name_en": "Dar for Smart Cities",
            "hq_country": "SAU",
            "sovereign_linkage_targets": ["MAR", "SAU"],
            "currency_contexts": {
                "EGY": {"iso": "EGP", "ar": "ج.م", "en": "EGP", "role": "legacy_baseline_preserved"},
                "SAU": {"iso": "SAR", "ar": "ر.س", "en": "SAR", "role": "sovereign_reference"},
                "MAR": {"iso": "MAD", "ar": "د.م", "en": "MAD", "role": "sovereign_budget_linkage"},
                "MULTI_FX": {
                    "iso": "MULTI_FX",
                    "ar": "متعدد العملات (SAR/MAD/EGP/USD)",
                    "en": "Multi-FX (SAR/MAD/EGP/USD)",
                    "role": "consolidated_multinational_view",
                },
            },
            "branches": [
                {"code": "SAU-HQ", "country": "SAU", "currency": "SAR", "role": "reference_sovereign_anchor"},
                {"code": "MAR-BR", "country": "MAR", "currency": "MAD", "role": "sovereign_budget_linkage"},
                {"code": "EGY-BR", "country": "EGY", "currency": "EGP", "role": "legacy_baseline_operations"},
            ],
            "deliverables_catalog": [
                "INT_RATE_RPT",
                "OIL_BUDGET_RPT",
                "INT_RATE_EWS_DASH",
                "OIL_BUDGET_DASH",
                "EXT_DEBT_RPT",
            ],
        },
    )
    contract.setdefault(
        "expert_overlay_and_print_policy",
        {
            "immutable_verified_metrics": True,
            "overrides_store": "expert_overrides.jsonl",
            "dual_dashboard_recommended": True,
            "print_targets": ["enterprise_board", "ministry_of_finance_mar_sau"],
        },
    )

    contract_path.write_text(json.dumps(contract, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    """
    AR: ينفّذ خطوات قراءة المستودع والتحقق والحساب وتصدير العقد المعتمد.
    EN: Runs warehouse loading, validation, deterministic calculations, and verified contract export.
    """
    # AR: 1. قراءة المستودع الكامل وفحص الترتيب الزمني والقيد المزدوج.
    # EN: 1. Load warehouse, validate chronological ordering, and verify double-entry rules.
    valid_rows, rejected_rows = load_and_validate_warehouse(str(WAREHOUSE_CSV))

    print("=== 1. نتيجة الفحص الكامل للمستودع ===")
    print(f"عدد المعاملات المقبولة: {len(valid_rows)}")
    print(f"عدد المعاملات المرفوضة: {len(rejected_rows)}")
    if valid_rows:
        print(f"أقدم تاريخ: {valid_rows[0]['tx_date']} | أحدث تاريخ: {valid_rows[-1]['tx_date']}")

    # AR: 2. عرض أول 5 استثناءات إن وُجدت.
    # EN: 2. Display up to 5 rejected exceptions if any exist.
    if rejected_rows:
        print("\n=== 2. أمثلة على الاستثناءات المرفوضة ===")
        for err in rejected_rows[:5]:
            print(err)

    # AR: 3. حساب ميزان المراجعة ومؤشرات القطاعات وصدمة صرف 20% + القوائم المالية الكاملة.
    # EN: 3. Compute trial balance, cluster indicators, 20% FX shock, and full financial statements.
    results = compute_trial_balance_and_indicators(
        valid_rows,
        fx_shock_percent=Decimal("0.20"),
        include_financial_statements=True,
    )

    print("\n=== 3. حالة توازن ميزان المراجعة (TB) ===")
    print(results["trial_balance_status"])

    # AR: 4. عرض ملخص القوائم المالية الختامية للتحقق قبل الربط بطبقة RAG والموازنة العامة.
    # EN: 4. Print statutory statement summaries prior to RAG and public-finance linkage.
    fs = results.get("financial_statements", {})

    print("\n=== 4. قائمة الدخل (الأرباح / الخسائر) ===")
    print(fs.get("income_statement", {}))

    print(f"عدد بنود الإيرادات المنفصلة: {len(fs.get('separate_revenues_schedule_egp', {}))}")
    print(f"عدد بنود المصروفات المنفصلة: {len(fs.get('separate_expenses_schedule_egp', {}))}")

    print("\n=== 5. قائمة المركز المالي التراكمية في نهاية كل ربع سنة ===")
    for quarter, bs in fs.get("quarterly_balance_sheets", {}).items():
        print(f"  {quarter}: {bs}")

    print("\n=== 6. قائمة التدفق النقدي (الطريقة المباشرة) ===")
    print(fs.get("cash_flow_statement_direct", {}))

    print("\n=== 7. تقرير الرقابة على الموازنة والانحرافات (أول 5 قطاعات) ===")
    for item in fs.get("budget_control_variance_report", [])[:5]:
        print(item)

    # AR: 5. إصدار عقد JSON المعتمد للمستودع الكامل ثم إلحاق بيانات الحوكمة والمنشأ.
    # EN: 5. Export the verified JSON contract, then attach provenance and multi-entity metadata.
    out_file = export_verified_json_contract(
        valid_rows,
        rejected_rows,
        results,
        output_path=str(CONTRACT_JSON),
    )
    _attach_governance_metadata(Path(out_file))
    print(f"\nتم إنشاء عقد JSON المعتمد بنجاح في الملف: {out_file}")


if __name__ == "__main__":
    main()