from unittest.mock import MagicMock

import inject

from pypi_auto_publish.application.interfaces import IPyPIIndexGateway
from pypi_auto_publish.di import DIContainer, override_dependencies


def test_di_container_initializes_and_supports_overrides() -> None:
    """Verify lazy DI initialization and scoped dependency overrides."""
    mediator = DIContainer.get_mediator()
    assert mediator is DIContainer.get_mediator()

    fake_gateway = MagicMock(spec=IPyPIIndexGateway)
    with override_dependencies({IPyPIIndexGateway: fake_gateway}):
        assert inject.instance(IPyPIIndexGateway) is fake_gateway

    assert DIContainer._initialized is False
