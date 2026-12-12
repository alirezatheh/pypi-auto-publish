import subprocess
import zipfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from packaging.version import Version

from pypi_auto_publish.domain import PackageBuildError, PackageMetadataError
from pypi_auto_publish.infrastructure.services import PackageBuildService


def _create_wheel(path: Path, metadata: str | None) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        if metadata is not None:
            archive.writestr("demo_pkg-1.0.0.dist-info/METADATA", metadata)
        archive.writestr("demo_pkg/__init__.py", "__version__ = '1.0.0'\n")
    return path


def test_read_wheel_metadata_extracts_headers_and_validates_errors(
    tmp_path: Path,
) -> None:
    """Verify wheel metadata parsing and malformed wheel rejection."""
    service = PackageBuildService()

    good = _create_wheel(
        tmp_path / "good.whl",
        "Metadata-Version: 2.1\nName: Demo_Pkg\nVersion: 1.2.3\n",
    )
    assert service.read_wheel_metadata(good) == ("Demo_Pkg", "1.2.3")

    missing_meta = _create_wheel(tmp_path / "no_meta.whl", None)
    with pytest.raises(PackageMetadataError, match="missing .dist-info/METADATA"):
        service.read_wheel_metadata(missing_meta)

    incomplete = _create_wheel(
        tmp_path / "incomplete.whl",
        "Metadata-Version: 2.1\nName: Demo\n",
    )
    with pytest.raises(PackageMetadataError, match="missing Name or Version"):
        service.read_wheel_metadata(incomplete)

    corrupt = tmp_path / "corrupt.whl"
    corrupt.write_bytes(b"not a zip")
    with pytest.raises(PackageMetadataError, match="Invalid wheel archive"):
        service.read_wheel_metadata(corrupt)


def test_build_package_handles_missing_source_subprocess_and_check_branches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify build_package error handling, dist cleanup, and check toggle."""
    service = PackageBuildService()

    with pytest.raises(PackageBuildError, match="Source directory not found"):
        service.build_package(
            source_dir=tmp_path / "missing",
            dist_dir=tmp_path / "dist",
        )

    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "stale.txt").write_text("old", encoding="utf-8")

    def _run_os_error(*args: object, **kwargs: object) -> object:
        raise OSError("exec failed")

    monkeypatch.setattr(subprocess, "run", _run_os_error)
    with pytest.raises(PackageBuildError, match="Unable to run PEP 517 build"):
        service.build_package(source_dir=tmp_path, dist_dir=dist)

    fail_proc = MagicMock(returncode=1, stderr="build boom", stdout="")
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: fail_proc)
    with pytest.raises(PackageBuildError, match="build boom"):
        service.build_package(source_dir=tmp_path, dist_dir=dist)

    ok_proc = MagicMock(returncode=0, stderr="", stdout="ok")
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: ok_proc)
    with pytest.raises(PackageBuildError, match="No wheel"):
        service.build_package(source_dir=tmp_path, dist_dir=dist)

    def _run_and_emit_wheel(cmd: list[str], **kwargs: object) -> MagicMock:
        if "build" in cmd:
            out_dir = Path(cmd[cmd.index("--outdir") + 1])
            _create_wheel(
                out_dir / "demo-2.0.0-py3-none-any.whl",
                "Metadata-Version: 2.1\nName: Demo_Pkg\nVersion: 2.0.0\n",
            )
            (out_dir / "ignored_dir").mkdir()
        return ok_proc

    monkeypatch.setattr(subprocess, "run", _run_and_emit_wheel)
    built = service.build_package(
        source_dir=tmp_path,
        dist_dir=dist,
        run_check=False,
    )
    assert built.name == "demo-pkg"
    assert built.version == Version("2.0.0")

    built_checked = service.build_package(
        source_dir=tmp_path,
        dist_dir=dist,
        run_check=True,
    )
    assert built_checked.version == Version("2.0.0")
