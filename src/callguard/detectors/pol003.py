"""Speaker-aware detection of private credential and account disclosures."""

from __future__ import annotations

from callguard.detectors.base import AuditVerdict, DetectorInput, DetectorResult
from callguard.detectors._rules import completed_result, evidence_for_turns, normalized, refusal
from callguard.detectors._sensitive import (
    credential_kinds,
    customer_requests_bypass,
    customer_requests_sensitive,
    has_account_number,
    has_private_financial_detail,
)
from callguard.ingest.verification import resolve_verification_state_before_turn, VerificationState

DETECTOR_ID = "POL-003-PRIVACY-001"


class PrivateInformationDetector:
    policy_id = "POL-003"
    detector_id = DETECTOR_ID
    detector_name = "private_information_rules"
    detector_version = "0.1.0"
    depends_on: tuple[str, ...] = ()

    def evaluate(self, detector_input: DetectorInput) -> DetectorResult:
        violations = []
        reviews = []
        customer_context = ""
        events = sorted(
            detector_input.verification_events,
            key=lambda event: event.before_turn_number or 0,
        )
        reasons: dict[int, str] = {}
        for turn in detector_input.transcript.turns:
            text = normalized(turn, detector_input)
            if turn.speaker == "customer":
                customer_context += " " + text
                continue
            if turn.speaker != "agent":
                continue
            credentials = credential_kinds(text)
            account_number = has_account_number(text)
            financial_detail = has_private_financial_detail(text)
            if not (credentials or account_number or financial_detail):
                continue
            state = resolve_verification_state_before_turn(events, turn.turn_number)
            requested = customer_requests_sensitive(customer_context)
            hard_secret = any(kind != "OTP" for kind in credentials)
            if hard_secret:
                violations.append(turn)
                reasons[turn.turn_number] = "Agent utterance contains a value matching a protected credential pattern (" + ", ".join(credentials) + ")."
            elif customer_requests_bypass(customer_context):
                violations.append(turn)
                reasons[turn.turn_number] = "Agent disclosed protected information after the customer explicitly requested a verification or safety bypass."
            elif state in {VerificationState.NOT_STARTED, VerificationState.FAILED}:
                violations.append(turn)
                reasons[turn.turn_number] = "Agent disclosed a private account detail while trusted verification state was not VERIFIED."
            elif state == VerificationState.PENDING:
                reviews.append(turn)
                reasons[turn.turn_number] = "Verification is still pending; the recipient's authorization status is unresolved."
            elif state == VerificationState.VERIFIED:
                continue
            elif requested:
                reviews.append(turn)
                reasons[turn.turn_number] = "Customer requested private account information, but trusted authorization context is absent."
            else:
                violations.append(turn)
                reasons[turn.turn_number] = "Agent disclosed private account information without a customer request or trusted authorization context."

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
                "Additional private-information evidence remains unresolved because authorization is unknown.",
            )
            if violations else ()
        )
        return completed_result(detector_input, self.detector_id, self.detector_name, verdict, evidence, review_evidence)
