## DocuMind

A lightweight Retrieval-Augmented Generation (RAG) app. Upload a document (PDF/TXT/MD), ask questions, and get concise answers grounded in the document context using a local Ollama LLM and embedder. Backend is FastAPI; frontend is a minimal, modern HTML/CSS/JS UI.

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

### Notes
- Data is in-memory; cleared on server restart
- Default models: chat `llama3.2`, embed `nomic-embed-text`

### License
Add your license (e.g., MIT).




