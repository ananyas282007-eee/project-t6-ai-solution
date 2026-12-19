import { BookOpen, CheckSquare, Sparkles } from 'lucide-react';
import type { StructuredAnswer } from '../types';

interface AnswerCardProps {
  data: StructuredAnswer;
}

export function AnswerCard({ data }: AnswerCardProps) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 shadow-lg shadow-black/20">
      <div className="mb-3 flex items-center gap-2 text-xs font-semibold tracking-wider text-cyan-400 uppercase">
        <Sparkles className="h-4 w-4" />
        <span>Structured Final Answer</span>
      </div>

      <h2 className="text-xl font-semibold tracking-tight text-white">{data.title}</h2>
      <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-slate-200">{data.answer}</p>

      {data.key_points.length > 0 && (
        <div className="mt-5 rounded-xl border border-slate-800/80 bg-slate-950/50 p-4">
          <div className="mb-2.5 flex items-center gap-2 text-xs font-semibold tracking-wider text-slate-300 uppercase">
            <CheckSquare className="h-4 w-4 text-cyan-400" />
            <span>Key Points</span>
          </div>
          <ul className="space-y-2 text-sm text-slate-200">
            {data.key_points.map((point, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-cyan-400" />
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-5 border-t border-slate-800/80 pt-4">
        <div className="mb-2 flex items-center gap-2 text-xs font-semibold tracking-wider text-slate-400 uppercase">
          <BookOpen className="h-3.5 w-3.5" />
          <span>Sources Used</span>
        </div>
        {data.sources_used.length === 0 ? (
          <p className="text-xs text-slate-500">No external documents or tool references cited.</p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {data.sources_used.map((source, idx) => (
              <span
                key={`${source}-${idx}`}
                className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 font-mono text-xs text-cyan-200"
              >
                {source}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
