"""The FastAPI app behind csmcopilot.online: JSON over the book of business, chat, and the built web app."""

from __future__ import annotations

import os
import threading
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse

from ..data import BookOfBusiness, load_book
from ..today import daily_plan, plan_markdown
from . import chat, views


def hosted_mode() -> bool:
    return os.environ.get("CSM_COPILOT_HOSTED", "").strip().lower() in ("1", "true", "yes")


_DEFAULT = object()
REPO_ROOT = Path(__file__).resolve().parents[2]


def default_static_dir() -> Path | None:
    """CSM_COPILOT_STATIC_DIR if set, else web/dist when it has been built, else no web app."""
    env = os.environ.get("CSM_COPILOT_STATIC_DIR", "").strip()
    if env:
        return Path(env)
    dist = REPO_ROOT / "web" / "dist"
    return dist if (dist / "index.html").is_file() else None


def create_app(book: BookOfBusiness | None = None, static_dir: str | Path | None | object = _DEFAULT) -> FastAPI:
    """static_dir: the built web app to serve; None serves the API only."""
    book = book or load_book()
    if static_dir is _DEFAULT:
        static_dir = default_static_dir()
    app = FastAPI(title="CSM Copilot", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.book = book
    app.state.hosted = hosted_mode
    app.state.conversations = chat.ConversationStore()
    app.state.chat_slots = threading.Semaphore(chat.MAX_RUNNING_CHATS)
    app.include_router(chat.router)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.get("/api/meta")
    def meta() -> dict:
        return views.meta_view(book, hosted=hosted_mode(), engines=chat.engines())

    @app.get("/api/portfolio")
    def portfolio() -> dict:
        return views.portfolio_view(book)

    @app.get("/api/accounts")
    def accounts() -> dict:
        return views.accounts_view(book)

    @app.get("/api/accounts/{slug}")
    def account(slug: str) -> dict:
        out = views.account_view(book, slug)
        if out is None:
            raise HTTPException(404, {"message": f"No account called '{slug}'", "valid": views.valid_slugs(book)})
        return out

    @app.get("/api/today")
    def today(day: date | None = Query(None, alias="date")) -> dict:
        return views.today_view(book, day or book.as_of)

    @app.get("/api/today/markdown", response_class=PlainTextResponse)
    def today_markdown(day: date | None = Query(None, alias="date")) -> PlainTextResponse:
        md = plan_markdown(daily_plan(book, day or book.as_of), book.meta["vendor"])
        return PlainTextResponse(md, media_type="text/markdown; charset=utf-8")

    @app.get("/api/growth/expansion")
    def growth_expansion() -> dict:
        return views.expansion_view(book)

    @app.get("/api/growth/advocates")
    def growth_advocates() -> dict:
        return views.advocates_view(book)

    @app.get("/api/sources/{ref}")
    def source(ref: str, account: str | None = None) -> dict:
        out = views.resolve_source(book, ref, account)
        if out is None:
            raise HTTPException(404, {"message": f"No record for '{ref}'"})
        return out

    if static_dir is not None:
        _serve_web_app(app, Path(static_dir))  # type: ignore[arg-type]
    return app


def _serve_web_app(app: FastAPI, root: Path) -> None:
    """Files from the build as they are; any other non-API path gets index.html so deep links work."""
    root = root.resolve()
    index = root / "index.html"

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def web_app(path: str):
        if path == "api" or path.startswith("api/"):
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        if path:
            target = (root / path).resolve()
            if target.is_relative_to(root) and target.is_file():
                # Vite fingerprints everything under assets/, so those never change.
                cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "public, max-age=3600"
                return FileResponse(target, headers={"Cache-Control": cache})
            if path.startswith("assets/") or "." in path.rsplit("/", 1)[-1]:
                return JSONResponse({"detail": "Not Found"}, status_code=404)
        return FileResponse(index, media_type="text/html", headers={"Cache-Control": "no-cache"})
