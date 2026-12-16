"""Exercise each startup boundary with the original Docker environment."""

from __future__ import annotations

import os
import subprocess  # nosec B404 - local wrapper tests
from pathlib import Path

import pytest

from tests.test_cont_init_config import BASH, ROOT, _run_cont_init

GITHUB = "CRW_SEARCH__GITHUB_ENGINES"
RESEARCH = "CRW_SEARCH__RESEARCH_ENGINES"
DEFAULTS = {
    GITHUB: "github",
    RESEARCH: "arxiv,crossref,google scholar,semantic scholar",
}
PORT = "CRW_SERVER__PORT"


def _bash(
    script: str, env: dict[str, str], shell: str = BASH
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # nosec B603 - only repository scripts, inputs passed as environment
        [shell, "-c", script],
        env={"PATH": os.defpath, **env},
        text=True,
        capture_output=True,
        check=False,
    )


def _service_env(env: dict[str, str]) -> dict[str, str]:
    # with-contenv reimports the Docker environment after cont-init, including
    # on service restarts. Capture what is passed through the final exec.
    run = (ROOT / "rootfs/etc/services.d/crw-server/run").read_text()
    command = "exec /command/s6-setuidgid appuser /usr/local/bin/crw-server"
    assert run.rstrip().endswith(command)  # nosec B101
    result = _bash(run.replace(command, "exec env"), env)
    assert result.returncode == 0, result.stderr  # nosec B101
    return dict(line.split("=", 1) for line in result.stdout.splitlines())


@pytest.mark.parametrize(
    "legacy",
    [
        {},
        DEFAULTS,
        {GITHUB: ""},
        {RESEARCH: ""},
        {GITHUB: "", RESEARCH: ""},
        {GITHUB: DEFAULTS[GITHUB]},
        {RESEARCH: DEFAULTS[RESEARCH]},
    ],
)
def test_known_engine_settings(tmp_path: Path, legacy: dict[str, str]) -> None:
    saved = {
        "CRW_AUTH__API_KEYS": "example-a,example-b",
        "CRW_SEARCH__SEARXNG_URL": "http://fixture:8888",
    }
    env = {**legacy, **saved}
    result = _run_cont_init(
        config_src=None, runtime_config=tmp_path / "run.toml", env=env
    )
    assert result.returncode == 0, result.stderr  # nosec B101
    received = _service_env(env)
    assert not DEFAULTS.keys() & received.keys()  # nosec B101
    assert saved.items() <= received.items()  # nosec B101


@pytest.mark.parametrize("field", [GITHUB, RESEARCH])
@pytest.mark.parametrize("suffix", [" ", ",private-setting", "\nprivate-setting"])
def test_custom_engines_stop_before_writing(
    tmp_path: Path, field: str, suffix: str
) -> None:
    runtime = tmp_path / "run.toml"
    runtime.write_text("retained")
    value = DEFAULTS[field] + suffix
    result = _run_cont_init(
        config_src=None, runtime_config=runtime, env={**DEFAULTS, field: value}
    )
    assert result.returncode != 0  # nosec B101
    assert "Unsupported saved search engine setting" in result.stderr  # nosec B101
    assert value not in result.stdout + result.stderr  # nosec B101
    assert runtime.read_text() == "retained"  # nosec B101


@pytest.mark.parametrize(
    "port",
    [
        "",
        "1",
        "3000",
        "3311",
        "65535",
        "0",
        "9222",
        "65536",
        "080",
        "12/path",
        "42@host",
        "12345678901234567890123456",
    ],
)
@pytest.mark.parametrize("shell", [BASH, "/bin/sh"])
def test_listener_and_health_agree(tmp_path: Path, port: str, shell: str) -> None:
    env = {PORT: port}
    result = _run_cont_init(
        config_src=None, runtime_config=tmp_path / "run.toml", env=env
    )
    # Execute the actual image health command with a local curl stand-in.
    command = (
        (ROOT / "Dockerfile")
        .read_text()
        .split("HEALTHCHECK --", 1)[1]
        .split("CMD ", 1)[1]
        .split("\n\n", 1)[0]
    )
    check = _bash('curl() { printf "%s\\n" "$@" >&2; }\n' + command, env, shell)
    if port in {"", "1", "3000", "3311", "65535"}:
        assert result.returncode == check.returncode == 0  # nosec B101
        effective = _service_env(env)[PORT]
        assert effective == (port or "3000")  # nosec B101
        url = f"http://127.0.0.1:{effective}/health"
        assert check.stderr.splitlines()[-1] == url  # nosec B101
    else:
        assert result.returncode != 0 and check.returncode != 0  # nosec B101
        assert not check.stderr  # nosec B101
