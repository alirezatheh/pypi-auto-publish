from pathlib import Path
from typing import Annotated

import typer

from pypi_auto_publish.domain import PyPIAutoPublishError
from pypi_auto_publish.presentation.facade import plan_publish, publish_package

app = typer.Typer(
    name="pypi-auto-publish",
    help="Build PEP 517 packages and auto-publish newer versions to PyPI.",
    no_args_is_help=True,
)


@app.command("plan")
def plan_command(
    source_dir: Annotated[
        Path,
        typer.Option("--source-dir", help="Project root directory."),
    ] = Path("."),
    dist_dir: Annotated[
        Path | None,
        typer.Option("--dist-dir", help="Optional output dist directory."),
    ] = None,
    package_name: Annotated[
        str | None,
        typer.Option(
            "--package-name",
            help="Optional PyPI package name override.",
        ),
    ] = None,
    skip_check: Annotated[
        bool,
        typer.Option("--skip-check", help="Skip twine check --strict."),
    ] = False,
    github_output: Annotated[
        bool,
        typer.Option("--github-output", help="Write outputs to GITHUB_OUTPUT."),
    ] = False,
) -> None:
    """Build distributions and compare against PyPI and TestPyPI."""
    try:
        plan = plan_publish(
            source_dir=source_dir,
            dist_dir=dist_dir,
            package_name=package_name,
            run_check=not skip_check,
            write_github_output=github_output,
        )
    except PyPIAutoPublishError as exc:
        typer.secho(f"Error: {exc}", err=True, fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc

    typer.echo(f"package-name={plan.package_name}")
    typer.echo(f"version={plan.local_version}")
    typer.echo(f"should-publish={'true' if plan.should_publish_pypi else 'false'}")
    typer.echo(
        f"should-publish-test={'true' if plan.should_publish_test_pypi else 'false'}"
    )


@app.command("publish")
def publish_command(
    source_dir: Annotated[
        Path,
        typer.Option("--source-dir", help="Project root directory."),
    ] = Path("."),
    dist_dir: Annotated[
        Path,
        typer.Option("--dist-dir", help="Directory for built distributions."),
    ] = Path("dist"),
    package_name: Annotated[
        str | None,
        typer.Option(
            "--package-name",
            help="Optional PyPI package name override.",
        ),
    ] = None,
    pypi_token: Annotated[
        str | None,
        typer.Option(
            "--pypi-token",
            envvar="PYPI_API_TOKEN",
            help="PyPI API token.",
        ),
    ] = None,
    test_pypi_token: Annotated[
        str | None,
        typer.Option(
            "--test-pypi-token",
            envvar="TEST_PYPI_API_TOKEN",
            help="TestPyPI API token.",
        ),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option(
            "--dry-run",
            help="Build and validate without uploading distributions.",
        ),
    ] = False,
    skip_check: Annotated[
        bool,
        typer.Option("--skip-check", help="Skip twine check --strict."),
    ] = False,
    github_output: Annotated[
        bool,
        typer.Option("--github-output", help="Write outputs to GITHUB_OUTPUT."),
    ] = False,
) -> None:
    """Build distributions and publish to TestPyPI and PyPI when newer."""
    try:
        result = publish_package(
            source_dir=source_dir,
            dist_dir=dist_dir,
            package_name=package_name,
            pypi_token=pypi_token or "",
            test_pypi_token=test_pypi_token or "",
            dry_run=dry_run,
            run_check=not skip_check,
            write_github_output=github_output,
        )
    except PyPIAutoPublishError as exc:
        typer.secho(f"Error: {exc}", err=True, fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc

    typer.echo(
        f"{result.package_name}=={result.version} "
        f"(published-pypi={'true' if result.published_pypi else 'false'}, "
        f"published-test={'true' if result.published_test_pypi else 'false'})"
    )


def main() -> None:
    """Entry point for the pypi-auto-publish CLI."""
    app()
