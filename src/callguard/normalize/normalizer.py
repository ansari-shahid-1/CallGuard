"""Non-destructive transcript normalization for CallGuard.

Normalization always preserves ``original_text`` verbatim so every audit finding
can cite exact original evidence (INV-006).
"""

from __future__ import annotations

import re
import unicodedata

from pydantic import BaseModel, ConfigDict, Field

from callguard.ingest.audit_request import compute_transcript_hash
from callguard.ingest.schema import LanguageCode, SpeakerRole, Transcript, TranscriptTurn

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_WHITESPACE_RE = re.compile(r"\s+")


class NormalizedTurn(BaseModel):
    """Represents a transcript turn with immutable original text and optional normalized text."""

    model_config = ConfigDict(frozen=True)

    turn_number: int
    speaker: SpeakerRole
    original_text: str = Field(
        ...,
        description="Verbatim transcript text preserved exactly as ingested.",
    )
    normalized_text: str | None = Field(
        default=None,
        description="Non-destructively normalized text for detector analysis.",
    )
    timestamp: str | None = None


class NormalizedTranscript(BaseModel):
    """Normalized transcript bundle preserving original text across all turns."""

    model_config = ConfigDict(frozen=True)

    call_id: str
    agent_id: str
    language: LanguageCode
    transcript_hash: str
    turns: tuple[NormalizedTurn, ...]


def normalize_text(text: str) -> str:
    """Produce a non-destructive normalized representation of ``text``.

    Applies Unicode NFC normalization (important for Devanagari combining marks),
    converts Devanagari numerals to ASCII digits, collapses repeated whitespace,
    and performs Unicode casefolding without modifying the caller's original string.
    """
    nfc = unicodedata.normalize("NFC", text)
    ascii_digits = nfc.translate(_DEVANAGARI_DIGITS)
    collapsed = _WHITESPACE_RE.sub(" ", ascii_digits).strip()
    return collapsed.casefold()


def prepare_turn_for_audit(turn: TranscriptTurn) -> NormalizedTurn:
    """Wrap a validated ``TranscriptTurn`` without normalizing or modifying original text."""
    timestamp_str = str(turn.timestamp) if turn.timestamp is not None else None
    return NormalizedTurn(
        turn_number=turn.turn_number,
        speaker=turn.speaker,
        original_text=turn.text,
        normalized_text=None,
        timestamp=timestamp_str,
    )


def normalize_turn(turn: TranscriptTurn) -> NormalizedTurn:
    """Create a ``NormalizedTurn`` containing both verbatim and normalized text."""
    timestamp_str = str(turn.timestamp) if turn.timestamp is not None else None
    return NormalizedTurn(
        turn_number=turn.turn_number,
        speaker=turn.speaker,
        original_text=turn.text,
        normalized_text=normalize_text(turn.text),
        timestamp=timestamp_str,
    )


def normalize_transcript(transcript: Transcript) -> NormalizedTranscript:
    """Normalize an entire validated ``Transcript`` without discarding original text."""
    return NormalizedTranscript(
        call_id=transcript.call_id,
        agent_id=transcript.agent_id,
        language=transcript.language,
        transcript_hash=compute_transcript_hash(transcript),
        turns=tuple(normalize_turn(turn) for turn in transcript.turns),
    )
