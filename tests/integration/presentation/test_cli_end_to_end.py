import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from pypi_auto_publish.application.interfaces import IPackagePublisher
from pypi_auto_publish.di import override_dependencies
from pypi_auto_publish.presentation.cli import app

RUNNER = CliRunner()


def _create_in_tree_pep517_project(project_dir: Path, version: str) -> None:
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "pyproject.toml").write_text(
        "[build-system]\n"
        "requires = []\n"
        'build-backend = "mini_backend"\n'
        'backend-path = ["."]\n',
        encoding="utf-8",
    )
    (project_dir / "mini_backend.py").write_text(
        "from pathlib import Path\n"
        "import tarfile\n"
        "import zipfile\n\n"
        f'VERSION = "{version}"\n'
        'NAME = "sample_demo_pkg"\n\n'
        "def build_wheel(wheel_directory, config_settings=None, "
        "metadata_directory=None):\n"
        '    filename = f"{NAME}-{VERSION}-py3-none-any.whl"\n'
        "    whl = Path(wheel_directory) / filename\n"
        '    dist_info = f"{NAME}-{VERSION}.dist-info"\n'
        '    with zipfile.ZipFile(whl, "w") as zf:\n'
        '        zf.writestr(f"{NAME}/__init__.py", '
        "f'__version__ = \"{VERSION}\"\\n')\n"
        '        zf.writestr(f"{dist_info}/METADATA", (\n'
        '            "Metadata-Version: 2.1\\n"\n'
        '            f"Name: {NAME}\\n"\n'
        '            f"Version: {VERSION}\\n"\n'
        '            "Summary: Sample package\\n"\n'
        '            "Description-Content-Type: text/markdown\\n\\n"\n'
        '            "# Sample\\n"\n'
        "        ))\n"
        '        zf.writestr(f"{dist_info}/WHEEL", (\n'
        '            "Wheel-Version: 1.0\\n"\n'
        '            "Generator: mini\\n"\n'
        '            "Root-Is-Purelib: true\\n"\n'
        '            "Tag: py3-none-any\\n"\n'
        "        ))\n"
        '        zf.writestr(f"{dist_info}/RECORD", "")\n'
        "    return filename\n\n"
        "def build_sdist(sdist_directory, config_settings=None):\n"
        '    filename = f"{NAME}-{VERSION}.tar.gz"\n'
        "    tar_path = Path(sdist_directory) / filename\n"
        '    pkg_info = Path(sdist_directory) / "PKG-INFO"\n'
        "    pkg_info.write_text(\n"
        '        "Metadata-Version: 2.1\\n"\n'
        '        f"Name: {NAME}\\n"\n'
        '        f"Version: {VERSION}\\n"\n'
        '        "Summary: Sample package\\n"\n'
        '        "Description-Content-Type: text/markdown\\n\\n"\n'
        '        "# Sample\\n",\n'
        '        encoding="utf-8",\n'
        "    )\n"
        '    with tarfile.open(tar_path, "w:gz") as tf:\n'
        '        tf.add("pyproject.toml", arcname=f"{NAME}-{VERSION}/pyproject.toml")\n'
        '        tf.add("mini_backend.py",'
        ' arcname=f"{NAME}-{VERSION}/mini_backend.py")\n'
        '        tf.add(pkg_info, arcname=f"{NAME}-{VERSION}/PKG-INFO")\n'
        "    pkg_info.unlink()\n"
        "    return filename\n",
        encoding="utf-8",
    )


def _start_pypi_server(
    responses: dict[str, tuple[int, dict[str, object]]],
) -> tuple[HTTPServer, str]:
    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            status, payload = responses.get(self.path, (404, {"message": "NA"}))
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            return

    server = HTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{port}"


def test_end_to_end_pep517_build_twine_check_and_pypi_comparison(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify real PEP 517 build, wheel metadata, twine check, and HTTP API."""
    project_dir = tmp_path / "sample-project"
    dist_dir = tmp_path / "dist"
    output_file = tmp_path / "github_output.txt"
    _create_in_tree_pep517_project(project_dir, version="2.0.0")

    pypi_server, pypi_url = _start_pypi_server(
        {
            "/pypi/sample-demo-pkg/json": (
                200,
                {"releases": {"1.5.0": [{"yanked": False}]}},
            )
        }
    )
    test_server, test_url = _start_pypi_server({})
    publisher = MagicMock(spec=IPackagePublisher)
    try:
        monkeypatch.setenv("PYPI_API_URL", pypi_url)
        monkeypatch.setenv("TEST_PYPI_API_URL", test_url)
        monkeypatch.setenv("GITHUB_OUTPUT", str(output_file))

        with override_dependencies({IPackagePublisher: publisher}):
            res = RUNNER.invoke(
                app,
                [
                    "publish",
                    "--source-dir",
                    str(project_dir),
                    "--dist-dir",
                    str(dist_dir),
                    "--pypi-token",
                    "example-pypi-token",
                    "--test-pypi-token",
                    "example-test-token",
                    "--github-output",
                ],
            )

        assert res.exit_code == 0, res.output
        assert "sample-demo-pkg==2.0.0" in res.output
        assert "published-pypi=true" in res.output
        assert "published-test=true" in res.output
        assert publisher.upload.call_count == 2
        built_files = sorted(p.name for p in dist_dir.iterdir())
        assert "sample_demo_pkg-2.0.0-py3-none-any.whl" in built_files

        out_text = output_file.read_text(encoding="utf-8")
        assert "package-name=sample-demo-pkg\n" in out_text
        assert "version=2.0.0\n" in out_text
        assert "should-publish=true\n" in out_text
        assert "should-publish-test=true\n" in out_text
        assert "published=true\n" in out_text
        assert "published-test=true\n" in out_text
    finally:
        pypi_server.shutdown()
        pypi_server.server_close()
        test_server.shutdown()
        test_server.server_close()
