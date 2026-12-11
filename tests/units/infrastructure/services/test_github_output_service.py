from pathlib import Path

import pytest

from pypi_auto_publish.infrastructure.services import GitHubOutputService


def test_output_service_writes_single_and_multiline_entries(
    tmp_path: Path,
) -> None:
    """Verify explicit output file writes single-line and multiline values."""
    out_file = tmp_path / "output.txt"
    service = GitHubOutputService(output_path=out_file)

    service.write_output("version", "2.0.0")
    service.write_output("details", "a\nb")

    content = out_file.read_text(encoding="utf-8")
    assert "version=2.0.0\n" in content
    assert "details<<PYPI_AUTO_PUBLISH_EOF\na\nb\n" in content


def test_output_service_uses_env_var_and_noops_when_unset(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify GITHUB_OUTPUT env resolution and no-op when unset."""
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    service = GitHubOutputService()
    service.write_output("version", "1.0.0")

    out_file = tmp_path / "env_output.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(out_file))
    service.write_output("published", "true")

    assert out_file.read_text(encoding="utf-8") == "published=true\n"
