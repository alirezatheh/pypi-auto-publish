from unittest.mock import MagicMock

import httpx
import pytest
from packaging.version import Version

from pypi_auto_publish.domain import PyPIIndexError
from pypi_auto_publish.infrastructure.services import PyPIIndexService


def _mock_response(
    status_code: int,
    payload: object = None,
    text: str = "",
) -> MagicMock:
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.text = text
    resp.json.return_value = payload
    return resp


def test_pypi_index_service_queries_both_indexes_and_handles_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify PyPI and TestPyPI HTTP responses, 404, and error paths."""
    service = PyPIIndexService(
        pypi_base_url="https://pypi.example.test/",
        test_pypi_base_url="https://test.pypi.example.test/",
    )

    monkeypatch.setattr(
        httpx,
        "get",
        lambda *a, **kw: _mock_response(
            200,
            {"releases": {"1.2.0": [{"yanked": False}]}},
        ),
    )
    assert service.get_latest_version("demo", test_pypi=False) == Version("1.2.0")

    monkeypatch.setattr(
        httpx, "get", lambda *a, **kw: _mock_response(404, text="missing")
    )
    assert service.get_latest_version("demo", test_pypi=True) is None

    monkeypatch.setattr(
        httpx, "get", lambda *a, **kw: _mock_response(503, text="unavailable")
    )
    with pytest.raises(PyPIIndexError, match="HTTP 503"):
        service.get_latest_version("demo")

    monkeypatch.setattr(httpx, "get", lambda *a, **kw: _mock_response(200, {}))
    with pytest.raises(PyPIIndexError, match="invalid JSON payload"):
        service.get_latest_version("demo")

    def _raise_http(*args: object, **kwargs: object) -> object:
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "get", _raise_http)
    with pytest.raises(PyPIIndexError, match="Failed to query"):
        service.get_latest_version("demo")
