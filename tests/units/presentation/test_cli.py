from pathlib import Path
from unittest.mock import MagicMock

import pytest
from packaging.version import Version
from typer.testing import CliRunner

from pypi_auto_publish.application.interfaces import (
    IOutputWriter,
    IPackageBuilder,
    IPackagePublisher,
    IPyPIIndexGateway,
)
from pypi_auto_publish.di import override_dependencies
from pypi_auto_publish.domain import BuiltPackage, PackageBuildError
from pypi_auto_publish.presentation.cli import app, main
from pypi_auto_publish.presentation.facade import plan_publish, publish_package

RUNNER = CliRunner()


def test_facade_and_cli_plan_and_publish(tmp_path: Path) -> None:
    """Verify facade functions and CLI plan/publish commands."""
    artifact = tmp_path / "demo-2.0.0-py3-none-any.whl"
    builder = MagicMock(spec=IPackageBuilder)
    builder.build_package.return_value = BuiltPackage(
        name="demo-pkg",
        version=Version("2.0.0"),
        dist_dir=tmp_path,
        artifacts=(artifact,),
    )
    index = MagicMock(spec=IPyPIIndexGateway)
    index.get_latest_version.return_value = Version("1.0.0")
    publisher = MagicMock(spec=IPackagePublisher)
    output = MagicMock(spec=IOutputWriter)
    overrides = {
        IPackageBuilder: builder,
        IPyPIIndexGateway: index,
        IPackagePublisher: publisher,
        IOutputWriter: output,
    }

    with override_dependencies(overrides):
        plan = plan_publish(source_dir=tmp_path)
        result = publish_package(
            source_dir=tmp_path,
            pypi_token="tok",
            dry_run=True,
        )
        plan_cli = RUNNER.invoke(app, ["plan", "--source-dir", str(tmp_path)])
        pub_cli = RUNNER.invoke(
            app,
            [
                "publish",
                "--source-dir",
                str(tmp_path),
                "--pypi-token",
                "tok",
            ],
        )

    assert plan.should_publish_pypi is True
    assert result.dry_run is True
    assert plan_cli.exit_code == 0
    assert "package-name=demo-pkg" in plan_cli.output
    assert "should-publish=true" in plan_cli.output
    assert pub_cli.exit_code == 0
    assert "published-pypi=true" in pub_cli.output


def test_cli_exits_nonzero_on_domain_errors(tmp_path: Path) -> None:
    """Verify CLI exits with code 1 when domain errors occur."""
    builder = MagicMock(spec=IPackageBuilder)
    builder.build_package.side_effect = PackageBuildError("broken build")

    with override_dependencies({IPackageBuilder: builder}):
        plan_res = RUNNER.invoke(app, ["plan", "--source-dir", str(tmp_path)])
        pub_res = RUNNER.invoke(app, ["publish", "--source-dir", str(tmp_path)])

    assert plan_res.exit_code == 1
    assert "Error: broken build" in plan_res.output
    assert pub_res.exit_code == 1
    assert "Error: broken build" in pub_res.output


def test_cli_main_invokes_typer_app(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify main entrypoint delegates to the Typer app."""
    called = False

    def _fake_app() -> None:
        nonlocal called
        called = True

    monkeypatch.setattr("pypi_auto_publish.presentation.cli.app", _fake_app)
    main()

    assert called is True
