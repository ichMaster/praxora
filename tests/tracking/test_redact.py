"""Redaction (tracking/tracker/redact.py): a credential-shaped value never reaches the log."""

from __future__ import annotations

import time

import pytest

from tracking.tracker import redact

ANTHROPIC = "sk-ant-api03-" + "A1b2C3d4" * 6
GITHUB = "ghp_" + "Zy9X8w7V" * 5
GITHUB_PAT = "github_pat_" + "11ABCDEFG0" * 4
LAUNCH = "q8Yt-3vB_zK1mN0pLr7sDw2xE5fGh6jU9iO4aS"

#: Each case: the text a command or a payload may hold, and the secret part that must not survive.
SECRETS = [
    (f"ANTHROPIC_API_KEY={ANTHROPIC} uv run pytest", ANTHROPIC),
    (f"git push https://x:{GITHUB}@github.com/o/r", GITHUB),
    (f"export GH_TOKEN={GITHUB_PAT}", GITHUB_PAT),
    ("curl -H 'Authorization: Bearer abcdef1234567890xyz'", "abcdef1234567890xyz"),
    ("mysql --password=hunter2hunter2 -u root", "hunter2hunter2"),
    (f"open http://127.0.0.1:8765/#{LAUNCH}", LAUNCH),
    ('{"token": "tok-55-secret-value"}', "tok-55-secret-value"),
    ("git clone https://someone:s3cr3t-pa55@example.invalid/o/r.git", "s3cr3t-pa55"),
    ("git clone https://tok3n-as-user-1234@example.invalid/o/r.git", "tok3n-as-user-1234"),
    ("git clone https://someone:p4ss@word@example.invalid/o/r.git", "word@example"),
    ("git clone https://" + "u" * 700 + ":l0ng-pa55@example.invalid/o/r.git", "l0ng-pa55"),
    ("export " + "A" * 80 + "_PASSWORD=hunter4hunter4", "hunter4hunter4"),
    ("password =\n  hunter5hunter5", "hunter5hunter5"),
    ("curl 'https://x.invalid/?a=1&token=t0ken-in-query-55'", "t0ken-in-query-55"),
    ("a=password=hunter6hunter6", "hunter6hunter6"),
    ("-https://someone:p4ssw0rd-dash@example.invalid/", "p4ssw0rd-dash"),
    ("1https://someone:p4ssw0rd-digit@example.invalid/", "p4ssw0rd-digit"),
    ("export DB_PASSWORD_PROD=hunter3hunter3", "hunter3hunter3"),
    ("MY_TOKEN_2: abcdefgh12345678", "abcdefgh12345678"),
    ("curl -H 'Authorization: Basic dXNlcjpwYXNzd29yZA=='", "dXNlcjpwYXNzd29yZA"),
    ('{"authorization": "token ghx-plain-value-1234"}', "ghx-plain-value-1234"),
    ("mysql --password hunter7hunter7 -u root", "hunter7hunter7"),
    ("gh auth login --token plain-token-value-99", "plain-token-value-99"),
    ("tool --api-key 'quoted key value 42' --verbose", "key value 42"),
    ('password = "correct horse battery staple"', "battery staple"),
    ("export SECRET='two words-here'", "words-here"),
    ('{"client_secret": "a \\"quoted\\" secret value"}', "secret value"),
]


def nested(value: object, depth: int) -> object:
    for level in range(depth):
        value = {f"level{level}": [value]}
    return value


@pytest.mark.parametrize("depth", [0, 1, 5])
@pytest.mark.parametrize("text, secret", SECRETS)
def test_a_credential_shaped_value_never_reaches_the_log(run_log, text, secret, depth):
    run_log.start()
    run_log.emit("tool.used", status="ok", tool="Bash", command=nested(text, depth))
    written = run_log.path.read_text(encoding="utf-8")
    assert secret not in written
    assert redact.MARKER in written


@pytest.mark.parametrize("key", ["token", "github_token", "api_key", "API-KEY", "password", "secret",
                                 "access_token_value", "accessTokenValue", "DB_PASSWORD_PROD", "x.secret.y",
                                 "apiKey", "private-key"])
def test_a_value_under_a_credential_key_is_withheld_and_the_key_kept(run_log, key):
    run_log.start()
    run_log.emit("tool.used", status="ok", tool="Bash", env={key: "plain-looking-value"})
    event = run_log.events()[-1]
    assert event["data"]["env"] == {key: redact.MARKER}


@pytest.mark.parametrize("value", [{"user": "someone", "pass": "pw"}, ["a", "b"], 12345, True])
def test_anything_under_a_credential_key_is_withheld_whatever_its_type(value):
    withheld = redact.redact({"credentials": value, "kept": value})
    assert withheld == {"credentials": redact.MARKER, "kept": value}


def test_prose_and_counts_that_name_a_token_are_kept():
    data = {
        "note": "The launch token reaches the page only in the URL fragment.",
        "input_tokens": 1234,
        "maxTokens": 10,
        "tokenizer": "words",
        "secretary": "the owner",
        "title": "Token rule: never in a log",
        "flags": "uv run pytest --tb=short -x",
    }
    assert redact.redact(data) == data


@pytest.mark.parametrize("key", ["x" * 600 + "_token", "x" * (redact.MAX_SCAN + 1)])
def test_a_long_key_is_checked_whole(key):
    assert redact.redact({key: "plain-looking-value"}) == {redact.redact_text(key): redact.MARKER}


def test_a_credential_in_a_key_never_reaches_the_log(run_log):
    run_log.start()
    keys = {GITHUB: 1, f"ANTHROPIC_API_KEY={ANTHROPIC}": "x"}
    run_log.emit("tool.used", status="ok", tool="Bash", env=keys)
    written = run_log.path.read_text(encoding="utf-8")
    assert GITHUB not in written and ANTHROPIC not in written and redact.MARKER in written


def test_redaction_stops_at_its_depth():
    assert redact.MARKER in str(redact.redact(nested("plain", redact.MAX_DEPTH + 5)))


LONG = ["a-" * 100_000, "token" * 40_000, "https://" * 25_000, "x://" + "@" * 200_000, "a=" * 100_000,
        "token-" * 30_000 + "=", "bearer " * 30_000]


@pytest.mark.parametrize("text", LONG)
def test_a_long_string_is_redacted_in_linear_time(text):
    started = time.perf_counter()
    redacted = redact.redact_text(text)
    assert time.perf_counter() - started < 1.0
    assert len(redacted) <= redact.MAX_SCAN + len("…") + 64
