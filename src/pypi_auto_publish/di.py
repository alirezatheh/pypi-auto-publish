from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import inject

from pypi_auto_publish.application.interfaces import (
    IOutputWriter,
    IPackageBuilder,
    IPackagePublisher,
    IPyPIIndexGateway,
)
from pypi_auto_publish.domain import VersionDomainService
from pypi_auto_publish.infrastructure.services import (
    GitHubOutputService,
    PackageBuildService,
    PyPIIndexService,
    TwinePublishService,
)


class DIContainer:
    """Application composition root managing inject bindings and overrides."""

    _initialized: bool = False

    @classmethod
    def initialize(
        cls,
        overrides: dict[type[Any], Any] | None = None,
    ) -> None:
        """Configure the inject container with production bindings.

        Args:
            overrides: Optional mapping of interface types to instances.
        """
        version_service = VersionDomainService()
        default_bindings: dict[type[Any], Any] = {
            VersionDomainService: version_service,
            IPackageBuilder: PackageBuildService(version_service=version_service),
            IPyPIIndexGateway: PyPIIndexService(version_service=version_service),
            IPackagePublisher: TwinePublishService(),
            IOutputWriter: GitHubOutputService(),
        }
        if overrides:
            default_bindings.update(overrides)

        def _configure(binder: inject.Binder) -> None:
            for interface, implementation in default_bindings.items():
                binder.bind(interface, implementation)

        inject.clear_and_configure(_configure)
        cls._initialized = True

    @classmethod
    def ensure_initialized(cls) -> None:
        """Initialize the inject container with default bindings if needed."""
        if not cls._initialized:
            cls.initialize()

    @classmethod
    def reset(cls) -> None:
        """Clear all inject bindings and reset initialization state."""
        inject.clear()
        cls._initialized = False


@contextmanager
def override_dependencies(overrides: dict[type[Any], Any]) -> Iterator[None]:
    """Temporarily replace DI bindings inside a context block.

    Args:
        overrides: Mapping of abstract interfaces or classes to test doubles.

    Yields:
        Control while the overridden container is active.
    """
    DIContainer.initialize(overrides=overrides)
    try:
        yield
    finally:
        DIContainer.reset()
