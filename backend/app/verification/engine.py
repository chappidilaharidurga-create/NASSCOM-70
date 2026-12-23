from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from app.ai.interfaces import (
    ClaimExtractor,
    EvidenceCandidate,
    EvidenceSearchProvider,
    EvidenceSummarizer,
    ProviderResult,
)
from app.ai.registry import (
    get_claim_extractor,
    get_evidence_search_provider,
    get_evidence_summarizer,
)
from app.verification.language import detect_script_language
from app.verification.verdict_policy import (
    VerdictDecision,
    aggregate_overall_verdict,
    decide_claim_verdict,
)


@dataclass
class EvaluatedClaim:
    claim_index: int
    original_text: str
    normalized_text: str
    language: str
    verifiability: str
    decision: VerdictDecision
    evidence: list[EvidenceCandidate] = field(default_factory=list)
    model_confidence: float | None = None
    method: str = "deterministic_evidence_policy"


@dataclass
class VerificationPipelineOutput:
    language_detected: str
    claims: list[EvaluatedClaim]
    overall_decision: VerdictDecision
    model_confidence: float | None
    service_runs: list[dict[str, Any]]
    credibility_factors: list[dict[str, Any]]
    limitations: list[str]
    summary: str
    explanation: str


class VerificationEngine:
    def __init__(
        self,
        claim_extractor: ClaimExtractor | None = None,
        search_provider: EvidenceSearchProvider | None = None,
        summarizer: EvidenceSummarizer | None = None,
    ) -> None:
        self.claim_extractor = claim_extractor or get_claim_extractor()
        self.search_provider = search_provider or get_evidence_search_provider()
        self.summarizer = summarizer or get_evidence_summarizer()

    async def verify_text(
        self,
        text: str,
        language: str = "auto",
    ) -> VerificationPipelineOutput:
        service_runs: list[dict[str, Any]] = []
        limitations: list[str] = []
        detected_lang = detect_script_language(text, language)

        # 1. Claim extraction
        extract_res: ProviderResult = await self.claim_extractor.extract_claims(text, detected_lang)
        service_runs.append(
            {
                "service_name": "Claim Extraction",
                "provider_name": extract_res.provider_name,
                "status": extract_res.status,
                "duration_ms": extract_res.duration_ms,
                "detail": extract_res.detail,
                "version": extract_res.version,
            }
        )
        raw_claims = extract_res.data.get("claims", []) if extract_res.status == "COMPLETED" else []
        if not raw_claims and text.strip():
            raw_claims = [
                {
                    "original_text": text.strip()[:500],
                    "normalized_text": text.strip()[:500],
                    "verifiability": "FACTUAL",
                }
            ]

        # 2. Evidence retrieval & evaluation per factual claim
        evaluated_claims: list[EvaluatedClaim] = []
        search_unavailable_recorded = False
        search_total_ms = 0
        search_any_success = False
        search_any_fail = False
        eval_total_ms = 0
        all_evidence: list[EvidenceCandidate] = []

        for idx, item in enumerate(raw_claims[:10]):
            orig = str(item.get("original_text", "")).strip()
            norm = str(item.get("normalized_text") or orig).strip()
            verifiability = str(item.get("verifiability") or "FACTUAL")
            if not orig:
                continue

            if verifiability == "OPINION":
                evaluated_claims.append(
                    EvaluatedClaim(
                        claim_index=idx,
                        original_text=orig,
                        normalized_text=norm,
                        language=detected_lang,
                        verifiability="OPINION",
                        decision=VerdictDecision(
                            verdict="UNVERIFIED",
                            evidence_strength="INSUFFICIENT",
                            rationale="Statement appears to express an opinion or value judgment rather than a verifiable fact.",
                        ),
                    )
                )
                continue

            search_res = await self.search_provider.search(norm, detected_lang)
            search_total_ms += search_res.duration_ms or 0
            candidates: list[EvidenceCandidate] = search_res.data.get("candidates", []) or []

            if search_res.status == "UNAVAILABLE":
                search_unavailable_recorded = True
            elif search_res.status == "COMPLETED":
                search_any_success = True
            elif search_res.status == "FAILED":
                search_any_fail = True

            t_eval = time.monotonic()
            eval_res = await self.summarizer.evaluate_claim(norm, candidates, detected_lang)
            eval_total_ms += int((time.monotonic() - t_eval) * 1000)

            final_candidates = eval_res.data.get("evidence", candidates)
            model_conf = eval_res.data.get("model_confidence")
            decision = decide_claim_verdict(final_candidates)
            all_evidence.extend(final_candidates)

            evaluated_claims.append(
                EvaluatedClaim(
                    claim_index=idx,
                    original_text=orig,
                    normalized_text=norm,
                    language=detected_lang,
                    verifiability=verifiability,
                    decision=decision,
                    evidence=final_candidates,
                    model_confidence=model_conf if isinstance(model_conf, (int, float)) else None,
                    method=eval_res.provider_name,
                )
            )

        if search_unavailable_recorded:
            service_runs.append(
                {
                    "service_name": "Evidence Retrieval",
                    "provider_name": self.search_provider.name,
                    "status": "UNAVAILABLE",
                    "duration_ms": None,
                    "detail": "No external search or fact-check provider is configured; no citations were invented.",
                    "version": None,
                }
            )
            limitations.append(
                "External evidence retrieval is not configured on this server. Configure Google Fact Check, Tavily, or Serper in backend/.env to retrieve live sources."
            )
        elif search_any_fail and not search_any_success:
            service_runs.append(
                {
                    "service_name": "Evidence Retrieval",
                    "provider_name": self.search_provider.name,
                    "status": "FAILED",
                    "duration_ms": search_total_ms,
                    "detail": "Evidence provider returned an error for all queries.",
                    "version": None,
                }
            )
            limitations.append("Live evidence retrieval failed due to an upstream provider error.")
        else:
            service_runs.append(
                {
                    "service_name": "Evidence Retrieval",
                    "provider_name": self.search_provider.name,
                    "status": "COMPLETED",
                    "duration_ms": search_total_ms,
                    "detail": f"Retrieved {len(all_evidence)} evidence source(s) across {len(evaluated_claims)} claim(s).",
                    "version": None,
                }
            )

        service_runs.append(
            {
                "service_name": "Evidence Evaluation",
                "provider_name": self.summarizer.name,
                "status": "COMPLETED",
                "duration_ms": eval_total_ms,
                "detail": "Applied transparent verdict policy separated from model confidence.",
                "version": "1.0",
            }
        )

        overall = aggregate_overall_verdict([c.decision for c in evaluated_claims])
        primary_count = sum(1 for e in all_evidence if e.source_type == "PRIMARY")
        fc_count = sum(1 for e in all_evidence if e.source_type == "FACT_CHECK")
        unique_publishers = len({e.publisher for e in all_evidence if e.publisher})

        credibility_factors = [
            {
                "factor": "Source Diversity",
                "value": f"{unique_publishers} unique publisher(s)",
                "note": "Independent corroboration improves reliability.",
            },
            {
                "factor": "Primary & Official Sources",
                "value": f"{primary_count} primary source(s)",
                "note": "Government, academic, and original institutional sources are prioritized.",
            },
            {
                "factor": "Established Fact-Checkers",
                "value": f"{fc_count} fact-check review(s)",
                "note": "Reviews from established fact-checking organizations.",
            },
        ]

        limitations.append(
            "Automated analysis assists investigation and does not replace independent human verification."
        )
        if detected_lang in {"te", "hi"}:
            limitations.append(
                f"Detected script language '{detected_lang}': accuracy depends on provider multilingual support."
            )

        summary = (
            f"Overall verdict: {overall.verdict} (evidence strength: {overall.evidence_strength}). "
            f"{len(evaluated_claims)} claim(s) analyzed against {len(all_evidence)} retrieved source(s)."
        )
        explanation = overall.rationale

        return VerificationPipelineOutput(
            language_detected=detected_lang,
            claims=evaluated_claims,
            overall_decision=overall,
            model_confidence=None,
            service_runs=service_runs,
            credibility_factors=credibility_factors,
            limitations=limitations,
            summary=summary,
            explanation=explanation,
        )
