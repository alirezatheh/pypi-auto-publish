from dataclasses import dataclass

import pytest

from pypi_auto_publish.application.mediator import (
    Command,
    CommandHandler,
    Mediator,
    Query,
    QueryHandler,
)


@dataclass(frozen=True)
class _SampleCommand(Command[int]):
    value: int


class _SampleCommandHandler(CommandHandler[_SampleCommand, int]):
    def handle(self, command: _SampleCommand) -> int:
        return command.value + 1


@dataclass(frozen=True)
class _SampleQuery(Query[str]):
    label: str


class _SampleQueryHandler(QueryHandler[_SampleQuery, str]):
    def handle(self, query: _SampleQuery) -> str:
        return query.label.lower()


def test_mediator_dispatches_registered_handlers() -> None:
    """Verify Mediator invokes registered command and query handlers."""
    mediator = Mediator()
    mediator.register_command(_SampleCommand, _SampleCommandHandler)
    mediator.register_query(_SampleQuery, _SampleQueryHandler)

    assert mediator.execute_command(_SampleCommand(value=5)) == 6
    assert mediator.execute_query(_SampleQuery(label="PKG")) == "pkg"


def test_mediator_raises_key_error_for_unregistered_requests() -> None:
    """Verify Mediator raises KeyError for unregistered handlers."""
    mediator = Mediator()

    with pytest.raises(KeyError, match="_SampleCommand"):
        mediator.execute_command(_SampleCommand(value=1))
    with pytest.raises(KeyError, match="_SampleQuery"):
        mediator.execute_query(_SampleQuery(label="x"))
