from abc import ABC, abstractmethod

from packaging.version import Version


class IPyPIIndexGateway(ABC):
    """Port for querying published package versions from PyPI and TestPyPI."""

    @abstractmethod
    def get_latest_version(
        self,
        package_name: str,
        *,
        test_pypi: bool = False,
    ) -> Version | None:
        """Fetch the highest non-yanked version on PyPI or TestPyPI.

        Args:
            package_name: Normalized PEP 503 package name.
            test_pypi: Query TestPyPI when ``True``, else PyPI.

        Returns:
            Latest ``Version`` or ``None`` when the package has no releases.
        """
        raise NotImplementedError
