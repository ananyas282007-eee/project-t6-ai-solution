import type {
  HealthResponse,
  HistoryEntry,
  IndexedDocument,
  WorkflowResponse,
} from './types';

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '';

async function handleResponse<T>(res: Response): Promise<T> {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const message = (data as { error?: string }).error || `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data as T;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`);
  return handleResponse<HealthResponse>(res);
}

export async function fetchDocuments(): Promise<IndexedDocument[]> {
  const res = await fetch(`${API_BASE}/api/documents`);
  const data = await handleResponse<{ documents: IndexedDocument[] }>(res);
  return data.documents;
}

export async function uploadDocument(file: File): Promise<{ source: string; chunks_indexed: number }> {
  const formData = new FormData();
  formData.append('file', file);
  const res = await fetch(`${API_BASE}/api/ingest`, {
    method: 'POST',
    body: formData,
  });
  const data = await handleResponse<{ document: { source: string; chunks_indexed: number } }>(res);
  return data.document;
}

export async function runWorkflow(query: string): Promise<WorkflowResponse> {
  const res = await fetch(`${API_BASE}/api/workflow/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query }),
  });
  return handleResponse<WorkflowResponse>(res);
}

export async function fetchHistory(limit = 15): Promise<HistoryEntry[]> {
  const res = await fetch(`${API_BASE}/api/history?limit=${limit}`);
  const data = await handleResponse<{ history: HistoryEntry[] }>(res);
  return data.history;
}
