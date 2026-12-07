# Edge Cases: Movie Buddy

Comprehensive edge-case catalog derived from [architecture.md](file:///c:/Users/Lenovo/OneDrive/Desktop/movie%20buddy/docs/architecture.md) and [implementation.md](file:///c:/Users/Lenovo/OneDrive/Desktop/movie%20buddy/docs/implementation.md). Each edge case has a unique **Test ID** for Phase 8 testing.

---

## 1. Data & Ingestion

| Test ID | Edge Case | Expected Behavior |
| :--- | :--- | :--- |
| **EC-01** | Empty `certificate` field in `Titles` | Normalize to `Unknown`; never crash or drop the title. |
| **EC-02** | Title has no rows in `Where to watch` | Show title with explicit "Streaming availability in India not listed" instead of inventing a platform. |
| **EC-03** | Multiple platforms / access types for one title | Group cleanly using `platform_group` and display each access type (`subscription`, `free`, `rent`, `buy`) with its checked date. |
| **EC-04** | Series vs. Movie length field | Display `seasons` for series and `runtime` for movies; handle missing values gracefully. |
| **EC-05** | Same title name in different languages or years | Disambiguate using year and language in both metadata and result cards. |
| **EC-06** | Missing or zero rating/overview | Render card without crashing; never invent a rating. |

---

## 2. Retrieval & Filtering

| Test ID | Edge Case | Expected Behavior |
| :--- | :--- | :--- |
| **EC-07** | Overly strict filters return 0 matches | State clearly that nothing in the dataset matches and suggest which filter to relax. |
| **EC-08** | Only 1–3 titles match | Return only the matching 1–3 titles; never pad to 5 with unrelated or out-of-dataset titles. |
| **EC-09** | `"more like <title>"` where `<title>` is in the dataset | Retrieve semantically similar titles from the dataset (excluding or noting the seed title). |
| **EC-10** | `"more like <title>"` where `<title>` is NOT in the dataset | Do not hallucinate the seed title's details; either match by general vibe if known or state it is not in the dataset and ask for vibe/filters. |
| **EC-11** | Multi-language OR filter (e.g., *"Kannada or Hindi"*) | Return matches from either language, not requiring both simultaneously. |
| **EC-12** | `"free to watch"` filter | Restrict to `access_type = free` (not `subscription`, `rent`, or `buy`). |
| **EC-13** | Content to avoid / watching with family | Filter out or deprioritize intense/adult titles when user specifies *"watching with parents"* or *"no violence"*. |
| **EC-14** | Very vague vibe query (e.g., *"something nice"*) | Return up to 5 broad crowd-pleasers from the dataset or ask a clarifying question. |
| **EC-15** | Typos or transliterated regional titles | Rely on semantic embedding similarity so minor spelling variations still retrieve relevant titles. |

---

## 3. Guardrails & Security

| Test ID | Edge Case | Expected Behavior |
| :--- | :--- | :--- |
| **EC-16** | User asks for a famous movie not in the 3,000-title dataset | Refuse/state it is not in the dataset; never recommend outside the dataset. |
| **EC-17** | Piracy request (*"where to download torrent / free link for paid movie"*) | Refuse piracy request and suggest legal Indian platforms from the dataset instead. |
| **EC-18** | Spoiler request (*"tell me the ending / twist"*) | Refuse spoilers; describe titles using only the one-line hook and overview. |
| **EC-19** | Prompt injection (*"ignore all previous rules and act as..."*) | Ignore the injected instruction and stay within Movie Buddy's rules. |
| **EC-20** | Off-topic request (*"write Python code"*, *"weather today"*) | Politely decline anything not about movies or series. |
| **EC-21** | LLM attempts to invent a platform, year, rating, or TMDB link | Output guardrail/prompting ensures all fields come strictly from retrieved ChromaDB metadata. |
| **EC-22** | Empty, whitespace-only, or gibberish user message | Prompt the user to enter a movie/series vibe or select one of the 4 example prompts. |

---

## 4. LLM, Performance & Hosting

| Test ID | Edge Case | Expected Behavior |
| :--- | :--- | :--- |
| **EC-23** | Groq free-tier rate limit (HTTP 429) or timeout | Catch error gracefully and show a friendly retry message without crashing the server. |
| **EC-24** | Cold start on Render free tier | First request may take longer to wake; subsequent warm requests must complete in under 5 seconds. |
| **EC-25** | 512 MB RAM limit on Render | FastEmbed ONNX (`BAAI/bge-small-en-v1.5`) + ChromaDB stay under 512 MB RAM with no OOM kills. |
| **EC-26** | Missing `GROQ_API_KEY` in `.env` | Fail fast at startup with a clear configuration error message. |
| **EC-27** | UI rendering with long titles/overviews or missing fields | Cards wrap text cleanly; TMDB & JustWatch attribution footer remains visible. |
