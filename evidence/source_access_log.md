# سجل الوصول إلى المصادر والبيئات الخارجية | Source & External Environment Access Log
**Project / المشروع:** AI-A2F-Proj — Decision Compass (`DEC-03`)  
**Scope Tag / وسم النطاق:** `[EXTERNAL_OPEN_WEIGHT_LLMaaS]`  
**Governance Rule / قاعدة الحوكمة:** Zero raw Egyptian sovereign data; deterministic Python engine (`engine/`) remains the sole source of truth for numbers.  

---

## 1. الغرض التدريبي والمعماري | Training & Architectural Purpose
* **AR:** يُعدّ هذا الملف جسرًا تدريبيًا وحوكميًا يربط بين المتخصصين التقنيين (لفهم حدود المحاسبة والموازنات وعدم اختلاق الأرقام) ومتخذي القرار الماليين (لفهم الفارق بين الحساب الحتمي، والتضمين المسبق، والاستدعاء الخارجي لنماذج مفتوحة الأوزان).
* **EN:** This log serves as a training and governance bridge helping technical specialists understand accounting/budget integrity and helping finance decision-makers distinguish deterministic computation from precomputed indexing and external open-weight model calls.

---

## 2. النماذج الأربعة المرجعية (الشريحة 5) | Reference Open-Weight Models (Slide 5)
> `[EXTERNAL_OPEN_WEIGHT_LLMaaS]` — المرجع المعماري المعلن في العرض التقديمي؛ لا يُستبدل حرفيًا في التوثيق العلمي ما لم يُصرّح بغير ذلك.

| الدور / Role | النموذج المرجعي / Reference Model | استراتيجية التشغيل المجانية / Free Research Strategy | ملاحظة الحوكمة / Governance Note |
| :--- | :--- | :--- | :--- |
| الاستدلال والتحليل / Reasoning | `Qwen3.8-27B-FP8` | مسار تجريبي عبر [OpenRouter](https://openrouter.ai) أو رجوع حتمي محلي | تفسيري فقط؛ لا يعدّل القيود أو الأرصدة |
| السياق العربي / Arabic Context | `Karnak-6B-v1.0` | اختبار مقارن عند الإتاحة + حارس UTF-8 | يخدم الصياغة العربية بعد التحقق الحسابي |
| التضمين المتجهي / Embedding | `Qwen3-Embedding-4B` | تضمين مسبق محلي (`Precomputed`) لتجنب غياب GPU مجاني | يُمنع اختلاق تشابهات غير موثقة |
| إعادة الترتيب / Reranking | `Qwen3-Reranker-4B` | إبقاء الترتيب الحتمي الأصلي عند غياب خدمة خارجية | يضمن قابلية إعادة الإنتاج للمحكّمين |

---

## 3. سجل البيئات والمصادر المعتمدة | Approved Environments & Sources Log

| التاريخ / Date | الجهة أو البيئة / Provider | النوع / Tier | `[EXTERNAL_OPEN_WEIGHT_LLMaaS]` | البيانات المسموحة / Permitted Data | الحالة / Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-12 | Local Python Engine + COA Master | Tier 1 — Deterministic Core | No (Offline) | عينات تدريبية ومرجع `mdm_sector_coa_bilingual_master.json` | Active / نشط |
| 2026-12 | [OpenRouter](https://openrouter.ai) | Tier 2 — Research Gateway | Yes (Experimental) | نصوص تفسيرية وعينات غير حساسة فقط | Configured / مضبوط |
| 2026-12 | [Google AI Studio](https://aistudio.google.com) | Tier 3 — Expansion Sandbox | No (Expansion Track) | اختبارات سياق وتوسع غير وزنية (مسار بديل موثق) | Documented / موثق |
| 2026-12 | [GitHub](https://github.com) & Snapshots | Reproducibility Archive | No | شيفرة، اختبارات، ولقطات ثابتة بدون مفاتيح | Active / نشط |

---

## 4. قيود الخصوصية والأسرار | Privacy, Secrets & IP Controls
* **AR:** يُمنع تمامًا رفع ملف `.env` أو مفاتيح API أو سجل `llm_audit_log.jsonl` إلى المستودع؛ وتُحترم حقوق الملكية الفكرية وشروط الاستخدام لكل مصدر مع تسجيل تاريخ الاطلاع.
* **EN:** Never commit `.env`, API keys, or `llm_audit_log.jsonl`; enforce IPR compliance, terms of use, and access-date citations for every external resource.

---

## 5. سجل التجارب (يُحدّث يدويًا بعد كل اختبار) | Experiment Log (Append Manually)
* **YYYY-MM-DD | Env:** `OpenRouter` | **Model:** `...` | **Context:** `DEC-03 synthetic sample` | **Result:** `pass / fallback` | **Reviewer:** `Dr. Safaa / Eng. Nesreen`