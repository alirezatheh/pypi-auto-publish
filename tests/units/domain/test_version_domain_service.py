import pytest
from packaging.version import Version

from pypi_auto_publish.domain import PackageMetadataError, VersionDomainService


def test_normalize_package_name_follows_pep503() -> None:
    """Verify PEP 503 distribution name normalization."""
    service = VersionDomainService()

    assert service.normalize_package_name("My_Cool.Package") == "my-cool-package"
    with pytest.raises(PackageMetadataError, match="must not be empty"):
        service.normalize_package_name("___")


def test_parse_version_parses_pep440_and_rejects_invalid() -> None:
    """Verify PEP 440 version parsing and invalid version rejection."""
    service = VersionDomainService()

    assert service.parse_version("2.1.0rc1") == Version("2.1.0rc1")
    with pytest.raises(PackageMetadataError, match="Invalid PEP 440"):
        service.parse_version("not-a-version")


def test_extract_latest_release_skips_empty_yanked_and_invalid_entries() -> None:
    """Verify yanked, empty, and non-PEP-440 PyPI releases are ignored."""
    service = VersionDomainService()
    releases = {
        "1.0.0": [{"filename": "pkg-1.0.0.whl", "yanked": False}],
        "1.2.0": [],
        "2.0.0": [{"filename": "pkg-2.0.0.whl", "yanked": True}],
        "legacy-bad": [{"filename": "pkg.tar.gz", "yanked": False}],
        "1.10.0": [
            {"filename": "pkg-1.10.0.whl", "yanked": False},
            {"filename": "pkg-1.10.0.tar.gz", "yanked": True},
        ],
    }

    assert service.extract_latest_release(releases) == Version("1.10.0")
    assert service.extract_latest_release({}) is None


def test_build_plan_compares_pypi_and_test_pypi_independently() -> None:
    """Verify publish plan evaluates PyPI and TestPyPI independently."""
    service = VersionDomainService()

    plan = service.build_plan(
        package_name="Demo_Pkg",
        local_version=Version("2.0.0"),
        pypi_version=Version("1.5.0"),
        test_pypi_version=Version("2.0.0"),
    )

    assert plan.package_name == "demo-pkg"
    assert plan.should_publish_pypi is True
    assert plan.should_publish_test_pypi is False
