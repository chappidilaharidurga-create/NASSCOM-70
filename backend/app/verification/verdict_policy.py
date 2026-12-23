from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from app.ai.interfaces import EvidenceCandidate

Verdict = Literal["VERIFIED", "MISLEADING", "UNVERIFIED", "MIXED"]
EvidenceStrength = Literal["STRONG", "MODERATE", "LIMITED", "INSUFFICIENT"]

_HIGH_CREDIBILITY_TYPES = {"PRIMARY", "FACT_CHECK"}


@dataclass
class VerdictDecision:
    verdict: Verdict
    evidence_strength: EvidenceStrength
    rationale: str


def _weight(source: EvidenceCandidate) -> int:
    return 2 if source.source_type in _HIGH_CREDIBILITY_TYPES else 1


def decide_claim_verdict(evidence: list[EvidenceCandidate]) -> VerdictDecision:
    """
    Deterministic, transparent verdict policy.
    Never invents verdicts without real retrieved evidence.
    """
    if not evidence:
        return VerdictDecision(
            verdict="UNVERIFIED",
            evidence_strength="INSUFFICIENT",
            rationale="No reliable external evidence was retrieved for this claim.",
        )

    support_weight = sum(_weight(e) for e in evidence if e.stance == "SUPPORTING")
    contradict_weight = sum(_weight(e) for e in evidence if e.stance == "CONTRADICTING")
    qualify_weight = sum(_weight(e) for e in evidence if e.stance == "QUALIFYING")
    total_decisive = support_weight + contradict_weight + qualify_weight

    high_cred_count = sum(1 for e in evidence if e.source_type in _HIGH_CREDIBILITY_TYPES)

    if total_decisive == 0:
        strength: EvidenceStrength = "LIMITED" if len(evidence) >= 2 else "INSUFFICIENT"
        return VerdictDecision(
            verdict="UNVERIFIED",
            evidence_strength=strength,
            rationale=(
                f"{len(evidence)} source(s) were retrieved, but none provided a clear supporting, "
                "contradicting, or qualifying determination."
            ),
        )

    if support_weight > 0 and contradict_weight > 0:
        strength = "STRONG" if high_cred_count >= 2 else ("MODERATE" if total_decisive >= 3 else "LIMITED")
        return VerdictDecision(
            verdict="MIXED",
            evidence_strength=strength,
            rationale=(
                "Retrieved evidence contains both supporting and contradicting signals across "
                f"{len(evidence)} source(s)."
            ),
        )

    if qualify_weight > 0 and support_weight > 0 and contradict_weight == 0:
        return VerdictDecision(
            verdict="MIXED",
            evidence_strength="MODERATE" if high_cred_count >= 1 else "LIMITED",
            rationale="Evidence supports parts of the claim while qualifying or adding important context.",
        )

    if contradict_weight >= 2 or (contradict_weight > 0 and support_weight == 0 and qualify_weight == 0):
        strength = "STRONG" if (contradict_weight >= 3 and high_cred_count >= 1) else (
            "MODERATE" if contradict_weight >= 2 else "LIMITED"
        )
        return VerdictDecision(
            verdict="MISLEADING",
            evidence_strength=strength,
            rationale=(
                "Retrieved credible evidence contradicts the claim or indicates material missing context."
            ),
        )

    if support_weight >= 2 and contradict_weight == 0 and qualify_weight == 0:
        strength = "STRONG" if (support_weight >= 3 and high_cred_count >= 1) else "MODERATE"
        return VerdictDecision(
            verdict="VERIFIED",
            evidence_strength=strength,
            rationale="Multiple or primary/fact-check sources consistently support the claim.",
        )

    return VerdictDecision(
        verdict="UNVERIFIED",
        evidence_strength="LIMITED",
        rationale="Available evidence is too limited or indirect to reach a decisive verdict.",
    )


def aggregate_overall_verdict(claim_decisions: list[VerdictDecision]) -> VerdictDecision:
    if not claim_decisions:
        return VerdictDecision(
            verdict="UNVERIFIED",
            evidence_strength="INSUFFICIENT",
            rationale="No verifiable factual claims were extracted or sufficient evidence was unavailable.",
        )

    verdicts = {d.verdict for d in claim_decisions}
    strengths = [d.evidence_strength for d in claim_decisions]

    if "STRONG" in strengths:
        overall_strength: EvidenceStrength = "STRONG"
    elif "MODERATE" in strengths:
        overall_strength = "MODERATE"
    elif "LIMITED" in strengths:
        overall_strength = "LIMITED"
    else:
        overall_strength = "INSUFFICIENT"

    if verdicts == {"VERIFIED"}:
        return VerdictDecision(
            verdict="VERIFIED",
            evidence_strength=overall_strength,
            rationale="All evaluated claims are supported by retrieved credible evidence.",
        )
    if verdicts == {"MISLEADING"}:
        return VerdictDecision(
            verdict="MISLEADING",
            evidence_strength=overall_strength,
            rationale="Evaluated claims are contradicted by retrieved credible evidence.",
        )
    if "VERIFIED" in verdicts and "MISLEADING" in verdicts:
        return VerdictDecision(
            verdict="MIXED",
            evidence_strength=overall_strength,
            rationale="Some claims are supported while other material claims are contradicted.",
        )
    if "MIXED" in verdicts:
        return VerdictDecision(
            verdict="MIXED",
            evidence_strength=overall_strength,
            rationale="At least one material claim received mixed or qualifying evidence.",
        )
    if "MISLEADING" in verdicts and "UNVERIFIED" in verdicts:
        return VerdictDecision(
            verdict="MISLEADING",
            evidence_strength=overall_strength,
            rationale="At least one claim is contradicted by credible evidence, while others remain unverified.",
        )
    return VerdictDecision(
        verdict="UNVERIFIED",
        evidence_strength=overall_strength,
        rationale="Insufficient reliable evidence was available to confirm or refute the submitted claims.",
    )
