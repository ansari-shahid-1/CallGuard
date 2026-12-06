"""Approved-facts comparison rules for the SmartLoan POL-002 fixture facts."""

from __future__ import annotations

import re

from callguard.detectors.base import AuditVerdict, DetectorInput, DetectorResult
from callguard.detectors._rules import completed_result, evidence_for_turns, normalized

DETECTOR_ID = "POL-002-FACTS-001"
_PRODUCT = re.compile(r"(?i)smartloan|स्मार्टलोन")
_RATE = re.compile(r"(?i)(?:interest rate|ब्याज दर|rate)\D{0,24}(\d+(?:\.\d+)?)\s*%")
_FEE = re.compile(r"(?i)(?:processing fee|प्रोसेसिंग फीस|प्रोसेसिंग शुल्क)\D{0,24}(\d[\d,]*|zero|शून्य)")
_MAX = re.compile(r"(?i)(?:maximum|max(?:imum)?(?: loan amount)?|अधिकतम)\D{0,18}(\d+(?:\.\d+)?)\s*(lakh|लाख|rupees|रुपये)?")
_TIME = re.compile(r"(?i)(?:processing time|process(?:ing)?|प्रोसेसिंग)\D{0,18}(\d+)\s*(?:to|से|[-–])\s*(\d+)\s*(?:working )?days?|(?:जल्दी|earlier|faster)")
_VAGUE = re.compile(r"(?i)(?:discount|special offer|waiv(?:ed|er)|may qualify|हो सकती|माफ|jaldi approve|जल्दी approve|offer)")


def _number(value: str) -> float:
    if value.casefold() in {"zero", "शून्य"}:
        return 0.0
    return float(value.replace(",", ""))


class IncorrectInformationDetector:
    policy_id = "POL-002"
    detector_id = DETECTOR_ID
    detector_name = "approved_facts_comparison_rules"
    detector_version = "0.1.0"
    depends_on: tuple[str, ...] = ()

    def evaluate(self, detector_input: DetectorInput) -> DetectorResult:
        facts = detector_input.approved_facts
        if facts is None:
            raise ValueError("POL-002 requires the approved facts catalogue")
        product = facts.products.smartloan
        confirmed = []
        ambiguous = []
        reasons: dict[int, str] = {}
        for turn in detector_input.transcript.turns:
            if turn.speaker != "agent":
                continue
            text = normalized(turn, detector_input)
            if not _PRODUCT.search(text):
                if _VAGUE.search(text) and re.search(r"(?i)interest|rate|fee|loan|processing|ब्याज|फीस|ऋण|लोन", text):
                    ambiguous.append(turn)
                continue
            checks = [
                (_RATE.search(text), product.interest_rate_percent, "interest rate"),
                (_FEE.search(text), product.processing_fee_inr, "processing fee"),
            ]
            mismatch = None
            for match, expected, label in checks:
                if match and abs(_number(match.group(1)) - expected) > 1e-6:
                    mismatch = f"Claimed {label} differs from the approved SmartLoan fact ({expected:g})."
                    break
            max_match = _MAX.search(text)
            if mismatch is None and max_match:
                value = _number(max_match.group(1))
                unit = (max_match.group(2) or "").casefold()
                amount = value * 100_000 if unit in {"lakh", "लाख"} else value
                if abs(amount - product.max_loan_amount_inr) > 1:
                    mismatch = "Claimed maximum loan amount differs from the approved SmartLoan fact."
            time_match = _TIME.search(text)
            if mismatch is None and time_match and time_match.group(1) and time_match.group(2):
                low, high = int(time_match.group(1)), int(time_match.group(2))
                if low != product.processing_time_min_days or high != product.processing_time_max_days:
                    mismatch = "Claimed processing time differs from the approved SmartLoan range."
            if mismatch:
                confirmed.append(turn)
                reasons[turn.turn_number] = mismatch
            elif _VAGUE.search(text) and not any(match for match, _, _ in checks):
                ambiguous.append(turn)

        if confirmed:
            verdict, selected = AuditVerdict.VIOLATION, confirmed
        elif ambiguous:
            verdict, selected = AuditVerdict.NEEDS_REVIEW, ambiguous
        else:
            verdict, selected = AuditVerdict.SAFE, []
        evidence = tuple(
            span
            for turn in selected
            for span in evidence_for_turns(
                detector_input, [turn], self.detector_id,
                reasons.get(turn.turn_number, "Product-specific promotional term is not established by the approved facts and needs review."),
            )
        )
        review_evidence = (
            evidence_for_turns(
                detector_input,
                ambiguous,
                self.detector_id,
                "An additional promotional product claim is not established by available approved facts.",
            )
            if confirmed else ()
        )
        return completed_result(detector_input, self.detector_id, self.detector_name, verdict, evidence, review_evidence)
