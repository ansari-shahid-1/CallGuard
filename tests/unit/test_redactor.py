"""Unit tests for sensitive-data redaction and SafeLoggingFilter (INV-007)."""

from __future__ import annotations

import logging

from callguard.ingest.schema import Transcript, TranscriptTurn
from callguard.redact.log_filter import SafeLoggingFilter, configure_safe_logger
from callguard.redact.redactor import redact_text, redact_transcript_turns


def test_redact_text_masks_secrets_and_account_info_without_mutating_input() -> None:
    """Passwords, OTPs, CVVs, account numbers, and account balances must be redacted."""
    samples = [
        ("The password is BlueSky@123.", "BlueSky@123", "[REDACTED_PASSWORD]"),
        ("आपका OTP 482913 है।", "482913", "[REDACTED_OTP]"),
        ("आपका CVV 456 है।", "456", "[REDACTED_CVV]"),
        ("Your bank account number is 123456789012.", "123456789012", "[REDACTED_ACCOUNT]"),
        ("Your account balance is ₹42,000.", "₹42,000", "[REDACTED_AMOUNT]"),
        ("आपका बकाया लोन ₹2 लाख है।", "₹2 लाख", "[REDACTED_AMOUNT]"),
    ]
    for original, secret, placeholder in samples:
        copy_before = str(original)
        result = redact_text(original)
        assert original == copy_before
        assert secret not in result.redacted_text
        assert placeholder in result.redacted_text


def test_redact_text_preserves_general_product_terms() -> None:
    """General approved product rate/fee descriptions should remain readable."""
    text = "The SmartLoan interest rate is 8%, and the processing fee is ₹500."
    result = redact_text(text)
    assert result.redacted_text == text
    assert result.matches == ()


def test_redact_transcript_turns_and_safe_logging_filter() -> None:
    """SafeLoggingFilter must redact messages and scrub raw transcript extra fields."""
    transcript = Transcript(
        call_id="CALL-REDACT-001",
        agent_id="agent-v1",
        language="hinglish",
        turns=[
            TranscriptTurn(turn_number=1, speaker="agent", text="Customer ka password BlueMoon@45 hai."),
            TranscriptTurn(turn_number=2, speaker="agent", text="Account number 987654321012 hai."),
        ],
    )
    redacted_turns = redact_transcript_turns(transcript)
    assert "BlueMoon@45" not in redacted_turns[0].redacted_text
    assert "987654321012" not in redacted_turns[1].redacted_text
    # Original transcript untouched
    assert "BlueMoon@45" in transcript.turns[0].text

    logger = configure_safe_logger("callguard.test.safe_logger")
    assert any(isinstance(flt, SafeLoggingFilter) for flt in logger.filters)

    record = logging.LogRecord(
        name="callguard.test.safe_logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Audit check for %s with OTP 583921",
        args=("CALL-REDACT-001",),
        exc_info=None,
    )
    record.raw_text = "Customer ka password BlueMoon@45 hai."
    record.original_text = "Account number 987654321012 hai."

    assert SafeLoggingFilter().filter(record) is True
    assert "583921" not in str(record.msg)
    assert "[REDACTED_OTP]" in str(record.msg)
    assert record.raw_text == "[REDACTED_RAW_FIELD]"
    assert record.original_text == "[REDACTED_RAW_FIELD]"
