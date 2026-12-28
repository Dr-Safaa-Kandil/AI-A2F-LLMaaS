# قائمة فحص وتسليم المشروع — التدقيق والعرض (Audit Checklist — AI-A2F-Proj / DEC-03)
# Project Audit & Delivery Checklist — Multi-Track Training, Review & Presentation

- **المشروع | Project:** `AI-A2F-Proj` (من المحاسبة الذكية إلى المالية العامة — المسار الموازي `DEC-03` / دار للمدن الذكية)
- **المنشأ والحوكمة | Provenance & Governance:** مشروع بحثي وتدريبي مستقل نشأ استجابة لدعوات هاكاثون إمباكت (`ITIDA`، 15-16 ديسمبر 2026) مع **حظر تام لأي بيانات سيادية مصرية**، والإبقاء على `EGY` كخط أساس محفوظ، وربط مرجعي سيادي بالمغرب (`MAR`) والسعودية (`SAU`).
- **المُعدّ | Author:** د. صفاء رزق قنديل (Dr. Safaa Rizk Kandil)
- **المراجعة والتدقيق الفني والمحاسبي | Technical & Accounting Audit:** م. نسرين خالد عبد الله (Eng. Nesreen Khaled Abdallah)
- **العرض والشرح الذاتي | Presentation & Walkthrough:** م. محمد خالد (Eng. Mohamed Khaled)

---

## خريطة التدريب متعدد المحاور (Multi-Track Training Matrix)

| المحور التدريبي / الدور | المسؤول | الهدف الوظيفي والعلمي | المخرجات المطلوبة |
| :--- | :--- | :--- | :--- |
| **المحاسبة والمراجعة الفنية** | م. نسرين خالد | تقسيم كل ملف إلى كتل وظيفية وشرح القيد المزدوج، ميزان المراجعة، القوائم الختامية، صدمات الصرف، ومنع الهلوسة الرقمية (`Zero Hallucination`). | اعتماد صحة المعادلات، قيود `ACID`، و`Immutable Ledger`. |
| **العرض والشرح الذاتي** | م. محمد خالد | فهم منطق كل ملف ودوره من القيد المحاسبي حتى التقرير واللوحة للاستعداد للعرض والتحكيم. | سرد مترابط للطبقات، السيناريوهات، والمخرجات الخمسة. |
| **الآلية المحاسبية وRAG** | الفريق المشترك | ربط الطبقة الحتمية (`Layer 1`) بطبقة الاسترجاع متعدد المسارات (`RAG`) و`expert_overrides.jsonl` ونسخ الطباعة. | جاهزية العرض الثنائي (`AR / EN`) دون تعديل الأرقام الأصلية. |

---

## 1. اكتمال ملفات الطبقة الأولى (Layer 1 — Deterministic Python Engine)
- [ ] `dar_smart_cities_1100_engine.py` — التحقق، القيد المزدوج، `build_financial_statements`، ميزان المراجعة، المؤشرات وصدمة `FX`، وتصدير `provenance`.
- [ ] `run_dar_1100.py` — تشغيل المستودع الكامل (1100 معاملة) وإصدار العقد وإلحاق حوكمة الكيانات (`SAU-HQ` / `MAR-BR` / `EGY-BR`).
- [ ] `dar_1100_verified_contract.json` — عقد `JSON` المعتمد المتضمن `provenance` و`multi_entity_governance` و`financial_statements`.
- [ ] `test_dar_smart_cities_1100_engine.py` — 4 اختبارات حتمية (PASSED).
- [ ] `test_financial_statements.py` — 3 اختبارات مستقلة للقوائم المالية (PASSED).
- [ ] `storage_adapter.py` — جسر الترحيل إلى `Supabase / PostgreSQL` مع `SHA-256` و`jurisdiction_context` وحظر البيانات السيادية المصرية.

## 2. تدقيق الحسابات والقوائم المالية (Zero Hallucination)
- [ ] `trial_balance_status.is_balanced == True` و`difference_egp == "0.00"`.
- [ ] فصل جداول الإيرادات والمصروفات وصحة `income_statement`.
- [ ] توازن `quarterly_balance_sheets` في نهاية `Q1, Q2, Q3, Q4` (`balance_difference_egp == "0.00"`).
- [ ] التحقق من `cash_flow_statement_direct` ومنطق `budget_control_variance_report`.
- [ ] استخدام `Decimal` بالكامل دون `float` في الحسابات، والحفاظ على `EGY` كخط أساس مع دعم `SAU / MAR / MULTI_FX`.

## 3. تدقيق التخزين والحوكمة (Supabase / PostgreSQL & Provenance)
- [ ] تفعيل `pgvector` وجاهزية جدول `regulatory_embeddings`.
- [ ] التحقق من قيود `ACID` في `journal_entries` (توازن المدين والدائن و`egypt_sovereign_data_used = false`).
- [ ] اختبار `Trigger` منع التعديل/الحذف (`Immutable Ledger`) على `journal_entries` و`audit_trail`.
- [ ] مراجعة صلاحيات `RBAC` / `RLS` وفصل `scenario_overrides.sql` و`expert_overrides.jsonl` عن الأصل قبل ربط طبقة `RAG` (`Qwen3.8-27B FP8` / `Karnak-6B-v1.0` / `DeepSeek` / `GLM` / `Gemini`).

## 4. تدقيق الطبقة الثانية والمخرجات الخمسة والطباعة (Layer 2 — RAG, Reports & Print)
- [ ] `document_rag_pipeline.py` — وسمية `jurisdiction` و`source_url` و`retrieved_at` وحظر أي بيانات سيادية مصرية.
- [ ] `report_generator.py` — دعم المخرجات الخمسة (`INT_RATE_RPT`, `OIL_BUDGET_RPT`, `INT_RATE_EWS_DASH`, `OIL_BUDGET_DASH`, `EXT_DEBT_RPT`) وطبقة تعديل الخبير.
- [ ] `streamlit_cloud_dashboard.py` (`ui/streamlit_cloud_dashboard.py`) — العملة الديناميكية (`EGY / SAU / MAR / MULTI_FX`)، فصل لوحتي المؤسسة والسياسات، وتصدير نسختي الطباعة (المؤسسة ووزارة المالية).
- [ ] `smoke_test_rag_report.py` — فحص وجود `provenance`، حظر البيانات السيادية المصرية، وتطابق مفاتيح `ar/en`.