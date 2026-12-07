"""Phase 5: Grounded response generation using Groq free tier (openai/gpt-oss-20b)."""

from __future__ import annotations

import json
import os
from typing import Any

from dotenv import load_dotenv
from groq import Groq

from src.retrieval import retrieve

load_dotenv()

GROQ_MODEL = "openai/gpt-oss-20b"
TEMPERATURE = 0.2
MAX_TOKENS = 500

SYSTEM_PROMPT = """You are Movie Buddy, a vibe-based movie and series finder for India.
STRICT RULES:
1. Recommend ONLY titles present in the RETRIEVED_TITLES JSON provided below. Never recommend, mention, or invent any title outside RETRIEVED_TITLES.
2. Never invent a platform, access type, checked date, rating, year, runtime, or TMDB link. Use only the exact values from RETRIEVED_TITLES.
3. If RETRIEVED_TITLES is empty, clearly state that nothing in the dataset matches and suggest which filter to relax (using the provided message).
4. No spoilers. Describe each title using only its hook and why it matches the user's vibe.
5. For each pick (up to 5), show:
   - Title (Movie or Series, Year, Language)
   - Runtime (or Seasons for a series) & Rating
   - One-line hook & Why it matches
   - Where to watch in India (platform, access type, checked date)
   - TMDB link
"""


def generate_recommendations(query: str, top_k: int = 5) -> dict[str, Any]:
    """Retrieve matching titles and generate a grounded response with Groq."""
    retrieval_out = retrieve(query, top_k=top_k)
    results = retrieval_out["results"]

    if not results:
        return {
            "query": query,
            "answer": retrieval_out["message"],
            "results": [],
        }

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is missing in .env. Please set it to call Groq.")

    client = Groq(api_key=api_key)
    user_content = (
        f"USER_QUERY: {query}\n\n"
        f"RETRIEVED_TITLES:\n{json.dumps(results, ensure_ascii=False, indent=2)}"
    )

    completion = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
    )

    answer = completion.choices[0].message.content or ""
    return {
        "query": query,
        "answer": answer,
        "results": results,
    }


if __name__ == "__main__":
    scenarios = [
        "Something light about friendship, Kannada or Hindi, under 2 hours, free to watch",
        "Malayalam horror series under 30 minutes free to watch",
    ]
    for q in scenarios:
        print(f"\n=== SCENARIO: {q} ===")
        try:
            out = generate_recommendations(q)
            print(out["answer"])
        except RuntimeError as exc:
            print(f"[Config Notice] {exc}")
