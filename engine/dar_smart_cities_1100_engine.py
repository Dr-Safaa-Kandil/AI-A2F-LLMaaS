"""
AR: المحرك الحتمي (الطبقة الأولى) لمشروع AI-A2F-Proj (من المحاسبة الذكية إلى المالية العامة — DEC-03).
    نشأت فكرة المشروع استجابة لدعوات هاكاثون إمباكت (ITIDA / IMPACT Hackathon في 15-16 ديسمبر 2026)،
    وأُعيد توظيف الجهد كمشروع بحثي تدريبي مستقل بدون أي استخدام لبيانات سيادية مصرية،
    مع الإبقاء على خط الأساس (EGY) وربط مرجعي سيادي بالمغرب (MAR) والسعودية (SAU).
    الوظيفة: قراءة المستودع (1100 معاملة)، التحقق من التوازن، استخراج القوائم المالية،
    وإصدار عقد JSON المعتمد ليكون المصدر الرقمي الوحيد للطبقة الثانية (RAG & LLM).

EN: Layer 1 Deterministic Python Engine for AI-A2F-Proj (Accounting to Public Finance — DEC-03).
    Originated from Impact Hackathon invitations (ITIDA, Dec 15-16, 2026) and repurposed into an independent
    R&D/training project with zero use of Egyptian sovereign data, preserving the EGY baseline while
    linking sovereign reference context to Morocco (MAR) and Saudi Arabia (SAU).
    Role: validate the 1,100-row warehouse, verify double-entry balance, build statutory statements,
    and export the verified JSON contract as the sole numeric source for Layer 2 (RAG & LLM).
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


# ------------------------------------------------------------------------------
# AR: 1. دالة قراءة ملف CSV والتحقق من سلامة الأعمدة الفعلية والعملة والقيد المزدوج
# EN: 1. CSV warehouse loader & double-entry / schema / FX validation
# ------------------------------------------------------------------------------
def load_and_validate_warehouse(csv_path: str) -> Tuple[List[Dict], List[Dict]]:
    """
    AR: تقرأ مستودع بيانات دار للمدن الذكية بأسماء أعمدته الفعلية وتعيد (المقبولة المرتبة زمنياً، المرفوضة).
    EN: Reads the Dar for Smart Cities CSV warehouse and returns (chronologically sorted valid rows, rejected rows).
    """
    valid_rows: List[Dict] = []
    rejected_rows: List[Dict] = []
    seen_tx_ids = set()

    # AR: الحقول الإلزامية المطابقة حرفياً لصف العناوين في ملف warehouse الفعلي.
    # EN: Mandatory column headers matching the warehouse CSV schema.
    required_fields = [
        "tx_id",
        "tx_date",
        "fiscal_quarter",
        "entity_name",
        "project_cluster",
        "debit_account_code",
        "credit_account_code",
        "amount_egp",
        "planned_budget_egp",
        "fx_currency",
        "spot_fx_rate_egp",
    ]

    with open(csv_path, mode="r", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        for row_num, row in enumerate(reader, start=2):
            # AR: التحقق من وجود كافة الحقول الإلزامية وعدم فراغها.
            # EN: Validate presence and non-emptiness of all required fields.
            missing = [f for f in required_fields if not row.get(f, "").strip()]
            if missing:
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": row.get("tx_id", "UNKNOWN").strip(),
                        "reason": f"حقول إلزامية مفقودة: {', '.join(missing)}",
                    }
                )
                continue

            tx_id = row["tx_id"].strip()
            # AR: منع تكرار رقم المعاملة الفريد.
            # EN: Reject duplicate transaction IDs.
            if tx_id in seen_tx_ids:
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": tx_id,
                        "reason": "معاملة مكررة (tx_id موجود مسبقاً)",
                    }
                )
                continue

            # AR: التحقق من صحة صيغة التاريخ (يدعم MM/DD/YYYY و YYYY-MM-DD و DD/MM/YYYY).
            # EN: Parse dates across supported formats (MM/DD/YYYY, YYYY-MM-DD, DD/MM/YYYY).
            raw_date = row["tx_date"].strip()
            parsed_date = None
            for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d/%m/%Y"):
                try:
                    parsed_date = datetime.strptime(raw_date, fmt).date()
                    break
                except ValueError:
                    continue

            if parsed_date is None:
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": tx_id,
                        "reason": f"صيغة تاريخ غير صالحة: {raw_date}",
                    }
                )
                continue

            # AR: تحويل القيم المالية باستخدام Decimal لضمان الدقة المحاسبية التامة.
            # EN: Convert numeric fields to Decimal for exact accounting precision.
            try:
                amount_egp = Decimal(row["amount_egp"].strip())
                planned_budget_egp = Decimal(row["planned_budget_egp"].strip())
                spot_fx_rate_egp = Decimal(row["spot_fx_rate_egp"].strip())
            except InvalidOperation:
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": tx_id,
                        "reason": "قيمة رقمية غير صالحة في amount_egp أو planned_budget_egp أو spot_fx_rate_egp",
                    }
                )
                continue

            # AR: التحقق من منطقية المبالغ وأسعار الصرف.
            # EN: Validate positive amounts and spot FX rates.
            if amount_egp <= Decimal("0"):
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": tx_id,
                        "reason": f"مبلغ القيد غير صالح (يجب أن يكون أكبر من الصفر): {amount_egp}",
                    }
                )
                continue

            if spot_fx_rate_egp <= Decimal("0"):
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": tx_id,
                        "reason": f"سعر الصرف الفوري غير صالح: {spot_fx_rate_egp}",
                    }
                )
                continue

            # AR: التحقق من عدم تطابق حساب المدين مع حساب الدائن في نفس القيد.
            # EN: Reject self-balancing entries where debit equals credit account.
            debit_acc = row["debit_account_code"].strip()
            credit_acc = row["credit_account_code"].strip()
            if debit_acc == credit_acc:
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": tx_id,
                        "reason": f"خطأ محاسبي: حساب المدين يطابق حساب الدائن ({debit_acc})",
                    }
                )
                continue

            # AR: التحقق من فحص التوازن الحتمي الموجود في الملف إن وُجدت قيمته.
            # EN: Respect explicit deterministic_balance_check rejection flags if present.
            balance_flag = row.get("deterministic_balance_check", "").strip().upper()
            if balance_flag in {"FALSE", "0", "UNBALANCED", "ERROR"}:
                rejected_rows.append(
                    {
                        "row": row_num,
                        "tx_id": tx_id,
                        "reason": f"القيد موسوم كغير متوازن في deterministic_balance_check ({balance_flag})",
                    }
                )
                continue

            # AR: حفظ السجل النظيف والمعتمد مع الحقول الوصفية الداعمة لطبقة RAG.
            # EN: Store validated record along with descriptive metadata for RAG.
            seen_tx_ids.add(tx_id)
            valid_rows.append(
                {
                    "tx_id": tx_id,
                    "tx_date": parsed_date,
                    "fiscal_quarter": row["fiscal_quarter"].strip(),
                    "entity_name": row["entity_name"].strip(),
                    "capital_structure": row.get("capital_structure", "").strip(),
                    "project_cluster": row["project_cluster"].strip(),
                    "building_ref": row.get("building_ref", "").strip(),
                    "pmi_domain_en": row.get("pmi_domain_en", "").strip(),
                    "pmi_domain_ar": row.get("pmi_domain_ar", "").strip(),
                    "indicator_pillar": row.get("indicator_pillar", "").strip(),
                    "ifrs_ias_standard": row.get("ifrs_ias_standard", "").strip(),
                    "debit_account_code": debit_acc,
                    "credit_account_code": credit_acc,
                    "amount_egp": amount_egp,
                    "planned_budget_egp": planned_budget_egp,
                    "fx_currency": row["fx_currency"].strip().upper(),
                    "spot_fx_rate_egp": spot_fx_rate_egp,
                    "is_fx_exposed": row.get("is_fx_exposed", "").strip(),
                    "stress_scenario": row.get("stress_scenario", "").strip(),
                }
            )

    # AR: الترتيب الزمني التصاعدي الصارم حسب التاريخ ثم رقم المعاملة.
    # EN: Sort accepted rows strictly by transaction date then tx_id.
    valid_rows.sort(key=lambda x: (x["tx_date"], x["tx_id"]))
    return valid_rows, rejected_rows


# ------------------------------------------------------------------------------
# AR: 2. دوال مساعدة لتصنيف شجرة الحسابات (COA) واستخراج القوائم المالية الختامية
# EN: 2. Chart-of-Accounts classification & quarter normalization helpers
# ------------------------------------------------------------------------------
def classify_account_code(account_code: str) -> str:
    """
    AR: تصنّف كود الحساب وفق الرقم الأول من شجرة الحسابات القياسية (1..5).
    EN: Classifies COA account codes by first digit (1=ASSET, 2=LIABILITY, 3=EQUITY, 4=REVENUE, 5=EXPENSE).
    """
    code = str(account_code).strip()
    if not code:
        return "UNCLASSIFIED"
    mapping = {
        "1": "ASSET",
        "2": "LIABILITY",
        "3": "EQUITY",
        "4": "REVENUE",
        "5": "EXPENSE",
    }
    return mapping.get(code[0], "UNCLASSIFIED")


def _normalize_quarter(row: Dict) -> str:
    """
    AR: تُعيد الربع المالي بصيغة موحدة (مثال: 2026-Q1) اعتماداً على حقل tx_date.
    EN: Normalizes transaction date into YYYY-QN quarter format.
    """
    tx_date = row["tx_date"]
    q = (tx_date.month - 1) // 3 + 1
    return f"{tx_date.year}-Q{q}"


def _q2(val: Decimal) -> str:
    """
    AR: دالة مساعدة لتقريب Decimal إلى منزلتين عشريتين كنص.
    EN: Rounds a Decimal to two decimal places as a string.
    """
    return str(val.quantize(Decimal("0.01")))


# ------------------------------------------------------------------------------
# AR: 3. دالة استخراج القوائم المالية الكاملة وتقرير الرقابة على الموازنة
# EN: 3. Statutory financial statements & budget control variance builder
# ------------------------------------------------------------------------------
def build_financial_statements(
    valid_rows: List[Dict],
    cash_account_prefixes: Tuple[str, ...] = ("10", "11"),
) -> Dict:
    """
    AR: تستخرج القوائم المالية الختامية وتقرير الرقابة على الموازنة من المعاملات المعتمدة.
    EN: Builds income statement, separate schedules, quarterly balance sheets, cash flow, and budget variance.
    """
    revenues: Dict[str, Decimal] = defaultdict(Decimal)
    expenses: Dict[str, Decimal] = defaultdict(Decimal)

    # AR: تحديد جميع الأرباع المالية الموجودة في البيانات وترتيبها زمنياً.
    # EN: Collect and sort all fiscal quarters present in valid rows.
    all_quarters = sorted({_normalize_quarter(r) for r in valid_rows})
    quarterly_bs = {
        q: {
            "assets": Decimal("0"),
            "liabilities": Decimal("0"),
            "equity": Decimal("0"),
        }
        for q in all_quarters
    }

    cash_inflows = Decimal("0")
    cash_outflows = Decimal("0")

    budget_by_cluster = defaultdict(
        lambda: {"planned_egp": Decimal("0"), "actual_egp": Decimal("0")}
    )

    for row in valid_rows:
        amount = row["amount_egp"]
        planned = row["planned_budget_egp"]
        debit_acc = row["debit_account_code"]
        credit_acc = row["credit_account_code"]
        tx_q = _normalize_quarter(row)
        cluster = row["project_cluster"]

        budget_by_cluster[cluster]["planned_egp"] += planned
        budget_by_cluster[cluster]["actual_egp"] += amount

        # AR: معالجة طرف المدين (Debit) وطرف الدائن (Credit) في كل قيد.
        # EN: Post debit and credit legs to COA buckets and cumulative quarterly equity.
        for acc_code, is_debit in ((debit_acc, True), (credit_acc, False)):
            acc_type = classify_account_code(acc_code)

            if acc_type == "REVENUE":
                delta = amount if not is_debit else -amount
                revenues[acc_code] += delta
                for q in all_quarters:
                    if q >= tx_q:
                        quarterly_bs[q]["equity"] += delta

            elif acc_type == "EXPENSE":
                delta = amount if is_debit else -amount
                expenses[acc_code] += delta
                for q in all_quarters:
                    if q >= tx_q:
                        quarterly_bs[q]["equity"] -= delta

            elif acc_type == "ASSET":
                delta = amount if is_debit else -amount
                for q in all_quarters:
                    if q >= tx_q:
                        quarterly_bs[q]["assets"] += delta

            elif acc_type == "LIABILITY":
                delta = amount if not is_debit else -amount
                for q in all_quarters:
                    if q >= tx_q:
                        quarterly_bs[q]["liabilities"] += delta

            elif acc_type == "EQUITY":
                delta = amount if not is_debit else -amount
                for q in all_quarters:
                    if q >= tx_q:
                        quarterly_bs[q]["equity"] += delta

            if acc_code.startswith(cash_account_prefixes):
                if is_debit:
                    cash_inflows += amount
                else:
                    cash_outflows += amount

    total_revenues = sum(revenues.values(), Decimal("0"))
    total_expenses = sum(expenses.values(), Decimal("0"))
    net_income = total_revenues - total_expenses

    # AR: بناء المركز المالي التراكمي لكل ربع مع التحقق من معادلة الميزانية.
    # EN: Assemble quarterly cumulative balance sheets and verify Assets = Liabilities + Equity.
    quarterly_balance_sheets = {}
    for q in all_quarters:
        assets_val = quarterly_bs[q]["assets"]
        liab_val = quarterly_bs[q]["liabilities"]
        eq_val = quarterly_bs[q]["equity"]
        diff_val = assets_val - (liab_val + eq_val)
        quarterly_balance_sheets[q] = {
            "total_assets_egp": _q2(assets_val),
            "total_liabilities_egp": _q2(liab_val),
            "total_equity_including_net_income_egp": _q2(eq_val),
            "balance_difference_egp": _q2(diff_val),
            "is_balanced": diff_val == Decimal("0"),
        }

    budget_variance_report = []
    for cluster, vals in sorted(budget_by_cluster.items()):
        planned = vals["planned_egp"]
        actual = vals["actual_egp"]
        variance = actual - planned
        variance_pct = (
            (variance / planned) * Decimal("100") if planned != Decimal("0") else Decimal("0")
        )
        budget_variance_report.append(
            {
                "project_cluster": cluster,
                "planned_budget_egp": _q2(planned),
                "actual_egp": _q2(actual),
                "variance_egp": _q2(variance),
                "variance_pct": f"{_q2(variance_pct)}%",
            }
        )

    return {
        "separate_revenues_schedule_egp": {
            k: _q2(v) for k, v in sorted(revenues.items())
        },
        "separate_expenses_schedule_egp": {
            k: _q2(v) for k, v in sorted(expenses.items())
        },
        "income_statement": {
            "total_revenues_egp": _q2(total_revenues),
            "total_expenses_egp": _q2(total_expenses),
            "net_profit_or_loss_egp": _q2(net_income),
            "result_status": "PROFIT" if net_income > 0 else ("LOSS" if net_income < 0 else "BREAK_EVEN"),
        },
        "quarterly_balance_sheets": quarterly_balance_sheets,
        "cash_flow_statement_direct": {
            "cash_inflows_egp": _q2(cash_inflows),
            "cash_outflows_egp": _q2(cash_outflows),
            "net_cash_flow_egp": _q2(cash_inflows - cash_outflows),
        },
        "budget_control_variance_report": budget_variance_report,
    }


# ------------------------------------------------------------------------------
# AR: 4. دالة بناء ميزان المراجعة (TB) وحساب المؤشرات وصدمات سعر الصرف (FX Shocks)
# EN: 4. Trial balance, cluster KPIs, and FX shock computation
# ------------------------------------------------------------------------------
def compute_trial_balance_and_indicators(
    valid_rows: List[Dict],
    fx_shock_percent: Decimal = Decimal("0.20"),
    include_financial_statements: bool = True,
) -> Dict:
    """
    AR: ترحّل كل معاملة إلى ميزان المراجعة وتجمع مؤشرات القطاعات وصدمة الصرف والقوائم المالية.
    EN: Posts double-entry lines into the trial balance and aggregates cluster KPIs and FX shock impacts.
    """
    tb_accounts = defaultdict(lambda: {"debit_egp": Decimal("0"), "credit_egp": Decimal("0")})
    cluster_summary = defaultdict(
        lambda: {
            "actual_egp": Decimal("0"),
            "planned_budget_egp": Decimal("0"),
            "fx_exposed_egp": Decimal("0"),
            "standards_referenced": set(),
        }
    )

    total_debit_egp = Decimal("0")
    total_credit_egp = Decimal("0")

    for row in valid_rows:
        amount = row["amount_egp"]
        budget = row["planned_budget_egp"]
        debit_acc = row["debit_account_code"]
        credit_acc = row["credit_account_code"]

        tb_accounts[debit_acc]["debit_egp"] += amount
        tb_accounts[credit_acc]["credit_egp"] += amount

        total_debit_egp += amount
        total_credit_egp += amount

        cluster = row["project_cluster"]
        cluster_summary[cluster]["actual_egp"] += amount
        cluster_summary[cluster]["planned_budget_egp"] += budget

        if row["ifrs_ias_standard"]:
            cluster_summary[cluster]["standards_referenced"].add(row["ifrs_ias_standard"])

        if row["fx_currency"] != "EGP":
            cluster_summary[cluster]["fx_exposed_egp"] += amount

    tb_difference = total_debit_egp - total_credit_egp
    is_balanced = tb_difference == Decimal("0")

    indicators_by_cluster = {}
    for cluster, vals in cluster_summary.items():
        actual = vals["actual_egp"]
        planned = vals["planned_budget_egp"]
        variance = actual - planned
        execution_pct = (
            (actual / planned) * Decimal("100") if planned != Decimal("0") else Decimal("0")
        )
        variance_pct = (
            (variance / planned) * Decimal("100") if planned != Decimal("0") else Decimal("0")
        )
        fx_shock_impact = vals["fx_exposed_egp"] * fx_shock_percent

        indicators_by_cluster[cluster] = {
            "actual_egp": _q2(actual),
            "planned_budget_egp": _q2(planned),
            "budget_variance_egp": _q2(variance),
            "budget_execution_pct": _q2(execution_pct),
            "variance_pct": _q2(variance_pct),
            "fx_exposed_egp": _q2(vals["fx_exposed_egp"]),
            f"fx_shock_impact_{int(fx_shock_percent * 100)}pct_egp": _q2(fx_shock_impact),
            "ifrs_ias_standards": sorted(vals["standards_referenced"]),
        }

    result: Dict = {
        "trial_balance_status": {
            "total_debit_egp": _q2(total_debit_egp),
            "total_credit_egp": _q2(total_credit_egp),
            "difference_egp": _q2(tb_difference),
            "is_balanced": is_balanced,
        },
        "accounts_breakdown": {
            acc: {
                "debit_egp": _q2(v["debit_egp"]),
                "credit_egp": _q2(v["credit_egp"]),
            }
            for acc, v in sorted(tb_accounts.items())
        },
        "cluster_indicators": indicators_by_cluster,
    }

    if include_financial_statements:
        result["financial_statements"] = build_financial_statements(valid_rows)

    return result


# ------------------------------------------------------------------------------
# AR: 5. دالة إصدار عقد JSON المعتمد للربط بالطبقة الثانية (RAG & LLM)
# EN: 5. Verified JSON contract exporter for Layer 2 (RAG & LLM)
# ------------------------------------------------------------------------------
def export_verified_json_contract(
    valid_rows: List[Dict],
    rejected_rows: List[Dict],
    computed_results: Dict,
    output_path: str = "verified_contract.json",
    provenance: Optional[Dict[str, Any]] = None,
) -> str:
    """
    AR: تُصدر عقد JSON المغلق والموثق مع بيانات المنشأ والحوكمة دون المساس بالأرقام المعتمدة.
    EN: Exports the verified JSON contract with provenance metadata while keeping verified_metrics untouched.
    """
    contract: Dict[str, Any] = {
        "metadata": {
            "project": "AI-A2F-Proj (DEC-03 Decision Compass) — Dar for Smart Cities",
            "source_warehouse": "dar_smart_cities_1100_fx_public_finance_warehouse",
            "generated_at": datetime.now().isoformat(),
            "layer": "Layer 1 — Deterministic Python Engine",
            "accepted_transactions": len(valid_rows),
            "rejected_transactions": len(rejected_rows),
        },
        "provenance": provenance
        or {
            "project_id": "AI-A2F-Proj",
            "origin_track": "DEC-03",
            "egypt_sovereign_data_used": False,
            "target_sovereign_context": ["MAR", "SAU"],
            "legacy_baseline_kept": "EGY",
        },
        "verified_metrics": computed_results,
        "audit_exceptions": rejected_rows,
    }

    Path(output_path).write_text(
        json.dumps(contract, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return output_path