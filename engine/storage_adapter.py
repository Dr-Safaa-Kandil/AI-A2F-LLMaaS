"""
AR: محوّل التخزين والترحيل لمشروع AI-A2F-Proj (من المحاسبة الذكية إلى المالية العامة — DEC-03).
    نشأت فكرة المشروع استجابة لدعوات هاكاثون إمباكت (ITIDA / IMPACT Hackathon في 15-16 ديسمبر 2026)،
    وأُعيد توظيف الجهد كمشروع بحثي تدريبي مستقل بدون أي استخدام لبيانات سيادية مصرية،
    مع الإبقاء على خط الأساس (EGY) وربط مرجعي سيادي بالمغرب (MAR) والسعودية (SAU).
    الوظيفة: ترحيل عقد JSON المعتمد (dar_1100_verified_contract.json) إلى Supabase/PostgreSQL
    ضمن معاملة ACID واحدة مع منع التكرار وفحص التوازن الحتمي ودفتر غير قابل للتعديل.

EN: Storage and migration adapter for AI-A2F-Proj (Accounting to Public Finance — DEC-03).
    Originated from Impact Hackathon invitations (ITIDA, Dec 15-16, 2026) and repurposed into an independent
    R&D/training project with zero use of Egyptian sovereign data, preserving the EGY baseline while
    linking sovereign reference context to Morocco (MAR) and Saudi Arabia (SAU).
    Role: post dar_1100_verified_contract.json to Supabase/PostgreSQL (pgvector + Immutable Ledger + Audit Trail)
    in a single ACID transaction with SHA-256 deduplication and deterministic balance checks.
"""

from __future__ import annotations

import hashlib
import json
import os
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, Optional

import psycopg


def compute_contract_hash(contract_payload: Dict[str, Any]) -> str:
    """
    AR: يولّد بصمة SHA-256 مستقرة لمحتوى العقد المعتمد (باستثناء timestamp المتغير) لمنع التكرار.
    EN: Computes a deterministic SHA-256 hash of the verified contract excluding generated_at to prevent duplicates.
    """
    # AR: بناء نسخة معيارية ثابتة من البيانات والحسابات والاستثناءات.
    # EN: Construct a canonical subset of metadata, verified metrics, and exceptions.
    canonical_copy = {
        "metadata": {
            k: v
            for k, v in contract_payload.get("metadata", {}).items()
            if k != "generated_at"
        },
        "verified_metrics": contract_payload.get("verified_metrics", {}),
        "audit_exceptions": contract_payload.get("audit_exceptions", []),
    }
    serialized = json.dumps(canonical_copy, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _ensure_schema_objects(cur: psycopg.Cursor) -> None:
    """
    AR: يتحقق من وجود الجداول والـ Triggers الضرورية في PostgreSQL/Supabase لدعم الدفتر غير القابل للتعديل وpgvector.
    EN: Ensures required tables, constraints, pgvector extension, and immutability triggers exist in PostgreSQL.
    """
    cur.execute("create extension if not exists vector;")

    cur.execute(
        """
        create table if not exists journal_entries (
            entry_id                   bigserial primary key,
            contract_hash              text not null unique,
            entry_date                 date not null,
            source_ref                 text not null,
            entered_by                 text not null,
            standard_tag               text not null default 'IFRS/IAS/IPSAS',
            jurisdiction_context       text not null default 'EGY_SAU_MAR_REF',
            egypt_sovereign_data_used  boolean not null default false,
            total_debit_egp            numeric(18, 2) not null,
            total_credit_egp           numeric(18, 2) not null,
            statements_json            jsonb not null,
            created_at                 timestamptz not null default now(),
            constraint chk_balanced_entry check (
                total_debit_egp = total_credit_egp and total_debit_egp > 0
            )
        );
        """
    )

    cur.execute(
        """
        create table if not exists audit_trail (
            audit_id         bigserial primary key,
            table_name       text not null,
            record_id        bigint not null,
            action_type      text not null,
            actor            text not null,
            payload_snapshot jsonb not null,
            logged_at        timestamptz not null default now()
        );
        """
    )

    cur.execute(
        """
        create table if not exists regulatory_embeddings (
            doc_id           bigserial primary key,
            standard_code    text not null,
            chunk_text       text not null,
            source_title     text not null,
            embedding        vector(1536),
            created_at       timestamptz not null default now()
        );
        """
    )

    cur.execute(
        """
        create or replace function prevent_ledger_mutation()
        returns trigger as $$
        begin
            raise exception 'Immutable Ledger: تعديل أو حذف القيود المعتمدة محظور؛ استخدم قيداً عكسياً.';
        end;
        $$ language plpgsql;
        """
    )

    cur.execute(
        """
        do $$
        begin
            if not exists (
                select 1 from pg_trigger where tgname = 'trg_immutable_journal_entries'
            ) then
                create trigger trg_immutable_journal_entries
                before update or delete on journal_entries
                for each row execute function prevent_ledger_mutation();
            end if;

            if not exists (
                select 1 from pg_trigger where tgname = 'trg_immutable_audit_trail'
            ) then
                create trigger trg_immutable_audit_trail
                before update or delete on audit_trail
                for each row execute function prevent_ledger_mutation();
            end if;
        end
        $$;
        """
    )


def sync_verified_contract_to_supabase(
    contract_path: str = "dar_1100_verified_contract.json",
    database_url: Optional[str] = None,
    entered_by: str = "layer1_deterministic_engine",
    ensure_schema: bool = True,
) -> Dict[str, Any]:
    """
    AR: يرحّل العقد المعتمد إلى Supabase/PostgreSQL ضمن معاملة ACID واحدة مع فحص التوازن ومنع التكرار والتدقيق.
    EN: Posts the verified contract to Supabase/PostgreSQL in a single ACID transaction with balance & hash checks.
    """
    db_url = database_url or os.environ.get("DATABASE_URL")
    if not db_url:
        raise ValueError(
            "مفقود DATABASE_URL. اضبطي متغير البيئة لرابط اتصال Supabase/PostgreSQL."
        )

    path = Path(contract_path)
    if not path.exists():
        raise FileNotFoundError(f"ملف العقد غير موجود: {contract_path}")

    contract = json.loads(path.read_text(encoding="utf-8"))
    provenance = contract.get("provenance", {})
    if provenance.get("egypt_sovereign_data_used") is True:
        raise ValueError("مرفوض: سياسة AI-A2F-Proj تحظر ترحيل أي بيانات سيادية مصرية.")

    metrics = contract.get("verified_metrics", {})
    tb = metrics.get("trial_balance_status", {})

    if not tb.get("is_balanced"):
        raise ValueError("مرفوض: ميزان المراجعة غير متوازن؛ لا يمكن الترحيل.")

    # AR: التحقق الإضافي من توازن القوائم الربعية إن وُجدت.
    # EN: Additional check ensuring every quarterly balance sheet is balanced before posting.
    quarterly_bs = metrics.get("financial_statements", {}).get("quarterly_balance_sheets", {})
    for quarter, sheet in quarterly_bs.items():
        if not sheet.get("is_balanced"):
            raise ValueError(f"مرفوض: قائمة المركز المالي للربع {quarter} غير متوازنة.")

    total_debit = Decimal(str(tb["total_debit_egp"]))
    total_credit = Decimal(str(tb["total_credit_egp"]))
    contract_hash = compute_contract_hash(contract)

    metadata = contract.get("metadata", {})
    generated_at = str(metadata.get("generated_at", ""))
    entry_date = generated_at[:10] if len(generated_at) >= 10 else "2026-12-22"

    governance = contract.get("multi_entity_governance", {})
    jurisdiction_context = ",".join(governance.get("sovereign_linkage_targets", ["MAR", "SAU"])) or "MAR,SAU"

    statements_payload = {
        "trial_balance_status": tb,
        "financial_statements": metrics.get("financial_statements", {}),
        "cluster_indicators": metrics.get("cluster_indicators", {}),
        "provenance": provenance,
        "multi_entity_governance": governance,
    }

    with psycopg.connect(db_url) as conn:
        with conn.cursor() as cur:
            if ensure_schema:
                _ensure_schema_objects(cur)

            # AR: فحص هل تم ترحيل هذا العقد مسبقاً عبر contract_hash.
            # EN: Deduplication lookup by SHA-256 contract_hash.
            cur.execute(
                "select entry_id from journal_entries where contract_hash = %s;",
                (contract_hash,),
            )
            existing = cur.fetchone()
            if existing:
                return {
                    "status": "SKIPPED_DUPLICATE",
                    "entry_id": existing[0],
                    "contract_hash": contract_hash,
                }

            # AR: 1) إدراج القيد المعتمد في الدفتر غير القابل للتعديل.
            # EN: 1) Insert verified entry into the immutable ledger.
            cur.execute(
                """
                insert into journal_entries (
                    contract_hash, entry_date, source_ref, entered_by,
                    standard_tag, jurisdiction_context, egypt_sovereign_data_used,
                    total_debit_egp, total_credit_egp, statements_json
                )
                values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                returning entry_id;
                """,
                (
                    contract_hash,
                    entry_date,
                    contract_path,
                    entered_by,
                    "IFRS/IAS/IPSAS",
                    jurisdiction_context,
                    False,
                    total_debit,
                    total_credit,
                    json.dumps(statements_payload, ensure_ascii=False),
                ),
            )
            entry_id = cur.fetchone()[0]

            # AR: 2) توثيق مسار التدقيق المالي (Audit Trail) مع منشأ العقد.
            # EN: 2) Record immutable Audit Trail snapshot including provenance metadata.
            audit_snapshot = {
                "project_id": "AI-A2F-Proj",
                "accepted_transactions": metadata.get("accepted_transactions"),
                "rejected_transactions": metadata.get("rejected_transactions"),
                "trial_balance_status": tb,
                "contract_hash": contract_hash,
                "provenance": provenance,
            }
            cur.execute(
                """
                insert into audit_trail (
                    table_name, record_id, action_type, actor, payload_snapshot
                )
                values (%s, %s, %s, %s, %s::jsonb);
                """,
                (
                    "journal_entries",
                    entry_id,
                    "VERIFIED_CONTRACT_POSTED",
                    entered_by,
                    json.dumps(audit_snapshot, ensure_ascii=False),
                ),
            )
        conn.commit()

    return {
        "status": "POSTED",
        "entry_id": entry_id,
        "contract_hash": contract_hash,
        "egypt_sovereign_data_used": False,
        "total_debit_egp": str(total_debit),
        "total_credit_egp": str(total_credit),
    }


if __name__ == "__main__":
    result = sync_verified_contract_to_supabase()
    print(json.dumps(result, ensure_ascii=False, indent=2))