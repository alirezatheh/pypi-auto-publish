from pathlib import Path
from unittest.mock import MagicMock

from packaging.version import Version

from pypi_auto_publish.application.commands import (
    PublishPackageCommand,
    PublishPackageCommandHandler,
)
from pypi_auto_publish.application.interfaces import (
    IOutputWriter,
    IPackageBuilder,
    IPackagePublisher,
    IPyPIIndexGateway,
)
from pypi_auto_publish.domain import BuiltPackage, VersionDomainService


def _make_handler(
    tmp_path: Path,
    local_version: str,
    pypi_version: Version | None,
    test_version: Version | None,
) -> tuple[PublishPackageCommandHandler, MagicMock, MagicMock]:
    artifact = tmp_path / f"pkg-{local_version}-py3-none-any.whl"
    builder = MagicMock(spec=IPackageBuilder)
    builder.build_package.return_value = BuiltPackage(
        name="demo-pkg",
        version=Version(local_version),
        dist_dir=tmp_path,
        artifacts=(artifact,),
    )
    index = MagicMock(spec=IPyPIIndexGateway)
    index.get_latest_version.side_effect = [pypi_version, test_version]
    publisher = MagicMock(spec=IPackagePublisher)
    output = MagicMock(spec=IOutputWriter)
    handler = PublishPackageCommandHandler(
        version_service=VersionDomainService(),
        package_builder=builder,
        index_gateway=index,
        package_publisher=publisher,
        output_writer=output,
    )
    return handler, publisher, output


def test_publish_command_uploads_to_both_indexes_when_ahead(
    tmp_path: Path,
) -> None:
    """Verify handler uploads to TestPyPI and PyPI and emits outputs."""
    handler, publisher, output = _make_handler(
        tmp_path, "2.0.0", Version("1.0.0"), Version("1.5.0")
    )

    result = handler.handle(
        PublishPackageCommand(
            source_dir=tmp_path,
            dist_dir=tmp_path / "dist",
            pypi_token="pypi-tok",
            test_pypi_token="test-tok",
            write_github_output=True,
        )
    )

    assert result.published_pypi is True
    assert result.published_test_pypi is True
    assert publisher.upload.call_count == 2
    output.write_output.assert_any_call("published", "true")
    output.write_output.assert_any_call("published-test", "true")


def test_publish_command_skips_uploads_on_dry_run_or_missing_tokens(
    tmp_path: Path,
) -> None:
    """Verify dry-run and missing tokens prevent uploads cleanly."""
    dry_handler, dry_publisher, dry_output = _make_handler(
        tmp_path, "2.0.0", None, None
    )
    dry_result = dry_handler.handle(
        PublishPackageCommand(
            source_dir=tmp_path,
            package_name="Custom_Pkg",
            pypi_token="pypi-tok",
            test_pypi_token="test-tok",
            dry_run=True,
            write_github_output=False,
        )
    )

    assert dry_result.package_name == "custom-pkg"
    assert dry_result.published_pypi is False
    assert dry_result.published_test_pypi is False
    dry_publisher.upload.assert_not_called()
    dry_output.write_output.assert_not_called()

    no_tok_handler, no_tok_publisher, _ = _make_handler(
        tmp_path, "2.0.0", Version("2.0.0"), None
    )
    no_tok_result = no_tok_handler.handle(PublishPackageCommand(source_dir=tmp_path))

    assert no_tok_result.published_pypi is False
    assert no_tok_result.published_test_pypi is False
    no_tok_publisher.upload.assert_not_called()
