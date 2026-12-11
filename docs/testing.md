# Testing Guide

`pypi-auto-publish` maintains 100% line and branch coverage across `src/pypi_auto_publish/` with fast, deterministic unit and integration suites.

---

## Suite Structure
`tests/units/` and `tests/integration/` mirror `src/pypi_auto_publish/` directory by directory (`domain/`, `application/`, `infrastructure/`, `presentation/`). `local/precommit/check_test_layout.py` enforces this mapping on every commit.

- **`tests/units/`**: Pure unit tests for PEP 503/440 version domain logic, yanked-release filtering, AST architecture boundaries, `Mediator`, `DIContainer`, isolated handlers, wheel METADATA inspection, PyPI JSON client, Twine publisher, facade, and CLI behavior.
- **`tests/integration/`**: End-to-end tests building a real wheel + inspecting `dist-info/METADATA`, running real `twine check --strict`, querying real local HTTP servers simulating PyPI and TestPyPI JSON APIs, writing real `GITHUB_OUTPUT` files, and invoking the Typer CLI via `CliRunner`.

Do not add `@pytest.mark.integration` manually; `tests/conftest.py` attaches it automatically to every test under `tests/integration/`.

---

## Conventions
- Write plain module-level pytest functions using Arrange, Act, Assert structure (never `class Test...` containers).
- Do not write hand-written fake or stub classes; use real wheel archives, local HTTP servers, or `unittest.mock.MagicMock(spec=...)` via `override_dependencies` at application interfaces.
- Keep every test under `TEST_BUDGET_SECONDS` (`4`s default).
- Run the full gate locally with:

```bash
.venv/bin/pytest --cov --cov-report=term-missing --cov-fail-under=100 --enforce-test-budget
```
