"""The server's application: the routes, the static page, the checks, the error body and the access table.

`create_app` builds it for one launch: the token and the port of that launch, the home whose `~/.praxora`
it uses, and the projects folder. It

- serves the page of `app/web/` at `/`, without the token and outside the access table, with the
  Content-Security-Policy of the v0.1 review (finding 3) on every response;
- puts every `/api/*` request and every socket behind `auth.Guard`: the `Host` and the `Origin` first, then
  the token;
- answers every refusal with the error body (`errors.py`), and anything unexpected with `internal`;
- loads `access.toml` and refuses to build, so the server does not start, when one of its routes or sockets
  has no entry there (`access.AccessError`);
- answers `no_project` from every route and socket but the projects and settings routes until a project is
  open (`projects.NoProject`);
- serves the chat socket `WS /ws/chat` (`chat.py`), with the Agent SDK client the caller's factory makes
  (`sdk_client`; the real `ClaudeSDKClient` by default), and stops the chat when the server stops.

The projects folder is `projects_dir` of `~/.praxora/config.toml` (`config.py`) unless the caller gives one.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.server import access, auth, chat, config, projects, settings
from app.server.errors import ApiError, error_response

#: The page: index.html, app.js, the panels and the vendored files.
WEB = Path(__file__).resolve().parents[1] / "web"

#: The page loads its own files only and talks to its own server only; its styles are inline in places.
CSP = (
    "default-src 'self'; script-src 'self'; connect-src 'self'; img-src 'self' data: blob:; "
    "style-src 'self' 'unsafe-inline'"
)

#: Sent with every response.
HEADERS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}

@dataclass(frozen=True)
class Launch:
    """What one launch's application knows: its port, its home, its projects folder, its write function and
    the project it has open. The token is not kept here, so no `repr` of the state can show it."""

    port: int
    home: Path
    projects_dir: Path
    settings_file: Path
    access: access.Access
    opened: projects.Opened
    chats: chat.Chats


class Headers:
    """Adds `HEADERS` to every HTTP response, the page's and the refusals' alike."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                names = {name.lower() for name, _ in message.get("headers", [])}
                extra = [
                    (name.lower().encode("latin-1"), value.encode("latin-1"))
                    for name, value in HEADERS.items()
                    if name.lower().encode("latin-1") not in names
                ]
                message["headers"] = [*message.get("headers", []), *extra]
            await send(message)

        await self.app(scope, receive, with_headers)


def code_of(status: int) -> str:
    """The contract's code for an HTTP error the framework raised (an unknown path, a wrong method)."""
    if status == 404:
        return "not_found"
    return "bad_request" if status < 500 else "internal"


def create_app(
    *,
    token: str,
    port: int,
    home: Path | None = None,
    projects_dir: Path | None = None,
    table: Path = access.TABLE,
    web: Path = WEB,
    sdk_client: chat.ClientFactory | None = None,
    init_wait: float = chat.INIT_WAIT_S,
) -> FastAPI:
    """The application of one launch. Raises `access.AccessError` when a route has no entry in `table`.
    `sdk_client` makes the chat's Agent SDK client from its options (the tests pass a fake one); `init_wait`
    is how long the first `system/init` of a client may take, in seconds."""
    home = home if home is not None else Path.home()
    folder = projects_dir if projects_dir is not None else config.projects_dir(home)
    settings_path = settings.settings_file(home)
    places = {
        "projects_dir": folder,
        "settings_file": settings_path,
        "attachments_dir": home / ".praxora" / "attachments",
    }
    entries = access.load(table)
    opened = projects.Opened()
    writer = access.Access(entries, places, project=lambda: opened.root)
    chats = chat.Chats(sdk_client or chat.real_client, init_wait=init_wait, home=home, writer=writer)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        await chats.close()  # the server stops: the turn ends, the client disconnects

    app = FastAPI(title="Praxora", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.launch = Launch(port, home, folder, settings_path, writer, opened, chats)

    @app.exception_handler(ApiError)
    async def api_error(_request: Request, error: ApiError) -> JSONResponse:
        return error_response(error.code, error.message)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException) -> JSONResponse:
        if error.status_code == 404:
            return error_response("not_found", f"Nothing is at {request.url.path}.")
        if error.status_code == 405:
            return error_response("bad_request", f"{request.url.path} does not take {request.method}.")
        return error_response(code_of(error.status_code), str(error.detail))

    @app.exception_handler(RequestValidationError)
    async def invalid(_request: Request, _error: RequestValidationError) -> JSONResponse:
        return error_response("bad_request", "The request is missing a field, or a field is malformed.")

    @app.exception_handler(Exception)
    async def unexpected(_request: Request, _error: Exception) -> JSONResponse:
        # Starlette answers an unexpected error outside the `Headers` middleware: the answer carries the
        # headers itself (code review v0.5 #5).
        response = error_response("internal", "Something went wrong in Praxora's server.")
        response.headers.update(HEADERS)
        return response

    settings.add_routes(app, settings_path, writer)
    projects.add_routes(app, folder, opened, writer)
    chat.add_routes(app, opened, chats)
    app.mount("/", StaticFiles(directory=web, html=True), name="page")

    access.check_routes(entries, access.route_names(app.routes))
    app.add_middleware(projects.NoProject, routes=app.router.routes, opened=opened)
    app.add_middleware(auth.Guard, token=token, port=port)
    app.add_middleware(Headers)
    return app
