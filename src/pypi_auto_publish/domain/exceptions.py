class PyPIAutoPublishError(Exception):
    """Base exception for all pypi-auto-publish domain errors."""


class PackageBuildError(PyPIAutoPublishError):
    """Raised when building or validating distributions fails."""


class PackageMetadataError(PyPIAutoPublishError):
    """Raised when wheel metadata or version strings are missing or invalid."""


class PyPIIndexError(PyPIAutoPublishError):
    """Raised when querying the PyPI or TestPyPI JSON API fails."""


class PublishError(PyPIAutoPublishError):
    """Raised when uploading distributions to PyPI or TestPyPI fails."""
