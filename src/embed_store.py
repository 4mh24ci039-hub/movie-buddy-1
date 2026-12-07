"""Phase 3: Embed chunks with FastEmbed (BAAI/bge-small-en-v1.5) and store in ChromaDB."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import chromadb
from fastembed import TextEmbedding

ROOT_DIR = Path(__file__).resolve().parent.parent
CHUNKS_FILE = ROOT_DIR / "data" / "processed" / "chunks.json"
CHROMA_DIR = ROOT_DIR / "data" / "chroma"
COLLECTION_NAME = "movie_buddy_titles"
MODEL_NAME = "BAAI/bge-small-en-v1.5"


def embed_and_store(
    chunks_path: Path = CHUNKS_FILE,
    chroma_dir: Path = CHROMA_DIR,
    collection_name: str = COLLECTION_NAME,
    batch_size: int = 128,
) -> int:
    """Embed all chunks using FastEmbed ONNX and persist them in ChromaDB."""
    with chunks_path.open("r", encoding="utf-8") as f:
        chunks: list[dict[str, Any]] = json.load(f)

    chroma_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(chroma_dir))

    # Recreate collection cleanly on full ingestion
    try:
        client.delete_collection(name=collection_name)
    except Exception:
        pass

    collection = client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )

    embedder = TextEmbedding(model_name=MODEL_NAME)

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start : start + batch_size]
        ids = [item["id"] for item in batch]
        texts = [item["text"] for item in batch]
        metadatas = [item["metadata"] for item in batch]
        embeddings = [vec.tolist() for vec in embedder.embed(texts)]

        collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    return collection.count()


if __name__ == "__main__":
    total = embed_and_store()
    print(f"Stored {total} chunks in ChromaDB at {CHROMA_DIR}")
