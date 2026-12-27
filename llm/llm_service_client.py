"""
AR: عميل موحّد لفصل الواجهة عن الاستضافة في مشروع AI-A2F-Proj (من المحاسبة الذكية إلى المالية العامة — DEC-03).
    [TRAINING_BRIDGE | جسر تدريبي]: يوضح للتقنيين كيف تُستدعى النماذج كطبقة تفسير فقط، ويُعرّف متخذي القرار
    بأن الأرقام المعتمدة مصدرها المحرك الحتمي (engine/) وليس النماذج اللغوية.
    [EXTERNAL_OPEN_WEIGHT_LLMaaS]: يوثّق النماذج الأربعة المرجعية (Qwen3.8-27B-FP8, Karnak-6B-v1.0,
    Qwen3-Embedding-4B, Qwen3-Reranker-4B) مع دعم بدائل بحثية اختيارية (OpenRouter / DeepSeek / GLM / Gemini)
    ورجوع آمن حتمي عند غياب المفاتيح أو نفاد الحصص المجانية.

EN: Unified service client decoupling UI from LLM hosting for AI-A2F-Proj (Accounting to Public Finance — DEC-03).
    [TRAINING_BRIDGE]: Helps engineers understand accounting-safe RAG boundaries and helps finance decision-makers
    see why models never replace deterministic ledger calculations.
    [EXTERNAL_OPEN_WEIGHT_LLMaaS]: Documents the four reference open-weight models (Qwen3.8-27B-FP8,
    Karnak-6B-v1.0, Qwen3-Embedding-4B, Qwen3-Reranker-4B) with optional research fallbacks and offline safe fallback.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# AR: المسار الافتراضي لسجل التدقيق المحلي لاستدعاءات النماذج (لأغراض الرقابة والتدريب).
# EN: Default path for local audit logging of model calls (for governance and training review).
DEFAULT_AUDIT_LOG_PATH = Path(__file__).resolve().parent / "llm_audit_log.jsonl"

# AR: قائمة النماذج الأربعة المرجعية المعلنة في العرض التقديمي (الشريحة 5) للتمييز عن البدائل التجريبية.
# EN: Reference open-weight models from Slide 5 to distinguish exact spec matches from research substitutes.
REFERENCE_OPEN_WEIGHT_MODELS = {
    "Qwen3.8-27B-FP8",
    "Qwen3.8-27B (FP8)",
    "Karnak-6B-v1.0",
    "Qwen3-Embedding-4B",
    "Qwen3-Reranker-4B",
}


def _load_env_file(env_path: str = ".env") -> None:
    """
    AR: يحمّل متغيرات ملف .env تلقائياً دون اشتراط مكتبات خارجية (مناسب للتجارب البحثية الخفيفة).
    EN: Automatically loads .env variables without external dependencies for lightweight research runs.
    """
    # AR: تحديد مسار ملف البيئة سواء كان نسبياً بجوار الملف أو مطلقاً.
    # EN: Resolve the env file path relative to this module or as an absolute path.
    path = Path(env_path)
    if not path.is_absolute():
        candidate_local = Path(__file__).resolve().parent / path
        path = candidate_local if candidate_local.exists() else path
    if not path.exists():
        return
    try:
        # AR: قراءة الأسطر وتعبئة المتغيرات غير الموجودة مسبقاً في البيئة دون كسر ترميز UTF-8.
        # EN: Parse key-value lines and populate unset os.environ entries with UTF-8 BOM safety.
        for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val
    except Exception:
        pass


def _parse_timeout_seconds(var_name: str = "LLM_TIMEOUT_SECONDS", default: int = 45) -> int:
    """
    AR: يقرأ مهلة الاتصال من البيئة ويحوّلها إلى عدد صحيح موجب بأمان لمنع تعليق الواجهة.
    EN: Parses connection timeout from environment variables into a safe positive integer.
    """
    raw = (os.getenv(var_name) or "").strip()
    if not raw:
        return default
    try:
        value = int(float(raw))
        return value if value > 0 else default
    except ValueError:
        return default


def _parse_int_env(var_name: str, default: int, min_value: int = 0) -> int:
    """
    AR: يقرأ عدداً صحيحاً من متغيرات البيئة مع قيمة افتراضية آمنة عند الخطأ.
    EN: Parses an integer from environment variables with a safe fallback on invalid input.
    """
    raw = (os.getenv(var_name) or "").strip()
    if not raw:
        return default
    try:
        value = int(float(raw))
        return value if value >= min_value else default
    except ValueError:
        return default


def _classify_provider_tier(base_url: str) -> str:
    """
    AR: يصنّف نوع البيئة الخارجية [EXTERNAL_OPEN_WEIGHT_LLMaaS] لأغراض الشفافية والتدريب.
    EN: Classifies the external endpoint tier [EXTERNAL_OPEN_WEIGHT_LLMaaS] for auditability and training.
    """
    normalized = (base_url or "").lower()
    if not normalized:
        return "none_offline_deterministic"
    if "openrouter.ai" in normalized:
        return "external_research_gateway_openrouter"
    if "generativelanguage.googleapis.com" in normalized or "ai.google.dev" in normalized:
        return "external_expansion_google_ai_studio"
    if "huggingface.co" in normalized:
        return "external_open_weight_hf"
    return "external_open_weight_llmass_custom"


def _append_audit_record(record: Dict[str, Any], audit_path: Optional[Path] = None) -> None:
    """
    AR: يكتب سجل تدقيق مختصراً لكل محاولة استدعاء دون المساس بالبيانات الحتمية.
    EN: Appends a compact audit record for each model call without touching deterministic outputs.
    """
    target = audit_path or DEFAULT_AUDIT_LOG_PATH
    try:
        with target.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception:
        pass


def guard_arabic_text(text: Optional[str]) -> Optional[str]:
    """
    AR: حارس خفيف لسلامة النص العربي (UTF-8) لتوحيد نهايات الأسطر وإصلاح الترميز التالف الشائع.
    EN: Lightweight UTF-8 guard for Arabic text that normalizes line endings and repairs common mojibake.
    """
    if text is None:
        return None
    # AR: توحيد نهايات الأسطر وإزالة المسافات الطرفية.
    # EN: Normalize newlines and strip surrounding whitespace.
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    mojibake_markers = ("ظ„", "ظ‚", "ط§", "ط¨", "Ã", "Â", "\ufffd")
    if any(marker in cleaned for marker in mojibake_markers):
        try:
            repaired = cleaned.encode("latin-1", errors="ignore").decode("utf-8", errors="ignore").strip()
            if repaired and re.search(r"[\u0600-\u06FF]", repaired):
                cleaned = repaired
        except Exception:
            pass
    return cleaned


@dataclass
class ServiceConfig:
    """
    AR: إعدادات الاتصال بالخدمات البعيدة [EXTERNAL_OPEN_WEIGHT_LLMaaS] للنماذج الأربعة والبدائل البحثية.
    EN: Endpoint and model configuration [EXTERNAL_OPEN_WEIGHT_LLMaaS] for reasoning, Arabic, embedding, and reranker.
    """

    base_url: str
    api_key: str
    reasoning_model: str
    arabic_model: str
    embedding_base_url: str
    embedding_api_key: str
    embedding_model: str
    reranker_base_url: str
    reranker_api_key: str
    reranker_model: str
    fallback_models: List[str]
    timeout_seconds: int = 45
    max_retries: int = 2
    audit_enabled: bool = True
    referer_url: str = ""
    app_title: str = "AI-A2F-DEC03-Research"

    @classmethod
    def from_env(cls, env_path: str = ".env") -> "ServiceConfig":
        """
        AR: يبني ServiceConfig من ملف .env ومتغيرات البيئة مع الإبقاء على النماذج الأربعة كمرجع افتراضي.
        EN: Builds ServiceConfig from .env and environment variables keeping the four models as reference defaults.
        """
        _load_env_file(env_path)
        base_url = os.getenv("LLM_BASE_URL", "").strip().rstrip("/")
        api_key = os.getenv("LLM_API_KEY", "").strip()
        raw_fallbacks = os.getenv("LLM_FALLBACK_MODELS", "DeepSeek,GLM,Gemini")
        fallback_models = [m.strip() for m in raw_fallbacks.split(",") if m.strip()]
        audit_raw = (os.getenv("LLM_AUDIT_ENABLED", "true") or "true").strip().lower()
        return cls(
            base_url=base_url,
            api_key=api_key,
            reasoning_model=os.getenv("LLM_REASONING_MODEL", "Qwen3.8-27B-FP8").strip(),
            arabic_model=os.getenv("LLM_ARABIC_MODEL", "Karnak-6B-v1.0").strip(),
            embedding_base_url=os.getenv("EMBEDDING_BASE_URL", base_url).strip().rstrip("/"),
            embedding_api_key=os.getenv("EMBEDDING_API_KEY", api_key).strip(),
            embedding_model=os.getenv("EMBEDDING_MODEL", "Qwen3-Embedding-4B").strip(),
            reranker_base_url=os.getenv("RERANKER_BASE_URL", base_url).strip().rstrip("/"),
            reranker_api_key=os.getenv("RERANKER_API_KEY", api_key).strip(),
            reranker_model=os.getenv("RERANKER_MODEL", "Qwen3-Reranker-4B").strip(),
            fallback_models=fallback_models,
            timeout_seconds=_parse_timeout_seconds("LLM_TIMEOUT_SECONDS", 45),
            max_retries=_parse_int_env("LLM_MAX_RETRIES", 2, min_value=0),
            audit_enabled=audit_raw in {"1", "true", "yes", "on"},
            referer_url=os.getenv("LLM_HTTP_REFERER", "").strip(),
            app_title=os.getenv("LLM_APP_TITLE", "AI-A2F-DEC03-Research").strip(),
        )


class RemoteModelClient:
    """
    AR: عميل متوافق مع واجهة OpenAI للاستدعاء البعيد [EXTERNAL_OPEN_WEIGHT_LLMaaS] مع تدقيق ورجوع آمن.
    EN: OpenAI-compatible client [EXTERNAL_OPEN_WEIGHT_LLMaaS] with audit logging and safe deterministic fallback.
    """

    def __init__(self, config: Optional[ServiceConfig] = None, audit_path: Optional[Path] = None) -> None:
        """
        AR: يهيئ العميل بالإعدادات الممررة أو المستخرجة من البيئة.
        EN: Initializes the client with the provided ServiceConfig or environment defaults.
        """
        self.config = config or ServiceConfig.from_env()
        self.audit_path = audit_path or DEFAULT_AUDIT_LOG_PATH

    def is_configured(self) -> bool:
        """
        AR: يتحقق من توفر عنوان نقطة النهاية ومفتاح الوصول (وإلا يعمل المشروع في الوضع الحتمي المحلي).
        EN: Checks whether endpoint URL and API key are configured; otherwise the project stays offline-deterministic.
        """
        return bool(self.config.base_url and self.config.api_key)

    def _post_json(self, url: str, payload: Dict[str, Any], api_key: str) -> Dict[str, Any]:
        """
        AR: [EXTERNAL_OPEN_WEIGHT_LLMaaS] يرسل طلب JSON بنظام POST مع إعادة المحاولة عند الأعطال المؤقتة.
        EN: [EXTERNAL_OPEN_WEIGHT_LLMaaS] Sends a JSON POST request with bounded retries for transient errors.
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        # AR: ترويسات تعريفية اختيارية للبوابات البحثية (مثل OpenRouter) دون إرسال أي بيانات حساسة.
        # EN: Optional attribution headers for research gateways (e.g., OpenRouter) with zero sensitive data.
        if self.config.referer_url:
            headers["HTTP-Referer"] = self.config.referer_url
        if self.config.app_title:
            headers["X-Title"] = self.config.app_title

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        last_err: Optional[Exception] = None

        for _ in range(max(1, self.config.max_retries + 1)):
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
                    return json.loads(resp.read().decode("utf-8", errors="replace"))
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError) as exc:
                last_err = exc
        raise RuntimeError(f"فشل الاتصال بنقطة النهاية ({url}): {last_err}")

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        prefer_arabic: bool = False,
        temperature: float = 0.2,
        fallback_models: Optional[List[str]] = None,
        context_code: str = "RESEARCH_REF",
    ) -> Dict[str, Any]:
        """
        AR: [EXTERNAL_OPEN_WEIGHT_LLMaaS] يستدعي Qwen3.8-27B-FP8 أو Karnak-6B-v1.0 مع بدائل بحثية ورجوع حتمي.
            [TRAINING_BRIDGE]: المخرجات تفسيرية فقط ولا يجوز استخدامها لتعديل أرصدة أو قيود المحرك الحتمي.
        EN: [EXTERNAL_OPEN_WEIGHT_LLMaaS] Calls Qwen3.8-27B-FP8 or Karnak-6B-v1.0 with research fallbacks.
            [TRAINING_BRIDGE]: Outputs are explanatory only and must never mutate deterministic ledger figures.
        """
        # AR: حارس حوكمة لمنع تمرير بيانات سيادية خام في هذا المسار البحثي التدريبي.
        # EN: Governance guard preventing raw sovereign data from entering this research/training path.
        if context_code.upper() == "EGY_SOVEREIGN_RAW":
            raise ValueError("Egyptian sovereign data is excluded / Excluded by AI-A2F-Proj provenance policy.")

        provider_tier = _classify_provider_tier(self.config.base_url)

        if not self.is_configured():
            result = {
                "ok": False,
                "mode": "offline_deterministic_fallback",
                "provider_tier": provider_tier,
                "external_open_weight_llmass": False,
                "model_used": None,
                "reference_spec_match": False,
                "content": None,
                "error": "لم يتم ضبط LLM_BASE_URL أو LLM_API_KEY؛ يُعتمد على الحساب الحتمي المحلي.",
            }
            if self.config.audit_enabled:
                _append_audit_record(
                    {
                        "ts": datetime.now(timezone.utc).isoformat(),
                        "project": "AI-A2F-Proj",
                        "op": "chat_completion",
                        "context": context_code,
                        "ok": False,
                        "mode": result["mode"],
                        "provider_tier": provider_tier,
                    },
                    self.audit_path,
                )
            return result

        # AR: ترتيب النماذج المرشحة حسب اللغة المفضلة ثم قائمة البدائل البحثية الاحتياطية.
        # EN: Order candidate models by language preference followed by configured/passed fallbacks.
        primary = self.config.arabic_model if prefer_arabic else self.config.reasoning_model
        secondary = self.config.reasoning_model if prefer_arabic else self.config.arabic_model
        extra_fallbacks = fallback_models if fallback_models is not None else self.config.fallback_models
        candidates = [primary, secondary] + list(extra_fallbacks)
        models_to_try = list(dict.fromkeys([m.strip() for m in candidates if m and m.strip()]))

        url = f"{self.config.base_url}/chat/completions"
        last_error = "Unknown error"
        for model_name in models_to_try:
            payload = {
                "model": model_name,
                "messages": messages,
                "temperature": temperature,
            }
            try:
                data = self._post_json(url, payload, self.config.api_key)
                content = guard_arabic_text(data["choices"][0]["message"]["content"])
                is_ref_model = model_name in REFERENCE_OPEN_WEIGHT_MODELS
                result = {
                    "ok": True,
                    "mode": "remote_endpoint",
                    "provider_tier": provider_tier,
                    "external_open_weight_llmass": True,
                    "model_used": model_name,
                    "reference_spec_match": is_ref_model,
                    "content": content,
                }
                if self.config.audit_enabled:
                    _append_audit_record(
                        {
                            "ts": datetime.now(timezone.utc).isoformat(),
                            "project": "AI-A2F-Proj",
                            "op": "chat_completion",
                            "context": context_code,
                            "ok": True,
                            "mode": "remote_endpoint",
                            "provider_tier": provider_tier,
                            "model_used": model_name,
                            "reference_spec_match": is_ref_model,
                        },
                        self.audit_path,
                    )
                return result
            except Exception as exc:
                last_error = str(exc)

        fallback_result = {
            "ok": False,
            "mode": "offline_deterministic_fallback",
            "provider_tier": provider_tier,
            "external_open_weight_llmass": False,
            "model_used": None,
            "reference_spec_match": False,
            "content": None,
            "error": last_error,
        }
        if self.config.audit_enabled:
            _append_audit_record(
                {
                    "ts": datetime.now(timezone.utc).isoformat(),
                    "project": "AI-A2F-Proj",
                    "op": "chat_completion",
                    "context": context_code,
                    "ok": False,
                    "mode": "offline_deterministic_fallback",
                    "provider_tier": provider_tier,
                    "error": last_error,
                },
                self.audit_path,
            )
        return fallback_result

    def embed_texts(self, texts: List[str]) -> Optional[List[List[float]]]:
        """
        AR: [EXTERNAL_OPEN_WEIGHT_LLMaaS] يستدعي خدمة التضمين (Qwen3-Embedding-4B) عبر /embeddings.
            عند غياب الخدمة الخارجية يُرجع None ليتحول الفهرس إلى التضمين المسبق أو البحث النصي المحلي.
        EN: [EXTERNAL_OPEN_WEIGHT_LLMaaS] Calls Qwen3-Embedding-4B via /embeddings; returns None for precomputed fallback.
        """
        if not (self.config.embedding_base_url and self.config.embedding_api_key and texts):
            return None
        url = f"{self.config.embedding_base_url}/embeddings"
        payload = {"model": self.config.embedding_model, "input": texts}
        try:
            data = self._post_json(url, payload, self.config.embedding_api_key)
            return [item["embedding"] for item in data["data"]]
        except Exception:
            return None

    def rerank(
        self,
        query: str,
        documents: List[str],
        top_n: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        AR: [EXTERNAL_OPEN_WEIGHT_LLMaaS] يستدعي إعادة الترتيب (Qwen3-Reranker-4B) عبر /rerank،
            ومع الرجوع الحتمي يحافظ على الترتيب الأصلي للمستندات المرجعية دون اختلاق درجات.
        EN: [EXTERNAL_OPEN_WEIGHT_LLMaaS] Calls Qwen3-Reranker-4B via /rerank, preserving original order on fallback.
        """
        if not documents:
            return []

        if not (self.config.reranker_base_url and self.config.reranker_api_key):
            limit = top_n if top_n is not None else len(documents)
            return [
                {"index": i, "score": 0.0, "document": doc, "source": "deterministic_order"}
                for i, doc in enumerate(documents[:limit])
            ]

        url = f"{self.config.reranker_base_url}/rerank"
        payload: Dict[str, Any] = {
            "model": self.config.reranker_model,
            "query": query,
            "documents": documents,
        }
        if top_n is not None:
            payload["top_n"] = top_n

        try:
            data = self._post_json(url, payload, self.config.reranker_api_key)
            results = data.get("results", [])
            parsed: List[Dict[str, Any]] = []
            for item in results:
                idx = item.get("index")
                if isinstance(idx, int) and 0 <= idx < len(documents):
                    parsed.append(
                        {
                            "index": idx,
                            "score": float(item.get("relevance_score", item.get("score", 0.0))),
                            "document": documents[idx],
                            "source": "external_open_weight_llmass",
                        }
                    )
            if parsed:
                return parsed[:top_n] if top_n is not None else parsed
        except Exception:
            pass

        limit = top_n if top_n is not None else len(documents)
        return [
            {"index": i, "score": 0.0, "document": doc, "source": "deterministic_order"}
            for i, doc in enumerate(documents[:limit])
        ]


if __name__ == "__main__":
    client = RemoteModelClient()
    print("Project:", "AI-A2F-Proj")
    print("Provider tier:", _classify_provider_tier(client.config.base_url))
    print("Configured:", client.is_configured())
    print("Reasoning model:", client.config.reasoning_model)
    print("Arabic model:", client.config.arabic_model)
    print("Embedding model:", client.config.embedding_model)
    print("Reranker model:", client.config.reranker_model)
    print("Fallback models:", client.config.fallback_models)