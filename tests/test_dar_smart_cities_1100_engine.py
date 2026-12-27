# ==============================================================================
# المشروع: بوصلة القرار (DEC-03) — مؤشرات تحليلية ذكية للمالية العامة
# الملف: اختبارات ضمان الجودة الآلية (QA Unit Tests) عبر pytest
# المراجع المعتمدة (الشريحة 7):
#   - IFRS (International Financial Reporting Standards)
#   - IPSASB (Public Sector Accounting Standards Board)
#   - MoF (Egyptian Ministry of Finance) | CBE (Central Bank of Egypt)
#   - CAPMAS (Central Agency for Public Mobilization & Statistics)
#   - Ruff (فحص وتنسيق الكود) | LM Evaluation Harness (لتقييم طبقة RAG لاحقاً)
#   - RAG Paper: arXiv:2005.11401 | Qwen3 Open-Source Repository
# التوثيق: د. صفاء رزق قنديل | مراجعة وتدقيق الكود: م. نسرين خالد
# ==============================================================================

import json
from decimal import Decimal
from pathlib import Path

try:
    from engine.dar_smart_cities_1100_engine import (
        compute_trial_balance_and_indicators,
        export_verified_json_contract,
        load_and_validate_warehouse,
    )
except ImportError:
    from dar_smart_cities_1100_engine import (
        compute_trial_balance_and_indicators,
        export_verified_json_contract,
        load_and_validate_warehouse,
    )

# الترويسة القياسية المطابقة لمستودع دار للمدن الذكية
CSV_HEADER = (
    "tx_id,tx_date,fiscal_quarter,entity_name,capital_structure,project_cluster,"
    "building_ref,pmi_domain_en,pmi_domain_ar,tx_type,tx_description_ar,"
    "indicator_pillar,ifrs_ias_standard,debit_account_code,debit_account_ar,"
    "debit_account_en,credit_account_code,credit_account_ar,credit_account_en,"
    "amount_egp,planned_budget_egp,budget_variance_egp,budget_execution_pct,"
    "fx_currency,budgeted_fx_rate_egp,spot_fx_rate_egp,amount_fx,is_fx_exposed,"
    "stress_scenario,stressed_fx_rate_egp,stressed_amount_egp,"
    "fx_sensitivity_delta_egp,fx_exposure_index,operating_cash_impact_egp,"
    "contingent_liability_egp,energy_storage_kwh,iot_active_nodes,"
    "human_role_ar,human_role_en,human_stage,deterministic_balance_check,"
    "audit_trail_status\n"
)


def _write_temp_csv(tmp_path: Path, rows: list[str]) -> str:
    """دالة مساعدة لإنشاء ملف CSV مؤقت أثناء تنفيذ اختبارات pytest."""
    csv_file = tmp_path / "temp_warehouse.csv"
    csv_file.write_text(CSV_HEADER + "\n".join(rows) + "\n", encoding="utf-8")
    return str(csv_file)


# ------------------------------------------------------------------------------
# 1. اختبار الترتيب الزمني والتوازن المحاسبي (وفق IFRS & IPSASB)
# ------------------------------------------------------------------------------
def test_chronological_order_and_trial_balance(tmp_path: Path):
    rows = [
        "DSC-T1,8/10/2026,Q3-2026,دار للمدن الذكية,Domestic + Foreign,Solar,BLD-1,Cost,تكلفة,OPEX,وصف,مالي,IAS 16,5101,مصروف,Exp,1101,نقدية,Cash,10000,12000,-2000,83.33,EGP,1,1,10000,FALSE,None,1,10000,0,0,0,0,0,0,محاسب,Acc,Stage1,TRUE,OK",
        "DSC-T2,1/5/2026,Q1-2026,دار للمدن الذكية,Domestic + Foreign,Solar,BLD-2,Cost,تكلفة,OPEX,وصف,مالي,IFRS 15,5102,مصروف,Exp,1102,نقدية,Cash,5000,5000,0,100,USD,48,50,100,TRUE,Shock,60,6000,1000,0.2,0,0,0,0,محاسب,Acc,Stage1,TRUE,OK",
    ]
    csv_path = _write_temp_csv(tmp_path, rows)
    valid, rejected = load_and_validate_warehouse(csv_path)

    assert len(valid) == 2
    assert len(rejected) == 0
    # التأكد من أن القيد الأقدم (يناير) يسبق القيد الأحدث (أغسطس)
    assert str(valid[0]["tx_date"]) == "2026-01-05"
    assert str(valid[1]["tx_date"]) == "2026-08-10"

    results = compute_trial_balance_and_indicators(valid)
    tb = results["trial_balance_status"]
    assert tb["is_balanced"] is True
    assert tb["difference_egp"] == "0.00"
    assert tb["total_debit_egp"] == "15000.00"


# ------------------------------------------------------------------------------
# 2. اختبار رفض العملة المفقودة (وفق متطلبات الإفصاح لـ CBE & MoF)
# ------------------------------------------------------------------------------
def test_reject_missing_currency(tmp_path: Path):
    rows = [
        "DSC-NOCUR,2/10/2026,Q1-2026,دار للمدن الذكية,Domestic,Smart,BLD-3,Cost,تكلفة,OPEX,وصف,مالي,IAS 21,5101,مصروف,Exp,1101,نقدية,Cash,3000,3000,0,100,,1,1,3000,FALSE,None,1,3000,0,0,0,0,0,0,محاسب,Acc,Stage1,TRUE,OK"
    ]
    csv_path = _write_temp_csv(tmp_path, rows)
    valid, rejected = load_and_validate_warehouse(csv_path)

    assert len(valid) == 0
    assert len(rejected) == 1
    assert "fx_currency" in rejected[0]["reason"]


# ------------------------------------------------------------------------------
# 3. اختبار رفض القيد غير المتوازن وتطابق حساب المدين مع الدائن
# ------------------------------------------------------------------------------
def test_reject_unbalanced_or_same_account(tmp_path: Path):
    rows = [
        # قيد موسوم كغير متوازن
        "DSC-UNBAL,3/1/2026,Q1-2026,دار للمدن الذكية,Domestic,Smart,BLD-4,Cost,تكلفة,OPEX,وصف,مالي,IAS 1,5101,مصروف,Exp,1101,نقدية,Cash,2000,2000,0,100,EGP,1,1,2000,FALSE,None,1,2000,0,0,0,0,0,0,محاسب,Acc,Stage1,FALSE,ERR",
        # قيد حسابه المدين يطابق حسابه الدائن
        "DSC-SAME,3/2/2026,Q1-2026,دار للمدن الذكية,Domestic,Smart,BLD-5,Cost,تكلفة,OPEX,وصف,مالي,IAS 1,5101,مصروف,Exp,5101,مصروف,Exp,2000,2000,0,100,EGP,1,1,2000,FALSE,None,1,2000,0,0,0,0,0,0,محاسب,Acc,Stage1,TRUE,OK",
    ]
    csv_path = _write_temp_csv(tmp_path, rows)
    valid, rejected = load_and_validate_warehouse(csv_path)

    assert len(valid) == 0
    assert len(rejected) == 2


# ------------------------------------------------------------------------------
# 4. اختبار حساب صدمة سعر الصرف (+20%) وتضمين عقد JSON لطبقة RAG
# ------------------------------------------------------------------------------
def test_fx_shock_20pct_and_json_contract(tmp_path: Path):
    rows = [
        "DSC-FX,4/1/2026,Q2-2026,دار للمدن الذكية,Foreign,3D Printing,BLD-6,Risk,مخاطر,CAPEX,وصف,استثماري,IAS 21,1201,أصل,Asset,2101,مورد,Vendor,100000,80000,20000,125,USD,48,50,2000,TRUE,Shock,60,120000,20000,0.2,0,0,0,0,محاسب,Acc,Stage1,TRUE,OK"
    ]
    csv_path = _write_temp_csv(tmp_path, rows)
    valid, rejected = load_and_validate_warehouse(csv_path)
    results = compute_trial_balance_and_indicators(valid, fx_shock_percent=Decimal("0.20"))

    cluster = results["cluster_indicators"]["3D Printing"]
    assert cluster["fx_exposed_egp"] == "100000.00"
    assert cluster["fx_shock_impact_20pct_egp"] == "20000.00"
    assert "IAS 21" in cluster["ifrs_ias_standards"]

    out_json = tmp_path / "contract_test.json"
    export_verified_json_contract(valid, rejected, results, output_path=str(out_json))
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["metadata"]["accepted_transactions"] == 1
    assert data["verified_metrics"]["trial_balance_status"]["is_balanced"] is True