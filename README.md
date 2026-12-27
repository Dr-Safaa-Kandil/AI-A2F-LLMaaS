# AI-A2F-LLMaaS-Stage

> **العربية:** مشروع منبثق عن مقترح لمسابقة وطنية — منظومة تحليل مالي ومحاسبي هجينة تفصل **الحساب الحتمي (Deterministic Accounting & MDM)** عن **طبقة الاستدلال والتوليد (RAG / LLMaaS)**، مع دعم المخرجات ثنائية اللغة (العربية/الإنجليزية) ومسار تدقيق كامل (**Audit Trail**).
>
> **English:** A project derived from a national competition proposal — a hybrid financial and accounting analytics system that separates **Deterministic Accounting & MDM** from the **Reasoning & Generation Layer (RAG / LLMaaS)**, with bilingual outputs (Arabic/English) and a full **Audit Trail**.

---

## الإثبات المعماري لتوحيد مسميات الحسابات المالية | Architectural Proof for Chart of Accounts Standardization

* **المرجع المعياري لشجرة الحسابات الهيكيلية الموحدة | Unified Master Chart of Accounts:**
  `engine/sector_coa_bilingual_master.json` — الرموز، المسميات (`ar/en`)، اتجاه التوازن بميزان المراجعة، القوائم المالية، والتصنيف الاقتصادي *(codes, `ar/en` labels, trial balance side, financial statements, economic classification)*.

* **قواعد التحقق المسبق (MDM) | Pre-Posting Validation Rules:**
  `engine/mdm_validation_rules.json` — تغطية `MDM-01`، `MDM-02`، `MDM-03`، و`MDM-05` قبل الترحيل *(pre-posting coverage for `MDM-01`, `MDM-02`, `MDM-03`, and `MDM-05`)*.

* **المحرك الحتمي وواجهة التوافق | Deterministic Engine & Compatibility Layer:**
  `engine/dar_smart_cities_1100_engine.py` — يحافظ على توافق الاختبارات القائمة مع إمكانية فصل منطق سجلات/إضبارات الشركة ومحاكاة الصدمات لاحقًا *(preserves existing test compatibility while allowing future decoupling of entity ledgers/dossiers and shock simulation)*.

* **عقد الحوكمة والتقارير | Governance & Reporting Contract:**
  `contracts/report_schema_dec03.json` — تفعيل `zero_hallucination_numbers: true`، وإلزامية الإسناد؛ وفي سياق الارتباط بمسابقة حكومية يُطبَّق حظر بيانات `EGY` *(enforces `zero_hallucination_numbers: true` and mandatory citations; when scoped to the government competition, blocks `EGY` datasets)*.

---

## بنية المشروع المختصرة | Project Structure Overview

* `engine/` — المحرك الحتمي، ملفات شجرة الحسابات وقواعد MDM، ومستودع البيانات التجريبي (1,100 قيد) *(deterministic engine, CoA & MDM rule files, and 1,100-entry sample dataset)*.
* `contracts/` — عقود مخطط التقارير والواجهات *(report schema and interface contracts)*.
* `llm/` — عميل النماذج، خط أنابيب RAG، سياسة التوجيه، وسجلات التدقيق المحلية (مستبعدة في `.gitignore`) *(model client, RAG pipeline, routing policy, and local audit logs ignored in `.gitignore`)*.
* `ui/` — توليد التقارير ثنائية اللغة ونسخ الطباعة *(bilingual report generation and print layouts)*.
* `tests/` — اختبارات `pytest` (`conftest.py`، مواءمة MDM، المحرك، القوائم المالية، فحص `.env`، الاختبار الدخاني، وعقد الـ Sandbox) *(`pytest` suite: `conftest.py`, MDM alignment, engine, financial statements, `.env` check, smoke test, and sandbox contract)*.

---

## تشغيل الاختبارات | Running Tests

### 1) الاختبارات الحتمية المحلية (بدون شبكة أو تكلفة) | Local Deterministic Tests (Offline / Zero Cost)

```powershell
python tests\check_env_structure.py
python -m pytest -v --tb=short tests\test_mdm_coa_alignment.py tests\test_dar_smart_cities_1100_engine.py tests\test_financial_statements.py