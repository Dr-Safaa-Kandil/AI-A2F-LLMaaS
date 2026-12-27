# ==============================================================================
# اختبار pytest مستقل لدالة build_financial_statements
# المشروع: بوصلة القرار (DEC-03) — دار للمدن الذكية
# الوظيفة: التحقق الآلي من القوائم المالية الختامية وتقرير الرقابة على الموازنة
#          (قائمة الدخل، المركز المالي التراكمي Q1-Q4، التدفق النقدي، الانحرافات)
# ==============================================================================

from datetime import date
from decimal import Decimal
from pathlib import Path

try:
    from engine.dar_smart_cities_1100_engine import (
        build_financial_statements,
        classify_account_code,
        compute_trial_balance_and_indicators,
        load_and_validate_warehouse,
    )
except ImportError:
    from dar_smart_cities_1100_engine import (
        build_financial_statements,
        classify_account_code,
        compute_trial_balance_and_indicators,
        load_and_validate_warehouse,
    )

WAREHOUSE_FILENAME = "dar_smart_cities_1100_fx_public_finance_warehouse.csv"


def _resolve_warehouse_csv_path() -> Path | None:
    """البحث عن ملف المستودع في المسارات المعتمدة داخل المشروع."""
    project_root = Path(__file__).resolve().parent.parent
    candidates = [
        project_root / "engine" / WAREHOUSE_FILENAME,
        project_root / WAREHOUSE_FILENAME,
        project_root / "data" / WAREHOUSE_FILENAME,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def test_classify_account_code_prefixes():
    """التحقق من تصنيف شجرة الحسابات حسب البادئة القياسية."""
    assert classify_account_code("1010") == "ASSET"
    assert classify_account_code("2010") == "LIABILITY"
    assert classify_account_code("3010") == "EQUITY"
    assert classify_account_code("4010") == "REVENUE"
    assert classify_account_code("5010") == "EXPENSE"
    assert classify_account_code("9000") == "UNCLASSIFIED"


def test_build_financial_statements_full_cycle():
    """
    اختبار دورة محاسبية مصطنعة تغطي Q1 وQ2 وQ3 وQ4 مع التحقق من:
    - فصل الإيرادات والمصروفات وقائمة الدخل
    - توازن المركز المالي التراكمي في نهاية كل ربع سنة
    - التدفق النقدي بالطريقة المباشرة
    - تقرير الرقابة على الموازنة والانحرافات
    """
    sample_rows = [
        # Q1: تأسيس نقدي (1010 أصول نقدية) مقابل رأس مال (3010 حقوق ملكية)
        {
            "tx_id": "TX-Q1-1",
            "tx_date": date(2026, 2, 10),
            "fiscal_quarter": "Q1",
            "entity_name": "Dar",
            "project_cluster": "Cluster A",
            "debit_account_code": "1010",
            "credit_account_code": "3010",
            "amount_egp": Decimal("1000.00"),
            "planned_budget_egp": Decimal("1000.00"),
            "fx_currency": "EGP",
            "spot_fx_rate_egp": Decimal("1.00"),
            "ifrs_ias_standard": "IAS 1",
        },
        # Q2: تحصيل إيراد نقدي (1010 مدين / 4010 دائن)
        {
            "tx_id": "TX-Q2-1",
            "tx_date": date(2026, 5, 5),
            "fiscal_quarter": "Q2",
            "entity_name": "Dar",
            "project_cluster": "Cluster A",
            "debit_account_code": "1010",
            "credit_account_code": "4010",
            "amount_egp": Decimal("500.00"),
            "planned_budget_egp": Decimal("400.00"),
            "fx_currency": "EGP",
            "spot_fx_rate_egp": Decimal("1.00"),
            "ifrs_ias_standard": "IFRS 15",
        },
        # Q3: سداد مصروف نقدي (5010 مدين / 1010 دائن)
        {
            "tx_id": "TX-Q3-1",
            "tx_date": date(2026, 8, 12),
            "fiscal_quarter": "Q3",
            "entity_name": "Dar",
            "project_cluster": "Cluster B",
            "debit_account_code": "5010",
            "credit_account_code": "1010",
            "amount_egp": Decimal("200.00"),
            "planned_budget_egp": Decimal("250.00"),
            "fx_currency": "EGP",
            "spot_fx_rate_egp": Decimal("1.00"),
            "ifrs_ias_standard": "IAS 1",
        },
        # Q4: إثبات التزام مقابل مصروف (5020 مدين / 2010 دائن)
        {
            "tx_id": "TX-Q4-1",
            "tx_date": date(2026, 11, 20),
            "fiscal_quarter": "Q4",
            "entity_name": "Dar",
            "project_cluster": "Cluster B",
            "debit_account_code": "5020",
            "credit_account_code": "2010",
            "amount_egp": Decimal("100.00"),
            "planned_budget_egp": Decimal("100.00"),
            "fx_currency": "EGP",
            "spot_fx_rate_egp": Decimal("1.00"),
            "ifrs_ias_standard": "IAS 37",
        },
    ]

    stmts = build_financial_statements(sample_rows)

    # 1. الإيرادات والمصروفات المنفصلة + قائمة الدخل
    assert stmts["separate_revenues_schedule_egp"] == {"4010": "500.00"}
    assert stmts["separate_expenses_schedule_egp"] == {
        "5010": "200.00",
        "5020": "100.00",
    }
    assert stmts["income_statement"] == {
        "total_revenues_egp": "500.00",
        "total_expenses_egp": "300.00",
        "net_profit_or_loss_egp": "200.00",
        "result_status": "PROFIT",
    }

    # 2. المركز المالي التراكمي في نهاية كل ربع سنة (Q1 - Q4)
    qbs = stmts["quarterly_balance_sheets"]
    assert set(qbs.keys()) == {"2026-Q1", "2026-Q2", "2026-Q3", "2026-Q4"}
    for quarter, sheet in qbs.items():
        assert sheet["is_balanced"] is True, f"اختلال توازن المركز المالي في {quarter}"
        assert sheet["balance_difference_egp"] == "0.00"

    assert qbs["2026-Q1"]["total_assets_egp"] == "1000.00"
    assert qbs["2026-Q2"]["total_assets_egp"] == "1500.00"
    assert qbs["2026-Q3"]["total_assets_egp"] == "1300.00"
    assert qbs["2026-Q4"]["total_assets_egp"] == "1300.00"

    # 3. التدفق النقدي (الطريقة المباشرة)
    assert stmts["cash_flow_statement_direct"] == {
        "cash_inflows_egp": "1500.00",
        "cash_outflows_egp": "200.00",
        "net_cash_flow_egp": "1300.00",
    }

    # 4. تقرير الرقابة على الموازنة والانحرافات
    variance_map = {
        item["project_cluster"]: item
        for item in stmts["budget_control_variance_report"]
    }
    assert variance_map["Cluster A"]["variance_egp"] == "100.00"
    assert variance_map["Cluster B"]["variance_egp"] == "-50.00"


def test_warehouse_1100_financial_statements_integration():
    """اختبار تكاملي على المستودع الكامل (1100 معاملة) للتحقق من توازن الأرباع الأربعة."""
    csv_path = _resolve_warehouse_csv_path()
    if csv_path is None:
        return

    valid_rows, rejected_rows = load_and_validate_warehouse(str(csv_path))
    assert len(valid_rows) == 1100
    assert len(rejected_rows) == 0

    results = compute_trial_balance_and_indicators(valid_rows, include_financial_statements=True)
    stmts = results["financial_statements"]

    assert results["trial_balance_status"]["is_balanced"] is True
    assert stmts["income_statement"]["result_status"] == "PROFIT"
    assert set(stmts["quarterly_balance_sheets"].keys()) == {
        "2026-Q1",
        "2026-Q2",
        "2026-Q3",
        "2026-Q4",
    }
    for quarter, sheet in stmts["quarterly_balance_sheets"].items():
        assert sheet["is_balanced"] is True, f"الربع {quarter} غير متوازن"
    assert len(stmts["budget_control_variance_report"]) == 4