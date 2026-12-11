import os
import subprocess  # nosec B404
import sys
from pathlib import Path

from pypi_auto_publish.application.interfaces import IPackagePublisher
from pypi_auto_publish.domain import PublishError


class TwinePublishService(IPackagePublisher):
    """Upload built Python distributions to PyPI or TestPyPI using Twine."""

    def __init__(
        self,
        *,
        pypi_upload_url: str | None = None,
        test_pypi_upload_url: str | None = None,
    ) -> None:
        self._pypi_upload_url = (
            pypi_upload_url
            if pypi_upload_url is not None
            else os.getenv("PYPI_UPLOAD_URL", "https://upload.pypi.org/legacy/")
        )
        self._test_pypi_upload_url = (
            test_pypi_upload_url
            if test_pypi_upload_url is not None
            else os.getenv(
                "TEST_PYPI_UPLOAD_URL",
                "https://test.pypi.org/legacy/",
            )
        )

    def upload(
        self,
        *,
        artifacts: tuple[Path, ...],
        token: str,
        test_pypi: bool = False,
    ) -> None:
        """Upload distribution artifacts via ``python -m twine upload``.

        Args:
            artifacts: Distribution file paths to upload.
            token: PyPI or TestPyPI API token.
            test_pypi: Upload to TestPyPI when ``True``, else PyPI.

        Raises:
            PublishError: If artifacts or token are empty or twine fails.
        """
        if not artifacts:
            raise PublishError("No distribution artifacts provided for upload.")
        if not token.strip():
            raise PublishError("API token must not be empty.")

        repository_url = (
            self._test_pypi_upload_url if test_pypi else self._pypi_upload_url
        )
        target_label = "TestPyPI" if test_pypi else "PyPI"
        command = [
            sys.executable,
            "-m",
            "twine",
            "upload",
            "--non-interactive",
            "--repository-url",
            repository_url,
            *[str(artifact) for artifact in artifacts],
        ]
        env = dict(os.environ)
        env["TWINE_USERNAME"] = "__token__"
        env["TWINE_PASSWORD"] = token.strip()
        try:
            completed = subprocess.run(  # nosec B603
                command,
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            raise PublishError(
                f"Unable to run twine upload for {target_label}: {exc}"
            ) from exc

        if completed.returncode != 0:
            details = (completed.stderr or completed.stdout).strip()
            raise PublishError(
                f"Twine upload to {target_label} failed with exit code "
                f"{completed.returncode}: {details}"
            )
