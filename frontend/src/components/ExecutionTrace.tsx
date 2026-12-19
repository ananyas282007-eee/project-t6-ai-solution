import { useState } from 'react';
import {
  ChevronDown,
  ChevronRight,
  Database,
  FileJson,
  ShieldCheck,
  Wrench,
} from 'lucide-react';
import type { WorkflowStep } from '../types';

interface ExecutionTraceProps {
  steps: WorkflowStep[];
}

function StepIcon({ step }: { step: number }) {
  if (step === 1) return <Database className="h-4 w-4 text-sky-400" />;
  if (step === 2) return <Wrench className="h-4 w-4 text-violet-400" />;
  if (step === 3) return <FileJson className="h-4 w-4 text-cyan-400" />;
  return <ShieldCheck className="h-4 w-4 text-emerald-400" />;
}

function stepMeta(step: WorkflowStep): string {
  if (step.step === 1) return `${step.chunks_found} chunk${step.chunks_found === 1 ? '' : 's'} retrieved`;
  if (step.step === 2) return `${step.calls_count} tool call${step.calls_count === 1 ? '' : 's'} (${step.iterations_used} iter)`;
  if (step.step === 3) return `${step.data.key_points.length} key points • ${step.data.sources_used.length} sources`;
  return `${step.data.hallucination_risk} risk • ${Math.round(step.data.grounded_score * 100)}% grounded`;
}

export function ExecutionTrace({ steps }: ExecutionTraceProps) {
  const [openSteps, setOpenSteps] = useState<Record<number, boolean>>({
    1: false,
    2: true,
    3: false,
    4: false,
  });

  const toggle = (stepNum: number) => {
    setOpenSteps((prev) => ({ ...prev, [stepNum]: !prev[stepNum] }));
  };

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-xs font-semibold tracking-wider text-slate-300 uppercase">
          Step-by-Step Execution Trace
        </h3>
        <span className="text-[11px] text-slate-500">
          RAG Retrieval → Tool Execution → Structured Answer → Hallucination Check
        </span>
      </div>

      <div className="space-y-2.5">
        {steps.map((step) => {
          const isOpen = !!openSteps[step.step];
          return (
            <div
              key={step.step}
              className="overflow-hidden rounded-xl border border-slate-800 bg-slate-900/60"
            >
              <button
                type="button"
                onClick={() => toggle(step.step)}
                className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition hover:bg-slate-800/40"
              >
                <div className="flex items-center gap-3">
                  <span className="flex h-6 w-6 items-center justify-center rounded-md bg-slate-800 text-xs font-bold text-slate-200">
                    {step.step}
                  </span>
                  <StepIcon step={step.step} />
                  <span className="text-sm font-medium text-slate-100">{step.name}</span>
                </div>
                <div className="flex items-center gap-3">
                  <span className="hidden text-xs text-slate-400 sm:inline">{stepMeta(step)}</span>
                  {isOpen ? (
                    <ChevronDown className="h-4 w-4 text-slate-400" />
                  ) : (
                    <ChevronRight className="h-4 w-4 text-slate-400" />
                  )}
                </div>
              </button>

              {isOpen && (
                <div className="border-t border-slate-800/80 bg-slate-950/60 p-4 text-xs text-slate-300">
                  {step.step === 1 && (
                    <div className="space-y-2.5">
                      {step.results.length === 0 ? (
                        <p className="text-slate-500">
                          No matching chunks retrieved from ChromaDB. Upload documents in the sidebar to enable RAG context.
                        </p>
                      ) : (
                        step.results.map((hit, idx) => (
                          <div
                            key={`${hit.source}-${hit.chunk_index}-${idx}`}
                            className="rounded-lg border border-slate-800 bg-slate-900/70 p-3"
                          >
                            <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2 text-[11px]">
                              <span className="font-mono font-medium text-sky-300">
                                {hit.source} (chunk {hit.chunk_index + 1}/{hit.total_chunks})
                              </span>
                              <span className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-400">
                                sim: {hit.score.toFixed(3)}
                              </span>
                            </div>
                            <p className="whitespace-pre-wrap leading-relaxed text-slate-300">{hit.text}</p>
                          </div>
                        ))
                      )}
                    </div>
                  )}

                  {step.step === 2 && (
                    <div className="space-y-3">
                      {step.tool_calls.length === 0 ? (
                        <p className="text-slate-400">No external tool calls were required for this query.</p>
                      ) : (
                        step.tool_calls.map((tc, idx) => (
                          <div
                            key={`${tc.tool}-${idx}`}
                            className="rounded-lg border border-slate-800 bg-slate-900/70 p-3"
                          >
                            <div className="mb-2 flex items-center justify-between">
                              <span className="font-mono font-semibold text-violet-300">{tc.tool}()</span>
                              <span className="text-[11px] text-slate-500">Iteration #{tc.iteration}</span>
                            </div>
                            <div className="grid gap-2 md:grid-cols-2">
                              <div>
                                <p className="mb-1 text-[10px] font-semibold tracking-wider text-slate-500 uppercase">
                                  Arguments
                                </p>
                                <pre className="overflow-x-auto rounded bg-slate-950 p-2 text-[11px] text-slate-300">
                                  {JSON.stringify(tc.arguments, null, 2)}
                                </pre>
                              </div>
                              <div>
                                <p className="mb-1 text-[10px] font-semibold tracking-wider text-slate-500 uppercase">
                                  Output
                                </p>
                                <pre className="overflow-x-auto rounded bg-slate-950 p-2 text-[11px] text-emerald-300">
                                  {JSON.stringify(tc.output, null, 2)}
                                </pre>
                              </div>
                            </div>
                          </div>
                        ))
                      )}
                      {step.agent_draft && (
                        <div className="rounded-lg border border-slate-800/80 bg-slate-900/40 p-3">
                          <p className="mb-1 text-[10px] font-semibold tracking-wider text-slate-500 uppercase">
                            Agent Draft Synthesis
                          </p>
                          <p className="whitespace-pre-wrap text-slate-300">{step.agent_draft}</p>
                        </div>
                      )}
                    </div>
                  )}

                  {step.step === 3 && (
                    <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-[11px] text-cyan-200">
                      {JSON.stringify(step.data, null, 2)}
                    </pre>
                  )}

                  {step.step === 4 && (
                    <pre className="overflow-x-auto rounded-lg bg-slate-900 p-3 text-[11px] text-emerald-200">
                      {JSON.stringify(step.data, null, 2)}
                    </pre>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
