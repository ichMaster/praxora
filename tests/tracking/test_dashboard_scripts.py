"""The run monitor's start and stop scripts (tracking/dashboard/start.sh, stop.sh): the dashboard started in
the background on a free port of 127.0.0.1, over the test's runs folder, and stopped with nothing left on the
port; a port another process holds is neither taken nor stopped."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "tracking" / "dashboard"


def script(name: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Run a script from outside the repository, with the tests' Python in place of `uv run python`; its log
    goes to the test's temporary home folder."""
    env = os.environ | {"PRAXORA_PYTHON": sys.executable}
    return subprocess.run(
        [str(SCRIPTS / name), *args], cwd="/", env=env, capture_output=True, text=True, timeout=60
    )


def listening(port: int) -> bool:
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", port)) == 0


@pytest.fixture
def free_port() -> Iterator[int]:
    """A port of 127.0.0.1 the system gave and nothing holds; any dashboard left on it is stopped after."""
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        port = taken.getsockname()[1]
    yield port
    if listening(port):
        script("stop.sh", "--port", str(port))


def test_the_scripts_start_and_stop_the_dashboard(runs_dir, free_port):
    port = str(free_port)
    started = script("start.sh", "--port", port)
    assert started.returncode == 0, started.stderr
    assert f"http://127.0.0.1:{port}" in started.stdout and f"stop.sh --port {port}" in started.stdout
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/runs", timeout=5) as answer:
        assert json.load(answer)["folder"] == str(runs_dir.resolve()), "it reads the test's runs folder"
    logs = Path.home() / ".praxora" / "logs"
    assert (logs / f"run-monitor-{port}.log").is_file(), "its log is in the owner's own folder"
    assert logs.stat().st_mode & 0o777 == 0o700
    again = script("start.sh", "--port", port)
    assert again.returncode == 0 and "already runs" in again.stdout, "a second start leaves it as it is"

    stopped = script("stop.sh", "--port", port)
    assert stopped.returncode == 0 and "stopped" in stopped.stdout, stopped.stderr
    assert not listening(free_port), "nothing is left on the port"
    idle = script("stop.sh", "--port", port)
    assert idle.returncode == 0 and "No run monitor" in idle.stdout


def test_the_scripts_leave_another_process_on_the_port_alone(free_port):
    with socket.socket() as other:
        other.bind(("127.0.0.1", free_port))
        other.listen()
        port = str(free_port)
        refused = script("start.sh", "--port", port)
        assert refused.returncode == 1 and "held by another process" in refused.stderr
        kept = script("stop.sh", "--port", port)
        assert kept.returncode == 1 and "nothing was stopped" in kept.stderr
        assert listening(free_port), "the other process still listens"


@pytest.mark.parametrize("args", [("--port", "abc"), ("--port", "0"), ("--port", "70000"), ("--bogus",)])
def test_the_scripts_refuse_a_bad_argument(args):
    for name in ("start.sh", "stop.sh"):
        refused = script(name, *args)
        assert refused.returncode == 2 and refused.stderr.startswith(name), (name, args, refused.stderr)


def test_start_refuses_a_log_that_is_a_link(free_port, tmp_path):
    logs = Path.home() / ".praxora" / "logs"
    logs.mkdir(parents=True)
    target = tmp_path / "someone-elses-file"
    target.write_text("kept\n")
    (logs / f"run-monitor-{free_port}.log").symlink_to(target)
    refused = script("start.sh", "--port", str(free_port))
    assert refused.returncode == 1 and "is a link" in refused.stderr
    assert target.read_text() == "kept\n" and not listening(free_port)
