from __future__ import annotations

import json
import os
import time

import pytest

from tests.helpers import DockerRuntime, docker_available

IMAGE_TAG = os.environ.get("AIO_PYTEST_IMAGE", "fastcrw-aio:pytest")
pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def runtime() -> DockerRuntime:
    if not docker_available():
        pytest.skip("Docker is unavailable; integration tests require Docker/OrbStack.")

    runtime = DockerRuntime(IMAGE_TAG)
    runtime.build()
    return runtime


def test_crw_server_serves_health_and_lightpanda_cdp(runtime: DockerRuntime) -> None:
    with runtime.container() as container:
        container.wait_for_http(path="/health")

        deadline = time.monotonic() + 90
        while runtime.inspect_state(container.name, "State.Health.Status") != "healthy":
            if time.monotonic() >= deadline:
                pytest.fail("Docker did not report a healthy API and renderer")
            time.sleep(1)

        report = json.loads(container.exec("aio doctor --json").stdout)
        assert report["app"] == "fastcrw-aio"  # nosec B101
        passed = {c["name"] for c in report["checks"] if c["status"] == "pass"}
        assert {"api", "api-port", "renderer", "storage"} <= passed  # nosec B101

        # crw-server API responds on /health.
        health = container.exec("curl -fsS http://127.0.0.1:3000/health").stdout
        assert health  # nosec B101

        # LightPanda CDP is reachable on 9222 inside the container.
        cdp = container.exec("curl -fsS http://127.0.0.1:9222/json/version").stdout
        assert "Lightpanda" in cdp  # nosec B101
        # Check actual listeners in the network namespace, including IPv6.
        sockets = container.exec("cat /proc/net/tcp /proc/net/tcp6").stdout
        renderer = [
            fields[1]
            for row in sockets.splitlines()
            if (fields := row.split())
            and fields[3] == "0A"
            and fields[1].endswith(":2406")
        ]
        assert renderer == ["0100007F:2406"]  # nosec B101


def test_runtime_config_written_and_points_at_bundled_lightpanda(
    runtime: DockerRuntime,
) -> None:
    with runtime.container() as container:
        container.wait_for_http(path="/health")
        assert container.path_exists("/config/aio/crw-runtime.toml")  # nosec B101

        config = container.read_text("/config/aio/crw-runtime.toml")
        assert 'ws_url = "ws://127.0.0.1:9222/"' in config  # nosec B101
        assert "ws://lightpanda:9222/" not in config  # nosec B101


def test_recreate_keeps_both_appdata_paths(runtime: DockerRuntime) -> None:
    from tests.helpers import run_command

    with runtime.container() as container:
        container.wait_for_http()
        metadata = "stat -c '%i:%u:%g:%a:%Y' /config/aio/crw-runtime.toml"
        before = container.exec(metadata).stdout
        container.exec("echo keep-config > /config/test-marker")
        container.exec("echo keep-data > /data/test-marker")
        # Drop the writable layer but retain the two disposable test volumes.
        run_command(["docker", "stop", container.name])
        run_command(["docker", "rm", container.name])
        run_command(
            [
                "docker",
                "run",
                "-d",
                "--platform",
                "linux/amd64",
                "--name",
                container.name,
                "-p",
                f"127.0.0.1:{container.http_port}:3000",
                "-v",
                f"{container.config_volume}:/config",
                "-v",
                f"{container.data_volume}:/data",
                runtime.image_tag,
            ]
        )
        container.wait_for_http()
        assert container.exec(metadata).stdout == before  # nosec B101
        assert (
            container.read_text("/config/test-marker").strip() == "keep-config"
        )  # nosec B101
        assert (
            container.read_text("/data/test-marker").strip() == "keep-data"
        )  # nosec B101
        container.exec("echo after-recreation > /data/after")
        assert (
            container.read_text("/data/after").strip() == "after-recreation"
        )  # nosec B101


def test_saved_listener_matches_host_mapping_and_doctor(runtime: DockerRuntime) -> None:
    settings = {
        "CRW_SEARCH__GITHUB_ENGINES": "github",
        "CRW_SEARCH__RESEARCH_ENGINES": "arxiv,crossref,google scholar,semantic scholar",
        "CRW_SERVER__PORT": "3311",
    }
    with runtime.container(env_overrides=settings, internal_port=3311) as container:
        container.wait_for_http()
        report = json.loads(container.exec("aio doctor --json").stdout)
        checks = {row["name"]: row["status"] for row in report["checks"]}
        assert checks["api-port"] == "pass"  # nosec B101
        assert checks["api"] == "pass"  # nosec B101
        container.restart()
        container.wait_for_http()
        assert container.exec("aio doctor --json").returncode == 0  # nosec B101
