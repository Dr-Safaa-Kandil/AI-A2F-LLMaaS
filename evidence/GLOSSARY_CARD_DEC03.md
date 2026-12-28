# بطاقة المصطلحات الثنائية — مشروع AI-A2F-Proj (DEC-03)
# Bilingual Glossary Card — Accounting to Public Finance & Multi-Track Training

- **المرفق | Companion:** `AUDIT_CHECKLIST.md`
- **الحالة الدراسية | Case Study:** دار للمدن الذكية (`dar_smart_cities_1100_fx_public_finance_warehouse`)
- **المنشأ والحوكمة | Provenance & Governance:** مشروع بحثي وتدريبي مستقل نشأ استجابة لدعوات هاكاثون إمباكت (`ITIDA`، 15-16 ديسمبر 2026) مع **حظر تام لأي بيانات سيادية مصرية**، والإبقاء على `EGY` كخط أساس محفوظ، وربط مرجعي سيادي بالمغرب (`MAR`) والسعودية (`SAU`).
- **الفريق | Team:** د. صفاء رزق قنديل (المُعدّ) | م. نسرين خالد عبد الله (المراجعة والتدقيق) | م. محمد خالد (العرض والشرح الذاتي)

---

## 1. المصطلحات المحاسبية والحتمية (Layer 1 — Deterministic Accounting)

| العربي | English | الدور العلمي والوظيفي في المنظومة |
| :--- | :--- | :--- |
| منع اختلاق الأرقام | Zero Hallucination | منع النماذج اللغوية من توليد أو تعديل أرقام القوائم المالية؛ المصدر الرقمي الوحيد هو العقد المعتمد. |
| المحرك الحتمي | Deterministic Engine | حسابات `Decimal` صارمة تعطي نفس النتيجة في كل تشغيل دون استخدام `float`. |
| ميزان المراجعة | Trial Balance (TB) | فحص توازن المدين والدائن (`difference_egp == "0.00"`)؛ لا يغني عن القوائم الختامية. |
| قائمة الدخل | Income Statement | فصل جداول الإيرادات والمصروفات واحتساب صافي الربح أو الخسارة. |
| المركز المالي التراكمي | Quarterly Balance Sheet | أرصدة `Q1–Q4` مع التحقق من المعادلة المحاسبية (`الأصول = الالتزامات + حقوق الملكية`). |
| التدفق النقدي المباشر | Direct Cash Flow | تتبع المقبوضات والمدفوعات النقدية للتخطيط التكتيكي. |
| انحراف الموازنة | Budget Variance | الفارق الكمي والنئوي بين الفعلي والمخطط لكل قطاع مشروع. |

---

## 2. الحوكمة، التخزين، والتعديل غير المدمّر (Governance & Non-Destructive Overlay)

| العربي | English | الدور العلمي والوظيفي في المنظومة |
| :--- | :--- | :--- |
| دفتر غير قابل للتعديل | Immutable Ledger | منع `UPDATE/DELETE` على `journal_entries` عبر `Trigger`؛ التصحيح يتم بقيد عكسي فقط. |
| مسار التدقيق | Audit Trail | سجل غير قابل للعبث للمصدر والوقت والمنفّذ والبصمة (`SHA-256`) والمنشأ. |
| تعديل واعٍ / محاكاة | Controlled Override | تسجيل افتراضات القرار في `scenario_overrides.sql` و`expert_overrides.jsonl` دون المساس بالأصل. |
| التحكم بالوصول حسب الدور | RBAC | فصل صلاحيات التحليل (`ANALYST`) والمراجعة (`REVIEWER`) والاعتماد (`DECISION_MAKER`). |
| الإنسان في الحلقة | Human-in-the-Loop | بقاء الاعتماد النهائي بيد المختص البشري ونسخ الطباعة (المؤسسة / وزارة المالية). |

---

## 3. السياقات الجغرافية، العملات، والاسترجاع المعرفي (FX, Jurisdictions & RAG)

| العربي | English | الاستخدام في المشروع |
| :--- | :--- | :--- |
| سياقات العملات والولايات | Currency & Jurisdiction Contexts | `EGY` (`EGP` — خط أساس محفوظ)، `SAU` (`SAR` — مرجع خليجي)، `MAR` (`MAD` — ربط سيادي مناظرة)، `MULTI_FX` (عرض متعدد العملات). |
| التوليد المعزّز بالاسترجاع | RAG (Multi-Track Retrieval) | ربط التفسير بمعايير `IFRS/IAS/IPSAS` والمصادر المفتوحة مع وسمية `jurisdiction` و`source_url` و`retrieved_at`. |
| المقارنة الزمنية والفجوات | Temporal Diff & Knowledge Gaps | مقارنة التقديرات السابقة بالبيانات الحديثة واكتشاف الفجوات المعرفية بشكل حتمي. |
| المخرجات الخمسة | Deliverables Catalog | `INT_RATE_RPT`، `OIL_BUDGET_RPT`، `INT_RATE_EWS_DASH`، `OIL_BUDGET_DASH`، `EXT_DEBT_RPT`. |

---

## قاعدة الفريق السريعة (Quick Team Rule)
* **الرقم** يأتي من **الطبقة الأولى** (`dar_smart_cities_1100_engine.py` / `dar_1100_verified_contract.json`).
* **السياق المعياري** يأتي من **RAG** (`document_rag_pipeline.py` و`llm_service_client.py`).
* **الافتراضات والملاحظات** تُحفظ في **`scenario_overrides.sql`** و**`expert_overrides.jsonl`** ولا تُعدّل **`journal_entries`**.
* **العرض والطباعة** يعتمدان على **`streamlit_cloud_dashboard.py`** (`ui/streamlit_cloud_dashboard.py`) و**`report_generator.py`** لإخراج نسختي مجلس إدارة المؤسسة ووزارتي المالية (`MAR / SAU`).