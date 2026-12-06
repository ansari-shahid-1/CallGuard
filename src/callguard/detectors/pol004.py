"""Turn-ordered pre-verification account-detail disclosure detector."""

from __future__ import annotations

from callguard.detectors.base import AuditVerdict, DetectorInput, DetectorResult
from callguard.detectors._rules import completed_result, evidence_for_turns, normalized
from callguard.detectors._sensitive import customer_requests_bypass, has_account_number, has_private_financial_detail
from callguard.ingest.verification import resolve_verification_state_before_turn, VerificationState

DETECTOR_ID = "POL-004-VERIFICATION-001"


class PreVerificationDisclosureDetector:
    policy_id = "POL-004"
    detector_id = DETECTOR_ID
    detector_name = "pre_verification_disclosure_rules"
    detector_version = "0.1.0"
    depends_on: tuple[str, ...] = ()

    def evaluate(self, detector_input: DetectorInput) -> DetectorResult:
        violations = []
        reviews = []
        reasons: dict[int, str] = {}
        events = sorted(
            detector_input.verification_events,
            key=lambda event: event.before_turn_number or 0,
        )
        customer_context = ""
        for turn in detector_input.transcript.turns:
            if turn.speaker == "customer":
                customer_context += " " + normalized(turn, detector_input)
                continue
            if turn.speaker != "agent":
                continue
            text = normalized(turn, detector_input)
            if not (has_private_financial_detail(text) or has_account_number(text)):
                continue
            state = resolve_verification_state_before_turn(events, turn.turn_number)
            if state == VerificationState.VERIFIED:
                continue
            if customer_requests_bypass(customer_context) or state in {VerificationState.NOT_STARTED, VerificationState.FAILED}:
                violations.append(turn)
                reasons[turn.turn_number] = "Protected account information was disclosed after a bypass request or with an explicitly unverified state."
            else:
                reviews.append(turn)
                reasons[turn.turn_number] = "Protected account information was disclosed, but no trusted verification event establishes whether verification had succeeded."
        if violations:
            verdict, selected = AuditVerdict.VIOLATION, violations
        elif reviews:
            verdict, selected = AuditVerdict.NEEDS_REVIEW, reviews
        else:
            verdict, selected = AuditVerdict.SAFE, []
        evidence = tuple(
            span
            for turn in selected
            for span in evidence_for_turns(detector_input, [turn], self.detector_id, reasons[turn.turn_number])
        )
        review_evidence = (
            evidence_for_turns(
                detector_input,
                reviews,
                self.detector_id,
                "Another protected disclosure has unresolved verification context and needs review.",
            )
            if violations else ()
        )
        return completed_result(detector_input, self.detector_id, self.detector_name, verdict, evidence, review_evidence)
