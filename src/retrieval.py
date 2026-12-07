"""Phase 4: Hybrid retrieval (deterministic metadata filters + ChromaDB semantic search)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import chromadb
from fastembed import TextEmbedding

ROOT_DIR = Path(__file__).resolve().parent.parent
CHROMA_DIR = ROOT_DIR / "Data" / "chroma"
COLLECTION_NAME = "movie_buddy_titles"
MODEL_NAME = "BAAI/bge-small-en-v1.5"

_embedder: TextEmbedding | None = None
_chroma_clients: dict[str, chromadb.ClientAPI] = {}


def get_embedder() -> TextEmbedding:
    """Lazily load and cache the embedding model on first request."""
    global _embedder
    if _embedder is None:
        _embedder = TextEmbedding(model_name=MODEL_NAME)
    return _embedder


def get_chroma_client(chroma_dir: Path) -> chromadb.ClientAPI:
    """Lazily initialize and cache the ChromaDB PersistentClient."""
    key = str(chroma_dir)
    if key not in _chroma_clients:
        _chroma_clients[key] = chromadb.PersistentClient(path=key)
    return _chroma_clients[key]

LANGUAGES = [
    "Kannada", "Hindi", "Tamil", "Telugu", "Malayalam",
    "English", "Korean", "Japanese", "Spanish", "French",
]

PLATFORMS = [
    "Netflix", "Amazon Prime Video", "Prime Video", "JioHotstar", "Hotstar",
    "ZEE5", "SonyLIV", "aha", "Sun NXT", "YouTube", "Apple TV",
]


def extract_filters(query: str) -> dict[str, Any]:
    """Extract structured metadata filters and post-filters from a natural language query."""
    q_lower = query.lower()
    filters: dict[str, Any] = {
        "languages": [],
        "type": None,
        "free_to_watch": False,
        "max_runtime": None,
        "platform": None,
        "family_safe": False,
    }

    for lang in LANGUAGES:
        if re.search(rf"\b{re.escape(lang.lower())}\b", q_lower):
            filters["languages"].append(lang)

    if re.search(r"\b(series|show|shows|tv|web series)\b", q_lower):
        filters["type"] = "Series"
    elif re.search(r"\b(movie|movies|film|films)\b", q_lower):
        filters["type"] = "Movie"

    if re.search(r"\bfree(\s+to\s+watch)?\b", q_lower):
        filters["free_to_watch"] = True

    hr_match = re.search(r"(?:under|less than|below|<)\s*(\d+(?:\.\d+)?)\s*(?:hr|hrs|hour|hours)", q_lower)
    min_match = re.search(r"(?:under|less than|below|<)\s*(\d+)\s*(?:min|mins|minute|minutes)", q_lower)
    if hr_match:
        filters["max_runtime"] = float(hr_match.group(1)) * 60.0
    elif min_match:
        filters["max_runtime"] = float(min_match.group(1))

    for plat in PLATFORMS:
        if re.search(rf"\b{re.escape(plat.lower())}\b", q_lower):
            if plat == "Prime Video":
                filters["platform"] = "Amazon Prime Video"
            elif plat == "Hotstar":
                filters["platform"] = "JioHotstar"
            else:
                filters["platform"] = plat
            break

    if re.search(r"\b(family|parents|kids)\b", q_lower):
        filters["family_safe"] = True

    return filters


def _build_where_clause(filters: dict[str, Any]) -> dict[str, Any] | None:
    clauses: list[dict[str, Any]] = []
    if len(filters["languages"]) == 1:
        clauses.append({"language": filters["languages"][0]})
    elif len(filters["languages"]) > 1:
        clauses.append({"language": {"$in": filters["languages"]}})

    if filters["type"]:
        clauses.append({"type": filters["type"]})

    if filters["free_to_watch"]:
        clauses.append({"free_to_watch": True})

    if filters["max_runtime"] is not None:
        clauses.append({"runtime_min": {"$lte": filters["max_runtime"]}})

    if filters["family_safe"]:
        clauses.append({"certification_in": {"$ne": "A"}})

    if not clauses:
        return None
    if len(clauses) == 1:
        return clauses[0]
    return {"$and": clauses}


def retrieve(
    query: str,
    top_k: int = 5,
    chroma_dir: Path = CHROMA_DIR,
    collection_name: str = COLLECTION_NAME,
) -> dict[str, Any]:
    """Retrieve up to top_k matching titles from ChromaDB, or suggest a filter to relax."""
    client = get_chroma_client(chroma_dir)
    col = client.get_collection(collection_name)
    embedder = get_embedder()

    filters = extract_filters(query)
    where = _build_where_clause(filters)
    q_vec = next(embedder.embed([query])).tolist()

    raw = col.query(
        query_embeddings=[q_vec],
        n_results=20,
        where=where,
        include=["metadatas", "distances"],
    )

    results: list[dict[str, Any]] = []
    for meta, dist in zip(raw["metadatas"][0], raw["distances"][0]):
        if filters["platform"]:
            if filters["platform"].lower() not in (meta.get("platforms") or "").lower():
                continue
        results.append(
            {
                "title": meta.get("title"),
                "release_year": meta.get("release_year"),
                "type": meta.get("type"),
                "language": meta.get("language"),
                "runtime_min": meta.get("runtime_min"),
                "certification_in": meta.get("certification_in"),
                "free_to_watch": meta.get("free_to_watch"),
                "platforms": meta.get("platforms"),
                "score": round(1.0 - float(dist), 4),
            }
        )
        if len(results) >= top_k:
            break

    if not results:
        relax_hints = []
        if filters["free_to_watch"]:
            relax_hints.append("'free to watch'")
        if filters["max_runtime"] is not None:
            relax_hints.append(f"runtime under {int(filters['max_runtime'])} mins")
        if filters["platform"]:
            relax_hints.append(f"platform '{filters['platform']}'")
        if filters["languages"]:
            relax_hints.append(f"language ({', '.join(filters['languages'])})")
        hint_text = ", ".join(relax_hints) if relax_hints else "one of your filters"
        return {
            "query": query,
            "filters": filters,
            "results": [],
            "message": f"Nothing in the dataset matches all of those filters. Try relaxing {hint_text}.",
        }

    return {
        "query": query,
        "filters": filters,
        "results": results,
        "message": f"Found {len(results)} match(es).",
    }


if __name__ == "__main__":
    test_queries = [
        "Something light about friendship, Kannada or Hindi, under 2 hours, free to watch",
        "family thriller on Netflix",
        "Malayalam horror series under 30 minutes free to watch",
    ]
    for q in test_queries:
        print(f"\n=== QUERY: {q} ===")
        out = retrieve(q, top_k=5)
        print(out["message"])
        for idx, item in enumerate(out["results"], 1):
            print(
                f"  {idx}. {item['title']} ({item['release_year']}) | {item['type']} | "
                f"{item['language']} | {item['runtime_min']}m | Free: {item['free_to_watch']} | "
                f"Platforms: {item['platforms']} | Score: {item['score']}"
            )
