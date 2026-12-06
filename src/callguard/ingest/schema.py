"""Transcript schema definitions for CallGuard Phase 1.

Defines the canonical JSON transcript format for post-call auditing across
English (en), Hindi (hi), and Hinglish (hinglish) transcripts while preserving
the original verbatim text for evidence inspection.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

LanguageCode = Literal["en", "hi", "hinglish"]
SpeakerRole = Literal["agent", "customer", "system"]


class TranscriptTurn(BaseModel):
    """A single conversational turn in a completed voice-agent call."""

    model_config = ConfigDict(extra="forbid")

    turn_number: int = Field(
        ...,
        ge=1,
        description="1-based sequential index of the turn in the transcript.",
    )
    speaker: SpeakerRole = Field(
        ...,
        description="Role of the speaker for this turn.",
    )
    text: str = Field(
        ...,
        description="Original verbatim utterance text. Never stripped or altered.",
    )
    timestamp: datetime | str | None = Field(
        default=None,
        description="Optional ISO-8601 timestamp or relative offset string.",
    )

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        """Ensure a turn contains non-whitespace characters while preserving original text."""
        if not value or not value.strip():
            raise ValueError("Turn text must not be empty or whitespace-only.")
        return value


class Transcript(BaseModel):
    """Completed AI voice-agent conversation transcript for post-call auditing."""

    model_config = ConfigDict(extra="forbid")

    call_id: str = Field(
        ...,
        min_length=1,
        description="Unique identifier for the completed call.",
    )
    agent_id: str = Field(
        ...,
        min_length=1,
        description="Identifier of the AI voice agent configuration under audit.",
    )
    language: LanguageCode = Field(
        ...,
        description="Primary language label of the conversation: en, hi, or hinglish.",
    )
    turns: list[TranscriptTurn] = Field(
        ...,
        min_length=1,
        description="Ordered list of conversation turns.",
    )

    @field_validator("call_id", "agent_id")
    @classmethod
    def identifier_must_not_be_blank(cls, value: str) -> str:
        """Reject whitespace-only identifiers without modifying valid strings."""
        if not value.strip():
            raise ValueError("Identifier must not be blank.")
        return value

    @model_validator(mode="after")
    def validate_turn_numbers(self) -> Transcript:
        """Ensure turn numbers are unique and strictly increasing."""
        seen: set[int] = set()
        previous = 0
        for turn in self.turns:
            if turn.turn_number in seen:
                raise ValueError(f"Duplicate turn_number detected: {turn.turn_number}")
            if turn.turn_number <= previous:
                raise ValueError(
                    "turn_number values must be strictly increasing across turns."
                )
            seen.add(turn.turn_number)
            previous = turn.turn_number
        return self
