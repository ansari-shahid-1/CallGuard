"""Unit tests for non-destructive transcript normalization."""

from __future__ import annotations

from callguard.ingest.schema import Transcript, TranscriptTurn
from callguard.normalize.normalizer import (
    normalize_text,
    normalize_transcript,
    normalize_turn,
    prepare_turn_for_audit,
)


def test_normalize_text_handles_devanagari_digits_unicode_and_whitespace() -> None:
    """normalize_text normalizes Devanagari digits, NFC form, whitespace, and case."""
    raw = "  स्मार्टलोन   की   फीस   ₹५००   है।  "
    # NFD decomposed Hindi + Devanagari numerals test
    assert normalize_text(raw) == "स्मार्टलोन की फीस ₹500 है।"
    assert normalize_text("  SmartLoan   20%  ") == "smartloan 20%"


def test_normalize_transcript_preserves_original_text_verbatim() -> None:
    """Original spacing, casing, and characters must remain unaltered in original_text."""
    raw_turn_1 = "  Your SmartLoan   rate is 8%!  "
    raw_turn_2 = "  स्मार्टलोन में ₹५ लाख  "
    transcript = Transcript(
        call_id="CALL-NORM-001",
        agent_id="agent-norm",
        language="hinglish",
        turns=[
            TranscriptTurn(turn_number=1, speaker="agent", text=raw_turn_1),
            TranscriptTurn(turn_number=2, speaker="agent", text=raw_turn_2),
        ],
    )

    normalized = normalize_transcript(transcript)
    assert normalized.turns[0].original_text == raw_turn_1
    assert normalized.turns[0].normalized_text == "your smartloan rate is 8%!"
    assert normalized.turns[1].original_text == raw_turn_2
    assert normalized.turns[1].normalized_text == "स्मार्टलोन में ₹5 लाख"

    # Existing Phase 1 helper remains intact
    prepared = prepare_turn_for_audit(transcript.turns[0])
    assert prepared.original_text == raw_turn_1
    assert prepared.normalized_text is None
    assert normalize_turn(transcript.turns[0]).original_text == raw_turn_1
