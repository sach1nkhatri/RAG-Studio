# RAG Studio

A document AI assistant that lets you upload documents, create bots, and ask questions grounded in your uploaded content. The system uses Retrieval-Augmented Generation (RAG): it retrieves relevant text chunks from your documents and feeds them to a language model so answers are based on your data only.

---

## Project Structure

The project has three main folders that must run together:

| Folder | Role |
|--------|------|
| `database` | Node.js/Express service. Handles user authentication, bots, documents, ingestion jobs, and chat history. Uses MongoDB. |
| `backend` | Python/Flask service. Runs the ingestion pipeline (extract, chunk, embed, index) and the query flow. Connects to LM Studio for embeddings and chat. |
| `frontend` | React/Vite application. The user interface for uploading documents, chatting with bots, and managing settings. |

A fourth component, **LM Studio**, must run separately on your machine. It hosts the embedding model and chat model. The backend talks to LM Studio over HTTP.

---

## How It Works

### Ingestion Pipeline

When you upload a document, the backend runs a staged pipeline:

1. **Extract** – Reads text from the file (PDF, Markdown, text, CSV, or JSON).
2. **Clean** – Normalises whitespace and line breaks.
3. **Chunk** – Splits text into smaller segments with configurable size and overlap.
4. **Embed** – Sends each chunk to LM Studio to get vector embeddings.
5. **Index** – Builds a FAISS index for fast similarity search.
6. **Summarise** – Generates document summary (if compute mode allows).
7. **Document guide** – Produces retrieval hints for better context at query time.
8. **Topics** – Extracts topic labels for auto-prompt enrichment.
9. **Finalise** – Saves the index path and updates the document status.

Each stage writes artefacts (e.g. `chunks.jsonl`, `embeddings.npy`, `*.index`) and supports checkpointing so the pipeline can resume after a failure.

### Query Flow

When you ask a question:

1. The question is embedded using the same LM Studio embedding model.
2. FAISS finds the most similar chunks from the index.
3. The backend builds a prompt with those chunks as context.
4. The prompt and question are sent to LM Studio for chat completion.
5. The response is streamed back to the frontend (SSE).

### Integration Between Services

- The **frontend** calls the **database** service for auth, bots, documents, and jobs.
- The **frontend** calls the **backend** for uploads, ingestion control, and queries.
- The **backend** calls the **database** service to create and update documents and jobs.
- The **backend** calls **LM Studio** for embeddings and chat completions.

---

## Prerequisites

- Node.js (v16 or later)
- Python 3.10 or later
- MongoDB (running locally or reachable)
- LM Studio (with an embedding model and a chat model loaded)

---

## How to Run

### 1. LM Studio (External)

1. Install [LM Studio](https://lmstudio.ai/) and start it.
2. Load an **embedding model** (e.g. `text-embedding-nomic-embed-text-v1.5`).
3. Load a **chat model** (e.g. `qwen3-14b` or another compatible model).
4. Start the local server in LM Studio (usually on port 1234).

The backend expects LM Studio at the URL set in `LM_STUDIO_URL` (see backend env below).

### 2. Database Service

```bash
cd database
npm install
npm run dev
```

The service listens on port 4000 by default. Ensure MongoDB is running and reachable at the URI in `.env` (see below).

### 3. Backend (AI Pipeline)

```bash
cd backend
pip install -r requirements.txt
python app.py
```

The backend listens on port 5001 by default. It will check that LM Studio is reachable and that the required models are loaded. If not, ingestion and query will fail.

### 4. Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on the port shown by Vite (often 5173). Open that URL in a browser.

---

## Environment Variables

### Database (`database/.env`)

Copy `database/.env.example` to `database/.env` and set:

| Variable | Description |
|----------|-------------|
| MONGO_URI | MongoDB connection string (e.g. `mongodb://localhost:27017/rag`) |
| PORT | Server port (default 4000) |
| JWT_SECRET | Secret for signing auth tokens (change in production) |
| DB_SERVICE_KEY | Optional; same value as backend for service-to-service auth |

### Backend (`backend/.env`)

Copy `backend/.env.example` to `backend/.env` and set:

| Variable | Description |
|----------|-------------|
| LM_STUDIO_URL | LM Studio base URL (e.g. `http://localhost:1234`) |
| LM_STUDIO_EMBED_MODEL | Name of the loaded embedding model |
| LM_STUDIO_CHAT_MODEL | Name of the loaded chat model |
| DB_SERVICE_URL | Database service URL (e.g. `http://localhost:4000`) |
| PORT | Backend port (default 5001) |
| MAX_UPLOAD_MB | Max file size in MB (default 25) |

### Frontend (`frontend/.env`)

Copy `frontend/.env.example` to `frontend/.env` and set:

| Variable | Description |
|----------|-------------|
| VITE_BACKEND_URL | Backend URL (e.g. `http://localhost:5001`) |
| VITE_DB_URL | Database service URL (e.g. `http://localhost:4000`) |

---

## Usage Flow

1. **Register or log in** – Create an account or sign in.
2. **Create a bot** – Go to Bot setup, create a bot, and set its name and scope.
3. **Upload documents** – Go to Upload docs, select the bot, and upload PDF, Markdown, or text files. Wait for ingestion to finish.
4. **Chat** – Go to Chat, select the bot, and ask questions. Answers are grounded in the uploaded documents.
5. **Settings** – Change theme, manage account, or delete bots and documents from Settings.

---

## Troubleshooting

**"Cannot connect to LM Studio"**  
Ensure LM Studio is running, the server is started, and the URL in `LM_STUDIO_URL` is correct.

**"Embedding model not loaded"**  
Load the embedding model in LM Studio and ensure its name matches `LM_STUDIO_EMBED_MODEL`.

**"Mongo connection failed"**  
Start MongoDB and check that `MONGO_URI` in the database `.env` is valid.

**Ingestion fails or stalls**  
Check backend logs for the failing stage. Common causes: LM Studio down, missing models, or disk space issues.

**Rate limit exceeded**  
The backend limits ingestion (5 per minute) and query (30 per minute) per IP. Wait a moment and try again.
