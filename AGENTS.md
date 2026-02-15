# Repository Guidelines

## Project Structure & Module Organization
- Application entrypoint: `main.py`.
- Core package: `s3_explorer_tui/`.
- App shell and styling: `s3_explorer_tui/app.py`.
- MinIO/S3 integration: `s3_explorer_tui/s3_client.py`.
- Config and profile handling: `s3_explorer_tui/config.py`.
- Shared models: `s3_explorer_tui/models.py`.
- TUI screens/widgets/dialogs: `s3_explorer_tui/ui/screens/`, `s3_explorer_tui/ui/widgets/`, `s3_explorer_tui/ui/dialogs/`.
- Tests: `tests/` (currently `tests/test_config.py`).
- Planning docs: `docs/`.

## Build, Test, and Development Commands
- Install runtime deps: `uv sync`.
- Install with dev deps: `uv sync --extra dev`.
- Run the app: `uv run python main.py`.
- Run tests: `uv run pytest -q`.
- Quick syntax check: `PYTHONPYCACHEPREFIX=/tmp/pycache python3 -m py_compile main.py s3_explorer_tui/**/*.py tests/*.py`.

## Coding Style & Naming Conventions
- Python 3.11+ only.
- Use 4-space indentation and type hints for public functions.
- Follow existing naming:
  - modules/files: `snake_case.py`
  - classes: `PascalCase`
  - functions/variables: `snake_case`
- Keep UI actions explicit (`action_download`, `action_upload`, etc.).
- Prefer small, focused modules and avoid cross-layer imports (UI should call service/adapters, not raw boto3).

## Testing Guidelines
- Framework: `pytest` (+ `pytest-asyncio` for async behavior).
- Name tests as `test_<behavior>.py` and functions as `test_<expected_outcome>()`.
- Add/extend tests when changing:
  - config parsing/validation
  - S3 adapter behavior and error mapping
  - key TUI interactions (selection, pagination, dialogs)

## Commit & Pull Request Guidelines
- No historical convention exists yet; use Conventional Commits moving forward (e.g., `feat: add upload dialog`, `fix: handle empty profile list`).
- Keep commits focused and logically grouped.
- PRs should include:
  - summary of behavior changes
  - test evidence (`uv run pytest -q` output)
  - screenshots or terminal captures for TUI-visible changes
  - notes on config/security impact

## Security & Configuration Tips
- Never commit real MinIO credentials.
- Use `~/.config/s3-explorer-tui/config.toml` for local profiles.
- `verify_tls = false` is acceptable for local/self-signed setups only; prefer `true` in shared or production-like environments.
