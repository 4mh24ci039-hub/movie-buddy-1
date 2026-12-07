"""Phase 2: One-Title-Per-Chunk builder for Movie Buddy."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
INPUT_FILE = PROCESSED_DIR / "titles_cleaned.json"
OUTPUT_FILE = PROCESSED_DIR / "chunks.json"


def _build_fallback_text(row: dict[str, Any]) -> str:
    parts = [
        f"Title: {row.get('title') or ''}",
        f"Type: {row.get('type') or ''}",
        f"Language: {row.get('language') or ''}",
        f"Genres: {row.get('genres') or ''}",
        f"Mood: {row.get('mood') or ''}",
        f"Themes: {row.get('themes') or ''}",
        f"Hook: {row.get('hook') or ''}",
        f"Overview: {row.get('overview') or ''}",
    ]
    return " | ".join(p for p in parts if not p.endswith(": "))


def build_chunks(
    input_path: Path = INPUT_FILE,
    output_path: Path = OUTPUT_FILE,
) -> list[dict[str, Any]]:
    """Convert each cleaned title into one self-contained chunk with flat ChromaDB metadata."""
    with input_path.open("r", encoding="utf-8") as f:
        titles: list[dict[str, Any]] = json.load(f)

    chunks: list[dict[str, Any]] = []
    for row in titles:
        wtw = row.get("where_to_watch") or []
        platforms = sorted({e["platform_group"] for e in wtw if e.get("platform_group")})

        text = row.get("search_text") or _build_fallback_text(row)
        metadata = {
            "title_id": str(row.get("title_id") or ""),
            "type": str(row.get("type") or ""),
            "title": str(row.get("title") or ""),
            "language": str(row.get("language") or ""),
            "industry": str(row.get("industry") or ""),
            "release_year": int(row["release_year"]) if row.get("release_year") is not None else 0,
            "era": str(row.get("era") or ""),
            "runtime_min": float(row["runtime_min"]) if row.get("runtime_min") is not None else 0.0,
            "seasons": int(row["seasons"]) if row.get("seasons") is not None else 0,
            "certification_in": str(row.get("certification_in") or "Unknown"),
            "intensity": str(row.get("intensity") or ""),
            "watch_with": str(row.get("watch_with") or ""),
            "content_notes": str(row.get("content_notes") or ""),
            "free_to_watch": bool(row.get("free_to_watch")),
            "rating": float(row["rating"]) if row.get("rating") is not None else 0.0,
            "platforms": ", ".join(platforms),
            "tmdb_url": str(row.get("tmdb_url") or ""),
            "hook": str(row.get("hook") or ""),
            "where_to_watch_json": json.dumps(wtw, ensure_ascii=False),
        }

        chunks.append(
            {
                "id": metadata["title_id"],
                "text": text,
                "metadata": metadata,
            }
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)

    return chunks


if __name__ == "__main__":
    result = build_chunks()
    print(f"Total chunks: {len(result)}")
    print("\nSample chunks (first 2):")
    for sample in result[:2]:
        print(json.dumps(sample, ensure_ascii=False, indent=2))
