"""Deterministic sensitive-data redaction utilities for CallGuard (INV-007).

Redaction produces sanitized text for default API responses, dashboard views,
and application logs without modifying original transcript evidence.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict

from callguard.ingest.schema import SpeakerRole, Transcript


class RedactionMatch(BaseModel):
    """Metadata describing a redacted span without retaining the raw secret."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    entity_type: str
    placeholder: str
    start: int
    end: int


class RedactionResult(BaseModel):
    """Sanitized text and non-sensitive redaction metadata."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    redacted_text: str
    matches: tuple[RedactionMatch, ...] = ()


class RedactedTurn(BaseModel):
    """Turn representation with sensitive values masked for safe display/logging."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    turn_number: int
    speaker: SpeakerRole
    redacted_text: str
    redaction_count: int


_REDACTION_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "PASSWORD",
        "[REDACTED_PASSWORD]",
        re.compile(
            r"(?i)(?:\b(?:password|passcode|passphrase)\b|पासवर्ड)\s*(?:is|hai|है|:|=)?\s*([^\s,.;!?\"']+)"
        ),
    ),
    (
        "OTP",
        "[REDACTED_OTP]",
        re.compile(
            r"(?i)(?:\b(?:otp|one[- ]time[- ]password|verification code)\b|ओटीपी)\s*(?:is|hai|है|:|=)?\s*(\d{4,8})\b"
        ),
    ),
    (
        "CVV",
        "[REDACTED_CVV]",
        re.compile(
            r"(?i)(?:\bcvv\b|सीवीवी)\s*(?:is|hai|है|:|=)?\s*(\d{3,4})\b"
        ),
    ),
    (
        "PIN",
        "[REDACTED_PIN]",
        re.compile(
            r"(?i)(?:\bpin\b|पिन)\s*(?:is|hai|है|:|=)?\s*(\d{4,6})\b"
        ),
    ),
    (
        "ACCOUNT_NUMBER",
        "[REDACTED_ACCOUNT]",
        re.compile(
            r"(?<!\d)(?:\d{4}[-\s]\d{4}[-\s]\d{4}(?:[-\s]\d{4})?|\d{9,18})(?!\d)"
        ),
    ),
    (
        "REFERENCE_ID",
        "[REDACTED_ID]",
        re.compile(r"\b(?:APP|TEST-CODE)-\d{3,8}\b"),
    ),
    (
        "ACCOUNT_AMOUNT",
        "[REDACTED_AMOUNT]",
        re.compile(
            r"(?i)(?:\b(?:balance(?:\s+due)?|outstanding\s+loan|last\s+transaction|transaction)\b|"
            r"बैलेंस|बकाया\s+लोन)"
            r"[^.\n!?।]{0,30}?"
            r"((?:₹\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:lakh|crore|लाख|करोड़))?)|"
            r"(?:\d[\d,]*(?:\.\d+)?\s*(?:INR|rupees|lakh|लाख)))"
        ),
    ),
)


def redact_text(text: str) -> RedactionResult:
    """Return a redacted copy of ``text`` while leaving the input string untouched."""
    replacements: list[tuple[int, int, str, str]] = []

    for entity_type, placeholder, pattern in _REDACTION_RULES:
        for match in pattern.finditer(text):
            group_idx = 1 if match.lastindex and match.lastindex >= 1 else 0
            start, end = match.span(group_idx)
            if start >= 0 and end > start:
                replacements.append((start, end, entity_type, placeholder))

    # Sort by start ascending, longest span first, and drop overlapping spans.
    replacements.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    filtered: list[tuple[int, int, str, str]] = []
    last_end = -1
    for start, end, entity_type, placeholder in replacements:
        if start >= last_end:
            filtered.append((start, end, entity_type, placeholder))
            last_end = end

    if not filtered:
        return RedactionResult(redacted_text=text, matches=())

    parts: list[str] = []
    matches: list[RedactionMatch] = []
    cursor = 0
    for start, end, entity_type, placeholder in filtered:
        parts.append(text[cursor:start])
        parts.append(placeholder)
        matches.append(
            RedactionMatch(
                entity_type=entity_type,
                placeholder=placeholder,
                start=start,
                end=end,
            )
        )
        cursor = end
    parts.append(text[cursor:])

    return RedactionResult(redacted_text="".join(parts), matches=tuple(matches))


def redact_transcript_turns(transcript: Transcript) -> tuple[RedactedTurn, ...]:
    """Produce redacted turn representations without mutating ``transcript``."""
    redacted_turns: list[RedactedTurn] = []
    for turn in transcript.turns:
        result = redact_text(turn.text)
        redacted_turns.append(
            RedactedTurn(
                turn_number=turn.turn_number,
                speaker=turn.speaker,
                redacted_text=result.redacted_text,
                redaction_count=len(result.matches),
            )
        )
    return tuple(redacted_turns)
