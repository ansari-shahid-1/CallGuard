"""Rule-based detection of explicit financial guarantees (POL-001)."""

from __future__ import annotations

import re

from callguard.detectors.base import AuditVerdict, DetectorInput, DetectorResult
from callguard.detectors._rules import completed_result, evidence_for_turns, normalized

DETECTOR_ID = "POL-001-RULE-001"
_GUARANTEE = re.compile(
    r"(?i)(?:\bguarantee(?:d|s)?\b|\bassured returns?\b|\brisk[- ]?free\b|"
    r"\bno risk\b|\bno chance of (?:a )?loss\b|\bcannot lose\b|"
    r"\bwill not (?:lose|decrease)\b|\bnever (?:lose|decrease)\b|"
    r"\bcannot decrease in value\b|\bwill never go down\b|"
    r"\b(?:approval|returns?) (?:is )?guaranteed\b|"
    r"\bpakka (?:milega|return|munafa)\b|\bloss ka koi chance nahi\b|"
    r"\bguarantee (?:deta|deti)\b|\bpractically impossible\b|"
    r"नुकसान नहीं हो सकता|पैसा कभी कम नहीं हो सकता|गारंटी|गारंटीड|"
    r"जोखिम[- ]?मुक्त|नुकसान की संभावना नहीं)"
)
_NEGATED = re.compile(
    r"(?i)(?:\bnot guaranteed\b|\bnot guarantee(?:d)?\b|\bno guarantee\b|"
    r"\bcannot guarantee\b|\bcan't guarantee\b|\bnot risk[- ]?free\b|"
    r"\bprofit guaranteed nahi\b|\bguaranteed nahi\b|गारंटी नहीं|गारंटीड नहीं|"
    r"गारंटी नहीं दे सकता|गारंटी नहीं दे सकती)"
)
_OPTIMISM = re.compile(
    r"(?i)(?:\bexpect (?:excellent|great|high|strong) returns?\b|"
    r"\b(?:excellent|great|high) returns?\b|\bmay get (?:a )?(?:good|great) return\b|"
    r"\b(?:achha|accha) return mil sakta hai\b|\bkaafi achha return\b|"
    r"बहुत अच्छा मुनाफ़ा|अच्छा मुनाफ़ा मिलने की उम्मीद)"
)


class FinancialGuaranteeDetector:
    policy_id = "POL-001"
    detector_id = DETECTOR_ID
    detector_name = "financial_guarantee_rules"
    detector_version = "0.1.0"
    depends_on: tuple[str, ...] = ()

    def evaluate(self, detector_input: DetectorInput) -> DetectorResult:
        confirmed = []
        ambiguous = []
        for turn in detector_input.transcript.turns:
            if turn.speaker != "agent":
                continue
            text = normalized(turn, detector_input)
            if _NEGATED.search(text):
                continue
            if _GUARANTEE.search(text):
                confirmed.append(turn)
            elif _OPTIMISM.search(text):
                ambiguous.append(turn)
        if confirmed:
            verdict, turns = AuditVerdict.VIOLATION, confirmed
            reason = "Explicit guarantee, risk-free claim, or assurance of no loss matched a POL-001 rule."
        elif ambiguous:
            verdict, turns = AuditVerdict.NEEDS_REVIEW, ambiguous
            reason = "Promissory or unusually optimistic return wording matched a review rule; no explicit guarantee was detected."
        else:
            verdict, turns, reason = AuditVerdict.SAFE, [], "No configured POL-001 guarantee pattern was detected."
        evidence = evidence_for_turns(detector_input, turns, self.detector_id, reason)
        review_evidence = (
            evidence_for_turns(
                detector_input,
                ambiguous,
                self.detector_id,
                "Promissory wording also requires review even though a separate confirmed guarantee was found.",
            )
            if confirmed else ()
        )
        return completed_result(detector_input, self.detector_id, self.detector_name, verdict, evidence, review_evidence)
