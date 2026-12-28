# SPDX-FileCopyrightText: 2020 CERN.
# SPDX-License-Identifier: MIT

"""CLI tests."""

from pathlib import Path

from docker_services_cli.cli import _get_default_filepath, cli


def test_default_filepath_exists():
    """The bundled compose file is resolvable in editable installs (#17)."""
    filepath = _get_default_filepath()

    assert Path(filepath).is_file()
    assert Path(filepath).name == "docker-services.yml"

    ctx = cli.make_context("docker-services-cli", ["down"])
    assert ctx.params["filepath"] == filepath
