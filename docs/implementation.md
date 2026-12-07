# Implementation Plan: Movie Buddy

A phased implementation plan derived from [problemStatement.md](file:///c:/Users/Lenovo/OneDrive/Desktop/movie%20buddy/docs/problemStatement.md) and [architecture.md](file:///c:/Users/Lenovo/OneDrive/Desktop/movie%20buddy/docs/architecture.md), using **free models, free tools, and free-tier hosting** within a **512 MB RAM** budget.

---

## Phase 0: Setup

- **Task:** Initialize the Python 3.11 project structure, virtual environment, `.gitignore`, `.env.example`, and `requirements.txt` (using only free, lightweight packages: `fastembed`, `chromadb`, `groq`, `openpyxl`, `python-dotenv`, and a lightweight web/UI framework). Exclude PyTorch and `sentence-transformers`.
- **Goal:** Establish a clean, reproducible local development environment with secrets safely isolated in `.env`.
- **Exit Criteria:**
  - Python 3.11 virtual environment activates and installs all dependencies without PyTorch.
  - `.env` is gitignored and `GROQ_API_KEY` loads via `python-dotenv`.

---

## Phase 1: Load and Clean the Data

- **Task:** Write an ingestion script to read `Data/movie_buddy_starter_3000.xlsx` (`Titles` and `Where to watch` sheets), normalize `platform_group` names, replace empty `certificate` values with `Unknown`, and join India streaming availability (platform, access type, checked date) to each of the 3,000 titles.
- **Goal:** Produce a clean, unified in-memory or intermediate dataset with zero missing/ambiguous platform or certificate fields.
- **Exit Criteria:**
  - All 3,000 titles load cleanly with no unhandled nulls.
  - Every title has normalized `platform_group` entries (or an explicit empty availability list) and `Unknown` for missing certificates.

---

## Phase 2: Chunking

- **Task:** Use **One Title = One Chunk (Entity-Level Chunking)**. For each of the 3,000 cleaned titles in `data/processed/titles_cleaned.json`, use `search_text` (with a structured fallback from `title`, `genres`, `mood`, `themes`, `hook`, and `overview`) as the embedded `text`, paired with flat, ChromaDB-compatible `metadata` (including `title_id`, `type`, `language`, `industry`, `release_year`, `era`, `runtime_min`, `seasons`, `certification_in`, `intensity`, `watch_with`, `free_to_watch`, `rating`, `platforms`, and `tmdb_url`) plus `where_to_watch` details for display. Save to `data/processed/chunks.json`.
- **Goal:** Create self-contained, retrieval-ready chunks that fit within `BAAI/bge-small-en-v1.5`'s 512-token window, prevent duplicate title hits in top-K retrieval, and support exact metadata filtering.
- **Exit Criteria:**
  - 3,000 structured chunks are generated and saved to `data/processed/chunks.json`.
  - Sample chunks include all required display and filter fields.

---

## Phase 3: Embeddings and Vector Database

- **Task:** Embed all 3,000 chunks from `data/processed/chunks.json` using **FastEmbed** (`BAAI/bge-small-en-v1.5`, ONNX, 384-dim, CPU-only, no PyTorch) and store their vectors, text, and metadata in a local persistent **ChromaDB** collection saved at `data/chroma/`.
- **Goal:** Build a fast, persistent local vector store that fits comfortably within Render's 512 MB RAM limit.
- **Exit Criteria:**
  - ChromaDB collection persists at `data/chroma/` with 3,000 indexed documents and metadata.
  - Peak memory usage during embedding and querying stays well under 512 MB.

---

## Phase 4: Retrieval

- **Task:** Implement two-step hybrid retrieval in `src/retrieval.py`:
  1. **Deterministic filter extraction:** Parse natural-language queries for facts (`language` with `$in` support, `type`, `era`/`release_year`), `free_to_watch`, `runtime_min`, `platforms`, `watch_with`, and `certification_in` (excluding `A` for family queries).
  2. **ChromaDB search + post-filtering:** Embed the vibe query with `BAAI/bge-small-en-v1.5`, query `movie_buddy_titles` with `where` filters (`n_results=20`), post-filter substring fields (`platforms`, `watch_with`), and return up to 5 picks with similarity scores.
  3. **Zero-match handling:** When nothing matches, explicitly say so and suggest which filter to relax. (No LLM integration yet.)
- **Goal:** Accurately retrieve up to 5 relevant, in-dataset candidates for any natural-language request.
- **Exit Criteria:**
  - Queries with combined vibe + metadata filters return relevant candidates from ChromaDB.
  - Queries with overly strict filters return a helpful filter-relaxation suggestion instead of hallucinated results.

---

## Phase 5: Generation with Groq

- **Task:** Connect the **Groq free tier** using `openai/gpt-oss-20b` (`temperature=0.2`, `max_tokens=500`) in `src/generation.py` (remote API, zero local RAM overhead). Format retrieved candidates from `src/retrieval.py` into up to 5 structured recommendations, including: title, movie/series, year, language, runtime/seasons, rating, one-line hook, why it matches, India streaming availability (platform, access type, checked date), and TMDB link. Enforce strict grounding in the system prompt so it recommends only retrieved titles and states when nothing matches.
- **Goal:** Generate natural, concise, grounded responses in under 5 seconds (once warm) using only retrieved context.
- **Exit Criteria:**
  - Groq API (`openai/gpt-oss-20b`, `temperature=0.2`, `max_tokens=500`) returns formatted recommendations strictly from the retrieved ChromaDB context.
  - Warm end-to-end response time is under 5 seconds.

---

## Phase 6: Guardrails

- **Task:** Implement plain-Python input/output guardrails in `src/guardrails.py` (no extra libraries or paid services) paired with the grounded `SYSTEM_PROMPT`:
  - **Pre-retrieval (`check_input`):** Reject empty input, refuse piracy/torrent/free-download requests (suggesting legal platforms), block prompt-injection attempts, and decline non-movie/series queries.
  - **Post-LLM (`check_output`):** Verify the generated response stays grounded in `retrieved_titles` (falling back to a deterministic summary of retrieved titles if empty or ungrounded).
- **Goal:** Ensure safe, accurate, policy-compliant responses across adversarial and out-of-scope inputs.
- **Exit Criteria:**
  - Out-of-scope, piracy, spoiler, and prompt-injection test cases are handled according to the rules in [problemStatement.md](file:///c:/Users/Lenovo/OneDrive/Desktop/movie%20buddy/docs/problemStatement.md).

---

## Phase 7: UI

- **Task:** Connect `ui/index.html` to a lightweight FastAPI server (`src/app.py`) that serves `ui/index.html` at `GET /`, `GET /health`, and `POST /api/recommend` (accepting `{ "query": "..." }` and returning `{ "answer": "...", "results": [...] }`), wiring Phase 4 retrieval, Phase 5 Groq generation, and Phase 6 guardrails end-to-end. Lazy-load the embedding model on the first request so the server binds to `0.0.0.0:$PORT` immediately.
- **Goal:** Deliver a clean, responsive UI that makes discovering and filtering titles effortless.
- **Exit Criteria:**
  - All UI elements (welcome message, 4 example prompts, chat box, result cards, attribution footer) render and function end-to-end via `POST /api/recommend`.

---

## Phase 8: Testing

- **Task:** Create and run a suite of **20 test questions** covering vibe queries, multi-filter queries, `"more like <title>"`, empty-match filter relaxation, piracy refusals, prompt injection, and non-movie/series queries. Measure warm response latency.
- **Goal:** Verify functional correctness, guardrail compliance, and `< 5s` warm latency.
- **Exit Criteria:**
  - All 20 test questions pass.
  - Warm response time is consistently under 5 seconds.

---

## Phase 9: Deploy on Render

- **Task:** Push the repository (including `data/chroma/` and `data/processed/`, while excluding `.env` and `.venv/`) to GitHub (`https://github.com/shravanthc/movie-buddy-.git`). Configure a **Render free web service** (512 MB RAM) with start command `uvicorn src.app:app --host 0.0.0.0 --port $PORT`, set `GROQ_API_KEY` and config env vars in Render's dashboard, and deploy using the committed ChromaDB store.
- **Goal:** Make Movie Buddy publicly accessible on a live Render URL within free-tier resource limits.
- **Exit Criteria:**
  - App is live on a public Render link.
  - No out-of-memory crashes under 512 MB RAM.
  - Live smoke tests pass with warm responses under 5 seconds.
