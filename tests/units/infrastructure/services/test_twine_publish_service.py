import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from pypi_auto_publish.domain import PublishError
from pypi_auto_publish.infrastructure.services import TwinePublishService


def test_twine_publish_service_validates_inputs_and_executes_upload(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Twine upload argument validation, env credentials, and errors."""
    artifact = tmp_path / "pkg-1.0.0.whl"
    artifact.write_bytes(b"whl")
    service = TwinePublishService(
        pypi_upload_url="https://upload.example.test/pypi/",
        test_pypi_upload_url="https://upload.example.test/testpypi/",
    )

    with pytest.raises(PublishError, match="No distribution artifacts"):
        service.upload(artifacts=(), token="tok")
    with pytest.raises(PublishError, match="API token must not be empty"):
        service.upload(artifacts=(artifact,), token="   ")

    captured: dict[str, object] = {}

    def _ok_run(cmd: list[str], **kwargs: object) -> MagicMock:
        captured["cmd"] = cmd
        captured["env"] = kwargs["env"]
        return MagicMock(returncode=0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", _ok_run)
    service.upload(artifacts=(artifact,), token="tok-123", test_pypi=True)
    assert "https://upload.example.test/testpypi/" in captured["cmd"]  # type: ignore[operator]
    assert captured["env"]["TWINE_USERNAME"] == "__token__"  # type: ignore[index]
    assert captured["env"]["TWINE_PASSWORD"] == "tok-123"  # type: ignore[index]

    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: MagicMock(returncode=1, stdout="", stderr="403 denied"),
    )
    with pytest.raises(PublishError, match="403 denied"):
        service.upload(artifacts=(artifact,), token="tok-123", test_pypi=False)

    def _raise_os(*args: object, **kwargs: object) -> object:
        raise OSError("missing binary")

    monkeypatch.setattr(subprocess, "run", _raise_os)
    with pytest.raises(PublishError, match="Unable to run twine upload"):
        service.upload(artifacts=(artifact,), token="tok-123")
