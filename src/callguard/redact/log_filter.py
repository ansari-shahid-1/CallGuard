"""Safe logging filter preventing raw sensitive transcript data from entering logs."""

from __future__ import annotations

import logging

from callguard.redact.redactor import redact_text

FORBIDDEN_RAW_LOG_FIELDS = frozenset(
    {
        "raw_text",
        "original_text",
        "transcript",
        "verbatim_quote",
    }
)


class SafeLoggingFilter(logging.Filter):
    """Sanitizes log messages and strips raw transcript attributes (INV-007)."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Redact sensitive values from the formatted log message and scrub raw extras."""
        rendered = record.getMessage()
        record.msg = redact_text(rendered).redacted_text
        record.args = ()

        for attr in FORBIDDEN_RAW_LOG_FIELDS:
            if hasattr(record, attr):
                setattr(record, attr, "[REDACTED_RAW_FIELD]")

        return True


def configure_safe_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Create or return a logger configured with ``SafeLoggingFilter``."""
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not any(isinstance(flt, SafeLoggingFilter) for flt in logger.filters):
        logger.addFilter(SafeLoggingFilter())
    return logger
