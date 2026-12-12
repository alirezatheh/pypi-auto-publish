import tempfile
from dataclasses import dataclass
from pathlib import Path

import inject

from pypi_auto_publish.application.interfaces import (
    IOutputWriter,
    IPackageBuilder,
    IPyPIIndexGateway,
)
from pypi_auto_publish.application.mediator import Mediator, QueryHandler
from pypi_auto_publish.domain import PublishPlan, VersionDomainService


@dataclass(frozen=True)
class PlanPublishQuery:
    """Query comparing a locally built distribution against PyPI indexes."""

    source_dir: Path = Path(".")
    dist_dir: Path | None = None
    package_name: str | None = None
    run_check: bool = True
    write_github_output: bool = False


@Mediator.register
class PlanPublishQueryHandler(QueryHandler[PlanPublishQuery, PublishPlan]):
    """Build package metadata and compute the PyPI publish plan."""

    @inject.autoparams()
    def __init__(
        self,
        version_service: VersionDomainService,
        package_builder: IPackageBuilder,
        index_gateway: IPyPIIndexGateway,
        output_writer: IOutputWriter,
    ) -> None:
        self._version_service = version_service
        self._package_builder = package_builder
        self._index_gateway = index_gateway
        self._output_writer = output_writer

    def handle(self, query: PlanPublishQuery) -> PublishPlan:
        """Build distributions and compare versions against PyPI and TestPyPI.

        Args:
            query: Publish planning parameters.

        Returns:
            Computed ``PublishPlan``.
        """
        if query.dist_dir is not None:
            built = self._package_builder.build_package(
                source_dir=query.source_dir,
                dist_dir=query.dist_dir,
                run_check=query.run_check,
            )
        else:
            with tempfile.TemporaryDirectory(
                prefix="pypi-auto-publish-plan-"
            ) as tmp_dir:
                built = self._package_builder.build_package(
                    source_dir=query.source_dir,
                    dist_dir=Path(tmp_dir),
                    run_check=query.run_check,
                )

        raw_name = (
            query.package_name.strip()
            if query.package_name and query.package_name.strip()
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
        if query.write_github_output:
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
        return plan
