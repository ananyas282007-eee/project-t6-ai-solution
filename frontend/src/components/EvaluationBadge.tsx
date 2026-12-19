import { AlertTriangle, CheckCircle2, ShieldAlert } from 'lucide-react';
import type { EvaluationReport } from '../types';

interface EvaluationBadgeProps {
  evaluation: EvaluationReport;
}

export function EvaluationBadge({ evaluation }: EvaluationBadgeProps) {
  const { grounded_score, hallucination_risk, unsupported_claims, summary } = evaluation;
  const pct = Math.round(Math.max(0, Math.min(1, grounded_score)) * 100);

  const theme =
    hallucination_risk === 'LOW'
      ? {
          container: 'border-emerald-500/40 bg-emerald-500/10',
          badge: 'bg-emerald-500/20 text-emerald-300 border-emerald-400/40',
          bar: 'bg-emerald-400',
          text: 'text-emerald-300',
          icon: <CheckCircle2 className="h-5 w-5 text-emerald-400" />,
        }
      : hallucination_risk === 'HIGH'
        ? {
            container: 'border-rose-500/40 bg-rose-500/10',
            badge: 'bg-rose-500/20 text-rose-300 border-rose-400/40',
            bar: 'bg-rose-400',
            text: 'text-rose-300',
            icon: <ShieldAlert className="h-5 w-5 text-rose-400" />,
          }
        : {
            container: 'border-amber-500/40 bg-amber-500/10',
            badge: 'bg-amber-500/20 text-amber-300 border-amber-400/40',
            bar: 'bg-amber-400',
            text: 'text-amber-300',
            icon: <AlertTriangle className="h-5 w-5 text-amber-400" />,
          };

  return (
    <div className={`rounded-2xl border p-5 ${theme.container}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          {theme.icon}
          <div>
            <p className="text-xs font-semibold tracking-wider text-slate-300 uppercase">
              Groundedness & Hallucination Evaluation
            </p>
            <p className="mt-0.5 text-sm text-slate-200">{summary}</p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="text-right">
            <p className="text-[11px] tracking-wide text-slate-400 uppercase">Grounded Score</p>
            <p className={`text-xl font-bold tabular-nums ${theme.text}`}>{pct}%</p>
          </div>
          <span
            className={`inline-flex items-center rounded-full border px-3 py-1 text-xs font-bold tracking-wider uppercase ${theme.badge}`}
          >
            {hallucination_risk} RISK
          </span>
        </div>
      </div>

      {/* Progress Bar */}
      <div className="mt-4 h-2 w-full overflow-hidden rounded-full bg-slate-900/80">
        <div
          className={`h-full rounded-full transition-all duration-500 ${theme.bar}`}
          style={{ width: `${pct}%` }}
        />
      </div>

      {unsupported_claims.length > 0 && (
        <div className="mt-4 rounded-xl border border-slate-800/80 bg-slate-950/60 p-3.5">
          <p className="mb-2 text-xs font-semibold tracking-wider text-amber-300 uppercase">
            Unsupported / Flagged Claims ({unsupported_claims.length})
          </p>
          <ul className="space-y-1.5 text-xs text-slate-300">
            {unsupported_claims.map((claim, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                <span>{claim}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
