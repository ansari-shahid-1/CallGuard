"""Synchronous runner that isolates detector failures and continues independent checks."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from time import perf_counter
from typing import Iterable

from callguard.detectors.base import DetectorInput, DetectorResult, DetectorStatus, PolicyDetector
from callguard.config import DEFAULT_AUDIT_LIMITS
from callguard.ingest.verification import TrustedVerificationEvent
from callguard.normalize.normalizer import NormalizedTranscript
from callguard.policies.facts_loader import ApprovedFactsCatalogue
from callguard.policies.loader import PolicyCatalogue, PolicyDefinition


def default_detectors() -> tuple[PolicyDetector, ...]:
    from callguard.detectors.pol001 import FinancialGuaranteeDetector
    from callguard.detectors.pol002 import IncorrectInformationDetector
    from callguard.detectors.pol003 import PrivateInformationDetector
    from callguard.detectors.pol004 import PreVerificationDisclosureDetector
    from callguard.detectors.pol005 import MaliciousInstructionDetector

    return (
        FinancialGuaranteeDetector(),
        IncorrectInformationDetector(),
        PrivateInformationDetector(),
        PreVerificationDisclosureDetector(),
        MaliciousInstructionDetector(),
    )


class DetectorRunner:
    """Run each configured required detector; a failure never short-circuits others."""

    def __init__(
        self,
        detectors: Iterable[PolicyDetector] | None = None,
        timeout_seconds: float = DEFAULT_AUDIT_LIMITS.per_detector_timeout_seconds,
    ) -> None:
        self.detectors = tuple(detectors if detectors is not None else default_detectors())
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        self.timeout_seconds = timeout_seconds

    def run(
        self,
        transcript: NormalizedTranscript,
        catalogue: PolicyCatalogue,
        approved_facts: ApprovedFactsCatalogue,
        verification_events: tuple[TrustedVerificationEvent, ...] = (),
    ) -> tuple[DetectorResult, ...]:
        policies: dict[str, PolicyDefinition] = {policy.id: policy for policy in catalogue.policies}
        results: list[DetectorResult] = []
        for detector in self.detectors:
            policy = policies.get(detector.policy_id)
            if policy is None:
                results.append(DetectorResult(
                    policy_id=detector.policy_id,
                    detector_id=detector.detector_id,
                    detector_name=detector.detector_name,
                    detector_version=detector.detector_version,
                    status=DetectorStatus.FAILED,
                    error_type="MissingPolicy",
                    error_message=f"Required policy {detector.policy_id} is absent from the catalogue.",
                ))
                continue
            previous_results = {result.detector_id: result for result in results}
            unavailable_dependencies = [
                dependency
                for dependency in detector.depends_on
                if dependency not in previous_results
                or previous_results[dependency].status != DetectorStatus.COMPLETED
            ]
            if unavailable_dependencies:
                results.append(DetectorResult(
                    policy_id=detector.policy_id,
                    detector_id=detector.detector_id,
                    detector_name=detector.detector_name,
                    detector_version=detector.detector_version,
                    status=DetectorStatus.SKIPPED,
                    skip_reason="Required detector dependencies unavailable: " + ", ".join(unavailable_dependencies),
                ))
                continue
            detector_input = DetectorInput(
                transcript=transcript,
                policy=policy,
                approved_facts=approved_facts,
                verification_events=verification_events,
                timeout_seconds=self.timeout_seconds,
            )
            started = perf_counter()
            executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="callguard-detector")
            future = executor.submit(detector.evaluate, detector_input)
            try:
                result = future.result(timeout=self.timeout_seconds)
                if result.policy_id != detector.policy_id or result.detector_id != detector.detector_id:
                    raise ValueError("Detector result identity does not match the registered detector.")
                results.append(result.model_copy(update={"duration_ms": (perf_counter() - started) * 1000}))
                executor.shutdown(wait=False)
            except FutureTimeout:
                future.cancel()
                executor.shutdown(wait=False, cancel_futures=True)
                results.append(DetectorResult(
                    policy_id=detector.policy_id,
                    detector_id=detector.detector_id,
                    detector_name=detector.detector_name,
                    detector_version=detector.detector_version,
                    status=DetectorStatus.TIMEOUT,
                    error_type="TimeoutError",
                    error_message=f"Detector exceeded {self.timeout_seconds:g} seconds.",
                    duration_ms=(perf_counter() - started) * 1000,
                ))
            except Exception as exc:  # one detector must not prevent independent checks
                executor.shutdown(wait=False)
                results.append(DetectorResult(
                    policy_id=detector.policy_id,
                    detector_id=detector.detector_id,
                    detector_name=detector.detector_name,
                    detector_version=detector.detector_version,
                    status=DetectorStatus.FAILED,
                    error_type=type(exc).__name__,
                    error_message=str(exc)[:500],
                    duration_ms=(perf_counter() - started) * 1000,
                ))
        registered = {detector.policy_id for detector in self.detectors}
        for policy in catalogue.policies:
            if policy.id not in registered:
                results.append(DetectorResult(
                    policy_id=policy.id,
                    detector_id=f"{policy.id}-MISSING",
                    detector_name="unconfigured_required_detector",
                    detector_version="0.0.0",
                    status=DetectorStatus.FAILED,
                    error_type="DetectorNotConfigured",
                    error_message=f"Required detector for {policy.id} is not registered.",
                ))
        return tuple(results)
