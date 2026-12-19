from __future__ import annotations

import os
from pathlib import Path

if os.getenv("VERCEL"):
    os.environ["HOME"] = "/tmp"
    os.environ["XDG_CACHE_HOME"] = "/tmp/.cache"
    os.environ["CHROMA_CACHE_DIR"] = "/tmp/.cache/chroma"
    os.environ["ANONYMIZED_TELEMETRY"] = "False"
    Path("/tmp/.cache/chroma").mkdir(parents=True, exist_ok=True)

# pyrefly: ignore[missing-import]
from flask import Flask, jsonify, request
from flask_cors import CORS

from evaluator import GEMINI_MODEL
from orchestrator import get_gemini_api_key, read_workflow_history, run_workflow
from rag_store import get_rag_store

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit
CORS(app)


@app.get("/api/health")
def health():
    store = get_rag_store()
    api_key = get_gemini_api_key()
    return jsonify(
        {
            "status": "ok",
            "model": GEMINI_MODEL,
            "gemini_configured": bool(api_key and api_key != "your_gemini_api_key_here"),
            "indexed_documents": len(store.list_documents()),
        }
    )


@app.post("/api/ingest")
def ingest_document():
    if "file" not in request.files:
        return jsonify({"error": "No file field provided in multipart form data."}), 400

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return jsonify({"error": "Please select a .txt or .pdf file to upload."}), 400

    try:
        raw_bytes = uploaded.read()
        if not raw_bytes:
            return jsonify({"error": "Uploaded file is empty."}), 400
        store = get_rag_store()
        result = store.ingest_bytes(uploaded.filename, raw_bytes)
        return jsonify({"message": "Document indexed successfully.", "document": result}), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Failed to ingest document: {exc}"}), 500


@app.get("/api/documents")
def list_documents():
    try:
        store = get_rag_store()
        docs = store.list_documents()
        return jsonify({"documents": docs, "count": len(docs)})
    except Exception as exc:
        return jsonify({"error": f"Failed to list documents: {exc}"}), 500


@app.post("/api/workflow/run")
def execute_workflow():
    payload = request.get_json(silent=True) or {}
    query = str(payload.get("query", "")).strip()
    if not query:
        return jsonify({"error": "Field 'query' is required and cannot be empty."}), 400

    try:
        result = run_workflow(query)
        return jsonify(result)
    except RuntimeError as exc:
        return jsonify({"error": str(exc)}), 400
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Workflow execution failed: {exc}"}), 500


@app.get("/api/history")
def get_history():
    try:
        limit = request.args.get("limit", default=20, type=int)
        history = read_workflow_history(limit=limit)
        return jsonify({"history": history, "count": len(history)})
    except Exception as exc:
        return jsonify({"error": f"Failed to load history: {exc}"}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
