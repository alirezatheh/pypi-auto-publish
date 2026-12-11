import re
from typing import Any

from packaging.version import InvalidVersion, Version

from pypi_auto_publish.domain.exceptions import PackageMetadataError
from pypi_auto_publish.domain.models import PublishPlan

_PEP503_NORMALIZE_RE = re.compile(r"[-_.]+")


class VersionDomainService:
    """Pure PEP 503/440 version comparison and PyPI release selection rules."""

    def normalize_package_name(self, name: str) -> str:
        """Normalize a Python distribution name according to PEP 503.

        Args:
            name: Raw package name.

        Returns:
            Lowercase hyphen-normalized distribution name.

        Raises:
            PackageMetadataError: If the normalized name is empty.
        """
        normalized = _PEP503_NORMALIZE_RE.sub("-", name.strip()).lower().strip("-")
        if not normalized:
            raise PackageMetadataError("Package name must not be empty.")
        return normalized

    def parse_version(self, raw: str) -> Version:
        """Parse a PEP 440 version string.

        Args:
            raw: Version string (for example ``2.0.0``).

        Returns:
            Parsed ``packaging.version.Version``.

        Raises:
            PackageMetadataError: If the string is not a valid PEP 440 version.
        """
        try:
            return Version(raw.strip())
        except InvalidVersion as exc:
            raise PackageMetadataError(f"Invalid PEP 440 version: {raw!r}") from exc

    def extract_latest_release(
        self,
        releases: dict[str, Any],
    ) -> Version | None:
        """Select the highest non-yanked release with uploaded files.

        Args:
            releases: Mapping of version string to release file metadata lists
                from the PyPI JSON API.

        Returns:
            Highest valid non-yanked ``Version``, or ``None`` if none exist.
        """
        valid_versions: list[Version] = []
        for raw_version, files in releases.items():
            if not isinstance(files, list) or not files:
                continue
            if all(
                isinstance(item, dict) and bool(item.get("yanked", False))
                for item in files
            ):
                continue
            try:
                valid_versions.append(Version(raw_version))
            except InvalidVersion:
                continue
        return max(valid_versions) if valid_versions else None

    def build_plan(
        self,
        *,
        package_name: str,
        local_version: Version,
        pypi_version: Version | None,
        test_pypi_version: Version | None,
    ) -> PublishPlan:
        """Compute whether local_version should be published to each index.

        Args:
            package_name: Package name (normalized via PEP 503).
            local_version: Locally built distribution version.
            pypi_version: Latest version on PyPI, or ``None``.
            test_pypi_version: Latest version on TestPyPI, or ``None``.

        Returns:
            Computed ``PublishPlan``.
        """
        normalized = self.normalize_package_name(package_name)
        should_pypi = pypi_version is None or local_version > pypi_version
        should_test = test_pypi_version is None or local_version > test_pypi_version
        return PublishPlan(
            package_name=normalized,
            local_version=local_version,
            pypi_version=pypi_version,
            test_pypi_version=test_pypi_version,
            should_publish_pypi=should_pypi,
            should_publish_test_pypi=should_test,
        )
