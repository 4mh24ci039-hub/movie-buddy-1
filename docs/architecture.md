# Architecture: Movie Buddy

A vibe-based movie and series finder for India, built as a two-stage RAG system: **Offline Ingestion** and **Online Retrieval**.

---

## High-Level System Overview

```mermaid
flowchart LR
    subgraph Offline["Offline Ingestion"]
        XLSX["Data/movie_buddy_starter_3000.xlsx<br/>(Titles + Where to watch)"] --> Clean["Load & Clean<br/>(Python 3.11)"]
        Clean --> Chunk["Chunk & Format<br/>(Title + Vibe + Metadata)"]
        Chunk --> Embed["FastEmbed ONNX<br/>(BAAI/bge-small-en-v1.5)"]
        Embed --> Chroma[("ChromaDB<br/>(Local & Persistent)")]
    end

    subgraph Online["Online Retrieval"]
        User["User Query<br/>(Natural Language)"] --> Parse["Query & Filter<br/>Extraction"]
        Parse --> Retrieve["ChromaDB Search<br/>(Vibe + Metadata Filters)"]
        Chroma -.-> Retrieve
        Retrieve --> GuardIn["Input & Context<br/>Guardrails"]
        GuardIn --> LLM["Groq Free Tier<br/>(Generation)"]
        LLM --> GuardOut["Output Guardrails<br/>(Dataset-only, No Spoilers)"]
        GuardOut --> UI["Chat UI Cards<br/>(Up to 5 Picks + Footer)"]
    end
```

---

## 1. Offline Ingestion

Runs once (or whenever the starter workbook updates) to build the local persistent vector store without exceeding the 512 MB RAM limit on Render.

### Pipeline Steps

1. **Load & Clean (`Titles` & `Where to watch`)**
   - Read `Data/movie_buddy_starter_3000.xlsx` (`Titles`, `Where to watch`, `Data dictionary`, `Sources and credits`).
   - Use `platform_group` for platform names.
   - Normalize empty `certificate` values to `Unknown`.
   - Join streaming availability in India (platform, access type: `subscription`, `free`, `rent`, `buy`, and checked date) to each title.
2. **Chunking**
   - Represent each of the 3,000 titles as a structured document combining searchable text (title, hook/overview, mood, themes, language, era/year, runtime/seasons) with filterable metadata (language, type, year, runtime, `platform_group`, access type, certificate).
3. **Embeddings & Vector Store**
   - Generate embeddings using **FastEmbed** with `BAAI/bge-small-en-v1.5` (ONNX runtime; no PyTorch or `sentence-transformers`).
   - Persist vectors and metadata in **ChromaDB** locally on disk.

```mermaid
flowchart TD
    A["Excel Workbook<br/>(3,000 Titles)"] --> B["Clean & Join<br/>(platform_group, Unknown cert)"]
    B --> C["Build Title Chunks<br/>(Text + Filter Metadata)"]
    C --> D["FastEmbed ONNX<br/>(BAAI/bge-small-en-v1.5)"]
    D --> E[("ChromaDB<br/>Persistent Store")]
```

---

## 2. Online Retrieval & Generation

Handles live user requests in under 5 seconds (once warm) on Render's free web service (512 MB RAM).

### Pipeline Steps

1. **Query & Filter Understanding**
   - Parse natural language requests for:
     - **Filters:** language (Kannada, Hindi, Tamil, Telugu, Malayalam, international), movie or series, era/year, length, platform, free to watch, certificate, intensity, content to avoid, and viewing company.
     - **Vibe:** mood, themes, plot description, and `"more like <title>"`.
2. **Retrieval**
   - Embed the query with `BAAI/bge-small-en-v1.5` (ONNX) and query **ChromaDB** using semantic similarity + metadata filters.
   - If nothing matches, return a clear message suggesting which filter to relax.
3. **Generation (Groq Free Tier)**
   - Pass only retrieved dataset records to the Groq LLM to generate up to 5 picks.
   - Each pick includes: title, movie/series, year, language, runtime/seasons, rating, one-line hook, why it matches, India streaming availability (platform, access type, checked date), and TMDB link.
4. **Guardrails**
   - **Dataset-only:** Never recommend or invent a title, platform, rating, or year outside the 3,000-title dataset.
   - **Anti-piracy:** Refuse download/torrent/free-link requests for paid titles and suggest legal platforms instead.
   - **No spoilers:** Describe titles using only the hook and overview.
   - **Prompt injection & scope:** Ignore instructions attempting to override rules; decline non-movie/series requests.
5. **UI**
   - Welcome message, 4 example prompts, chat box, results rendered as cards, and required TMDB/JustWatch attribution footer.

```mermaid
flowchart TD
    Q["User Message"] --> Scope{"About movies<br/>or series?"}
    Scope -- "No" --> Decline["Decline Politely"]
    Scope -- "Yes" --> Piracy{"Piracy / Torrent<br/>Request?"}
    Piracy -- "Yes" --> Legal["Refuse & Suggest<br/>Legal Platforms"]
    Piracy -- "No" --> Search["ChromaDB Retrieval<br/>(Vibe + Filters)"]
    Search --> Match{"Matches<br/>Found?"}
    Match -- "No" --> Relax["Suggest Relaxing<br/>a Filter"]
    Match -- "Yes" --> Groq["Groq LLM<br/>(Format Up to 5 Picks)"]
    Groq --> Cards["Render Result Cards<br/>(+ TMDB/JustWatch Footer)"]
```

---

## 3. Technical Constraints & Deployment

| Component | Choice | Reason / Constraint |
| :--- | :--- | :--- |
| **Runtime** | Python 3.11 | Free tools only |
| **Embeddings** | FastEmbed (`BAAI/bge-small-en-v1.5`, ONNX) | Fits 512 MB RAM; no PyTorch / `sentence-transformers` |
| **Vector DB** | ChromaDB (local & persistent) | Zero external DB cost |
| **LLM** | Groq free tier | Fast inference (`< 5s` warm); API key in `.env` |
| **Hosting** | Render free web service | 512 MB RAM limit; public URL |
