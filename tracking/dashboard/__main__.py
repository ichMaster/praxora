"""Start the run monitor's dashboard: `uv run python -m tracking.dashboard [--port N]`.

It binds to `127.0.0.1` only, on port 8420 unless `--port` names another, and serves until it is stopped
(Ctrl-C). It reads the runs folder and writes nothing.
"""

from __future__ import annotations

import argparse
import sys

from tracking.dashboard.server import HOST, PORT


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m tracking.dashboard", description=__doc__.split("\n")[0])
    parser.add_argument("--port", type=int, default=PORT, help=f"the port on {HOST} (default {PORT})")
    port = parser.parse_args(argv).port
    import uvicorn

    print(f"The run monitor: http://{HOST}:{port}", flush=True)
    uvicorn.run("tracking.dashboard.server:app", host=HOST, port=port, log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
