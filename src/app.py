"""Phase 7 & 9: Lightweight FastAPI server for Movie Buddy (Render free tier)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.generation import generate_recommendations
from src.guardrails import check_input, check_output

ROOT_DIR = Path(__file__).resolve().parent.parent
UI_FILE = ROOT_DIR / "ui" / "index.html"

app = FastAPI(title="Movie Buddy", version="1.0.0")


class RecommendRequest(BaseModel):
    query: str


@app.get("/")
def serve_ui() -> FileResponse:
    return FileResponse(UI_FILE)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/recommend")
def recommend(req: RecommendRequest) -> dict[str, Any]:
    allowed, refusal = check_input(req.query)
    if not allowed:
        return {"answer": refusal, "results": []}

    try:
        out = generate_recommendations(req.query, top_k=int(os.getenv("TOP_K", "5")))
    except Exception:
        return {
            "answer": "Sorry, I couldn't reach the recommendation engine right now. Please try again in a moment.",
            "results": [],
        }

    answer = check_output(out.get("answer", ""), out.get("results", []))
    return {
        "answer": answer,
        "results": out.get("results", []),
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("src.app:app", host="0.0.0.0", port=port)
