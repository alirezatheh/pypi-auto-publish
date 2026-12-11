from dataclasses import dataclass
from pathlib import Path

import inject

from pypi_auto_publish.application.interfaces import (
    IOutputWriter,
    IPackageBuilder,
    IPackagePublisher,
    IPyPIIndexGateway,
)
from pypi_auto_publish.application.mediator import Command, CommandHandler
from pypi_auto_publish.domain import PublishResult, VersionDomainService


@dataclass(frozen=True)
class PublishPackageCommand(Command[PublishResult]):
    """Command to build and conditionally publish distributions to PyPI."""

    source_dir: Path = Path(".")
    dist_dir: Path = Path("dist")
    package_name: str | None = None
    pypi_token: str = ""
    test_pypi_token: str = ""
    dry_run: bool = False
    run_check: bool = True
    write_github_output: bool = False


class PublishPackageCommandHandler(
    CommandHandler[PublishPackageCommand, PublishResult]
):
    """Build distributions, compare versions, and publish to indexes."""

    @inject.autoparams()
    def __init__(
        self,
        version_service: VersionDomainService,
        package_builder: IPackageBuilder,
        index_gateway: IPyPIIndexGateway,
        package_publisher: IPackagePublisher,
        output_writer: IOutputWriter,
    ) -> None:
        self._version_service = version_service
        self._package_builder = package_builder
        self._index_gateway = index_gateway
        self._package_publisher = package_publisher
        self._output_writer = output_writer

    def handle(self, command: PublishPackageCommand) -> PublishResult:
        """Build, validate, compare versions, and upload new distributions.

        Args:
            command: Build and publish parameters.

        Returns:
            ``PublishResult`` detailing publish actions for each index.
        """
        built = self._package_builder.build_package(
            source_dir=command.source_dir,
            dist_dir=command.dist_dir,
            run_check=command.run_check,
        )
        raw_name = (
            command.package_name.strip()
            if command.package_name and command.package_name.strip()
            else built.name
        )
        normalized = self._version_service.normalize_package_name(raw_name)
        pypi_version = self._index_gateway.get_latest_version(
            normalized,
            test_pypi=False,
        )
        test_pypi_version = self._index_gateway.get_latest_version(
            normalized,
            test_pypi=True,
        )
        plan = self._version_service.build_plan(
            package_name=normalized,
            local_version=built.version,
            pypi_version=pypi_version,
            test_pypi_version=test_pypi_version,
        )

        published_test = False
        published_pypi = False
        if not command.dry_run:
            if plan.should_publish_test_pypi and command.test_pypi_token.strip():
                self._package_publisher.upload(
                    artifacts=built.artifacts,
                    token=command.test_pypi_token.strip(),
                    test_pypi=True,
                )
                published_test = True

            if plan.should_publish_pypi and command.pypi_token.strip():
                self._package_publisher.upload(
                    artifacts=built.artifacts,
                    token=command.pypi_token.strip(),
                    test_pypi=False,
                )
                published_pypi = True

        if command.write_github_output:
            self._output_writer.write_output("package-name", plan.package_name)
            self._output_writer.write_output("version", str(plan.local_version))
            self._output_writer.write_output(
                "should-publish",
                "true" if plan.should_publish_pypi else "false",
            )
            self._output_writer.write_output(
                "should-publish-test",
                "true" if plan.should_publish_test_pypi else "false",
            )
            self._output_writer.write_output(
                "published",
                "true" if published_pypi else "false",
            )
            self._output_writer.write_output(
                "published-test",
                "true" if published_test else "false",
            )

        return PublishResult(
            package_name=plan.package_name,
            version=plan.local_version,
            published_pypi=published_pypi,
            published_test_pypi=published_test,
            should_publish_pypi=plan.should_publish_pypi,
            should_publish_test_pypi=plan.should_publish_test_pypi,
            artifacts=built.artifacts,
            dry_run=command.dry_run,
        )
