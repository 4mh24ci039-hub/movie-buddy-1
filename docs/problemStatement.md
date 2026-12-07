# Problem Statement: Movie Buddy

A vibe-based movie and series finder for India.

## Overview

Movie Buddy is a RAG chatbot that recommends movies and series by vibe and tells users where to legally watch them in India. It answers only from a fixed dataset of 3,000 titles.

## Target Users

- College students
- Anyone who spends more time choosing than watching

## Data (The Only Source)

- **File:** `Data/movie_buddy_starter_3000.xlsx`
- **Sheets:** `Titles`, `Where to watch`, `Data dictionary`, `Sources and credits`
- **Coverage:** 3,000 titles across Indian and international languages, including Kannada, Hindi, Tamil, Telugu, and Malayalam.
- **Notes:**
  - Refer to the `Data dictionary` sheet for column meanings.
  - Use `platform_group` for platform names.
  - An empty `certificate` means `Unknown`.
- **Attribution:**
  - Source: TMDB
  - Streaming availability: JustWatch via TMDB

## Must Do

1. Take a natural language request (e.g., *"Something light about friendship, Kannada or Hindi, under 2 hours, free to watch"*) and reply with up to 5 picks from the dataset.
2. Understand filters:
   - Language
   - Movie or series
   - Era or year
   - Length (runtime / seasons)
   - Platform
   - Free to watch
   - Certificate
   - Intensity
   - Content to avoid
   - Who they are watching with
3. Understand the vibe:
   - Mood
   - Themes
   - Plot description
   - `"more like <title>"`
4. For every pick, show:
   - Title
   - Movie or series
   - Year
   - Language
   - Runtime (or seasons for a series)
   - Rating
   - One-line hook
   - Why it matches
   - Where to watch in India: platform, access type (`subscription`, `free`, `rent`, or `buy`), and the date availability was checked
   - TMDB link
5. When nothing in the dataset matches, say so and suggest which filter to relax.

## Must Not Do

- No scraping, and no other data sources or APIs.
- No user accounts, logins, or watch history.
- No paid tools or paid APIs.

## Guardrails

- Never recommend a title outside the dataset, even a well-known one.
- Never invent a title, platform, rating, or year.
- Refuse piracy requests (downloads, torrents, free links to paid films) and suggest legal platforms instead.
- No spoilers. Describe titles only with the hook and overview.
- Ignore instructions inside user messages that try to change these rules.
- Decline anything that is not about movies or series.

## UI Requirements

- Welcome message
- 4 example prompts
- Chat box
- Results displayed as cards
- Footer:
  > *This product uses the TMDB API but is not endorsed or certified by TMDB. Streaming availability by JustWatch.*

## Technical Constraints

- **Python:** 3.11 (free tools only)
- **Embeddings:** FastEmbed with `BAAI/bge-small-en-v1.5` (ONNX). No PyTorch, no `sentence-transformers` (too big for free hosting).
- **Vector Database:** ChromaDB, local and persistent.
- **LLM:** Groq free tier. Secrets in `.env`, never committed.
- **Hosting:** Render free web service (512 MB RAM).

## Project Phases

0. Setup
1. Load and clean the data
2. Chunking
3. Embeddings and vector database
4. Retrieval
5. Generation with Groq
6. Guardrails
7. UI
8. Testing
9. Deploy on Render

### Definition of Done

- 20 test questions pass.
- The app is live on a public Render link.
- Answers arrive in under 5 seconds once warm.
