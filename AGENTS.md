# Repository Guidelines

>This repository generates PBMC-focused question/answer data and Alpaca-format training files from paper text. Use the pipeline in `tools/` for end-to-end runs.

## Project Structure & Module Organization
- `src/` – core modules and utilities used across the project.
- `tools/` – CLI scripts (`pipeline.py`, `generate_alpaca.py`).
- `papers/` – input paper `.txt` files.
- `questions/` – input/question JSONL (e.g., `minimal_questions.jsonl`).
- `TRANING_DATA/` – generated outputs: `*_alpaca_output.jsonl`, `*_errors.jsonl`, `*_summary.json`.
- `web/` – optional web integration and helpers (`web_app.py`, start scripts).
- `tests/` – primary test suite (pytest discovery target per `pytest.ini`).
- Top-level `test_*.py` – ad‑hoc/debug tests; prefer adding new tests under `tests/`.

## Build, Test, and Development Commands
- Setup: `python -m venv venv && source venv/bin/activate` (Windows: `venv\Scripts\activate`) then `pip install -r requirements.txt`.
- Configure: `cp .env.example .env` and fill provider keys (OpenRouter/SiliconFlow/Gemini/custom).
- Pipeline (recommended): `python tools/pipeline.py --lang zh --force --regen-questions --tail 2`.
- Tests (quiet): `pytest -q` (markers: `unit`, `integration`, `slow`, `api`). Example: `pytest -m "not slow" -q`.
- Web (optional): Linux/macOS `bash start_web.sh`; Windows `start_web.bat` (or `python web_app.py`).

## Coding Style & Naming Conventions
- Python 3.8+; 4‑space indentation; follow PEP 8.
- Names: modules/files/functions `snake_case`; classes `PascalCase`; constants `UPPER_SNAKE_CASE`.
- Add type hints for new/changed public functions; prefer Pydantic models for structured data.
- Logging via `loguru`; include task context (paper path, question id) in logs.

## Testing Guidelines
- Framework: `pytest` (see `pytest.ini`: discovery under `tests/`, `python_files = test_*.py`).
- Place new tests in `tests/` and use markers (`@pytest.mark.unit`, etc.).
- Keep tests deterministic; use small example inputs in `papers/` and `questions/`.
- Run `pytest -q` locally before opening a PR.

## Commit & Pull Request Guidelines
- Use conventional prefixes when possible: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`.
- PRs must include: purpose, approach, and test evidence (command output or generated file snippet). Link related issues.
- Update docs (`README.md`, `QUICK_START.md`) when behavior or flags change.

## Security & Configuration Tips
- Never commit secrets; use `.env` (based on `.env.example`).
- Avoid uploading large generated files in `TRANING_DATA/` to PRs; share small excerpts when needed.

## Agent-Specific Instructions
- Keep changes minimal and focused; do not rename top-level folders.
- Prefer extending `src/` and `tools/`; avoid unrelated test edits.
- Validate with `pytest -q` and a sample pipeline run before proposing changes.
