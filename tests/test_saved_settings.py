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
    result = _bash(run.replace("cd /app", "cd /").replace(command, "exec env"), env)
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
        assert "--fail-early" in check.stderr.splitlines()  # nosec B101
        assert check.stderr.splitlines()[-2:] == [
            "http://127.0.0.1:9222/json/version",
            url,
        ]  # nosec B101
    else:
        assert result.returncode != 0 and check.returncode != 0  # nosec B101
        assert not check.stderr  # nosec B101


def test_renderer_does_not_inherit_api_or_provider_keys() -> None:
    keys = {
        "CRW_AUTH__API_KEYS": "example-one,example-two",
        "CRW_SEARCH__OPENALEX_API_KEY": "example-openalex",
        "CRW_SEARCH__S2_API_KEY": "example-s2",
    }
    run = (ROOT / "rootfs/etc/services.d/lightpanda/run").read_text()
    command = "exec /command/s6-setuidgid appuser /usr/local/bin/lightpanda"
    assert command in run  # nosec B101
    result = _bash(run.replace(command, "exec env #"), keys)
    assert result.returncode == 0  # nosec B101
    renderer = dict(line.split("=", 1) for line in result.stdout.splitlines())
    assert renderer["USER"] == "appuser"  # nosec B101
    assert renderer["LIGHTPANDA_DISABLE_TELEMETRY"] == "true"  # nosec B101
    assert not keys.keys() & renderer.keys()  # nosec B101
    assert keys.items() <= _service_env(keys).items()  # nosec B101


def test_blank_fields_leave_native_config_intact() -> None:
    keys = [
        "CRW_AUTH__API_KEYS",
        "CRW_RENDERER__MODE",
        "CRW_SEARCH__SEARXNG_URL",
        "CRW_SEARCH__OPENALEX_API_KEY",
        "CRW_SEARCH__OPENALEX_MAILTO",
        "CRW_SEARCH__S2_API_KEY",
    ]
    path = "/config/explicit.toml"
    received = _service_env({"CRW_CONFIG": path, **dict.fromkeys(keys, "")})
    assert received["CRW_CONFIG"] == path  # nosec B101
    assert not set(keys) & received.keys()  # nosec B101
    saved = dict.fromkeys(keys, "saved-value")
    assert saved.items() <= _service_env(saved).items()  # nosec B101


def test_unavailable_renderer_stops_before_touching_storage(tmp_path: Path) -> None:
    path = tmp_path / "crw-runtime.toml"
    result = _run_cont_init(
        config_src=None, runtime_config=path, env={"CRW_RENDERER__MODE": "camoufox"}
    )
    assert result.returncode != 0  # nosec B101
    assert not path.exists()  # nosec B101


@pytest.mark.parametrize(
    "empty",
    [" ", "   , ,", "\t,\n", "[]", " [  ] ", "\u00a0", "\u2007,\u202f", "\u00a0[]"],
)
def test_empty_key_list_cannot_hide_custom_keys(tmp_path: Path, empty: str) -> None:
    out = tmp_path / "run.toml"
    auth = tmp_path / "custom.toml"
    contents = '[auth]\napi_keys = ["synthetic-marker"]\n'
    auth.write_text(contents)
    env = {"CRW_CONFIG": str(auth), "CRW_AUTH__API_KEYS": empty}
    result = _run_cont_init(config_src=None, runtime_config=out, env=env)
    assert result.returncode != 0  # nosec B101
    assert "CRW_AUTH__API_KEYS" in result.stderr  # nosec B101
    assert "synthetic-marker" not in result.stderr + result.stdout  # nosec B101
    assert auth.read_text() == contents and not out.exists()  # nosec B101


@pytest.mark.parametrize("value", ["", "a,b", " a , b ", '["a", "b"]'])
def test_valid_saved_keys_remain_native(tmp_path: Path, value: str) -> None:
    env = {"CRW_AUTH__API_KEYS": value}
    result = _run_cont_init(
        config_src=None, runtime_config=tmp_path / "run.toml", env=env
    )
    assert result.returncode == 0, result.stderr  # nosec B101
    assert _service_env(env).get("CRW_AUTH__API_KEYS") == (value or None)  # nosec B101


@pytest.mark.parametrize("mode", [None, "", "0", "1", "true", "01", "1 "])
def test_private_renderer_policy(mode: str | None) -> None:
    run = (ROOT / "rootfs/etc/services.d/lightpanda/run").read_text()
    command = "exec /command/s6-setuidgid appuser /usr/local/bin/lightpanda"
    assert command in run  # nosec B101
    env = {} if mode is None else {"CRW_ALLOW_LOOPBACK_FOR_TESTS": mode}
    result = _bash(run.replace(command, "printf '%s\\n'"), env)
    assert result.returncode == 0, result.stderr  # nosec B101
    args = result.stdout.splitlines()
    assert args[:5] == ["serve", "--host", "127.0.0.1", "--port", "9222"]  # nosec B101
    if mode == "1":
        assert not args[5:]  # nosec B101
        return
    assert args[5] == "--block-private-networks"  # nosec B101
    assert args[6::2] == ["--block-cidrs"] * 21  # nosec B101
    ranges = set(args[7::2])
    assert len(ranges) == 21  # nosec B101
    extra = {"100.64.0.0/10", "198.18.0.0/15", "::/96", "2002::/16"}
    assert extra <= ranges  # nosec B101
