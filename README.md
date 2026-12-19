# Project T6 — Engineering AI Assistant

A full-stack AI application that answers engineering questions using uploaded documents, calculation tools and a Gemini-assisted workflow. The dashboard shows the retrieved context, tool calls, structured answer and grounding evaluation.

Built with Python, Flask, ChromaDB, Pydantic, React and TypeScript.

## Features

- **Document ingestion:** Upload PDF or TXT files and index overlapping text chunks.
- **Retrieval-augmented generation (RAG):** Retrieve relevant chunks from ChromaDB to provide context for a question.
- **Tool calling:** Let the model request mathematical calculations or look up built-in engineering references.
- **Structured answers:** Validate the title, explanation, key points and source labels with Pydantic.
- **Grounding evaluation:** Assess support from the retrieved passages and tool outputs, with a score and hallucination risk level.
- **Interactive dashboard:** View indexed documents, workflow stages, answers and recent run history.

## How it works

```mermaid
flowchart TD
    A[React dashboard] --> B[Flask API]
    B --> C[PDF / TXT ingestion]
    C --> D[ChromaDB index]
    B --> E[Workflow]
    D -->|Retrieved chunks| E
    E --> F[Gemini tool selection]
    F --> G[Calculator / reference lookup]
    G --> F
    F --> H[Structured synthesis]
    H --> I[Pydantic validation]
    I --> J[Grounding evaluation]
    J --> B
```

The workflow retrieves up to four chunks, permits up to five tool-selection iterations, synthesizes a structured answer and evaluates its support from the available context. The local embedding function hashes words and adjacent word pairs into normalized vectors. Retrieval therefore works best when the question and document share terminology.

## Project structure

```text
backend/
  app.py              Flask API
  rag_store.py        PDF/TXT processing and Chroma retrieval
  orchestrator.py     Workflow and run history
  tools.py            Calculator and engineering references
  evaluator.py        Grounding evaluation
  requirements.txt    Python dependencies
  .env.example        Environment variable template
frontend/
  src/
    App.tsx           Dashboard
    api.ts            API client
    types.ts          TypeScript types
    components/       Dashboard components
  package.json        Frontend dependencies and scripts
  vite.config.ts      Vite configuration and API proxy
```

## Getting started

### Prerequisites

- Python 3.11
- Node.js 22.12 or newer and npm
- A Gemini API key for live workflow execution

### 1. Set up the backend

From the repository root, run the following commands in PowerShell.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and replace the placeholder with your Gemini API key.

```dotenv
GEMINI_API_KEY=your_gemini_api_key_here
```

The default model is `gemini-2.5-flash`. You can set `GEMINI_MODEL` in the environment to choose another available model. Keep your API key private.

Start the backend from the `backend` directory.

```powershell
.\.venv\Scripts\python.exe app.py
```

### 2. Set up the frontend

In a second terminal, start from the repository root.

```powershell
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Vite proxies `/api` requests to the Flask backend on port 5000.

On macOS or Linux, use `python3 -m venv .venv`, activate it with `source .venv/bin/activate`, then use `python -m pip install -r requirements.txt` and `python app.py`. Copy the environment template with `cp .env.example .env`.

## Using the dashboard

1. Upload a text-based PDF or TXT document using the sidebar.
2. Enter an engineering question, such as “Calculate the power dissipation of a 5 V regulator with 12 V input and 0.5 A load.”
3. Select **Run End-to-End Workflow**.
4. Expand the execution trace to inspect retrieved passages, tool arguments and results, the structured response and evaluation.
5. Select a recent history entry to reuse its query.

The upload limit is 16 MB. Scanned PDFs need OCR before upload. A live workflow sends the query and retrieved context to Gemini and may incur API charges.

## API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Report application status and model configuration |
| POST | `/api/ingest` | Index a multipart upload in the `file` field |
| GET | `/api/documents` | List indexed documents |
| POST | `/api/workflow/run` | Run a workflow with a JSON `query` field |
| GET | `/api/history` | List recent workflow summaries |

## Build

From the frontend directory:

```bash
npm run build
npm run preview
```

The backend stores its local Chroma index and workflow log under `backend/`. Re-uploading a document with the same filename replaces its indexed chunks.

## Limitations

- Retrieval uses a lightweight lexical hash representation and may miss paraphrases.
- Grounding scores are model-generated estimates and should be reviewed alongside the source passages.
- Live responses depend on Gemini availability and account configuration.
- The local development server and local storage are intended for demonstration. Temporary serverless storage may be lost between runs.
- Engineering reference entries are illustrative. Check manufacturer datasheets before making design decisions.

## Technical documentation

- [Flask](https://flask.palletsprojects.com/en/stable/quickstart/)
- [Chroma](https://cookbook.chromadb.dev/core/collections/)
- [Gemini OpenAI compatibility](https://aistudio.google.com/docs/openai)
- [Pydantic](https://pydantic.dev/docs/validation/latest/get-started/)
- [pypdf](https://pypdf.readthedocs.io/en/stable/)
- [React](https://react.dev/learn) and [Vite](https://vite.dev/guide/)
