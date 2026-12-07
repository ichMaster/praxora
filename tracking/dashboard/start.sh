#!/usr/bin/env bash
# Start the run monitor's dashboard in the background, from any folder:
#
#     tracking/dashboard/start.sh [--port N] [--open]
#
# It runs `uv run python -m tracking.dashboard --port N` (8420 by default) from the repository's root, waits
# until it listens on 127.0.0.1, and prints its address. Its output goes to ~/.praxora/logs/, a folder only
# the owner can open; a log that is a link or another user's file is refused. A dashboard already listening on
# the port is left as it is; a port another process holds is refused. `--open` opens the page in the browser.
# `PRAXORA_PYTHON` names another Python to run it with (the tests use their own). stop.sh stops it.
set -euo pipefail

port=8420
open_page=0
while (($#)); do
  case "$1" in
    --port) port="${2:-}"; shift 2 || shift ;;
    --open) open_page=1; shift ;;
    -h | --help) sed -n '2,11s/^# \{0,1\}//p' "$0"; exit 0 ;;
    *) echo "start.sh: unknown argument: $1 (use --port N, --open)" >&2; exit 2 ;;
  esac
done
if [[ ! "$port" =~ ^[0-9]+$ ]] || ((port < 1 || port > 65535)); then
  echo "start.sh: the port must be a number from 1 to 65535, not '$port'" >&2
  exit 2
fi

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
url="http://127.0.0.1:$port"
logs="$HOME/.praxora/logs"
log="$logs/run-monitor-$port.log"
stop_hint="tracking/dashboard/stop.sh"
((port == 8420)) || stop_hint="$stop_hint --port $port"

listener() { lsof -nP -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null | head -n 1 || true; }
is_dashboard() { [[ "$(ps -o command= -p "$1" 2>/dev/null || true)" == *"-m tracking.dashboard"* ]]; }
open_in_browser() {
  if ((open_page)); then
    if command -v open >/dev/null; then open "$url"; elif command -v xdg-open >/dev/null; then xdg-open "$url"; fi
  fi
}

pid="$(listener)"
if [[ -n "$pid" ]]; then
  if is_dashboard "$pid"; then
    echo "The run monitor already runs: $url (PID $pid). Stop it with $stop_hint."
    open_in_browser
    exit 0
  fi
  echo "start.sh: port $port is held by another process (PID $pid): $(ps -o command= -p "$pid" 2>/dev/null || true)" >&2
  echo "start.sh: choose another port with --port N" >&2
  exit 1
fi

if [[ -n "${PRAXORA_PYTHON:-}" ]]; then python=("$PRAXORA_PYTHON"); else python=(uv run python); fi
mkdir -p "$logs"
chmod 700 "$logs"
if [[ -L "$log" || (-e "$log" && ! -O "$log") ]]; then
  echo "start.sh: $log is a link or another user's file; remove it and start again" >&2
  exit 1
fi
cd "$root"
nohup "${python[@]}" -m tracking.dashboard --port "$port" >"$log" 2>&1 </dev/null &
starter=$!

for _ in $(seq 1 300); do # up to 30 s: the first `uv run` may sync the environment
  pid="$(listener)"
  [[ -n "$pid" ]] && break
  if ! kill -0 "$starter" 2>/dev/null; then
    echo "start.sh: the run monitor did not start; the end of its log, $log:" >&2
    tail -n 20 "$log" >&2 || true
    exit 1
  fi
  sleep 0.1
done
if [[ -z "$pid" ]]; then
  echo "start.sh: the run monitor did not listen on port $port within 30 s; its log: $log" >&2
  exit 1
fi

echo "The run monitor: $url (PID $pid). Log: $log. Stop it with $stop_hint."
open_in_browser
