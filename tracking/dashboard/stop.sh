#!/usr/bin/env bash
# Stop the run monitor's dashboard that tracking/dashboard/start.sh started:
#
#     tracking/dashboard/stop.sh [--port N]
#
# It finds the process listening on the port (8420 by default) and stops it only when it is the dashboard
# (`-m tracking.dashboard`); any other process on the port is left alone. It waits until the port is free.
set -euo pipefail

port=8420
while (($#)); do
  case "$1" in
    --port) port="${2:-}"; shift 2 || shift ;;
    -h | --help) sed -n '2,7s/^# \{0,1\}//p' "$0"; exit 0 ;;
    *) echo "stop.sh: unknown argument: $1 (use --port N)" >&2; exit 2 ;;
  esac
done
if [[ ! "$port" =~ ^[0-9]+$ ]] || ((port < 1 || port > 65535)); then
  echo "stop.sh: the port must be a number from 1 to 65535, not '$port'" >&2
  exit 2
fi

listeners() { lsof -nP -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null | sort -u || true; }

pids="$(listeners)"
if [[ -z "$pids" ]]; then
  echo "No run monitor listens on port $port."
  exit 0
fi
for pid in $pids; do
  command="$(ps -o command= -p "$pid" 2>/dev/null || true)"
  if [[ "$command" != *"-m tracking.dashboard"* ]]; then
    echo "stop.sh: port $port is held by another process (PID $pid), not the run monitor: $command" >&2
    echo "stop.sh: nothing was stopped" >&2
    exit 1
  fi
done

# shellcheck disable=SC2086 # one PID per word
kill $pids
for _ in $(seq 1 50); do # up to 5 s
  if [[ -z "$(listeners)" ]]; then
    echo "The run monitor on port $port is stopped (PID $(echo $pids))."
    exit 0
  fi
  sleep 0.1
done
echo "stop.sh: the run monitor (PID $(echo $pids)) still listens on port $port after 5 s; stop it with: kill -9 $(echo $pids)" >&2
exit 1
