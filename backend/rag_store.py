from __future__ import annotations

import hashlib
import math
import os
import re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

if os.getenv("VERCEL"):
    os.environ["HOME"] = "/tmp"
    os.environ["XDG_CACHE_HOME"] = "/tmp/.cache"
    os.environ["CHROMA_CACHE_DIR"] = "/tmp/.cache/chroma"
    os.environ["ANONYMIZED_TELEMETRY"] = "False"
    Path("/tmp/.cache/chroma").mkdir(parents=True, exist_ok=True)

# pyrefly: ignore[missing-import]
import chromadb
# pyrefly: ignore[missing-import]
from chromadb.config import Settings
# pyrefly: ignore[missing-import]
from pypdf import PdfReader

BACKEND_DIR = Path(__file__).resolve().parent
DATA_DIR = Path("/tmp/project_t6") if os.getenv("VERCEL") else BACKEND_DIR
CHROMA_PATH = DATA_DIR / "chroma_db"
COLLECTION_NAME = "project_t6_documents"

CHUNK_SIZE = 500
CHUNK_OVERLAP = 80
ALLOWED_EXTENSIONS = {".txt", ".pdf"}


def _clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Split text into overlapping chunks of roughly `chunk_size` characters."""
    cleaned = _clean_text(text)
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    total_len = len(cleaned)

    while start < total_len:
        end = min(start + chunk_size, total_len)
        if end < total_len:
            # Prefer breaking on paragraph, sentence, or word boundary.
            window = cleaned[start:end]
            split_idx = max(
                window.rfind("\n\n"),
                window.rfind(". "),
                window.rfind("\n"),
                window.rfind(" "),
            )
            if split_idx > chunk_size // 3:
                end = start + split_idx + 1

        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= total_len:
            break

        next_start = max(end - overlap, start + 1)
        start = next_start

    return chunks


def extract_text_from_bytes(filename: str, data: bytes) -> str:
    """Extract plain text from .txt or .pdf bytes."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: .txt, .pdf")

    if ext == ".txt":
        return data.decode("utf-8", errors="replace")

    reader = PdfReader(BytesIO(data))
    pages: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""
        if page_text.strip():
            pages.append(f"[Page {idx}]\n{page_text.strip()}")
    return "\n\n".join(pages)


class LocalHashEmbeddingFunction:
    """Lightweight, zero-download embedding function safe for serverless /tmp limits."""

    def __init__(self, dim: int = 256) -> None:
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "local_hash_tfidf_256"

    def _embed_text(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = re.findall(r"[a-z0-9]+", (text or "").lower())
        if not tokens:
            return vec

        features: list[tuple[str, float]] = [(tok, 1.0) for tok in tokens]
        for i in range(len(tokens) - 1):
            features.append((f"{tokens[i]}_{tokens[i + 1]}", 0.7))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    def __call__(self, input: list[str]) -> list[list[float]]:
        return [self._embed_text(text) for text in input]

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)


class RAGStore:
    """Local persistent ChromaDB vector store for document ingestion and retrieval."""

    def __init__(self, persist_dir: Path = CHROMA_PATH, collection_name: str = COLLECTION_NAME) -> None:
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=str(self.persist_dir),
            settings=Settings(anonymized_telemetry=False),
        )
        self.embedding_fn = LocalHashEmbeddingFunction(dim=256)
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
            embedding_function=self.embedding_fn,
        )

    def ingest_bytes(self, filename: str, data: bytes) -> dict[str, Any]:
        safe_name = Path(filename).name.strip()
        if not safe_name:
            raise ValueError("Filename cannot be empty.")

        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise ValueError(f"Unsupported file type '{ext}'. Only .txt and .pdf are allowed.")

        text = extract_text_from_bytes(safe_name, data)
        chunks = chunk_text(text)
        if not chunks:
            raise ValueError(f"No readable text could be extracted from '{safe_name}'.")

        # Remove previous version of the same document so re-uploads stay clean.
        try:
            self.collection.delete(where={"source": safe_name})
        except Exception:
            pass

        ingested_at = datetime.now(timezone.utc).isoformat()
        doc_hash = hashlib.sha256(f"{safe_name}:{ingested_at}".encode("utf-8")).hexdigest()[:10]

        ids = [f"{doc_hash}_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "source": safe_name,
                "file_type": ext.lstrip("."),
                "chunk_index": i,
                "total_chunks": len(chunks),
                "ingested_at": ingested_at,
                "char_count": len(chunk),
            }
            for i, chunk in enumerate(chunks)
        ]

        self.collection.add(ids=ids, documents=chunks, metadatas=metadatas)

        return {
            "source": safe_name,
            "file_type": ext.lstrip("."),
            "chunks_indexed": len(chunks),
            "total_characters": len(text),
            "ingested_at": ingested_at,
        }

    def retrieve(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        count = self.collection.count()
        if count == 0 or not query.strip():
            return []

        n_results = min(max(1, top_k), count)
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        documents = (results.get("documents") or [[]])[0]
        metadatas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]

        hits: list[dict[str, Any]] = []
        for idx, doc_text in enumerate(documents):
            meta = metadatas[idx] if idx < len(metadatas) and metadatas[idx] else {}
            distance = distances[idx] if idx < len(distances) and distances[idx] is not None else 1.0
            similarity = round(max(0.0, min(1.0, 1.0 - float(distance))), 4)
            hits.append(
                {
                    "text": doc_text,
                    "source": meta.get("source", "unknown"),
                    "chunk_index": meta.get("chunk_index", 0),
                    "total_chunks": meta.get("total_chunks", 1),
                    "file_type": meta.get("file_type", "txt"),
                    "score": similarity,
                }
            )
        return hits

    def list_documents(self) -> list[dict[str, Any]]:
        total = self.collection.count()
        if total == 0:
            return []

        data = self.collection.get(include=["metadatas"])
        metadatas = data.get("metadatas") or []

        grouped: dict[str, dict[str, Any]] = {}
        for meta in metadatas:
            if not meta:
                continue
            source = str(meta.get("source", "unknown"))
            if source not in grouped:
                grouped[source] = {
                    "source": source,
                    "file_type": meta.get("file_type", "txt"),
                    "chunks": 0,
                    "ingested_at": meta.get("ingested_at", ""),
                }
            grouped[source]["chunks"] += 1
            if meta.get("ingested_at", "") > grouped[source]["ingested_at"]:
                grouped[source]["ingested_at"] = meta.get("ingested_at", "")

        return sorted(grouped.values(), key=lambda d: d["ingested_at"], reverse=True)


_store_instance: RAGStore | None = None


def get_rag_store() -> RAGStore:
    global _store_instance
    if _store_instance is None:
        _store_instance = RAGStore()
    return _store_instance
