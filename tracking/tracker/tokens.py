"""The tokens a run's sessions spent, read from the Claude Code transcripts of those sessions.

Claude Code writes each session's transcript to `<config>/projects/<project>/<session>.jsonl`, and each
subagent's, a fork of `execute-issues` included, to `<config>/projects/<project>/<session>/subagents/
agent-<id>.jsonl`; `<config>` is `CLAUDE_CONFIG_DIR`, else `~/.claude`. Each assistant message there carries
its `model` and its `usage`: the input tokens, the output tokens, the cache reads and the cache writes. A
message written in several blocks repeats the same usage under the same message id, so each id is counted
once.

The sessions come from the run's own log (the `session` the hooks give each `tool.used`), and each file is
read on from where its last read stopped. Nothing here writes, and nothing is read but the usage: no prompt,
no reply and no tool output leaves the transcript (`tracking.tracker.usage` turns a line into a priced
`Usage`). `reduce.Reducer.state` attributes the usage to the run's steps, issues and review fixes.
"""

from __future__ import annotations

import os
import stat
from collections.abc import Iterable
from pathlib import Path

from tracking.tracker.usage import NAME, Usage, parse

#: The most of a transcript one read takes in memory at once.
CHUNK = 1 << 22

#: The longest line kept while its end is awaited; a longer one is dropped up to its newline.
LINE_MAX = 1 << 26

#: A transcript is opened without following a link and without waiting on a pipe.
OPEN_FLAGS = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0)


def config_root() -> Path:
    """Claude Code's configuration folder: `CLAUDE_CONFIG_DIR`, else `~/.claude`."""
    named = os.environ.get("CLAUDE_CONFIG_DIR")
    return Path(named).expanduser() if named else Path.home() / ".claude"


class Transcript:
    """One transcript file, read on from where the last read stopped. A file that is shorter than what was
    read, or another file in its place, is read again from its start."""

    def __init__(self, path: Path, session: str, agent: str | None) -> None:
        self.path, self.session, self.agent = path, session, agent
        self.offset = 0
        self.identity: tuple[int, int] | None = None
        self.messages: dict[str, Usage] = {}
        self._rest = b""
        self._skip = False  # inside a line longer than LINE_MAX

    def read(self) -> list[Usage]:
        try:
            with os.fdopen(os.open(self.path, OPEN_FLAGS), "rb") as file:
                status = os.fstat(file.fileno())
                if not stat.S_ISREG(status.st_mode):
                    return list(self.messages.values())
                identity = (status.st_dev, status.st_ino)
                if identity != self.identity or status.st_size < self.offset:
                    self.offset, self.identity, self.messages = 0, identity, {}
                    self._rest, self._skip = b"", False
                file.seek(self.offset)
                while chunk := file.read(CHUNK):
                    self.offset += len(chunk)
                    self._lines(chunk)
        except OSError:
            pass  # gone, a link or unreadable for now: what was read stands
        return list(self.messages.values())

    def _lines(self, chunk: bytes) -> None:
        *lines, rest = (self._rest + chunk).split(b"\n")
        if self._skip:
            if lines:
                lines, self._skip = lines[1:], False  # the end of the over-long line
            else:
                rest = b""
        if len(rest) > LINE_MAX:
            rest, self._skip = b"", True
        self._rest = rest
        for line in lines:
            found = parse(line, self.session, self.agent)
            if found:
                self.messages[found[0]] = found[1]


class Transcripts:
    """The transcripts of any sessions asked for, each kept between reads. Not safe across threads by itself:
    its caller holds a lock."""

    def __init__(self, root: Path | None = None) -> None:
        self._root = root
        self._files: dict[Path, Transcript] = {}

    def usage(self, sessions: Iterable[str]) -> list[Usage]:
        """Every assistant message of the sessions and of their subagents, each message once."""
        root = (self._root or config_root()) / "projects"
        found: list[Usage] = []
        for session in sorted(set(sessions)):
            if not NAME.fullmatch(session):
                continue
            for path, agent in self._paths(root, session):
                transcript = self._files.get(path)
                if transcript is None:
                    transcript = self._files[path] = Transcript(path, session, agent)
                found.extend(transcript.read())
        return found

    @staticmethod
    def _paths(root: Path, session: str) -> list[tuple[Path, str | None]]:
        paths: list[tuple[Path, str | None]] = []
        try:
            projects = [entry for entry in os.scandir(root) if entry.is_dir(follow_symlinks=False)]
        except OSError:
            return paths
        for project in projects:
            main = Path(project.path) / f"{session}.jsonl"
            if main.is_file() and not main.is_symlink():
                paths.append((main, None))
            folder = Path(project.path) / session
            if folder.is_symlink() or (folder / "subagents").is_symlink():
                continue
            try:
                with os.scandir(folder / "subagents") as entries:
                    for entry in entries:
                        agent = entry.name.removeprefix("agent-").removesuffix(".jsonl")
                        if (entry.name.startswith("agent-") and entry.name.endswith(".jsonl")
                                and NAME.fullmatch(agent) and entry.is_file(follow_symlinks=False)):
                            paths.append((Path(entry.path), agent))
            except OSError:
                continue
        return paths
