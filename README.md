# AI-A2F-LLMaaS-Stage — بوصلة القرار (DEC-03)

منظومة تحليل مالي ومحاسبي هجينة تفصل **الحساب الحتمي (Deterministic Accounting & MDM)** عن **طبقة الاستدلال والتوليد (RAG / LLMaaS)**، مع دعم المخرجات ثنائية اللغة (عربي/إنجليزي) ومسار تدقيق كامل (Audit Trail).

## الإثبات المعماري لتوحيد مسميات الحسابات المالية
- **المرجع المعياري للشجرة الموحدة:** `engine/sector_coa_bilingual_master.json` (الرموز، المسميات `ar/en`، اتجاه التوازن، القوائم، والتصنيف الاقتصادي).
- **قواعد التحقق المسبق (MDM):** `engine/mdm_validation_rules.json` (تغطية `MDM-01`، `MDM-02`، `MDM-03`، `MDM-05` قبل الترحيل).
- **المحرك الحتمي وواجهة التوافق:** `engine/dar_smart_cities_1100_engine.py` (يحافظ على توافق الاختبارات القائمة مع إمكانية فصل منطق دفتر الشركة ومحاكاة الصدمات لاحقاً).
- **عقد الحوكمة والتقارير:** `contracts/report_schema_dec03.json` (`zero_hallucination_numbers: true`، حظر البيانات السيادية المصرية `EGY`، وإلزامية الإسناد).

## بنية المشروع المختصرة
- `engine/` — المحرك الحتمي، ملفات شجرة الحسابات وقواعد MDM، ومستودع البيانات التجريبي (1,100 قيد).
- `contracts/` — عقود مخطط التقارير والواجهات.
- `llm/` — عميل النماذج، خط أنابيب RAG، سياسة التوجيه، وسجلات التدقيق المحلية (مستبعدة في `.gitignore`).
- `ui/` — توليد التقارير ثنائية اللغة ونسخ الطباعة.
- `tests/` — اختبارات `pytest` (`conftest.py`، مواءمة MDM، المحرك، القوائم المالية، فحص `.env`، الاختبار الدخاني، وعقد الـ Sandbox).

## تشغيل الاختبارات
### 1) الاختبارات الحتمية المحلية (بدون شبكة أو تكلفة)
```powershell
python tests\check_env_structure.py
python -m pytest -v --tb=short tests\test_mdm_coa_alignment.py tests\test_dar_smart_cities_1100_engine.py tests\test_financial_statements.py