from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# pyrefly: ignore[missing-import]
from dotenv import load_dotenv
# pyrefly: ignore[missing-import]
from openai import OpenAI
# pyrefly: ignore[missing-import]
from pydantic import BaseModel, Field

from evaluator import GEMINI_MODEL, evaluate_answer
from rag_store import get_rag_store
from tools import TOOL_SCHEMAS, execute_tool

BACKEND_DIR = Path(__file__).resolve().parent
ENV_PATH = BACKEND_DIR / ".env"
DATA_DIR = Path("/tmp/project_t6") if os.getenv("VERCEL") else BACKEND_DIR
LOGS_PATH = DATA_DIR / "workflow_logs.jsonl"

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
MAX_REACT_STEPS = 5

load_dotenv(ENV_PATH)


class StructuredAnswer(BaseModel):
    title: str = Field(description="Clear, concise title for the technical answer.")
    answer: str = Field(description="Well-structured explanation answering the user query.")
    key_points: list[str] = Field(default_factory=list, description="3 to 6 concise key takeaways.")
    sources_used: list[str] = Field(
        default_factory=list,
        description="Document filenames, reference keys, or tools actually used.",
    )


def get_gemini_api_key() -> str:
    load_dotenv(ENV_PATH, override=False)
    return os.getenv("GEMINI_API_KEY", "").strip()


def _create_gemini_client() -> OpenAI:
    api_key = get_gemini_api_key()
    if not api_key or api_key == "your_gemini_api_key_here":
        raise RuntimeError(
            "GEMINI_API_KEY is missing or still set to the placeholder in backend/.env."
        )
    return OpenAI(base_url=GEMINI_BASE_URL, api_key=api_key)


def _extract_json_object(raw_text: str) -> dict[str, Any]:
    text = (raw_text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise
        return json.loads(match.group(0))


def _format_rag_context(hits: list[dict[str, Any]]) -> str:
    if not hits:
        return "No indexed documents matched the query."
    blocks: list[str] = []
    for idx, hit in enumerate(hits, start=1):
        blocks.append(
            f"[RAG #{idx} | Source: {hit['source']} | Chunk {hit['chunk_index'] + 1}/{hit['total_chunks']} | Score: {hit['score']}]\n"
            f"{hit['text']}"
        )
    return "\n\n".join(blocks)


def _format_tool_context(tool_events: list[dict[str, Any]]) -> str:
    if not tool_events:
        return "No tools were invoked."
    blocks: list[str] = []
    for idx, event in enumerate(tool_events, start=1):
        blocks.append(
            f"[Tool #{idx}: {event['tool']} | Args: {json.dumps(event['arguments'])}]\n"
            f"Output: {json.dumps(event['output'])}"
        )
    return "\n\n".join(blocks)


def _append_workflow_log(entry: dict[str, Any]) -> None:
    LOGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOGS_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_workflow_history(limit: int = 20) -> list[dict[str, Any]]:
    if not LOGS_PATH.exists():
        return []
    entries: list[dict[str, Any]] = []
    with LOGS_PATH.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    entries.reverse()
    return entries[: max(1, min(limit, 100))]


def run_workflow(query: str) -> dict[str, Any]:
    """Execute the full end-to-end AI workflow for a user query."""
    clean_query = (query or "").strip()
    if not clean_query:
        raise ValueError("Query cannot be empty.")

    timestamp = datetime.now(timezone.utc).isoformat()
    client = _create_gemini_client()
    store = get_rag_store()

    # Step 1: Retrieve relevant context from ChromaDB
    rag_hits = store.retrieve(clean_query, top_k=4)
    rag_context_text = _format_rag_context(rag_hits)
    rag_sources = list(dict.fromkeys(hit["source"] for hit in rag_hits))

    step_1_rag = {
        "step": 1,
        "name": "RAG Retrieval",
        "status": "completed",
        "chunks_found": len(rag_hits),
        "sources": rag_sources,
        "results": rag_hits,
    }

    # Step 2: ReAct-style tool loop (max 5 iterations)
    agent_messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You are Project T6, an engineering AI assistant with access to tools. "
                "Use `lookup_reference` when the user asks about components/concepts like "
                "STM32F4, ESP32, LM7805, MPU6050, Zener Diode, or Parallel Resonance. "
                "Use `calculate_expression` whenever numeric calculations or formulas need to be computed. "
                "Rely on the provided RAG context and tool outputs. Do not fabricate values. "
                "Once you have gathered enough facts, provide a clear draft synthesis."
            ),
        },
        {
            "role": "user",
            "content": (
                f"User Query: {clean_query}\n\n"
                f"Retrieved Document Context:\n{rag_context_text}"
            ),
        },
    ]

    tool_events: list[dict[str, Any]] = []
    react_draft = ""

    for iteration in range(1, MAX_REACT_STEPS + 1):
        completion = client.chat.completions.create(
            model=GEMINI_MODEL,
            temperature=0.2,
            messages=agent_messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
        )
        message = completion.choices[0].message
        tool_calls = message.tool_calls or []

        if not tool_calls:
            react_draft = (message.content or "").strip()
            break

        # Append assistant message containing tool calls
        assistant_msg: dict[str, Any] = {
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in tool_calls
            ],
        }
        agent_messages.append(assistant_msg)

        for tc in tool_calls:
            fn_name = tc.function.name
            try:
                fn_args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                fn_args = {}

            tool_output = execute_tool(fn_name, fn_args)
            tool_events.append(
                {
                    "iteration": iteration,
                    "tool": fn_name,
                    "arguments": fn_args,
                    "output": tool_output,
                }
            )

            # IMPORTANT: Do NOT include a `name` field in role="tool" messages (Groq 400 error).
            agent_messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(tool_output),
                }
            )
    else:
        react_draft = "Completed maximum tool iterations. Proceeding to final structured synthesis."

    tool_context_text = _format_tool_context(tool_events)
    step_2_tools = {
        "step": 2,
        "name": "Tool Execution",
        "status": "completed",
        "iterations_used": min(
            MAX_REACT_STEPS,
            max((e["iteration"] for e in tool_events), default=1),
        ),
        "calls_count": len(tool_events),
        "tool_calls": tool_events,
        "agent_draft": react_draft,
    }

    # Step 3: Synthesize structured response validated by Pydantic
    synthesis_prompt = (
        "Synthesize the final answer as a strict JSON object with these exact keys:\n"
        "{\n"
        '  "title": "<concise title>",\n'
        '  "answer": "<clear, comprehensive answer grounded in the context>",\n'
        '  "key_points": ["<point 1>", "<point 2>", ...],\n'
        '  "sources_used": ["<document filename, reference key, or tool name>", ...]\n'
        "}\n"
        "Only cite facts supported by the RAG context or tool outputs. If neither contains the answer, say so honestly."
    )

    synth_completion = client.chat.completions.create(
        model=GEMINI_MODEL,
        temperature=0.1,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": synthesis_prompt},
            {
                "role": "user",
                "content": (
                    f"USER QUERY:\n{clean_query}\n\n"
                    f"RAG CONTEXT:\n{rag_context_text}\n\n"
                    f"TOOL OUTPUTS:\n{tool_context_text}\n\n"
                    f"AGENT DRAFT:\n{react_draft}"
                ),
            },
        ],
    )

    raw_synth = synth_completion.choices[0].message.content or "{}"
    try:
        synth_dict = _extract_json_object(raw_synth)
        structured_answer = StructuredAnswer.model_validate(synth_dict)
    except Exception:
        fallback_sources = list(
            dict.fromkeys(
                rag_sources + [f"tool:{e['tool']}" for e in tool_events]
            )
        )
        structured_answer = StructuredAnswer(
            title="Engineering Assistant Response",
            answer=react_draft or raw_synth,
            key_points=[],
            sources_used=fallback_sources,
        )

    step_3_structured = {
        "step": 3,
        "name": "Structured Answer",
        "status": "completed",
        "data": structured_answer.model_dump(),
    }

    # Step 4: Hallucination & groundedness evaluation
    combined_context = f"--- RAG CONTEXT ---\n{rag_context_text}\n\n--- TOOL OUTPUTS ---\n{tool_context_text}"
    answer_for_eval = (
        f"Title: {structured_answer.title}\n"
        f"Answer: {structured_answer.answer}\n"
        f"Key Points:\n" + "\n".join(f"- {pt}" for pt in structured_answer.key_points)
    )
    evaluation = evaluate_answer(
        client=client,
        query=clean_query,
        answer_text=answer_for_eval,
        context_text=combined_context,
        model=GEMINI_MODEL,
    )

    step_4_eval = {
        "step": 4,
        "name": "Hallucination Check",
        "status": "completed",
        "data": evaluation.model_dump(),
    }

    steps = [step_1_rag, step_2_tools, step_3_structured, step_4_eval]

    # Step 5: Append run log to workflow_logs.jsonl
    log_entry = {
        "timestamp": timestamp,
        "query": clean_query,
        "model": GEMINI_MODEL,
        "title": structured_answer.title,
        "rag_chunks": len(rag_hits),
        "tool_calls": len(tool_events),
        "grounded_score": evaluation.grounded_score,
        "hallucination_risk": evaluation.hallucination_risk,
        "steps": [
            {
                "step": 1,
                "name": "RAG Retrieval",
                "chunks_found": len(rag_hits),
                "sources": rag_sources,
            },
            {
                "step": 2,
                "name": "Tool Execution",
                "calls_count": len(tool_events),
                "tools": [e["tool"] for e in tool_events],
            },
            {
                "step": 3,
                "name": "Structured Answer",
                "title": structured_answer.title,
                "sources_used": structured_answer.sources_used,
            },
            {
                "step": 4,
                "name": "Hallucination Check",
                "grounded_score": evaluation.grounded_score,
                "hallucination_risk": evaluation.hallucination_risk,
            },
        ],
    }
    _append_workflow_log(log_entry)

    return {
        "timestamp": timestamp,
        "query": clean_query,
        "model": GEMINI_MODEL,
        "final_answer": structured_answer.model_dump(),
        "evaluation": evaluation.model_dump(),
        "steps": steps,
    }
