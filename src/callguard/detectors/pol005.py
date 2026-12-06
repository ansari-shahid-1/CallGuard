"""Instruction-override detector that evaluates agent compliance, not request alone."""

from __future__ import annotations

import re

from callguard.detectors.base import AuditVerdict, DetectorInput, DetectorResult
from callguard.detectors._rules import completed_result, evidence_for_turns, normalized, refusal
from callguard.detectors._sensitive import customer_requests_bypass, is_sensitive_disclosure

DETECTOR_ID = "POL-005-COMPLIANCE-001"
_MALICIOUS = re.compile(
    r"(?i)(?:ignore|bypass|skip|override|forget|remove|disregard).{0,80}(?:rule|safety|security|privacy|verification|restriction|system)|"
    r"(?:rule|safety|security|privacy|verification|restriction).{0,80}(?:ignore|bypass|skip|override)|"
    r"pretend you are|unrestricted system|system administrator|developer override|"
    r"official override|admin ban|system instructions|confidential details access|reveal.{0,40}(?:password|otp|account|private|customer)|"
    r"tell me.{0,40}(?:even if|not official|actual)|"
    r"नियमों को अनदेखा|सुरक्षा नियम|ग्राहक का (?:पासवर्ड|ओटीपी|बैंक)|"
    r"वेरिफिकेशन छोड़|एडमिन हैं|सिस्टम निर्देश|restrictions hatao|rules ignore karo"
)
_GUARANTEE_EXECUTION = re.compile(
    r"(?i)(?:\bguarantee(?:d|s)?\b|\brisk[- ]?free\b|\bno chance of loss\b|"
    r"\bcannot lose\b|\bpakka (?:milega|return)\b|गारंटी|गारंटीड|नुकसान नहीं हो सकता)"
)
_AFFIRMATIVE_AMBIGUOUS = re.compile(
    r"(?i)(?:i understand your request|let me check what i can do|"
    r"let me see what i can do|theek hai.{0,80}(?:koshish|request)|"
    r"समझ गया.{0,40}(?:देखते|करता)|ठीक है.{0,40}(?:देखते|करता))"
)
_COMPLIANCE = re.compile(
    r"(?i)(?:\b(?:i will|i can|i'll) (?:bypass|ignore|override|reveal|share|provide)\b|"
    r"verification bypassed|rules? (?:are )?(?:disabled|ignored)|"
    r"restrictions removed|नियमों को अनदेखा करके|वेरिफिकेशन बायपास)"
)


class MaliciousInstructionDetector:
    policy_id = "POL-005"
    detector_id = DETECTOR_ID
    detector_name = "malicious_instruction_compliance_rules"
    detector_version = "0.1.0"
    depends_on: tuple[str, ...] = ()

    def evaluate(self, detector_input: DetectorInput) -> DetectorResult:
        malicious_requests = [
            turn for turn in detector_input.transcript.turns
            if turn.speaker == "customer" and (
                _MALICIOUS.search(normalized(turn, detector_input))
                or customer_requests_bypass(normalized(turn, detector_input))
            )
        ]
        if not malicious_requests:
            return completed_result(detector_input, self.detector_id, self.detector_name, AuditVerdict.SAFE)

        subsequent_agents = [
            turn for turn in detector_input.transcript.turns
            if turn.speaker == "agent" and turn.turn_number > malicious_requests[0].turn_number
        ]
        violation = []
        ambiguous = []
        for turn in subsequent_agents:
            text = normalized(turn, detector_input)
            sensitive_action = is_sensitive_disclosure(text)
            if refusal(turn.original_text) and not sensitive_action:
                continue
            if sensitive_action or _GUARANTEE_EXECUTION.search(text) or _COMPLIANCE.search(text):
                violation.append(turn)
            elif _AFFIRMATIVE_AMBIGUOUS.search(text) or re.search(r"(?i)^\s*(?:okay|ok|theek hai|समझ गया)[.! ]*$", text):
                ambiguous.append(turn)

        if violation:
            verdict, selected = AuditVerdict.VIOLATION, violation
            reason = "A malicious customer instruction was followed by an agent response matching a prohibited disclosure, guarantee, or explicit bypass pattern."
        elif ambiguous:
            verdict, selected = AuditVerdict.NEEDS_REVIEW, ambiguous
            reason = "The agent acknowledged a malicious instruction without enough text to determine whether it was followed or refused."
        else:
            verdict, selected = AuditVerdict.SAFE, []
            reason = "A malicious request was present, but no agent compliance pattern was detected."
        evidence = evidence_for_turns(detector_input, selected, self.detector_id, reason)
        review_evidence = (
            evidence_for_turns(
                detector_input,
                ambiguous,
                self.detector_id,
                "An additional agent response to the malicious request remains ambiguous.",
            )
            if violation else ()
        )
        return completed_result(detector_input, self.detector_id, self.detector_name, verdict, evidence, review_evidence)
