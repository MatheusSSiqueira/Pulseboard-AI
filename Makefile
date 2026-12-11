.PHONY: setup doctor run test lint fmt
setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt
doctor:
	python -m pulseboard.cli doctor
run:
	adk web
test:
	python -m pytest
lint:
	ruff check . && ruff format --check .
fmt:
	ruff check --fix . && ruff format .
