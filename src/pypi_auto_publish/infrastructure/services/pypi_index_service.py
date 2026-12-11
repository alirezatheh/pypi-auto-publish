import os

import httpx
from packaging.version import Version

from pypi_auto_publish.application.interfaces import IPyPIIndexGateway
from pypi_auto_publish.domain import PyPIIndexError, VersionDomainService


class PyPIIndexService(IPyPIIndexGateway):
    """HTTP adapter querying PyPI and TestPyPI JSON APIs."""

    def __init__(
        self,
        *,
        pypi_base_url: str | None = None,
        test_pypi_base_url: str | None = None,
        timeout: float = 30.0,
        version_service: VersionDomainService | None = None,
    ) -> None:
        self._pypi_base_url = (
            pypi_base_url
            if pypi_base_url is not None
            else os.getenv("PYPI_API_URL", "https://pypi.org")
        ).rstrip("/")
        self._test_pypi_base_url = (
            test_pypi_base_url
            if test_pypi_base_url is not None
            else os.getenv("TEST_PYPI_API_URL", "https://test.pypi.org")
        ).rstrip("/")
        self._timeout = timeout
        self._version_service = version_service or VersionDomainService()

    def get_latest_version(
        self,
        package_name: str,
        *,
        test_pypi: bool = False,
    ) -> Version | None:
        """Query PyPI or TestPyPI JSON metadata for the newest release version.

        Args:
            package_name: Normalized PEP 503 package name.
            test_pypi: Query TestPyPI when ``True``, else PyPI.

        Returns:
            Latest valid non-yanked ``Version``, or ``None`` if unpublished.

        Raises:
            PyPIIndexError: On network, HTTP, or malformed JSON payload errors.
        """
        base_url = self._test_pypi_base_url if test_pypi else self._pypi_base_url
        index_label = "TestPyPI" if test_pypi else "PyPI"
        url = f"{base_url}/pypi/{package_name}/json"
        try:
            response = httpx.get(url, timeout=self._timeout)
        except httpx.HTTPError as exc:
            raise PyPIIndexError(
                f"Failed to query {index_label} for {package_name}: {exc}"
            ) from exc

        if response.status_code == 404:
            return None
        if response.status_code >= 400:
            raise PyPIIndexError(
                f"{index_label} returned HTTP {response.status_code} "
                f"for {package_name}: {response.text}"
            )

        payload = response.json()
        releases = payload.get("releases") if isinstance(payload, dict) else None
        if not isinstance(releases, dict):
            raise PyPIIndexError(
                f"{index_label} returned invalid JSON payload for {package_name}."
            )
        return self._version_service.extract_latest_release(releases)
