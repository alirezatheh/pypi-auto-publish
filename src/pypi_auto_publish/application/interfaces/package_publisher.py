from abc import ABC, abstractmethod
from pathlib import Path


class IPackagePublisher(ABC):
    """Port for uploading built distributions to PyPI or TestPyPI."""

    @abstractmethod
    def upload(
        self,
        *,
        artifacts: tuple[Path, ...],
        token: str,
        test_pypi: bool = False,
    ) -> None:
        """Upload distribution artifacts to PyPI or TestPyPI.

        Args:
            artifacts: Distribution file paths to upload.
            token: PyPI or TestPyPI API token.
            test_pypi: Upload to TestPyPI when ``True``, else PyPI.
        """
        raise NotImplementedError
