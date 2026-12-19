from __future__ import annotations

import os
import shutil
import subprocess  # nosec B404 - tests shell out to the bundled cont-init script
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONT_INIT = ROOT / "rootfs/etc/cont-init.d/01-crw-config.sh"
BASH = shutil.which("bash")
if BASH is None:
    raise RuntimeError("bash is required for cont-init tests")


def _run_cont_init(
    *,
    config_src: Path | None,
    runtime_config: Path,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    cmd_env = {"PATH": os.defpath}
    cmd_env["AIO_CRW_RUNTIME_CONFIG"] = str(runtime_config)
    cmd_env["AIO_CRW_CONFIG_SRC"] = str(config_src or ROOT / "config.docker.toml")
    if env:
        cmd_env.update(env)
    return subprocess.run(  # nosec B603 - trusted local script
        # The host has no appuser. Substitute permission checks and adapt
        # GNU no-target-directory to BSD mv on macOS for the fixture.
        [
            BASH,
            "-c",
            'chown() { return "${TEST_CHOWN_EXIT:-0}"; }; '
            'mock_access() { return "${TEST_ACCESS_EXIT:-0}"; }; '
            'mock_grep() { mock_access && grep "$@"; }; '
            "if [[ $OSTYPE == darwin* ]]; then "
            'mv() { [[ $1 == -nT && ! -d $4 ]] || return 1; shift; command mv -n "$@"; }; '
            "fi;\n"
            + CONT_INIT.read_text()
            .replace("/command/s6-setuidgid appuser /usr/bin/test", "mock_access")
            .replace("/command/s6-setuidgid appuser /usr/bin/grep", "mock_grep"),
        ],
        env=cmd_env,
        check=False,
        text=True,
        capture_output=True,
    )


def test_cont_init_rewrites_lightpanda_endpoint_to_localhost() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "config.docker.toml"
        src.write_text(
            '[renderer.lightpanda]\nws_url = "ws://lightpanda:9222/"\n'
            '[search]\nsearxng_url = "http://searxng:8080"\n'
        )
        out = Path(tmp) / "crw-runtime.toml"

        result = _run_cont_init(config_src=src, runtime_config=out)
        assert result.returncode == 0, result.stderr  # nosec B101
        text = out.read_text()
        assert 'ws_url = "ws://127.0.0.1:9222/"' in text  # nosec B101
        assert "ws://lightpanda:9222/" not in text  # nosec B101
        # Non-renderer keys are preserved.
        assert 'searxng_url = "http://searxng:8080"' in text  # nosec B101


def test_missing_source_cannot_replace_retained_config(tmp_path: Path) -> None:
    out = tmp_path / "crw-runtime.toml"
    out.write_text("retained")
    result = _run_cont_init(config_src=tmp_path / "missing", runtime_config=out)
    assert result.returncode != 0  # nosec B101
    assert out.read_text() == "retained"  # nosec B101


def test_cont_init_rejects_invalid_port() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "crw-runtime.toml"
        result = _run_cont_init(
            config_src=None,
            runtime_config=out,
            env={"CRW_SERVER__PORT": "not-a-port"},
        )
        assert result.returncode != 0  # nosec B101
        assert "not a valid port" in result.stderr  # nosec B101


def test_cont_init_rejects_invalid_renderer_mode() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "crw-runtime.toml"
        result = _run_cont_init(
            config_src=None,
            runtime_config=out,
            env={"CRW_RENDERER__MODE": "bogus"},
        )
        assert result.returncode != 0  # nosec B101
        assert "bogus" not in result.stdout + result.stderr  # nosec B101
        assert "not a valid renderer mode" in result.stderr  # nosec B101


def test_cont_init_rejects_non_http_searxng_url() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "crw-runtime.toml"
        result = _run_cont_init(
            config_src=None,
            runtime_config=out,
            env={"CRW_SEARCH__SEARXNG_URL": "ftp://searxng:8080"},
        )
        assert result.returncode != 0  # nosec B101
        assert "searxng:8080" not in result.stdout + result.stderr  # nosec B101
        assert "must be an http(s) URL" in result.stderr  # nosec B101


def test_cont_init_rejects_overwriting_source(tmp_path: Path) -> None:
    src = tmp_path / "source.toml"
    original = 'ws_url = "ws://lightpanda:9222/"\n'
    src.write_text(original)
    result = _run_cont_init(config_src=src, runtime_config=src)
    assert result.returncode != 0  # nosec B101
    assert src.read_text() == original  # nosec B101


def test_existing_config_and_parent_metadata_survive_restart(tmp_path: Path) -> None:
    out = tmp_path / "aio" / "crw-runtime.toml"
    result = _run_cont_init(config_src=None, runtime_config=out)
    assert result.returncode == 0, result.stderr  # nosec B101
    assert out.stat().st_mode & 0o777 == 0o640  # nosec B101
    out.parent.chmod(0o700)
    out.chmod(0o600)
    hidden = out.parent / ".local"
    hidden.write_text("retained")

    def inventory() -> list:
        return [
            (stat.st_ino, stat.st_mode, stat.st_uid, stat.st_gid, stat.st_mtime_ns)
            for stat in (out.parent.stat(), out.stat(), hidden.stat())
        ]

    before = inventory()
    result = _run_cont_init(
        config_src=None, runtime_config=out, env={"TEST_CHOWN_EXIT": "1"}
    )
    assert result.returncode == 0, result.stderr  # nosec B101
    assert inventory() == before  # nosec B101
    assert hidden.read_text() == "retained"  # nosec B101


def test_manual_changes_require_operator_choice(tmp_path: Path) -> None:
    out = tmp_path / "crw-runtime.toml"
    custom = '[auth]\napi_keys = ["local-sentinel"]\n'
    out.write_text(custom)
    for env in ({}, {"CRW_CONFIG": str(out)}):
        result = _run_cont_init(config_src=None, runtime_config=out, env=env)
        assert result.returncode != 0  # nosec B101
        assert "Retained runtime configuration differs" in result.stderr  # nosec B101
        assert "local-sentinel" not in result.stderr + result.stdout  # nosec B101
        assert out.read_text() == custom  # nosec B101

    reviewed = tmp_path / "custom.toml"
    reviewed.write_text(custom)
    env = {"CRW_CONFIG": str(reviewed)}
    result = _run_cont_init(config_src=None, runtime_config=out, env=env)
    assert result.returncode == 0, result.stderr  # nosec B101
    assert out.read_text() == reviewed.read_text() == custom  # nosec B101


def test_refuse_symlinks_without_touching_targets(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    retained = real / "settings"
    retained.write_text("retained")
    folder = tmp_path / "linked-dir"
    folder.symlink_to(real, target_is_directory=True)
    link = tmp_path / "linked-file"
    link.symlink_to(retained)
    dangling = tmp_path / "dangling"
    dangling.symlink_to(real / "missing")
    for out in (folder / "settings", folder / "new", link, dangling, real):
        result = _run_cont_init(config_src=None, runtime_config=out)
        assert result.returncode != 0  # nosec B101
        assert "Unsafe runtime path" in result.stderr  # nosec B101
    assert link.is_symlink() and dangling.is_symlink()  # nosec B101
    assert list(real.iterdir()) == [retained]  # nosec B101
    assert retained.read_text() == "retained"  # nosec B101


def test_failed_initialization_never_publishes_partial_file(tmp_path: Path) -> None:
    out = tmp_path / "crw-runtime.toml"
    stale = tmp_path / "crw-runtime.toml.ABCDEF"
    stale.write_text("interrupted")
    result = _run_cont_init(
        config_src=None, runtime_config=out, env={"TEST_CHOWN_EXIT": "1"}
    )
    assert result.returncode != 0  # nosec B101
    assert list(tmp_path.iterdir()) == [stale]  # nosec B101

    result = _run_cont_init(config_src=None, runtime_config=out)
    assert result.returncode == 0, result.stderr  # nosec B101
    assert out.read_bytes() == (ROOT / "config.docker.toml").read_bytes()  # nosec B101
    assert stale.read_text() == "interrupted"  # nosec B101


def test_interrupted_first_start_and_inaccessible_directory(tmp_path: Path) -> None:
    out = tmp_path / "aio" / "crw-runtime.toml"
    failed = _run_cont_init(
        config_src=None, runtime_config=out, env={"TEST_CHOWN_EXIT": "1"}
    )
    assert failed.returncode != 0 and not list(tmp_path.iterdir())  # nosec B101
    # A killed process may leave a private sibling. Do not reuse it.
    orphan = tmp_path / "aio.staged"
    orphan.mkdir(mode=0o700)
    retry = _run_cont_init(config_src=None, runtime_config=out)
    assert retry.returncode == 0 and out.is_file() and orphan.is_dir()  # nosec B101
    before = out.read_bytes()
    for exists in (True, False):
        if not exists:
            out.unlink()
        original = out.parent.stat()
        blocked = _run_cont_init(
            config_src=None, runtime_config=out, env={"TEST_ACCESS_EXIT": "1"}
        )
        assert (
            blocked.returncode != 0 and "appuser cannot access" in blocked.stderr
        )  # nosec B101
        assert out.exists() == exists  # nosec B101
        if exists:
            assert out.read_bytes() == before  # nosec B101
        assert out.parent.stat().st_mtime_ns == original.st_mtime_ns  # nosec B101


def test_custom_config_must_be_a_readable_file_with_settings(tmp_path: Path) -> None:
    out = tmp_path / "crw-runtime.toml"
    original = b"retained runtime"
    out.write_bytes(original)
    custom = tmp_path / "custom.toml"
    dangling = tmp_path / "broken.toml"
    dangling.symlink_to(custom)
    pipe = tmp_path / "pipe.toml"
    os.mkfifo(pipe)

    def refuse(path: Path, denied: bool = False) -> None:
        env = {"CRW_CONFIG": str(path), "TEST_ACCESS_EXIT": str(int(denied))}
        result = _run_cont_init(config_src=None, runtime_config=out, env=env)
        assert result.returncode != 0  # nosec B101
        assert "CRW_CONFIG" in result.stderr  # nosec B101
        assert "fixture-private" not in result.stdout + result.stderr  # nosec B101
        assert out.read_bytes() == original  # nosec B101

    for path in (custom, dangling, pipe, tmp_path):
        refuse(path)
    for content in ("", " \n\t\n", " # fixture-private\n\n"):
        custom.write_text(content)
        refuse(custom)
        assert custom.read_text() == content  # nosec B101
    custom.write_text('[auth]\napi_keys = ["fixture-private"]\n')
    refuse(custom, denied=True)
    custom.chmod(0o400)
    for path in (custom, dangling):
        selected = _run_cont_init(
            config_src=None, runtime_config=out, env={"CRW_CONFIG": str(path)}
        )
        assert selected.returncode == 0, selected.stderr  # nosec B101
        assert out.read_bytes() == original  # nosec B101
        assert custom.stat().st_mode & 0o777 == 0o400  # nosec B101
