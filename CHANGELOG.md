# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.0.0] - 2026-12-12

### Changed
- Rebuilt package with Clean Architecture, CQRS mediator, `inject` DI container, and Typer CLI (`pypi-auto-publish`) targeting Python 3.11-3.14.
- Replaced global `pip install .` + `python -m build --no-isolation` with isolated PEP 517 builds and direct wheel `METADATA` inspection (`zipfile` + `email.parser`), automatically detecting package name and version.
- Hardened `action.yaml` using an isolated `${RUNNER_TEMP}` virtual environment, `twine check --strict`, and step `env:` secrets instead of shell interpolation.

### Fixed
- Fixed GitHub Actions step conditions that compared string outputs against unquoted `true`, and fixed `GITHUB_OUTPUT` writing so outputs append directly to the file path in `GITHUB_OUTPUT`.
- Fixed PyPI release version detection for new packages (HTTP 404), empty release maps, yanked releases, and legacy non-PEP-440 keys.
- Fixed README documentation typo (`test-api-pypi-token` -> `test-pypi-api-token`).

### Added
- Added `source-dir`, `dist-dir`, `dry-run`, and `skip-check` inputs plus `package-name`, `version`, `should-publish`, `should-publish-test`, `published`, and `published-test` outputs.
- Added full unit and integration test suites with 100% line and branch coverage, AST architecture boundary checks, and CI across Python 3.11-3.14.

## [1.0.0] - 2022-11-24

### Added
- Initial GitHub Action release building and publishing packages to TestPyPI and PyPI.

[unreleased]: https://github.com/alirezatheh/pypi-auto-publish/compare/v2.0.0...HEAD
[2.0.0]: https://github.com/alirezatheh/pypi-auto-publish/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/alirezatheh/pypi-auto-publish/releases/tag/v1.0.0
