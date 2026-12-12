from pathlib import Path
from unittest.mock import MagicMock

from packaging.version import Version

from pypi_auto_publish.application.interfaces import (
    IOutputWriter,
    IPackageBuilder,
    IPyPIIndexGateway,
)
from pypi_auto_publish.application.queries import (
    PlanPublishQuery,
    PlanPublishQueryHandler,
)
from pypi_auto_publish.domain import BuiltPackage, VersionDomainService


def test_plan_publish_handler_builds_into_temp_dir_and_writes_outputs(
    tmp_path: Path,
) -> None:
    """Verify handler builds into temporary dir and emits GitHub outputs."""
    builder = MagicMock(spec=IPackageBuilder)
    builder.build_package.return_value = BuiltPackage(
        name="demo-pkg",
        version=Version("2.0.0"),
        dist_dir=tmp_path,
        artifacts=(tmp_path / "demo_pkg-2.0.0-py3-none-any.whl",),
    )
    index = MagicMock(spec=IPyPIIndexGateway)
    index.get_latest_version.side_effect = [Version("1.0.0"), None]
    output = MagicMock(spec=IOutputWriter)
    handler = PlanPublishQueryHandler(
        version_service=VersionDomainService(),
        package_builder=builder,
        index_gateway=index,
        output_writer=output,
    )

    plan = handler.handle(
        PlanPublishQuery(source_dir=tmp_path, write_github_output=True)
    )

    assert plan.package_name == "demo-pkg"
    assert plan.should_publish_pypi is True
    assert plan.should_publish_test_pypi is True
    output.write_output.assert_any_call("package-name", "demo-pkg")
    output.write_output.assert_any_call("version", "2.0.0")
    output.write_output.assert_any_call("should-publish", "true")
    output.write_output.assert_any_call("should-publish-test", "true")


def test_plan_publish_handler_uses_explicit_dist_dir_and_package_override(
    tmp_path: Path,
) -> None:
    """Verify explicit dist_dir and package_name override are respected."""
    dist_dir = tmp_path / "custom-dist"
    builder = MagicMock(spec=IPackageBuilder)
    builder.build_package.return_value = BuiltPackage(
        name="internal-name",
        version=Version("1.0.0"),
        dist_dir=dist_dir,
        artifacts=(),
    )
    index = MagicMock(spec=IPyPIIndexGateway)
    index.get_latest_version.side_effect = [Version("1.0.0"), Version("1.0.0")]
    output = MagicMock(spec=IOutputWriter)
    handler = PlanPublishQueryHandler(
        version_service=VersionDomainService(),
        package_builder=builder,
        index_gateway=index,
        output_writer=output,
    )

    plan = handler.handle(
        PlanPublishQuery(
            source_dir=tmp_path,
            dist_dir=dist_dir,
            package_name="Public_Name",
            write_github_output=False,
        )
    )

    assert plan.package_name == "public-name"
    assert plan.should_publish_pypi is False
    assert plan.should_publish_test_pypi is False
    output.write_output.assert_not_called()
