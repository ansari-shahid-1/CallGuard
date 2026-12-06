"""Build and run a repeatable Docker-backed synthetic audit demonstration."""

from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from callguard.config import SYNTHETIC_DATA_DIR
from callguard.ingest.schema import Transcript

IMAGE_TAG = "callguard:demo"
VOLUME_NAME = "callguard-data"
CONTAINER_NAME = "callguard-demo"
DEMO_LABEL = "io.callguard.managed-demo"
SAMPLE_FILE = "en_violation_01.json"


def load_sample_transcript() -> Transcript:
    """Load the packaged synthetic violation transcript used by the demo."""
    sample_path = Path(SYNTHETIC_DATA_DIR) / SAMPLE_FILE
    try:
        raw = json.loads(sample_path.read_text(encoding="utf-8"))
        return Transcript.model_validate(raw)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        raise RuntimeError(f"Could not load valid packaged sample {SAMPLE_FILE}: {exc}") from exc


def make_submission(transcript: Transcript, run_id: str) -> dict[str, Any]:
    """Wrap a fixture in the real API schema and isolate each demo call ID."""
    sample = transcript.model_dump(mode="json")
    sample["call_id"] = f"CALLGUARD-DEMO-{run_id}"
    return {"transcript": sample}


def docker_run_command(container_name: str = CONTAINER_NAME) -> list[str]:
    """Return a Docker command that mounts the existing persistent volume."""
    return [
        "docker", "run", "--detach", "--name", container_name,
        "--label", f"{DEMO_LABEL}=true",
        "--publish", "127.0.0.1::8000",
        "--mount", f"type=volume,source={VOLUME_NAME},target=/var/lib/callguard",
        IMAGE_TAG,
    ]


def format_audit_result(payload: dict[str, Any], base_url: str) -> str:
    """Format only the API's redacted response fields for terminal display."""
    decision = payload.get("decision") or {}
    output = {
        "audit_id": payload.get("audit_id"),
        "call_id": payload.get("call_id"),
        "processing_status": payload.get("processing_status"),
        "verdict": payload.get("verdict"),
        "evidence": decision.get("evidence", []),
        "audit_url": f"{base_url}/audits/{payload.get('audit_id', '')}",
        "dashboard_url": f"{base_url}/",
    }
    return json.dumps(output, ensure_ascii=False, indent=2)


def _docker(args: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    try:
        result = subprocess.run(args, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("Docker CLI was not found. Install Docker Desktop and start its engine.") from exc
    if check and result.returncode:
        details = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"Command failed ({result.returncode}): {' '.join(args)}\n{details}")
    return result


def _request_json(url: str, *, method: str = "GET", data: dict[str, Any] | None = None) -> dict[str, Any]:
    body = json.dumps(data).encode("utf-8") if data is not None else None
    request = urllib.request.Request(
        url,
        data=body,
        method=method,
        headers={"Content-Type": "application/json"} if body is not None else {},
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"HTTP request failed for {url}: {exc}") from exc


def _remove_previous_demo_container() -> None:
    """Replace only containers explicitly labelled as managed by this runner."""
    result = _docker([
        "docker", "ps", "--all", "--quiet", "--filter", f"label={DEMO_LABEL}=true",
    ])
    identifiers = [item.strip() for item in result.stdout.splitlines() if item.strip()]
    if identifiers:
        _docker(["docker", "rm", "--force", *identifiers])


def _wait_for_health(base_url: str, timeout_seconds: float = 35.0) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        try:
            health = _request_json(f"{base_url}/health")
            if health.get("status") == "ok":
                return
            last_error = RuntimeError(f"Unexpected health response: {health}")
        except RuntimeError as exc:
            last_error = exc
        time.sleep(0.5)
    raise RuntimeError(f"CallGuard did not become healthy within {timeout_seconds:g}s: {last_error}")


def run_demo() -> str:
    """Build the current image, run one synthetic audit, and return its output."""
    transcript = load_sample_transcript()
    run_id = uuid.uuid4().hex[:12]
    submission = make_submission(transcript, run_id)

    _docker(["docker", "info", "--format", "{{.ServerVersion}}"])
    _docker(["docker", "build", "--tag", IMAGE_TAG, "."])
    _remove_previous_demo_container()
    # `docker volume create` returns the existing volume unchanged when it exists.
    _docker(["docker", "volume", "create", VOLUME_NAME])
    _docker(docker_run_command())

    try:
        port_result = _docker(["docker", "port", CONTAINER_NAME, "8000/tcp"])
        binding = next((line.strip() for line in port_result.stdout.splitlines() if line.strip()), "")
        if ":" not in binding:
            raise RuntimeError(f"Could not determine the published service port: {binding!r}")
        port = binding.rsplit(":", 1)[1]
        base_url = f"http://127.0.0.1:{port}"
        _wait_for_health(base_url)
        result = _request_json(f"{base_url}/audits", method="POST", data=submission)
        return format_audit_result(result, base_url)
    except Exception:
        # Remove only the runner's labelled container; the persistent volume remains intact.
        _docker(["docker", "rm", "--force", CONTAINER_NAME], check=False)
        raise


def main() -> int:
    try:
        print(run_demo())
        print(
            f"\nThe service is running as {CONTAINER_NAME}. "
            f"Stop it with: docker stop {CONTAINER_NAME}\n"
            "The callguard-data volume and its audit history are retained."
        )
        return 0
    except RuntimeError as exc:
        print(f"CallGuard demo failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
