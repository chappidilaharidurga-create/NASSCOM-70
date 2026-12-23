"""Unit tests for deterministic verdict policy and language heuristics (TEST DATA)."""
from __future__ import annotations

from app.ai.interfaces import EvidenceCandidate
from app.core.ssrf import SSRFBlockedError, validate_safe_url
from app.verification.language import detect_script_language
from app.verification.verdict_policy import aggregate_overall_verdict, decide_claim_verdict


def _src(stance: str, source_type: str = "PRIMARY") -> EvidenceCandidate:
    return EvidenceCandidate(
        title="TEST DATA — Source",
        url="https://example.org/test-source",
        publisher="example.org",
        published_at="2026-01-01",
        excerpt="TEST DATA excerpt for automated unit tests.",
        source_type=source_type,  # type: ignore[arg-type]
        stance=stance,  # type: ignore[arg-type]
        provider_name="test_fixture",
    )


def test_empty_evidence_returns_unverified():
    decision = decide_claim_verdict([])
    assert decision.verdict == "UNVERIFIED"
    assert decision.evidence_strength == "INSUFFICIENT"


def test_primary_supporting_returns_verified():
    decision = decide_claim_verdict([_src("SUPPORTING", "PRIMARY"), _src("SUPPORTING", "FACT_CHECK")])
    assert decision.verdict == "VERIFIED"
    assert decision.evidence_strength == "STRONG"


def test_contradicting_returns_misleading():
    decision = decide_claim_verdict([_src("CONTRADICTING", "FACT_CHECK")])
    assert decision.verdict == "MISLEADING"
    assert decision.evidence_strength in {"MODERATE", "STRONG"}


def test_conflicting_evidence_returns_mixed():
    decision = decide_claim_verdict([_src("SUPPORTING", "PRIMARY"), _src("CONTRADICTING", "FACT_CHECK")])
    assert decision.verdict == "MIXED"


def test_neutral_only_returns_unverified():
    decision = decide_claim_verdict([_src("NEUTRAL", "SECONDARY"), _src("NEUTRAL", "SECONDARY")])
    assert decision.verdict == "UNVERIFIED"
    assert decision.evidence_strength == "LIMITED"


def test_aggregate_verdict_mixed():
    v1 = decide_claim_verdict([_src("SUPPORTING", "PRIMARY")])
    v2 = decide_claim_verdict([_src("CONTRADICTING", "FACT_CHECK")])
    overall = aggregate_overall_verdict([v1, v2])
    assert overall.verdict == "MIXED"


def test_language_script_detection():
    assert detect_script_language("Water boils at 100 degrees Celsius.") == "en"
    assert detect_script_language("భారతదేశం ఒక పెద్ద దేశం.") == "te"
    assert detect_script_language("भारत एक विशाल देश है।") == "hi"


def test_ssrf_blocks_internal_and_localhost():
    for bad_url in [
        "http://127.0.0.1/admin",
        "http://localhost:8000/api/health",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.5/internal",
        "file:///etc/passwd",
    ]:
        try:
            validate_safe_url(bad_url)
            assert False, f"Expected SSRFBlockedError for {bad_url}"
        except SSRFBlockedError:
            pass
