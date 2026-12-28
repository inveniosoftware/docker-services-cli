# SPDX-FileCopyrightText: 2020 CERN.
# SPDX-License-Identifier: MIT

"""Module tests."""

import os

import pytest

from docker_services_cli.config import SERVICES, SERVICES_ALL_DEFAULT_VERSIONS
from docker_services_cli.env import (
    _is_version,
    _load_or_set_env,
    _version_from_service_string,
    override_default_env,
    set_env,
)


def test_is_version():
    assert _is_version("10")
    assert _is_version("10.1")
    assert _is_version("10.1.2")
    assert _is_version("10.1.2a3")
    assert not _is_version("SERVICE_10_LATEST")


def test_load_or_set_env_default():
    """Tests the loading of a given default value."""
    _load_or_set_env("TEST_VERSION_DEFAULT", "1.0.0")

    assert os.environ.get("TEST_VERSION_DEFAULT") == "1.0.0"

    del os.environ["TEST_VERSION_DEFAULT"]


def test_load_or_set_env_from_value():
    """Tests the loading of a set value."""
    os.environ["TEST_VERSION_DEFAULT"] = "2.0.0"
    _load_or_set_env("TEST_VERSION_DEFAULT", "1.0.0")

    assert os.environ.get("TEST_VERSION_DEFAULT") == "2.0.0"

    del os.environ["TEST_VERSION_DEFAULT"]


def test_load_or_set_env_from_string():
    """Tests the loading of a service default value from string."""
    os.environ["TEST_SERVICE_VERSION_DEFAULT"] = "1.0.0"
    os.environ["TEST_VERSION_DEFAULT"] = "TEST_SERVICE_VERSION_DEFAULT"
    _load_or_set_env("TEST_VERSION_DEFAULT", "2.0.0")

    assert os.environ.get("TEST_VERSION_DEFAULT") == "1.0.0"

    del os.environ["TEST_SERVICE_VERSION_DEFAULT"]
    del os.environ["TEST_VERSION_DEFAULT"]


def test_setversion_not_set():
    """Tests the loading when it results in a system exit."""
    os.environ["TEST_VERSION_DEFAULT"] = "TEST_NOT_EXISTING"

    with pytest.raises(SystemExit) as ex:
        _load_or_set_env("TEST_VERSION_DEFAULT", "2.0.0")

    assert ex.value.code == 1

    del os.environ["TEST_VERSION_DEFAULT"]


@pytest.mark.parametrize(
    "service_and_version_string,envvar,expected_value",
    [
        # case in which no version is passed, default value should be used
        (
            "elasticsearch",
            "ELASTICSEARCH_VERSION",
            SERVICES["elasticsearch"]["DEFAULT_VERSIONS"][
                SERVICES["elasticsearch"]["ELASTICSEARCH_VERSION"]
            ],
        ),
        # case in which a wrong version is passed, fails
        pytest.param(
            "postgresql-1",
            "POSTGRESQL_VERSION",
            SERVICES["postgresql"]["DEFAULT_VERSIONS"][
                SERVICES["postgresql"]["POSTGRESQL_VERSION"]
            ],
            marks=pytest.mark.xfail,
        ),
        # case in which a correct non default version is passed
        (
            "mysql8",
            "MYSQL_VERSION",
            SERVICES["mysql"]["DEFAULT_VERSIONS"]["MYSQL_8_LATEST"],
        ),
    ],
)
def test_override_default_service_versions(
    service_and_version_string, envvar, expected_value
):
    """Test overriding default versions with service+version strings."""
    set_env()  # set default environment
    override_default_env([service_and_version_string])
    assert os.getenv(envvar) == expected_value


@pytest.mark.parametrize(
    "service_string,expected",
    [
        ("elasticsearch7", "ELASTICSEARCH_7_LATEST"),
        ("mysql8", "MYSQL_8_LATEST"),
        ("postgresql18", "POSTGRESQL_18_LATEST"),
        # no version suffix, or an unknown major version
        ("elasticsearch", None),
        ("postgresql99", None),
        ("notaservice7", None),
    ],
)
def test_version_from_service_string(service_string, expected):
    """Service+version strings resolve through the shared lookup."""
    assert _version_from_service_string(service_string) == (
        SERVICES_ALL_DEFAULT_VERSIONS.get(expected) if expected else None
    )


def test_load_or_set_env_from_service_string(monkeypatch):
    """A service+version string exported as *_VERSION is accepted (#22)."""
    monkeypatch.delenv("elasticsearch7", raising=False)
    monkeypatch.setenv("ELASTICSEARCH_VERSION", "elasticsearch7")

    _load_or_set_env("ELASTICSEARCH_VERSION", "ELASTICSEARCH_7_LATEST")

    assert os.environ["ELASTICSEARCH_VERSION"] == SERVICES_ALL_DEFAULT_VERSIONS[
        "ELASTICSEARCH_7_LATEST"
    ]


def test_env_and_cli_paths_agree(monkeypatch):
    """Environment and --search configurations resolve to the same version."""
    monkeypatch.delenv("elasticsearch7", raising=False)
    monkeypatch.setenv("ELASTICSEARCH_VERSION", "elasticsearch7")
    _load_or_set_env("ELASTICSEARCH_VERSION", "ELASTICSEARCH_7_LATEST")
    from_env = os.environ["ELASTICSEARCH_VERSION"]

    monkeypatch.delenv("ELASTICSEARCH_VERSION")
    override_default_env(["elasticsearch7"])

    assert os.environ["ELASTICSEARCH_VERSION"] == from_env


def test_load_or_set_env_unknown_service_string():
    """An unknown service+version string still fails."""
    os.environ["TEST_VERSION_DEFAULT"] = "postgresql99"

    with pytest.raises(SystemExit) as ex:
        _load_or_set_env("TEST_VERSION_DEFAULT", "2.0.0")

    assert ex.value.code == 1

    del os.environ["TEST_VERSION_DEFAULT"]
