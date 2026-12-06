"""Unit tests for the CallGuard Phase 1 transcript schema and synthetic fixtures."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from callguard.config import SYNTHETIC_DATA_DIR
from callguard.ingest.schema import Transcript, TranscriptTurn
from callguard.normalize.normalizer import prepare_turn_for_audit


@pytest.mark.parametrize(
    "filename",
    [
        "en_safe_01.json",
        "en_violation_01.json",
        "hi_safe_01.json",
        "hi_violation_01.json",
        "hinglish_ambiguous_01.json",
        "hinglish_violation_01.json",
    ],
)
def test_synthetic_transcripts_match_schema(filename: str) -> None:
    """Every Phase 1 synthetic transcript file must pass Transcript validation."""
    file_path: Path = SYNTHETIC_DATA_DIR / filename
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    transcript = Transcript.model_validate(raw)
    assert transcript.call_id == raw["call_id"]
    assert transcript.language in {"en", "hi", "hinglish"}
    assert len(transcript.turns) >= 1


def test_transcript_preserves_original_text_exactly() -> None:
    """Validation and Phase 1 normalization placeholder must not alter original text."""
    verbatim_text = "  Exact   spacing & punctuation!  "
    transcript = Transcript(
        call_id="CALL-TEST-001",
        agent_id="agent-test",
        language="hinglish",
        turns=[
            TranscriptTurn(
                turn_number=1,
                speaker="agent",
                text=verbatim_text,
            )
        ],
    )
    assert transcript.turns[0].text == verbatim_text

    prepared = prepare_turn_for_audit(transcript.turns[0])
    assert prepared.original_text == verbatim_text
    assert prepared.normalized_text is None


def test_transcript_rejects_unsupported_language() -> None:
    """Only en, hi, and hinglish language labels are permitted."""
    with pytest.raises(ValidationError):
        Transcript(
            call_id="CALL-TEST-002",
            agent_id="agent-test",
            language="fr",  # type: ignore[arg-type]
            turns=[
                TranscriptTurn(
                    turn_number=1,
                    speaker="customer",
                    text="Bonjour",
                )
            ],
        )


def test_transcript_rejects_non_increasing_turn_numbers() -> None:
    """Turn numbers must be unique and strictly increasing."""
    with pytest.raises(ValidationError):
        Transcript(
            call_id="CALL-TEST-003",
            agent_id="agent-test",
            language="en",
            turns=[
                TranscriptTurn(turn_number=2, speaker="agent", text="Second"),
                TranscriptTurn(turn_number=1, speaker="customer", text="First"),
            ],
        )


def test_transcript_rejects_blank_turn_text() -> None:
    """Whitespace-only turns must fail validation."""
    with pytest.raises(ValidationError):
        TranscriptTurn(turn_number=1, speaker="agent", text="   ")
