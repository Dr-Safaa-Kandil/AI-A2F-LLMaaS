-- ==============================================================================
-- AR: جدول التعديلات والمحاكاة الإدارية لمشروع AI-A2F-Proj (DEC-03).
--     نشأت فكرة المشروع استجابة لدعوات هاكاثون إمباكت (ITIDA / IMPACT Hackathon في 15-16 ديسمبر 2026)،
--     وأُعيد توظيف الجهد كمشروع بحثي تدريبي مستقل بدون أي استخدام لبيانات سيادية مصرية،
--     مع الإبقاء على خط الأساس (EGY) وربط مرجعي سيادي بالمغرب (MAR) والسعودية (SAU).
--     الوظيفة: فصل التعديل الواعي والمحاكاة الإدارية عن الدفتر غير القابل
--              للتعديل (journal_entries) مع ربطها ببصمة العقد ودور المراجع.
--
-- EN: Scenario overrides & expert-review table for AI-A2F-Proj (DEC-03).
--     Originated from Impact Hackathon invitations (ITIDA, Dec 15-16, 2026) and repurposed into an
--     independent R&D/training project with zero use of Egyptian sovereign data, preserving the EGY
--     baseline while linking sovereign reference context to Morocco (MAR) and Saudi Arabia (SAU).
--     Role: decouple human-in-the-loop overrides and FX/budget simulations from the immutable ledger
--     (journal_entries), bound to contract_hash, reviewer role, jurisdiction, and deliverable code.
-- ==============================================================================

create table if not exists scenario_overrides (
    override_id               bigserial primary key,
    contract_hash             text not null,
    jurisdiction_context      text not null default 'MAR_SAU_REF'
                              check (jurisdiction_context in ('EGY', 'SAU', 'MAR', 'MULTI_FX', 'MAR_SAU_REF')),
    currency_context          text not null default 'SAR'
                              check (currency_context in ('EGP', 'SAR', 'MAD', 'MULTI_FX', 'USD')),
    deliverable_code          text not null default 'INT_RATE_RPT'
                              check (deliverable_code in (
                                  'INT_RATE_RPT',
                                  'OIL_BUDGET_RPT',
                                  'INT_RATE_EWS_DASH',
                                  'OIL_BUDGET_DASH',
                                  'EXT_DEBT_RPT'
                              )),
    egypt_sovereign_data_used boolean not null default false
                              constraint chk_no_egy_sovereign check (egypt_sovereign_data_used = false),
    actor                     text not null,
    actor_role                text not null check (actor_role in ('ANALYST', 'REVIEWER', 'DECISION_MAKER')),
    override_type             text not null check (override_type in ('FX_SHOCK_SIM', 'BUDGET_NOTE', 'POLICY_FLAG')),
    parameters_json           jsonb not null,
    rationale_ar              text not null,
    rationale_en              text,
    approval_status           text not null default 'PENDING_HUMAN_REVIEW'
                              check (approval_status in ('PENDING_HUMAN_REVIEW', 'APPROVED_FOR_DISCUSSION', 'REJECTED')),
    created_at                timestamptz not null default now()
);

-- AR: فهرس مركب لتسريع استرجاع أحدث التعديلات حسب بصمة العقد.
-- EN: Composite index for fast retrieval of recent overrides by contract_hash.
create index if not exists idx_scenario_overrides_hash_time
    on scenario_overrides (contract_hash, created_at desc);

-- AR: فهرس لحالة الاعتماد للمراجعة البشرية (Human-in-the-Loop).
-- EN: Index on approval_status to support Human-in-the-Loop review queues.
create index if not exists idx_scenario_overrides_status
    on scenario_overrides (approval_status);

-- AR: فهرس للولاية الجغرافية والمخرج التحليلي لنسخ الطباعة.
-- EN: Index on jurisdiction_context and deliverable_code for print-brief filtering.
create index if not exists idx_scenario_overrides_jur_deliv
    on scenario_overrides (jurisdiction_context, deliverable_code);