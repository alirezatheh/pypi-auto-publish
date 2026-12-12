from pathlib import Path

from pypi_auto_publish.application.commands import PublishPackageCommand
from pypi_auto_publish.application.mediator import (
    Mediator,
    ensure_handlers_registered,
)
from pypi_auto_publish.application.queries import PlanPublishQuery
from pypi_auto_publish.di import DIContainer
from pypi_auto_publish.domain import PublishPlan, PublishResult


def plan_publish(
    *,
    source_dir: Path = Path("."),
    dist_dir: Path | None = None,
    package_name: str | None = None,
    run_check: bool = True,
    write_github_output: bool = False,
) -> PublishPlan:
    """Build distributions and compare version against PyPI and TestPyPI.

    Args:
        source_dir: Python project directory containing pyproject.toml.
        dist_dir: Optional directory for built distributions.
        package_name: Optional PyPI package name override.
        run_check: Whether to validate built artifacts with twine check.
        write_github_output: Whether to append values to GITHUB_OUTPUT.

    Returns:
        Computed ``PublishPlan``.
    """
    DIContainer.ensure_initialized()
    ensure_handlers_registered()
    plan: PublishPlan = Mediator.send(
        PlanPublishQuery(
            source_dir=source_dir,
            dist_dir=dist_dir,
            package_name=package_name,
            run_check=run_check,
            write_github_output=write_github_output,
        )
    )
    return plan


def publish_package(
    *,
    source_dir: Path = Path("."),
    dist_dir: Path = Path("dist"),
    package_name: str | None = None,
    pypi_token: str = "",
    test_pypi_token: str = "",
    dry_run: bool = False,
    run_check: bool = True,
    write_github_output: bool = False,
) -> PublishResult:
    """Build, validate, and publish new distributions to PyPI and TestPyPI.

    Args:
        source_dir: Python project directory containing pyproject.toml.
        dist_dir: Directory where built distributions are written.
        package_name: Optional PyPI package name override.
        pypi_token: PyPI API token (skipped when empty).
        test_pypi_token: TestPyPI API token (skipped when empty).
        dry_run: Build and compare versions without uploading.
        run_check: Whether to validate built artifacts with twine check.
        write_github_output: Whether to append values to GITHUB_OUTPUT.

    Returns:
        ``PublishResult`` detailing publish outcomes for each index.
    """
    DIContainer.ensure_initialized()
    ensure_handlers_registered()
    result: PublishResult = Mediator.send(
        PublishPackageCommand(
            source_dir=source_dir,
            dist_dir=dist_dir,
            package_name=package_name,
            pypi_token=pypi_token,
            test_pypi_token=test_pypi_token,
            dry_run=dry_run,
            run_check=run_check,
            write_github_output=write_github_output,
        )
    )
    return result
