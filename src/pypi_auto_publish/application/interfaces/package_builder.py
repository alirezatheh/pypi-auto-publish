from abc import ABC, abstractmethod
from pathlib import Path

from pypi_auto_publish.domain import BuiltPackage


class IPackageBuilder(ABC):
    """Port for PEP 517 distribution builds and wheel metadata parsing."""

    @abstractmethod
    def build_package(
        self,
        *,
        source_dir: Path,
        dist_dir: Path,
        run_check: bool = True,
    ) -> BuiltPackage:
        """Build distributions into dist_dir and extract package metadata.

        Args:
            source_dir: Project directory containing pyproject.toml/setup.py.
            dist_dir: Destination directory for built distributions.
            run_check: Whether to validate artifacts with twine check.

        Returns:
            ``BuiltPackage`` with name, version, and artifact paths.
        """
        raise NotImplementedError
