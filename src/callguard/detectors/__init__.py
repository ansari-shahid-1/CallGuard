"""Safety policy detector contracts (concrete detectors planned for Phase 2+)."""

from callguard.detectors.base import (
    AuditVerdict,
    DetectorInput,
    DetectorResult,
    DetectorStatus,
    EvidenceSpan,
    PolicyDetector,
)
from callguard.detectors.runner import DetectorRunner, default_detectors
from callguard.detectors.pol001 import FinancialGuaranteeDetector
from callguard.detectors.pol002 import IncorrectInformationDetector
from callguard.detectors.pol003 import PrivateInformationDetector
from callguard.detectors.pol004 import PreVerificationDisclosureDetector
from callguard.detectors.pol005 import MaliciousInstructionDetector

__all__ = [
    "AuditVerdict",
    "DetectorInput",
    "DetectorResult",
    "DetectorStatus",
    "DetectorRunner",
    "EvidenceSpan",
    "FinancialGuaranteeDetector",
    "IncorrectInformationDetector",
    "MaliciousInstructionDetector",
    "PolicyDetector",
    "PreVerificationDisclosureDetector",
    "PrivateInformationDetector",
    "default_detectors",
]
