<p align="center">
  <img src="docs/assets/social-preview.png" alt="pypi-auto-publish — Automated PEP 517 PyPI and TestPyPI Publishing" width="100%" />
</p>

<h1 align="center">pypi-auto-publish</h1>

<p align="center">
  <strong>Build PEP 517 Python distributions in isolation, validate with <code>twine check --strict</code>, and publish automatically to TestPyPI and PyPI whenever your local version is ahead.</strong>
</p>

<p align="center">
  <a href="https://github.com/alirezatheh/pypi-auto-publish/actions/workflows/ci.yml">
    <img src="https://github.com/alirezatheh/pypi-auto-publish/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <a href="https://codecov.io/gh/alirezatheh/pypi-auto-publish">
    <img src="https://codecov.io/gh/alirezatheh/pypi-auto-publish/branch/main/graph/badge.svg" alt="Coverage" />
  </a>
  <a href="https://www.python.org/downloads/">
    <img src="https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-3776AB?logo=python&logoColor=white" alt="Python 3.11-3.14" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License" />
  </a>
</p>

---

## Highlights
- **True PEP 517 Isolated Builds** — builds wheels and sdists with `python -m build` (supporting Hatchling, Setuptools, Poetry, Flit, PDM, and Maturin) without polluting the runner environment via `pip install .`.
- **Automatic Wheel Metadata Detection** — reads canonical PEP 503 package `Name` and PEP 440 `Version` directly from `*.dist-info/METADATA` inside the built wheel and validates every distribution with `twine check --strict`.
- **Resilient PyPI & TestPyPI Comparison** — handles brand-new packages (`404`), empty release maps, yanked releases, and legacy non-PEP-440 version strings cleanly via `httpx`.
- **Typed Python CLI & API** — structured with Clean Architecture, CQRS mediator, `inject` DI container, strict `mypy`, and 100% line and branch coverage.

---

## GitHub Action Usage
```yaml
name: Publish to PyPI

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  pypi-publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.14"
      - uses: alirezatheh/pypi-auto-publish@v2
        id: pypi
        with:
          test-pypi-api-token: ${{ secrets.TEST_PYPI_API_TOKEN }}
          pypi-api-token: ${{ secrets.PYPI_API_TOKEN }}
```

### Action Inputs
| Input                 | Required | Default   | Description                                                                     |
|-----------------------|----------|-----------|---------------------------------------------------------------------------------|
| `test-pypi-api-token` | No       | `""`      | TestPyPI API token. If omitted, TestPyPI upload is skipped.                     |
| `pypi-api-token`      | No       | `""`      | PyPI API token. If omitted, PyPI upload is skipped.                             |
| `package-name`        | No       | `""`      | Optional PyPI package name override (auto-detected from built wheel METADATA).  |
| `source-dir`          | No       | `"."`     | Path to the Python project directory containing `pyproject.toml` or `setup.py`. |
| `dist-dir`            | No       | `dist`    | Output directory for built `.whl` and `.tar.gz` distributions.                  |
| `dry-run`             | No       | `"false"` | Build, validate, and compare versions without uploading distributions.          |
| `skip-check`          | No       | `"false"` | Skip `twine check --strict` validation before upload.                           |

### Action Outputs
| Output                | Description                                                                 |
|-----------------------|-----------------------------------------------------------------------------|
| `package-name`        | Normalized PEP 503 package name detected from wheel metadata or configured. |
| `version`             | Local PEP 440 version string extracted from the built wheel.                |
| `should-publish`      | `"true"` when the local version exceeds the latest PyPI version.            |
| `should-publish-test` | `"true"` when the local version exceeds the latest TestPyPI version.        |
| `published`           | `"true"` when distributions were uploaded to PyPI.                          |
| `published-test`      | `"true"` when distributions were uploaded to TestPyPI.                      |

---

## Local CLI & Python API
```bash
pip install -e .

# Build and compare against PyPI and TestPyPI without uploading
pypi-auto-publish plan --source-dir .

# Build, run twine check --strict, and dry-run publishing
pypi-auto-publish publish --source-dir . --dry-run
```

```python
from pathlib import Path
from pypi_auto_publish import plan_publish, publish_package

plan = plan_publish(source_dir=Path("."))
if plan.should_publish_pypi:
    result = publish_package(source_dir=Path("."), dry_run=True)
    print(result.package_name, result.version, result.artifacts)
```

---

## Documentation
- [Architecture](docs/architecture.md)
- [Testing Guide](docs/testing.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [Security Policy](SECURITY.md)

---

## Acknowledgements
Inspired by [etils-actions/pypi-auto-publish](https://github.com/etils-actions/pypi-auto-publish).
