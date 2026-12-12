import shutil
import subprocess  # nosec B404
import sys
import zipfile
from email.parser import Parser
from pathlib import Path

from pypi_auto_publish.application.interfaces import IPackageBuilder
from pypi_auto_publish.domain import (
    BuiltPackage,
    PackageBuildError,
    PackageMetadataError,
    VersionDomainService,
)


class PackageBuildService(IPackageBuilder):
    """PEP 517 isolated builder, wheel metadata reader, and twine checker."""

    def __init__(
        self,
        version_service: VersionDomainService | None = None,
    ) -> None:
        self._version_service = version_service or VersionDomainService()

    def build_package(
        self,
        *,
        source_dir: Path,
        dist_dir: Path,
        run_check: bool = True,
    ) -> BuiltPackage:
        """Build distributions in isolation and inspect wheel metadata.

        Args:
            source_dir: Project root containing pyproject.toml or setup.py.
            dist_dir: Directory where artifacts are written (cleaned first).
            run_check: Validate built artifacts via ``twine check --strict``.

        Returns:
            ``BuiltPackage`` with normalized name, parsed version, and files.

        Raises:
            PackageBuildError: If source_dir is missing or build/check fails.
            PackageMetadataError: If wheel metadata is missing or invalid.
        """
        resolved_source = source_dir.resolve()
        if not resolved_source.is_dir():
            raise PackageBuildError(f"Source directory not found: {source_dir}")

        resolved_dist = dist_dir.resolve()
        if resolved_dist.exists():
            shutil.rmtree(resolved_dist)
        resolved_dist.mkdir(parents=True, exist_ok=True)

        self._run_command(
            [
                sys.executable,
                "-m",
                "build",
                "--outdir",
                str(resolved_dist),
                str(resolved_source),
            ],
            step="PEP 517 build",
        )

        artifacts = tuple(sorted(p for p in resolved_dist.iterdir() if p.is_file()))
        wheels = [p for p in artifacts if p.suffix == ".whl"]
        if not wheels:
            raise PackageBuildError(
                f"No wheel (.whl) artifact was produced in {resolved_dist}."
            )

        if run_check:
            self._run_command(
                [
                    sys.executable,
                    "-m",
                    "twine",
                    "check",
                    "--strict",
                    *[str(artifact) for artifact in artifacts],
                ],
                step="twine check --strict",
            )

        raw_name, raw_version = self.read_wheel_metadata(wheels[0])
        normalized_name = self._version_service.normalize_package_name(raw_name)
        version = self._version_service.parse_version(raw_version)
        return BuiltPackage(
            name=normalized_name,
            version=version,
            dist_dir=resolved_dist,
            artifacts=artifacts,
        )

    def read_wheel_metadata(self, wheel_path: Path) -> tuple[str, str]:
        """Extract raw Name and Version headers from a wheel's METADATA file.

        Args:
            wheel_path: Path to a built ``.whl`` archive.

        Returns:
            Tuple of ``(name, version)``.

        Raises:
            PackageMetadataError: If archive or METADATA headers are invalid.
        """
        try:
            with zipfile.ZipFile(wheel_path, "r") as archive:
                metadata_members = [
                    member
                    for member in archive.namelist()
                    if member.endswith(".dist-info/METADATA")
                ]
                if not metadata_members:
                    raise PackageMetadataError(
                        f"Wheel {wheel_path.name} is missing .dist-info/METADATA."
                    )
                raw_metadata = archive.read(metadata_members[0]).decode("utf-8")
        except zipfile.BadZipFile as exc:
            raise PackageMetadataError(
                f"Invalid wheel archive {wheel_path.name}: {exc}"
            ) from exc

        parsed = Parser().parsestr(raw_metadata)
        name = parsed.get("Name")
        version = parsed.get("Version")
        if not name or not version:
            raise PackageMetadataError(
                f"Wheel {wheel_path.name} METADATA is missing Name or Version."
            )
        return name.strip(), version.strip()

    def _run_command(self, command: list[str], *, step: str) -> None:
        try:
            completed = subprocess.run(  # nosec B603
                command,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as exc:
            raise PackageBuildError(f"Unable to run {step}: {exc}") from exc

        if completed.returncode != 0:
            details = (completed.stderr or completed.stdout).strip()
            raise PackageBuildError(
                f"{step} failed with exit code {completed.returncode}: {details}"
            )
