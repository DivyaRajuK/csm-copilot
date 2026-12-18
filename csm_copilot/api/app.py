"""The FastAPI app behind csmcopilot.online: JSON over the book of business, chat, and the built web app."""

from __future__ import annotations

import os
import threading
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import PlainTextResponse

from ..data import BookOfBusiness, load_book
from ..today import daily_plan, plan_markdown
from . import chat, views


def hosted_mode() -> bool:
    return os.environ.get("CSM_COPILOT_HOSTED", "").strip().lower() in ("1", "true", "yes")


def create_app(book: BookOfBusiness | None = None, static_dir: str | Path | None = None) -> FastAPI:
    book = book or load_book()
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

    return app
