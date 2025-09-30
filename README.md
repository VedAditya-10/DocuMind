## CollegeGPT

Lightweight RAG app to ask questions about your own documents (PDF/TXT/MD). Backend uses FastAPI with local Ollama for chat and embeddings; frontend is a simple HTML/CSS/JS page.

### Features
- Upload a document and auto-split into chunks
- In-memory vector search (cosine similarity)
- RAG answers grounded in your document
- Clean, single‑page UI with source scores

### Quick Start
```powershell
# 1) Setup (from repo root)
python -m venv myenv
myenv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

# 2) Ollama (separate terminal)
ollama pull llama3.2
ollama pull nomic-embed-text
ollama serve

# 3) Run API
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
# or: python backend\main.py

# 4) Open UI
#   A) Open frontend/index.html directly
#   B) cd frontend; python -m http.server 8080  -> http://localhost:8080
```

Optional env (defaults shown):
```powershell
$env:OLLAMA_BASE_URL = "http://localhost:11434"
$env:OLLAMA_CHAT_MODEL = "llama3.2"
$env:OLLAMA_EMBED_MODEL = "nomic-embed-text"
```

Point UI to a different API (before script.js):
```html
<script>window.API_URL_OVERRIDE='http://127.0.0.1:8000';</script>
```

### API (brief)
- GET `/health` → `{ status: "ok" }`
- POST `/upload` (form-data `file`, optional `reset`) → `{ status, chunks }`
- POST `/chat` (`{ message, k? }`) → `{ answer, sources }`

### Notes
- Data is in-memory; cleared on server restart
- Default models: chat `llama3.2`, embed `nomic-embed-text`

### License
Add your license (e.g., MIT).


