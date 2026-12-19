import { useCallback, useEffect, useState } from 'react';
import {
  AlertCircle,
  Cpu,
  Loader2,
  Play,
  Sparkles,
} from 'lucide-react';
import {
  fetchDocuments,
  fetchHealth,
  fetchHistory,
  runWorkflow,
  uploadDocument,
} from './api';
import { AnswerCard } from './components/AnswerCard';
import { EvaluationBadge } from './components/EvaluationBadge';
import { ExecutionTrace } from './components/ExecutionTrace';
import { Sidebar } from './components/Sidebar';
import type {
  HealthResponse,
  HistoryEntry,
  IndexedDocument,
  WorkflowResponse,
} from './types';

const EXAMPLE_QUERIES = [
  'Calculate the resonant frequency of a parallel RLC circuit with L = 1mH and C = 1uF and summarize its behavior.',
  'Compare STM32F4 and ESP32 specs for an IoT sensor node using an MPU6050 IMU.',
  'For an LM7805 powered from 12V supplying 0.5A, calculate power dissipation and list key design considerations.',
];

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [documents, setDocuments] = useState<IndexedDocument[]>([]);
  const [history, setHistory] = useState<HistoryEntry[]>([]);

  const [query, setQuery] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadMessage, setUploadMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<WorkflowResponse | null>(null);

  const loadSidebarData = useCallback(async () => {
    try {
      const [h, docs, hist] = await Promise.all([
        fetchHealth().catch(() => null),
        fetchDocuments().catch(() => []),
        fetchHistory(15).catch(() => []),
      ]);
      if (h) setHealth(h);
      setDocuments(docs);
      setHistory(hist);
    } catch {
      // Keep UI responsive even if backend is still starting up.
    }
  }, []);

  useEffect(() => {
    loadSidebarData();
  }, [loadSidebarData]);

  const handleUploadFile = async (file: File) => {
    setIsUploading(true);
    setUploadMessage(null);
    try {
      const doc = await uploadDocument(file);
      setUploadMessage({
        type: 'success',
        text: `Indexed "${doc.source}" (${doc.chunks_indexed} chunks).`,
      });
      await loadSidebarData();
    } catch (err) {
      setUploadMessage({
        type: 'error',
        text: err instanceof Error ? err.message : 'Upload failed.',
      });
    } finally {
      setIsUploading(false);
    }
  };

  const handleRunWorkflow = async (overrideQuery?: string) => {
    const activeQuery = (overrideQuery ?? query).trim();
    if (!activeQuery) {
      setError('Please enter a query before running the workflow.');
      return;
    }
    setError(null);
    setIsRunning(true);
    try {
      const response = await runWorkflow(activeQuery);
      setResult(response);
      await loadSidebarData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Workflow execution failed.');
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-950 text-slate-100 lg:h-screen lg:overflow-hidden">
      {/* Top Header */}
      <header className="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 bg-slate-900/80 px-5 py-3 backdrop-blur">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 shadow-lg shadow-cyan-500/20">
            <Cpu className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-wide text-white">
              Project T6 <span className="font-normal text-slate-400">| End-to-End AI Solution</span>
            </h1>
            <p className="text-[11px] text-slate-400">
              RAG • Tool-Using ReAct Agent • Structured Extraction • Hallucination Evaluation
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 ${
              health?.status === 'ok'
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                : 'border-rose-500/30 bg-rose-500/10 text-rose-300'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                health?.status === 'ok' ? 'bg-emerald-400' : 'bg-rose-400'
              }`}
            />
            {health?.status === 'ok' ? 'API Online' : 'API Offline'}
          </span>
          {health && (
            <span
              className={`hidden rounded-full border px-2.5 py-1 font-mono text-[11px] sm:inline-flex ${
                health.gemini_configured
                  ? 'border-cyan-500/30 bg-cyan-500/10 text-cyan-200'
                  : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
              }`}
            >
              {health.gemini_configured ? health.model : 'GEMINI_API_KEY missing'}
            </span>
          )}
        </div>
      </header>

      {/* Main Split Layout */}
      <div className="flex min-h-0 flex-1 flex-col lg:flex-row">
        <Sidebar
          documents={documents}
          history={history}
          isUploading={isUploading}
          uploadMessage={uploadMessage}
          onUploadFile={handleUploadFile}
          onSelectHistoryQuery={(q) => {
            setQuery(q);
            setError(null);
          }}
          onRefresh={loadSidebarData}
        />

        <main className="min-w-0 flex-1 overflow-y-auto p-5 lg:p-7">
          <div className="mx-auto max-w-4xl space-y-6">
            {/* Query Panel */}
            <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 shadow-lg shadow-black/20">
              <label
                htmlFor="workflow-query"
                className="mb-2 block text-xs font-semibold tracking-wider text-slate-300 uppercase"
              >
                Workflow Query
              </label>
              <textarea
                id="workflow-query"
                rows={3}
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter' && !isRunning) {
                    handleRunWorkflow();
                  }
                }}
                placeholder="Ask an engineering question, request a circuit calculation, or query your uploaded documents..."
                className="w-full resize-none rounded-xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-sm text-slate-100 placeholder-slate-500 transition outline-none focus:border-cyan-500 focus:ring-2 focus:ring-cyan-500/20"
              />

              <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-1.5">
                  {EXAMPLE_QUERIES.map((example, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => setQuery(example)}
                      className="rounded-lg border border-slate-800 bg-slate-950/60 px-2.5 py-1 text-[11px] text-slate-400 transition hover:border-cyan-500/40 hover:text-cyan-200"
                    >
                      Example {idx + 1}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  disabled={isRunning || !query.trim()}
                  onClick={() => handleRunWorkflow()}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 px-5 py-2.5 text-sm font-semibold text-white shadow-lg shadow-cyan-500/20 transition hover:from-cyan-400 hover:to-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isRunning ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>Running Workflow...</span>
                    </>
                  ) : (
                    <>
                      <Play className="h-4 w-4 fill-current" />
                      <span>Run End-to-End Workflow</span>
                    </>
                  )}
                </button>
              </div>
            </section>

            {/* Error Alert */}
            {error && (
              <div className="flex items-start gap-2.5 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                <span>{error}</span>
              </div>
            )}

            {/* Loading State */}
            {isRunning && (
              <div className="rounded-2xl border border-cyan-500/30 bg-cyan-500/5 p-6 text-center">
                <Loader2 className="mx-auto h-7 w-7 animate-spin text-cyan-400" />
                <p className="mt-3 text-sm font-medium text-cyan-200">
                  Executing 4-Stage Pipeline on Gemini ({health?.model || 'gemini-2.5-flash'})...
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  1. RAG Retrieval → 2. ReAct Tool Loop → 3. Structured Synthesis → 4. Hallucination Evaluation
                </p>
              </div>
            )}

            {/* Results */}
            {!isRunning && result && (
              <div className="space-y-6">
                <EvaluationBadge evaluation={result.evaluation} />
                <AnswerCard data={result.final_answer} />
                <ExecutionTrace steps={result.steps} />
              </div>
            )}

            {/* Empty State */}
            {!isRunning && !result && !error && (
              <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-900/30 px-6 py-14 text-center">
                <Sparkles className="mx-auto h-8 w-8 text-cyan-400/70" />
                <h2 className="mt-3 text-base font-semibold text-slate-200">
                  Ready to run an end-to-end AI workflow
                </h2>
                <p className="mx-auto mt-1.5 max-w-md text-xs leading-relaxed text-slate-400">
                  Upload PDF or TXT engineering docs on the left, then submit a query above to watch
                  ChromaDB retrieval, Groq tool calling, Pydantic structured extraction, and groundedness scoring in one pipeline.
                </p>
              </div>
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
