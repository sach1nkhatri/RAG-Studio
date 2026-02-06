# Integration of Tools and Technologies in RAG System Design and Development

---

## Step A: Repo Map and Detected Routes

### Repo Map (Paths)

| Category | Path |
|----------|------|
| README | *Not found at project root* |
| Frontend package | `frontend/package.json` |
| Database package | `database/package.json` |
| Backend deps | `backend/requirements.txt` |
| Config templates | `backend/.env.example`, `database/.env.example`, `frontend/.env.example` |
| Backend entry | `backend/app.py` |
| Database service entry | `database/server.js` |
| Frontend entry | `frontend/src/main.jsx`, `frontend/src/App.jsx` |
| Backend config | `backend/config/settings.py` |
| RAG engine | `backend/rag/rag_engine.py` |
| Embedder | `backend/rag/embedder.py` |
| Vectorstore | `backend/rag/vectorstore.py` |
| Extractor | `backend/rag/extractor.py` |
| Pipeline runner | `backend/rag/pipeline/runner.py` |
| Pipeline stages | `backend/rag/pipeline/stages.py` |
| Pipeline config | `backend/rag/pipeline/config.py` |
| Pipeline checkpoint | `backend/rag/pipeline/checkpoint.py` |
| Auth routes | `database/routes/authRoutes.js` |
| Bot routes | `database/routes/botRoutes.js` |
| Document routes | `database/routes/docRoutes.js` |
| Chat routes | `database/routes/chatRoutes.js` |
| Ingestion job routes | `database/routes/ingestionJobRoutes.js` |
| Rate limiting | `backend/utils/rate_limit.py` |
| Frontend API client | `frontend/src/api/client.js`, `frontend/src/api/ragService.js` |
| Frontend socket | `frontend/src/sockets/socket.js` |

### Detected Endpoints

| Service | Method | Path | Purpose |
|---------|--------|------|---------|
| AI Backend | GET | `/health` | Health check |
| AI Backend | GET | `/health?deep=true` | Deep health (LM Studio, FAISS, DB) |
| AI Backend | POST | `/ingest/start` | Start ingestion pipeline |
| AI Backend | GET | `/ingest/status/<job_id>` | Get job status |
| AI Backend | POST | `/ingest/retry/<job_id>` | Retry failed job |
| AI Backend | POST | `/ingest/cancel/<job_id>` | Cancel job |
| AI Backend | POST | `/vectorize` | Legacy: fast ingestion |
| AI Backend | POST | `/query` | RAG query (SSE stream) |
| AI Backend | GET | `/documents/<id>/artifacts` | Document artifacts |
| AI Backend | POST | `/documents/<id>/reprocess` | Reprocess document |
| DB Service | GET | `/health` | Health check |
| DB Service | POST | `/auth/register` | Register user |
| DB Service | POST | `/auth/login` | Login |
| DB Service | GET | `/auth/me` | Current user |
| DB Service | GET/PUT/DELETE | `/bots`, `/bots/:id` | Bot CRUD |
| DB Service | GET/POST/PUT/DELETE | `/documents`, `/documents/:id`, `/documents/bot/:botId` | Document CRUD |
| DB Service | GET/POST/PUT/DELETE | `/ingestion-jobs`, `/ingestion-jobs/:jobId` | Job CRUD |
| DB Service | GET/PUT | `/bots/:botId/chat` | Chat load/save |
| LM Studio | POST | `/v1/embeddings` | Embedding generation |
| LM Studio | POST | `/v1/chat/completions` | Chat completion (stream) |

---

## 1. System Overview

The system is a Retrieval-Augmented Generation (RAG) application that allows users to upload documents, configure bots, and ask questions grounded in uploaded content. It consists of a React frontend, a Flask-based AI backend that orchestrates ingestion and query, a Node.js/Express database service backed by MongoDB, and an external LLM server (LM Studio) that provides embeddings and chat completions.

Integration in this context refers to the coordination of these four layers: (1) the frontend calls the database service for authentication, bots, documents, and jobs; (2) the frontend calls the AI backend for file upload, ingestion control, and query streaming; (3) the AI backend calls the database service to create and update documents and ingestion jobs; and (4) the AI backend calls LM Studio for embeddings and chat generation. Data flows from uploaded files through extraction, chunking, embedding, and FAISS indexing, then at query time through retrieval, prompt assembly, and streaming response generation.

---

## 2. Technology Stack Summary

| Layer | Technology | Purpose | Evidence |
|-------|------------|---------|----------|
| Frontend | React 18 | UI and routing | `frontend/package.json` — `"react": "^18.3.1"` |
| Frontend | Vite | Build tooling | `frontend/package.json` — `"vite": "^5.2.0"` |
| Frontend | Axios | HTTP client | `frontend/package.json` — `"axios": "^1.6.7"` |
| Frontend | Socket.IO Client | Real-time ingestion progress | `frontend/package.json` — `"socket.io-client": "^4.7.5"`; `frontend/src/sockets/socket.js` |
| Frontend | React Markdown | Render AI responses | `frontend/package.json` — `"react-markdown": "^9.0.1"` |
| AI Backend | Flask | HTTP API and routing | `backend/requirements.txt` — `flask>=3.0.0`; `backend/app.py` |
| AI Backend | Flask-SocketIO | Progress events | `backend/requirements.txt`; `backend/app.py` line 42 |
| AI Backend | Requests | HTTP to LM Studio and DB | `backend/requirements.txt`; `backend/rag/embedder.py`, `backend/app.py` |
| AI Backend | NumPy | Embedding arrays | `backend/requirements.txt`; `backend/rag/vectorstore.py` |
| AI Backend | FAISS (CPU) | Vector similarity search | `backend/requirements.txt` — `faiss-cpu>=1.7.4`; `backend/rag/vectorstore.py` line 9 |
| AI Backend | PyPDF2 | PDF text extraction | `backend/requirements.txt`; `backend/rag/extractor.py` line 5 |
| Database Service | Express | REST API | `database/package.json` — `"express": "^4.18.2"` |
| Database Service | Mongoose | MongoDB ODM | `database/package.json`; `database/server.js` |
| Database Service | JWT (jsonwebtoken) | Auth tokens | `database/package.json`; `database/routes/authRoutes.js` line 9 |
| External LLM | LM Studio | Embeddings and chat | `backend/.env.example` — `LM_STUDIO_URL`; `backend/rag/embedder.py` line 88; `backend/rag/rag_engine.py` line 155 |

---

## 3. Integration Architecture

The system has four main components: the **Frontend** (React, Vite), the **AI Backend** (Flask), the **Database Service** (Node.js/Express), and the **LLM Server** (LM Studio). The frontend runs in the browser and communicates with both the database service and the AI backend. The AI backend orchestrates ingestion and query, calls the database service for metadata, and delegates embedding and generation to LM Studio.

Ports are configurable via environment variables: the database service defaults to port 4000 (`database/.env.example` — `PORT=4000`), the AI backend to 5001 (`backend/.env.example` — `PORT=5001`), and LM Studio typically runs on 1234 (secret removed for security; URL redacted in `.env.example`).

```
                    ┌─────────────────────────────────────────────────────────┐
                    │                     Frontend (Browser)                   │
                    │  VITE_BACKEND_URL (default :5001)  VITE_DB_URL (:4000)   │
                    └───────────────┬─────────────────────┬───────────────────┘
                                    │                     │
                         HTTP + JWT │                     │ HTTP + JWT
                         Socket.IO  │                     │
                                    ▼                     ▼
┌───────────────────┐    ┌─────────────────────┐    ┌─────────────────────────┐
│  LM Studio        │    │  AI Backend (Flask) │    │  Database Service       │
│  [REDACTED]:1234  │◄───│  localhost:5001     │───►│  localhost:4000         │
│  /v1/embeddings   │    │  /ingest/*, /query  │    │  /bots, /documents,     │
│  /v1/chat/...     │    │  (JWT forwarded)    │    │  /ingestion-jobs, /chat │
└───────────────────┘    └─────────────────────┘    └───────────┬─────────────┘
                                                                │
                                                                ▼
                                                    ┌─────────────────────────┐
                                                    │  MongoDB (MONGO_URI)    │
                                                    │  default: /rag          │
                                                    └─────────────────────────┘
```

---

## 4. RAG Pipeline Integration (Ingestion)

Ingestion is implemented as a staged pipeline with checkpointing and retry support. The pipeline runs in a background thread (`backend/rag/pipeline/runner.py` — `run_pipeline_in_background`) and executes stages in order.

### Stage Order and Artefacts

| Stage | File | Function | Produced Artefact |
|-------|------|----------|-------------------|
| extract | `backend/rag/pipeline/stages.py` | `stage_extract` | `extracted_text.txt` |
| clean | `backend/rag/pipeline/stages.py` | `stage_clean` | `cleaned_text.txt` |
| chunk | `backend/rag/pipeline/stages.py` | `stage_chunk` | `chunks.jsonl` |
| embed | `backend/rag/pipeline/stages.py` | `stage_embed` | `embeddings.npy` |
| index | `backend/rag/pipeline/stages.py` | `stage_index` | `*.index`, `*.index.meta.json` |
| summarize | `backend/rag/pipeline/stages.py` | `stage_summarize` (line 491) | `doc_summary.md` |
| document_guide | `backend/rag/pipeline/stages.py` | `stage_document_guide` (line 586) | Document guide for retrieval |
| topics | `backend/rag/pipeline/stages.py` | `stage_topics` (line 655) | Topics for auto-prompt |
| finalize | `backend/rag/pipeline/stages.py` | `stage_finalize` | Bot index path update, document status |

**Extract** (`stage_extract`, line 49): Uses `extract_text` from `backend/rag/extractor.py`, which supports PDF (PyPDF2), JSON (flattened to text), and plain text (.txt, .md, .rtf, .csv). Writes `artifacts/extracted_text.txt`.

**Clean** (`stage_clean`, line 100): Normalises whitespace and line breaks, writes `cleaned_text.txt`.

**Chunk** (`stage_chunk`, line 150): Uses `chunk_text` from `backend/rag/chunker.py` with `chunk_size`, `overlap`, and `chunk_strategy` from pipeline config. Outputs `chunks.jsonl` with `{chunk_id, text}` per line.

**Embed** (`stage_embed`, line 224): Calls LM Studio `/v1/embeddings` via the embedder (`backend/rag/embedder.py` line 88). Saves vectors to `embeddings.npy`.

**Index** (`stage_index`): Builds a FAISS `IndexFlatL2` via `build_faiss_index` (`backend/rag/vectorstore.py` line 9), saves index and metadata. Supports merging with an existing index when appending documents.

**Checkpointing and Retry** (`backend/rag/pipeline/checkpoint.py`): Checkpoints are stored as `{job_id}.json` in the jobs directory. `load_checkpoint` and `save_checkpoint` allow resuming from the last completed stage. The runner calls `save_checkpoint` after each stage and uses `load_checkpoint` on start to determine where to continue (`backend/rag/pipeline/runner.py` lines 76–90).

---

## 5. Query-Time Integration

Query flow is implemented in `backend/rag/rag_engine.py` and `backend/app.py`.

**Query embedding**: The question is embedded via `self.embedder.embed_texts([question])` (`rag_engine.py` line 245), which POSTs to LM Studio `/v1/embeddings` (`embedder.py` line 88).

**Retrieval**: FAISS search is performed with `search(index, query_vec, top_k=...)` (`rag_engine.py` line 275; `vectorstore.py` line 41). Retrieval supports basic (chunk-level) and hierarchical (section-then-chunk) modes. Section metadata is loaded from `{index_path}.sections.meta.json` when hierarchical mode is used.

**Configuration**:
- `top_k`: Default 2 in `app.py` (line 782), overridable in request body; also defined per compute mode in `backend/rag/pipeline/config.py` (e.g. `top_k: 5` for fast, balanced, deep).
- `chunk_size`, `overlap`: Per compute mode in `config.py` (e.g. fast: 800/60, balanced: 650/80, deep: 450/120). Overridable via `CHUNK_SIZE` and `CHUNK_OVERLAP` env vars (`config.py` lines 49–56).
- `chunk_strategy`: `CHUNK_STRATEGY` env var, values `semantic` or `simple` (`config.py` line 59).
- `max_context_chars`: 12000 in `app.py` (line 847) to fit system prompt and context within token limits.

**Prompt assembly**: `_build_prompt` in `rag_engine.py` (line 119) truncates system prompt and context to ~8500 tokens. Context is formatted as `[{chunk_id}] {text}` per chunk (line 324).

**Streaming (SSE)**: The `/query` route returns `Response(event_stream(), headers={...})` with `Content-Type: text/event-stream` (`app.py` lines 861–877). Events are `data: {json}\n\n` with types `meta`, `token`, and `done`. LM Studio responses are parsed by `_parse_lm_studio_line` (line 750), which extracts `delta.content` from each SSE chunk.

**Frontend consumption**: `streamQuery` in `frontend/src/api/ragService.js` (line 82) uses `fetch` with `resp.body.getReader()`, splits on `\n\n`, parses `data:` lines as JSON, and invokes `onEvent` for each event. The chat page accumulates tokens and updates the UI accordingly (`frontend/src/chat/pages/ChatPage.jsx`).

---

## 6. Communication Patterns

**Frontend → Database Service**: All requests use `dbClient` from `frontend/src/api/client.js`, which attaches `Authorization: Bearer ${token}` from `localStorage.getItem('token')`. Endpoints: `/auth/login`, `/auth/register`, `/bots`, `/documents`, `/ingestion-jobs`, `/bots/:botId/chat`, etc.

**Frontend → AI Backend**: Uses `backendClient` with the same JWT. Endpoints: `/ingest/start`, `/ingest/status`, `/vectorize`, `/query`, `/documents/:id/artifacts`. For ingestion progress, the frontend connects via Socket.IO (`frontend/src/sockets/socket.js`) to `VITE_BACKEND_URL` and subscribes to `ingest_progress` and `vectorize_progress` (`frontend/src/upload/pages/UploadPage.jsx` lines 66–71).

**AI Backend → Database Service**: Uses `_db_service_headers` (`backend/app.py` line 212): if a JWT is present (from the incoming request), it sends `Authorization: Bearer {jwt}`; otherwise it sends `X-SERVICE-KEY: {DB_SERVICE_KEY}` for backward compatibility. DB_SERVICE_KEY is configured in `.env.example` (secret removed for security).

**AI Backend → LM Studio**: Direct HTTP with no auth. Embeddings: POST to `{base_url}/v1/embeddings` (`embedder.py` line 88). Chat: POST to `{base_url}/v1/chat/completions` with `stream: true` (`rag_engine.py` line 155).

```
Frontend                AI Backend              DB Service           LM Studio
   |                         |                       |                    |
   |--POST /ingest/start---->|                       |                    |
   |  (JWT)                  |--POST /ingestion-jobs->|                    |
   |                         |  (JWT or X-SERVICE-KEY)|                    |
   |                         |                       |                    |
   |<--socket: ingest_progress|                       |                    |
   |                         |                       |                    |
   |--POST /query----------->|                       |                    |
   |  (JWT)                  |--GET /bots/:id-------->|                    |
   |                         |  (JWT)                |                    |
   |                         |--POST /v1/embeddings----------------------->|
   |                         |--POST /v1/chat/completions (stream)-------->|
   |<--SSE: meta, token, done|                       |                    |
```

---

## 7. Security and Responsible Integration

**JWT usage**: Tokens are issued on login/register in `database/routes/authRoutes.js` via `jwt.sign({ userId }, JWT_SECRET, { expiresIn: '7d' })` (line 9). Verification uses `jwt.verify(token, JWT_SECRET)` (line 18). The `authenticate` middleware is applied to bot, document, ingestion job, and chat routes (`botRoutes.js` line 8, `docRoutes.js` line 9, etc.).

**Service-to-service auth**: The AI backend sends either the user's JWT or `X-SERVICE-KEY` when calling the database service (`backend/app.py` line 218). The database service's `authenticate` middleware checks only `Authorization: Bearer {token}`; X-SERVICE-KEY verification in the database service was not found in the codebase. See Unverified section.

**File upload**: `MAX_CONTENT_LENGTH` is set from `MAX_UPLOAD_MB` (default 25 MB) (`backend/app.py` line 39; `backend/config/settings.py` line 35). Allowed extensions: `.pdf`, `.txt`, `.md`, `.rtf`, `.csv`, `.json` (`config/settings.py` line 36). Validation is done in `_allowed_file` (`app.py` line 146) and `secure_filename` is used for storage.

**Rate limiting**: Implemented in `backend/utils/rate_limit.py`. Ingestion: 5 requests per 60 seconds per IP (`rate_limiter_ingest`). Query: 30 requests per 60 seconds per IP (`rate_limiter_query`). Applied in `app.py` for `/ingest/start` (line 595) and `/query` (line 766).

**Limitations**: The `/query` and `/ingest/*` endpoints require a JWT (lines 603, 791); unauthenticated access is rejected. LM Studio has no authentication in this setup and is assumed to run in a trusted network. CORS is enabled on the backend (`app.py` line 40) and database service (`database/server.js` line 14).

---

## 8. Reproducibility Notes

**Local run (high-level)**:
1. Start MongoDB (for `MONGO_URI`).
2. Start LM Studio, load embedding and chat models matching `LM_STUDIO_EMBED_MODEL` and `LM_STUDIO_CHAT_MODEL`.
3. Start database service: `cd database && npm install && npm run dev`.
4. Start AI backend: `cd backend && pip install -r requirements.txt && python app.py` (or equivalent).
5. Start frontend: `cd frontend && npm install && npm run dev`.

**Required environment variables (names only)**:
- Backend: `LM_STUDIO_URL`, `LM_STUDIO_CHAT_MODEL`, `LM_STUDIO_EMBED_MODEL`, `DB_SERVICE_URL`, `DB_SERVICE_KEY` (optional), `PORT`, `LOG_LEVEL`, `MAX_UPLOAD_MB`, `CHUNK_SIZE`, `CHUNK_OVERLAP`, `CHUNK_STRATEGY`.
- Database: `MONGO_URI`, `PORT`, `JWT_SECRET`, `DB_SERVICE_KEY` (optional).
- Frontend: `VITE_BACKEND_URL`, `VITE_DB_URL`.

**Known considerations**: LM Studio must be running and models loaded before ingestion or query. FAISS indexes and pipeline artefacts are stored under `backend/data/`. The database service uses JWT; ensure `JWT_SECRET` is consistent across restarts.

---

## 9. Unverified / Needs Confirmation

- **X-SERVICE-KEY verification in database service**: The backend sends `X-SERVICE-KEY` when no JWT is available, but the database `authenticate` middleware in `database/routes/authRoutes.js` checks only the Bearer token. Confirm whether a separate middleware accepts `X-SERVICE-KEY` for service-to-service calls, or if all DB requests from the backend are expected to carry a user JWT.
- **ChromaDB / other vector stores**: Grep found no references to ChromaDB; only FAISS is used (`backend/rag/vectorstore.py`).
- **Additional ingestion stages**: Document guide and topics stages are referenced in `stages.py`; exact file paths for their outputs should be confirmed in `backend/rag/pipeline/stages.py` and related modules.
- **Ingestion job route ordering**: In `database/routes/ingestionJobRoutes.js`, `GET /ingestion-jobs/:jobId` (line 51) is declared before `GET /ingestion-jobs/bot/:botId` (line 61). Express matches routes in order; a request to `/ingestion-jobs/bot/xyz` may match the first route with `jobId=bot`. The more specific route should be declared first.
