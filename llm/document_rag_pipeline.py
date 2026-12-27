"""
AR: طبقة الاسترجاع متعدد المسارات والمقارنة عبر الزمن لمشروع AI-A2F-Proj (من المحاسبة الذكية إلى المالية العامة — DEC-03).
    نشأت فكرة المشروع استجابة لدعوات هاكاثون إمباكت (ITIDA / IMPACT Hackathon في 15-16 ديسمبر 2026)،
    وأُعيد توظيف الجهد كمشروع بحثي تدريبي مستقل مع حظر صارم لأي بيانات سيادية مصرية،
    واعتماد المغرب (MAR) كمرجع مناظرة والسعودية (SAU) كمرجع خليجي، مع فصل كامل عن المحرك الحتمي.

EN: Multi-track retrieval and temporal comparison pipeline for AI-A2F-Proj (Accounting to Public Finance — DEC-03).
    Originated from Impact Hackathon invitations (ITIDA, Dec 15-16, 2026) and repurposed into an independent
    R&D/training project with strict exclusion of Egyptian sovereign data, using Morocco (MAR) as peer reference
    and Saudi Arabia (SAU) as Gulf benchmark, strictly separated from the deterministic engine.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# AR: قائمة رموز السياقات السيادية المحظورة في هذا المسار البحثي.
# EN: Blocked sovereign codes enforced by the AI-A2F-Proj provenance policy.
BLOCKED_SOVEREIGN_CODES = {"EGY_SOVEREIGN", "EGY_SOVEREIGN_RAW", "EGY_GOV", "EGY_MOF"}


def _validate_non_egyptian_sovereign(country_code: str, jurisdiction: str = "") -> None:
    """
    AR: يتحقق من عدم تمرير أي بيانات أو سياقات سيادية مصرية إلى طبقة الاسترجاع.
    EN: Enforces the zero-Egyptian-sovereign-data rule across ingestion and retrieval.
    """
    c_norm = (country_code or "").strip().upper()
    j_norm = (jurisdiction or "").strip().upper()
    if c_norm in {"EGY", *BLOCKED_SOVEREIGN_CODES} or j_norm in {"EGY", *BLOCKED_SOVEREIGN_CODES}:
        raise ValueError(
            "Egyptian sovereign data is prohibited in AI-A2F-Proj RAG pipeline "
            "(use MAR, SAU, or GLOBAL reference contexts)."
        )


@dataclass
class DocumentChunk:
    """
    AR: مقطع معرفي موثّق من مصدر مفتوح للعموم مع بيانات المنشأ والولاية والاطلاع.
    EN: Cited knowledge chunk from a public source carrying provenance, jurisdiction, and retrieval metadata.
    """

    doc_id: str
    country_code: str  # مثال: MAR | SAU | GLOBAL
    accounting_basis: str  # مثال: GFSM_2014 | cash | accrual | macro_index
    title_ar: str
    title_en: str
    source_org: str
    source_url: str
    access_date: str  # تاريخ الاطلاع (YYYY-MM-DD)
    report_period: str  # مثال: "2026-06" أو "2026-12"
    page_number: int  # رقم الصفحة للتوثيق
    category: str  # external_shock | prior_estimate | debt_structure | fiscal_indicator
    content_ar: str
    content_en: str
    metrics: Dict[str, float]  # أرقام مستخلصة إن وجدت
    jurisdiction: str = "GLOBAL"
    retrieved_at: str = ""
    egypt_sovereign_data: bool = False


class DocumentRAGPipeline:
    """
    AR: محرك استرجاع متعدد الأبعاد يقارن التقديرات السابقة بالتطورات الحديثة ويجهّز حزمة السياق (Context Pack).
    EN: Multi-track retrieval engine comparing prior estimates against recent updates and building Context Packs.
    """

    def __init__(self, knowledge_store_path: str = "rag_knowledge_store.jsonl") -> None:
        """
        AR: يهيئ مخزن المعرفة الإلحاقي ويحمّل المقاطع المعتمدة مع تطبيق قيود الحوكمة.
        EN: Initializes the append-only knowledge store and loads valid chunks under governance checks.
        """
        self.store_path = Path(knowledge_store_path)
        self.chunks: List[DocumentChunk] = []
        self._load_store()

    def _load_store(self) -> None:
        """
        AR: يقرأ مخزن JSONL ويتجاهل أو يرفض أي مقطع يحمل بيانات سيادية مصرية محظورة.
        EN: Loads JSONL chunks while normalizing defaults and excluding any blocked Egyptian sovereign records.
        """
        self.chunks = []
        if not self.store_path.exists() or self.store_path.stat().st_size == 0:
            return
        now_iso = datetime.now(timezone.utc).isoformat()
        with self.store_path.open("r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                data = json.loads(line)
                country = str(data.get("country_code", "GLOBAL")).upper()
                jurisdiction = str(data.get("jurisdiction", country)).upper()
                if country in {"EGY", *BLOCKED_SOVEREIGN_CODES} or bool(data.get("egypt_sovereign_data", False)):
                    continue
                data.setdefault("country_code", "GLOBAL")
                data.setdefault("accounting_basis", "GFSM_2014")
                data.setdefault("jurisdiction", jurisdiction)
                data.setdefault("retrieved_at", data.get("access_date") or now_iso)
                data.setdefault("egypt_sovereign_data", False)
                self.chunks.append(DocumentChunk(**data))

    def add_chunk(self, chunk: DocumentChunk) -> None:
        """
        AR: يضيف مقطع مستند موثّقاً إلى مخزن المعرفة بصيغة إلحاقية (Append-Only) بعد التحقق من الحظر.
        EN: Appends a verified chunk to the JSONL knowledge store after enforcing the sovereign data guard.
        """
        if chunk.egypt_sovereign_data:
            raise ValueError("Egyptian sovereign data flag is True; ingestion blocked by AI-A2F-Proj policy.")
        _validate_non_egyptian_sovereign(chunk.country_code, chunk.jurisdiction)
        chunk.country_code = chunk.country_code.strip().upper()
        chunk.jurisdiction = (chunk.jurisdiction or chunk.country_code).strip().upper()
        if not chunk.retrieved_at:
            chunk.retrieved_at = datetime.now(timezone.utc).isoformat()

        self.chunks.append(chunk)
        with self.store_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """
        AR: يجزّئ النص العربي والإنجليزي إلى رموز بحث مع إزالة الرموز غير اللفظية.
        EN: Tokenizes Arabic and English text into normalized search terms.
        """
        cleaned = re.sub(r"[^\w\u0600-\u06FF]+", " ", text.lower())
        return {tok for tok in cleaned.split() if len(tok) > 1}

    def _score_chunk(self, query_tokens: set[str], chunk: DocumentChunk) -> float:
        """
        AR: يحسب درجة التطابق اللفظي بين الاستعلام والمقطع المعرفي.
        EN: Computes lexical overlap relevance between the query tokens and a chunk.
        """
        doc_text = (
            f"{chunk.country_code} {chunk.jurisdiction} {chunk.accounting_basis} "
            f"{chunk.title_ar} {chunk.title_en} {chunk.content_ar} {chunk.content_en} {chunk.source_org}"
        )
        doc_tokens = self._tokenize(doc_text)
        if not doc_tokens or not query_tokens:
            return 0.0
        overlap = len(query_tokens & doc_tokens)
        return overlap / max(len(query_tokens), 1)

    def retrieve_multi_track(
        self,
        query: str,
        country_code: Optional[str] = None,
        include_global_shocks: bool = True,
        top_k_per_track: int = 3,
    ) -> Dict[str, List[Dict[str, Any]]]:
        """
        AR: يسترجع المقاطع عبر المسارات الأربعة مع تصفية الولاية وحظر أي طلب سيادي مصري.
        EN: Retrieves chunks across four policy tracks with jurisdiction filtering and Egypt sovereign guard.
        """
        if country_code:
            _validate_non_egyptian_sovereign(country_code, country_code)

        query_tokens = self._tokenize(query)
        tracks: Dict[str, List[tuple[float, DocumentChunk]]] = {
            "external_shock": [],
            "prior_estimate": [],
            "debt_structure": [],
            "fiscal_indicator": [],
        }

        for chunk in self.chunks:
            if chunk.category not in tracks:
                continue
            if country_code:
                is_target_country = chunk.country_code.upper() == country_code.upper()
                is_global = include_global_shocks and chunk.country_code.upper() == "GLOBAL"
                if not (is_target_country or is_global):
                    continue
            score = self._score_chunk(query_tokens, chunk)
            tracks[chunk.category].append((score, chunk))

        results: Dict[str, List[Dict[str, Any]]] = {}
        for track_name, scored_items in tracks.items():
            scored_items.sort(key=lambda x: (x[0], x[1].report_period), reverse=True)
            results[track_name] = [
                {**asdict(c), "relevance_score": round(s, 3)}
                for s, c in scored_items[:top_k_per_track]
            ]
        return results

    def compute_temporal_diff(
        self,
        metric_key: str,
        country_code: Optional[str] = None,
        baseline_period: Optional[str] = None,
        latest_period: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        AR: يحسب الفرق الزمني الحتمي بين تقدير سابق وبيان أحدث لاكتشاف الفجوات المعرفية.
        EN: Computes deterministic temporal deltas between baseline and latest observations.
        """
        if country_code:
            _validate_non_egyptian_sovereign(country_code, country_code)

        observations = [
            (
                c.report_period,
                float(c.metrics[metric_key]),
                c.country_code,
                c.doc_id,
                c.source_org,
                c.page_number,
            )
            for c in self.chunks
            if metric_key in c.metrics
            and (not country_code or c.country_code.upper() == country_code.upper() or c.country_code.upper() == "GLOBAL")
        ]
        if not observations:
            return {
                "metric_key": metric_key,
                "country_code": country_code or "ALL",
                "status": "knowledge_gap",
                "message_ar": f"فجوة معرفية: لا توجد بيانات تاريخية مسجلة للمؤشر ({metric_key}).",
                "message_en": f"Knowledge gap: no historical observations found for ({metric_key}).",
            }

        observations.sort(key=lambda x: x[0])
        base_obs = (
            next((o for o in observations if o[0] == baseline_period), observations[0])
            if baseline_period
            else observations[0]
        )
        new_obs = (
            next((o for o in reversed(observations) if o[0] == latest_period), observations[-1])
            if latest_period
            else observations[-1]
        )

        delta_val = round(new_obs[1] - base_obs[1], 4)
        pct_change = round((delta_val / base_obs[1]) * 100, 2) if base_obs[1] != 0 else None

        return {
            "metric_key": metric_key,
            "country_code": country_code or "ALL",
            "status": "compared",
            "baseline": {
                "period": base_obs[0],
                "value": base_obs[1],
                "country_code": base_obs[2],
                "doc_id": base_obs[3],
                "source_org": base_obs[4],
                "page": base_obs[5],
            },
            "latest": {
                "period": new_obs[0],
                "value": new_obs[1],
                "country_code": new_obs[2],
                "doc_id": new_obs[3],
                "source_org": new_obs[4],
                "page": new_obs[5],
            },
            "delta": delta_val,
            "pct_change": pct_change,
        }

    def build_decision_compass_pack(
        self,
        research_topic: str,
        country_code: str = "MAR",
        benchmark_country_code: Optional[str] = "SAU",
        tracked_metrics: Optional[List[str]] = None,
        shock_bps_list: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """
        AR: يبني حزمة السياق الكاملة لدولة مناظرة مع مرجع إقليمي واستشهادات موثّقة.
        EN: Builds a complete Context Pack for a target jurisdiction with optional regional benchmark and citations.
        """
        _validate_non_egyptian_sovereign(country_code, country_code)
        if benchmark_country_code:
            _validate_non_egyptian_sovereign(benchmark_country_code, benchmark_country_code)

        if tracked_metrics is None:
            tracked_metrics = [
                "global_interest_rate_pct",
                "debt_service_gdp_pct",
                "variable_rate_share_pct",
            ]
        if shock_bps_list is None:
            shock_bps_list = [0, 100, 200, -50]

        retrieved = self.retrieve_multi_track(research_topic, country_code=country_code)
        benchmark_retrieved = (
            self.retrieve_multi_track(
                research_topic,
                country_code=benchmark_country_code,
                include_global_shocks=False,
            )
            if benchmark_country_code
            else {}
        )

        diffs = [self.compute_temporal_diff(m, country_code=country_code) for m in tracked_metrics]
        knowledge_gaps = [d for d in diffs if d.get("status") == "knowledge_gap"]

        citations_map: Dict[str, Dict[str, Any]] = {}
        for track_group in (retrieved, benchmark_retrieved):
            for items in track_group.values():
                for item in items:
                    key = f"{item['doc_id']}_p{item['page_number']}"
                    citations_map[key] = {
                        "doc_id": item["doc_id"],
                        "country_code": item["country_code"],
                        "jurisdiction": item.get("jurisdiction", item["country_code"]),
                        "accounting_basis": item["accounting_basis"],
                        "title_ar": item["title_ar"],
                        "title_en": item["title_en"],
                        "source_org": item["source_org"],
                        "source_url": item["source_url"],
                        "access_date": item["access_date"],
                        "retrieved_at": item.get("retrieved_at", item["access_date"]),
                        "page_number": item["page_number"],
                    }

        return {
            "project_id": "AI-A2F-Proj",
            "egypt_sovereign_data_used": False,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "research_topic": research_topic,
            "target_country": country_code,
            "benchmark_country": benchmark_country_code,
            "retrieved_tracks": retrieved,
            "benchmark_tracks": benchmark_retrieved,
            "temporal_comparisons": diffs,
            "knowledge_gaps": knowledge_gaps,
            "scenario_parameters": {
                "interest_rate_shocks_bps": shock_bps_list,
                "note": "تُمرَّر هذه المعاملات إلى المحرك الحتمي أو وحدة السيناريوهات لحساب الأثر الكمي.",
            },
            "verified_citations": list(citations_map.values()),
        }


def seed_peer_country_demo_data(pipeline: DocumentRAGPipeline) -> None:
    """
    AR: يبذر بيانات تجريبية أولية للمغرب (MAR) والسعودية (SAU) والمؤشرات العالمية (GLOBAL) دون بيانات سيادية مصرية.
    EN: Seeds demo chunks for Morocco (MAR), Saudi Arabia (SAU), and GLOBAL with zero Egyptian sovereign data.
    """
    if pipeline.chunks:
        return

    now_dt = datetime.now(timezone.utc)
    access_today = now_dt.strftime("%Y-%m-%d")
    retrieved_iso = now_dt.isoformat()
    demo_chunks = [
        DocumentChunk(
            doc_id="DOC-GLOBAL-RATE-2026-06",
            country_code="GLOBAL",
            jurisdiction="GLOBAL",
            accounting_basis="macro_index",
            title_ar="مرجع أسعار الفائدة العالمية — تقدير سابق",
            title_en="Global Interest Rate Reference — Prior Baseline",
            source_org="IMF DataMapper",
            source_url="https://www.imf.org/external/datamapper/",
            access_date=access_today,
            retrieved_at=retrieved_iso,
            report_period="2026-06",
            page_number=1,
            category="external_shock",
            content_ar="متوسط مرجعي لأسعار الفائدة العالمية في التقدير السابق عند 4.5%.",
            content_en="Prior reference average for global interest rates at 4.5%.",
            metrics={"global_interest_rate_pct": 4.5},
        ),
        DocumentChunk(
            doc_id="DOC-GLOBAL-RATE-2026-12",
            country_code="GLOBAL",
            jurisdiction="GLOBAL",
            accounting_basis="macro_index",
            title_ar="تحديث أسعار الفائدة العالمية — بيان أحدث",
            title_en="Global Interest Rate Update — Latest Observation",
            source_org="IMF Country & Macro Portal",
            source_url="https://www.imf.org/en/Countries",
            access_date=access_today,
            retrieved_at=retrieved_iso,
            report_period="2026-12",
            page_number=3,
            category="external_shock",
            content_ar="تحديث يرفع متوسط أسعار الفائدة العالمية إلى 5.25% (+75 نقطة أساس).",
            content_en="Update raising expected global interest rates to 5.25% (+75 bps).",
            metrics={"global_interest_rate_pct": 5.25},
        ),
        DocumentChunk(
            doc_id="DOC-MAR-DEBT-PRIOR-2026-06",
            country_code="MAR",
            jurisdiction="MAR",
            accounting_basis="GFSM_2014",
            title_ar="تقديرات خدمة الدين في المغرب — فترة سابقة",
            title_en="Morocco Debt Service Estimates — Prior Period",
            source_org="وزارة الاقتصاد والمالية المغربية / World Bank DataBank",
            source_url="https://www.finances.gov.ma/",
            access_date=access_today,
            retrieved_at=retrieved_iso,
            report_period="2026-06",
            page_number=12,
            category="prior_estimate",
            content_ar="تقدير مرجعي لخدمة الدين كنسبة من الناتج المحلي الإجمالي في النشرة السابقة.",
            content_en="Prior reference estimate for debt service as a share of GDP.",
            metrics={"debt_service_gdp_pct": 4.1},
        ),
        DocumentChunk(
            doc_id="DOC-MAR-DEBT-STRUCT-2026-11",
            country_code="MAR",
            jurisdiction="MAR",
            accounting_basis="GFSM_2014",
            title_ar="هيكل الدين العام في المغرب ونسبة التعرض لإعادة التسعير",
            title_en="Morocco Public Debt Structure & Repricing Exposure",
            source_org="World Bank IDS",
            source_url="https://www.worldbank.org/en/programs/debt-statistics",
            access_date=access_today,
            retrieved_at=retrieved_iso,
            report_period="2026-11",
            page_number=19,
            category="debt_structure",
            content_ar="توصيف توزيع الدين بين محلي وخارجي وآجال الاستحقاق للمقارنة مع المؤشرات الدولية.",
            content_en="Breakdown of domestic vs. external debt and maturities for international comparison.",
            metrics={"variable_rate_share_pct": 29.0, "debt_service_gdp_pct": 4.4},
        ),
        DocumentChunk(
            doc_id="DOC-SAU-FISCAL-BENCH-2026-11",
            country_code="SAU",
            jurisdiction="SAU",
            accounting_basis="accrual",
            title_ar="مرجع خليجي للمقارنة الهيكلية — الميزانية العامة",
            title_en="Gulf Structural Benchmark — Budgetary Indicators",
            source_org="وزارة المالية السعودية",
            source_url="https://www.mof.gov.sa/en/budget/Pages/default.aspx",
            access_date=access_today,
            retrieved_at=retrieved_iso,
            report_period="2026-11",
            page_number=7,
            category="fiscal_indicator",
            content_ar="مرجع هيكلي خليجي يوضح اختلاف حساسية الموازنة بين اقتصادات الطاقة والتمويل المختلط.",
            content_en="Gulf structural benchmark illustrating fiscal sensitivity differences.",
            metrics={"variable_rate_share_pct": 18.0},
        ),
    ]
    for ch in demo_chunks:
        pipeline.add_chunk(ch)


if __name__ == "__main__":
    rag = DocumentRAGPipeline()
    seed_peer_country_demo_data(rag)

    topic = "تحليل تأثير ارتفاع أسعار الفائدة العالمية على خدمة الدين في دولة مناظرة"
    pack = rag.build_decision_compass_pack(
        research_topic=topic,
        country_code="MAR",
        benchmark_country_code="SAU",
    )
    print(json.dumps(pack, ensure_ascii=False, indent=2))