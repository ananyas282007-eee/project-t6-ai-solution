export interface HealthResponse {
  status: string;
  model: string;
  gemini_configured: boolean;
  indexed_documents: number;
}

export interface IndexedDocument {
  source: string;
  file_type: string;
  chunks: number;
  ingested_at: string;
}

export interface RagHit {
  text: string;
  source: string;
  chunk_index: number;
  total_chunks: number;
  file_type: string;
  score: number;
}

export interface ToolCallEvent {
  iteration: number;
  tool: string;
  arguments: Record<string, unknown>;
  output: Record<string, unknown>;
}

export interface StructuredAnswer {
  title: string;
  answer: string;
  key_points: string[];
  sources_used: string[];
}

export type HallucinationRisk = 'LOW' | 'MEDIUM' | 'HIGH';

export interface EvaluationReport {
  grounded_score: number;
  hallucination_risk: HallucinationRisk;
  unsupported_claims: string[];
  summary: string;
}

export interface Step1Rag {
  step: 1;
  name: string;
  status: string;
  chunks_found: number;
  sources: string[];
  results: RagHit[];
}

export interface Step2Tools {
  step: 2;
  name: string;
  status: string;
  iterations_used: number;
  calls_count: number;
  tool_calls: ToolCallEvent[];
  agent_draft: string;
}

export interface Step3Structured {
  step: 3;
  name: string;
  status: string;
  data: StructuredAnswer;
}

export interface Step4Eval {
  step: 4;
  name: string;
  status: string;
  data: EvaluationReport;
}

export type WorkflowStep = Step1Rag | Step2Tools | Step3Structured | Step4Eval;

export interface WorkflowResponse {
  timestamp: string;
  query: string;
  model: string;
  final_answer: StructuredAnswer;
  evaluation: EvaluationReport;
  steps: WorkflowStep[];
}

export interface HistoryEntry {
  timestamp: string;
  query: string;
  model?: string;
  title?: string;
  rag_chunks?: number;
  tool_calls?: number;
  grounded_score: number;
  hallucination_risk: HallucinationRisk;
}
