import io
import os
from typing import List, Dict, Any
import httpx
from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import numpy as np
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader


OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
CHAT_MODEL = os.environ.get("OLLAMA_CHAT_MODEL", "llama3.2")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")


class ChatRequest(BaseModel):
    message: str
    k: int = 4


class InMemoryVectorStore:
    def __init__(self) -> None:
        self.embeddings: np.ndarray | None = None
        self.texts: List[str] = []
        self.metadatas: List[Dict[str, Any]] = []

    def clear(self) -> None:
        self.embeddings = None
        self.texts = []
        self.metadatas = []

    def add(self, vectors: np.ndarray, texts: List[str], metadatas: List[Dict[str, Any]] | None = None) -> None:
        if metadatas is None:
            metadatas = [{} for _ in texts]
        if self.embeddings is None:
            self.embeddings = vectors.astype(np.float32)
        else:
            self.embeddings = np.vstack([self.embeddings, vectors.astype(np.float32)])
        self.texts.extend(texts)
        self.metadatas.extend(metadatas)

    def search(self, query_vec: np.ndarray, k: int = 4) -> List[Dict[str, Any]]:
        if self.embeddings is None or len(self.texts) == 0:
            return []
        # cosine similarity
        a = query_vec.astype(np.float32)
        b = self.embeddings
        a_norm = a / (np.linalg.norm(a) + 1e-8)
        b_norm = b / (np.linalg.norm(b, axis=1, keepdims=True) + 1e-8)
        sims = (b_norm @ a_norm)
        idxs = np.argsort(-sims)[:k]
        results: List[Dict[str, Any]] = []
        for i in idxs:
            results.append({
                "text": self.texts[int(i)],
                "metadata": self.metadatas[int(i)],
                "score": float(sims[int(i)])
            })
        return results


store = InMemoryVectorStore()


app = FastAPI(title="CollegeGPT RAG API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def ollama_embed(texts: List[str]) -> np.ndarray:
    url = f"{OLLAMA_BASE_URL}/api/embeddings"
    vectors: List[List[float]] = []
    async with httpx.AsyncClient(timeout=60) as client:
        for t in texts:
            payload = {"model": EMBED_MODEL, "prompt": t}
            try:
                r = await client.post(url, json=payload)
                r.raise_for_status()
                data = r.json()
                vectors.append(data["embedding"])  # type: ignore[index]
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Embedding failed: {e}")
    return np.array(vectors, dtype=np.float32)


async def ollama_chat(system_prompt: str, user_prompt: str) -> str:
    url = f"{OLLAMA_BASE_URL}/api/chat"
    payload = {
        "model": CHAT_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(url, json=payload)
        try:
            r.raise_for_status()
        except Exception:
            raise HTTPException(status_code=500, detail=f"Ollama chat error: {r.text}")
        data = r.json()
      
        try:
            return data["message"]["content"]  
        except Exception:
            return str(data)


def load_text_from_pdf(file_bytes: bytes) -> str:
    reader = PdfReader(io.BytesIO(file_bytes))
    pages: List[str] = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n\n".join(pages)


def load_text_from_plain(file_bytes: bytes) -> str:
  
    try:
        return file_bytes.decode("utf-8")
    except Exception:
        return file_bytes.decode("latin-1", errors="ignore")


@app.get("/health")
async def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/upload")
async def upload(
    file: UploadFile = File(...),
    reset: bool = Form(False),
) -> Dict[str, Any]:
    content = await file.read()
    if file.filename.lower().endswith(".pdf"):
        text = load_text_from_pdf(content)
    else:
        text = load_text_from_plain(content)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=150,
        separators=["\n\n", "\n", ". ", " "]
    )
    docs = [c.strip() for c in splitter.split_text(text) if c.strip()]
    if len(docs) == 0:
        raise HTTPException(status_code=400, detail="No text found in document")

    vectors = await ollama_embed(docs)

    if reset:
        store.clear()
    store.add(vectors=vectors, texts=docs, metadatas=[{"source": file.filename} for _ in docs])

    return {"status": "indexed", "chunks": len(docs), "reset": reset}


@app.post("/chat")
async def chat(req: ChatRequest) -> Dict[str, Any]:
    q = req.message.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Empty question")

    q_vec = await ollama_embed([q])
    results = store.search(q_vec[0], k=req.k)

    context_blocks = []
    for r in results:
        context_blocks.append(r["text"])
    context = "\n\n---\n\n".join(context_blocks)

    system_prompt = (
        "You are a helpful RAG assistant. Answer the user's question using the provided context. "
        "If the answer isn't in the context, say you don't know. Keep answers concise."
    )

    user_prompt = (
        f"Context:\n{context}\n\n"
        f"Question: {q}\n\n"
        f"Answer:"
    )

    answer = await ollama_chat(system_prompt, user_prompt)
    return {"answer": answer, "sources": results}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)



