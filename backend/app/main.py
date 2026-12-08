from __future__ import annotations

import logging
import os
import re
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .ai_merge import merge_ai_proposals
from .llm import extract_with_llm, llm_configured
from .rules import (
    analyse_request,
    apply_client_reply,
    collect_questions,
    score_items,
)
from .schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ReplyRequest,
    ReplyResponse,
)

logger = logging.getLogger("briefready")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("BriefReady API started; request content is not persisted.")
    yield
    logger.info("BriefReady API stopped.")


app = FastAPI(
    title="BriefReady API",
    version="1.0.0",
    description="Evidence-gated project brief extraction and review.",
    lifespan=lifespan,
)

allowed_origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if origin.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "BriefReady API",
        "llm_configured": llm_configured(),
        "storage": "none",
    }


def quote_is_exact(text: str, quote: str) -> bool:
    collapse = lambda value: re.sub(r"\s+", " ", value).strip()
    return bool(collapse(quote)) and collapse(quote) in collapse(text)


@app.post("/api/analyze", response_model=AnalyzeResponse)
async def analyze(request: AnalyzeRequest) -> AnalyzeResponse:
    text = request.text.strip()
    project_type, items, quote_gate = analyse_request(text, request.project_type)
    ai_used = False
    engine = "rules"
    notice = "Rules-only mode is active. Add an LLM API key to enable optional extraction; all confirmation gates stay server-side."

    llm = await extract_with_llm(text, project_type.value)
    if llm.items is not None:
        items, stats = merge_ai_proposals(text, items, llm.items)
        ai_used = True
        engine = "rules + AI"
        rejected = stats["rejected"] + llm.dropped
        notice = (
            f"AI ({llm.provider}) proposed {stats['proposed']} items; {stats['added']} added, "
            f"{stats['reconciled']} cross-checked against rules, {rejected} rejected by the quote gate. "
            "Review flags still require a person."
        )
        quoted = [item for item in items if item.quote]
        verified = sum(quote_is_exact(text, item.quote or "") for item in quoted)
        quote_gate = f"{verified}/{len(quoted)} quotes verified"
    elif llm.error and llm.error != "no_key":
        notice = f"The AI step was unavailable ({llm.error}); showing the rules-only result. Gates are unchanged."

    return AnalyzeResponse(
        original_text=text,
        project_type=project_type,
        items=items,
        questions=collect_questions(items),
        score=score_items(items),
        quote_gate=quote_gate,
        engine=engine,
        ai_used=ai_used,
        notice=notice,
    )


@app.post("/api/reply", response_model=ReplyResponse)
def reply(request: ReplyRequest) -> ReplyResponse:
    try:
        items, before_score, after_score, changes, matched_count, message = apply_client_reply(
            request.original_text,
            request.project_type,
            request.items,
            request.reply_text,
        )
    except Exception as exc:  # Defensive boundary for user-edited item payloads.
        logger.exception("Could not apply client reply")
        raise HTTPException(status_code=422, detail="Could not apply the client reply to the current review.") from exc

    return ReplyResponse(
        items=items,
        questions=collect_questions(items),
        before_score=before_score,
        after_score=after_score,
        changes=changes,
        matched_count=matched_count,
        message=message,
    )
