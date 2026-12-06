.PHONY: install run test docker-build docker-run

# Platform-aware Python and virtual environment paths.
# On Windows 11, GNU Make sets OS=Windows_NT. If GNU Make is not installed,
# run the equivalent PowerShell commands documented in README.md.
ifeq ($(OS),Windows_NT)
PYTHON ?= python
VENV_PYTHON ?= .venv\Scripts\python.exe
else
PYTHON ?= python3
VENV_PYTHON ?= .venv/bin/python
endif

install:
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install --no-deps -r requirements-dev.lock
	$(VENV_PYTHON) -m pip install --no-build-isolation --no-deps -e .

run:
	$(VENV_PYTHON) -m uvicorn callguard.api.app:app --app-dir src --reload --host 127.0.0.1 --port 8000

test:
	$(VENV_PYTHON) -m pytest

docker-build:
	docker build -t callguard:phase1 .

docker-run:
	docker volume create callguard-data
	docker run --rm -p 8000:8000 --mount source=callguard-data,target=/var/lib/callguard callguard:phase1
