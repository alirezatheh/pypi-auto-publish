from unittest.mock import MagicMock

import inject

from pypi_auto_publish.application.interfaces import IPyPIIndexGateway
from pypi_auto_publish.di import DIContainer, override_dependencies
from pypi_auto_publish.domain import VersionDomainService


def test_di_container_initializes_and_supports_overrides() -> None:
    """Verify lazy DI initialization and scoped dependency overrides."""
    DIContainer.ensure_initialized()
    assert DIContainer._initialized is True
    assert isinstance(inject.instance(VersionDomainService), VersionDomainService)
    DIContainer.ensure_initialized()

    fake_gateway = MagicMock(spec=IPyPIIndexGateway)
    with override_dependencies({IPyPIIndexGateway: fake_gateway}):
        assert inject.instance(IPyPIIndexGateway) is fake_gateway

    assert DIContainer._initialized is False
