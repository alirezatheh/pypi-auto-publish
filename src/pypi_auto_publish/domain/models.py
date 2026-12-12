from dataclasses import dataclass
from pathlib import Path

from packaging.version import Version


@dataclass(frozen=True)
class BuiltPackage:
    """Distribution artifacts and metadata produced by a PEP 517 build."""

    name: str
    version: Version
    dist_dir: Path
    artifacts: tuple[Path, ...]


@dataclass(frozen=True)
class PublishPlan:
    """Comparison of a local package version against PyPI and TestPyPI."""

    package_name: str
    local_version: Version
    pypi_version: Version | None
    test_pypi_version: Version | None
    should_publish_pypi: bool
    should_publish_test_pypi: bool


@dataclass(frozen=True)
class PublishResult:
    """Outcome produced after executing a package publish command."""

    package_name: str
    version: Version
    published_pypi: bool
    published_test_pypi: bool
    should_publish_pypi: bool
    should_publish_test_pypi: bool
    artifacts: tuple[Path, ...]
    dry_run: bool
