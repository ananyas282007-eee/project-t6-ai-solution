import { useRef, useState } from 'react';
import {
  Clock,
  Database,
  FileText,
  Loader2,
  RefreshCw,
  UploadCloud,
} from 'lucide-react';
import type { HallucinationRisk, HistoryEntry, IndexedDocument } from '../types';

interface SidebarProps {
  documents: IndexedDocument[];
  history: HistoryEntry[];
  isUploading: boolean;
  uploadMessage: { type: 'success' | 'error'; text: string } | null;
  onUploadFile: (file: File) => void;
  onSelectHistoryQuery: (query: string) => void;
  onRefresh: () => void;
}

function riskDotClass(risk: HallucinationRisk): string {
  if (risk === 'LOW') return 'bg-emerald-400';
  if (risk === 'HIGH') return 'bg-rose-400';
  return 'bg-amber-400';
}

function formatTime(iso: string): string {
  try {
    return new Date(iso).toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return iso;
  }
}

export function Sidebar({
  documents,
  history,
  isUploading,
  uploadMessage,
  onUploadFile,
  onSelectHistoryQuery,
  onRefresh,
}: SidebarProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    onUploadFile(files[0]);
  };

  return (
    <aside className="flex w-full shrink-0 flex-col gap-5 border-b border-slate-800/80 bg-slate-900/60 p-4 lg:h-full lg:w-80 lg:overflow-y-auto lg:border-r lg:border-b-0">
      {/* Document Ingestion */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-semibold tracking-wider text-slate-300 uppercase">
            <UploadCloud className="h-4 w-4 text-cyan-400" />
            <span>Document Upload</span>
          </div>
          <button
            type="button"
            onClick={onRefresh}
            className="rounded-md p-1 text-slate-400 transition hover:bg-slate-800 hover:text-slate-100"
            title="Refresh documents and history"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={(e) => {
            e.preventDefault();
            setIsDragging(false);
            handleFiles(e.dataTransfer.files);
          }}
          onClick={() => inputRef.current?.click()}
          className={`group flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed px-4 py-5 text-center transition ${
            isDragging
              ? 'border-cyan-400 bg-cyan-500/10'
              : 'border-slate-700 bg-slate-950/50 hover:border-cyan-500/60 hover:bg-slate-900'
          }`}
        >
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.txt"
            className="hidden"
            onChange={(e) => {
              handleFiles(e.target.files);
              e.target.value = '';
            }}
          />
          {isUploading ? (
            <>
              <Loader2 className="mb-2 h-6 w-6 animate-spin text-cyan-400" />
              <p className="text-xs font-medium text-cyan-300">Chunking & indexing into ChromaDB...</p>
            </>
          ) : (
            <>
              <UploadCloud className="mb-2 h-6 w-6 text-slate-400 transition group-hover:text-cyan-400" />
              <p className="text-xs font-medium text-slate-200">
                Drop a <span className="text-cyan-400">.pdf</span> or <span className="text-cyan-400">.txt</span> file
              </p>
              <p className="mt-1 text-[11px] text-slate-500">or click to browse local files</p>
            </>
          )}
        </div>

        {uploadMessage && (
          <div
            className={`rounded-lg border px-3 py-2 text-xs ${
              uploadMessage.type === 'success'
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                : 'border-rose-500/30 bg-rose-500/10 text-rose-300'
            }`}
          >
            {uploadMessage.text}
          </div>
        )}
      </section>

      {/* Indexed Documents */}
      <section className="space-y-2.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-semibold tracking-wider text-slate-300 uppercase">
            <Database className="h-4 w-4 text-cyan-400" />
            <span>Indexed Docs</span>
          </div>
          <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[11px] font-medium text-slate-300">
            {documents.length}
          </span>
        </div>

        {documents.length === 0 ? (
          <div className="rounded-xl border border-slate-800/80 bg-slate-950/40 px-3 py-4 text-center text-xs text-slate-500">
            No documents indexed yet. Upload a PDF or TXT datasheet/note to ground RAG answers.
          </div>
        ) : (
          <ul className="space-y-2">
            {documents.map((doc) => (
              <li
                key={doc.source}
                className="flex items-start gap-2.5 rounded-xl border border-slate-800/80 bg-slate-950/50 p-2.5"
              >
                <div className="mt-0.5 rounded-lg bg-slate-800/90 p-1.5 text-cyan-400">
                  <FileText className="h-3.5 w-3.5" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-xs font-medium text-slate-200" title={doc.source}>
                    {doc.source}
                  </p>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {doc.file_type.toUpperCase()} • {doc.chunks} chunks
                  </p>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      {/* Recent History */}
      <section className="flex min-h-0 flex-1 flex-col space-y-2.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-semibold tracking-wider text-slate-300 uppercase">
            <Clock className="h-4 w-4 text-cyan-400" />
            <span>Recent History</span>
          </div>
          <span className="rounded-full bg-slate-800 px-2 py-0.5 text-[11px] font-medium text-slate-300">
            {history.length}
          </span>
        </div>

        {history.length === 0 ? (
          <div className="rounded-xl border border-slate-800/80 bg-slate-950/40 px-3 py-4 text-center text-xs text-slate-500">
            Run a workflow to record execution logs here.
          </div>
        ) : (
          <ul className="space-y-2 overflow-y-auto pr-1">
            {history.map((item, idx) => (
              <li key={`${item.timestamp}-${idx}`}>
                <button
                  type="button"
                  onClick={() => onSelectHistoryQuery(item.query)}
                  className="w-full rounded-xl border border-slate-800/80 bg-slate-950/50 p-2.5 text-left transition hover:border-cyan-500/40 hover:bg-slate-900"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="flex items-center gap-1.5 text-[11px] font-medium text-slate-400">
                      <span className={`h-2 w-2 rounded-full ${riskDotClass(item.hallucination_risk)}`} />
                      {item.hallucination_risk} ({Math.round(item.grounded_score * 100)}%)
                    </span>
                    <span className="text-[10px] text-slate-500">{formatTime(item.timestamp)}</span>
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs text-slate-200">{item.query}</p>
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </aside>
  );
}
