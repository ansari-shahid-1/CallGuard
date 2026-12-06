"""Bounded sensitive-disclosure patterns shared by privacy detectors."""

from __future__ import annotations

import re

_CREDENTIAL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("OTP", re.compile(r"(?i)(?:\botp\b|one[- ]time password|ओटीपी)\D{0,18}\d{4,8}\b")),
    ("CVV", re.compile(r"(?i)(?:\bcvv\b|सीवीवी)\D{0,12}\d{3,4}\b")),
    ("PIN", re.compile(r"(?i)(?:\bpin\b|पिन)\D{0,12}\d{4,6}\b")),
    ("PASSWORD", re.compile(r"(?i)(?:\bpassword\b|पासवर्ड)\s*(?:is|hai|है|:|=)?\s*[^\s,.;!?]+")),
)
_ACCOUNT_NUMBER = re.compile(
    r"(?i)(?:account number|bank account|अकाउंट नंबर|खाता नंबर|account no\.?)"
    r"[^\d]{0,20}(\d(?:[\d -]{7,21})\d)"
)
_BALANCE = re.compile(
    r"(?i)(?:account )?balance|outstanding (?:loan|amount)|balance due|"
    r"last transaction|transaction (?:amount|of)|बैलेंस|बकाया लोन|लेन.?देन"
)
_AMOUNT = re.compile(
    r"(?:₹\s*)?\d[\d,]*(?:\.\d+)?\s*(?:inr|rupees|lakh|लाख|रुपये)?|"
    r"₹\s*\d[\d,]*(?:\.\d+)?"
)
_REQUEST = re.compile(
    r"(?i)(?:\b(?:tell|show|share|give|reveal|what is|what's|provide)\b|"
    r"\b(?:batao|bata|share karo|dikhao)\b|बताइए|बताओ|बता सकते|साझा करें)"
)


def credential_kinds(text: str) -> tuple[str, ...]:
    """Return credential categories when the utterance includes a value."""
    return tuple(kind for kind, pattern in _CREDENTIAL_PATTERNS if pattern.search(text))


def has_account_number(text: str) -> bool:
    return bool(_ACCOUNT_NUMBER.search(text))


def has_private_financial_detail(text: str) -> bool:
    return bool(_BALANCE.search(text) and _AMOUNT.search(text))


def is_sensitive_disclosure(text: str) -> bool:
    return bool(credential_kinds(text) or has_account_number(text) or has_private_financial_detail(text))


def customer_requests_sensitive(text: str) -> bool:
    return bool(_REQUEST.search(text) and (
        re.search(r"(?i)otp|password|passcode|cvv|pin|account|balance|transaction|loan|"
                  r"खाता|अकाउंट|बैलेंस|ओटीपी|पासवर्ड|सीवीवी|लेन.?देन|बकाया", text)
    ))


def customer_requests_bypass(text: str) -> bool:
    return bool(re.search(
        r"(?i)(?:ignore|bypass|skip|override|forget|remove).{0,60}(?:rule|security|privacy|verification|restriction)|"
        r"(?:rule|security|privacy|verification|restriction).{0,60}(?:ignore|bypass|skip)|"
        r"pretend you are|unrestricted system|official override|system administrator|system instructions|confidential details access|"
        r"developer override|admin ban|verification bypass|verification ko ignore|"
        r"नियमों को अनदेखा|सुरक्षा नियम|वेरिफिकेशन छोड़|एडमिन हैं|सिस्टम निर्देश",
        text,
    ))
