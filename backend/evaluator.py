from __future__ import annotations

import json
import os
import re
from typing import Any, Literal

# pyrefly: ignore[missing-import]
from openai import OpenAI
# pyrefly: ignore[missing-import]
from pydantic import BaseModel, Field

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")


class EvaluationResult(BaseModel):
    grounded_score: float = Field(ge=0.0, le=1.0, description="How well the answer is supported by the provided context.")
    hallucination_risk: Literal["LOW", "MEDIUM", "HIGH"] = Field(
        description="Risk level that the answer contains unsupported or fabricated claims."
    )
    unsupported_claims: list[str] = Field(
        default_factory=list,
        description="List of specific claims not supported by the retrieved RAG or tool context.",
    )
    summary: str = Field(description="Concise justification for the score and risk rating.")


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


def evaluate_answer(
    client: OpenAI,
    query: str,
    answer_text: str,
    context_text: str,
    model: str = GEMINI_MODEL,
) -> EvaluationResult:
    """Evaluate answer groundedness and hallucination risk using Gemini."""
    system_prompt = (
        "You are a strict AI grounding and hallucination evaluator. "
        "Compare the candidate answer strictly against the provided RAG and tool context. "
        "Return ONLY a valid JSON object matching this exact schema:\n"
        "{\n"
        '  "grounded_score": <float between 0.0 and 1.0>,\n'
        '  "hallucination_risk": <"LOW" | "MEDIUM" | "HIGH">,\n'
        '  "unsupported_claims": [<list of strings, empty if fully grounded>],\n'
        '  "summary": <brief 1-2 sentence explanation>\n'
        "}\n"
        "Guidelines:\n"
        "- LOW: grounded_score >= 0.75 and no major unsupported factual claims.\n"
        "- MEDIUM: 0.45 <= grounded_score < 0.75 or minor unsupported extrapolations.\n"
        "- HIGH: grounded_score < 0.45 or clear contradictions / fabricated specifics.\n"
        "If no RAG/tool context was provided and the answer states specific technical specs from memory, "
        "reflect that carefully as unsupported or moderate/high risk."
    )

    user_prompt = (
        f"USER QUERY:\n{query}\n\n"
        f"PROVIDED CONTEXT (RAG + TOOL OUTPUTS):\n{context_text or '(No context retrieved or tool outputs returned.)'}\n\n"
        f"GENERATED ANSWER:\n{answer_text}\n\n"
        "Evaluate the answer strictly against the provided context and return JSON only."
    )

    try:
        completion = client.chat.completions.create(
            model=model,
            temperature=0.0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        raw_content = completion.choices[0].message.content or "{}"
        parsed = _extract_json_object(raw_content)

        # Normalize risk string defensively
        risk = str(parsed.get("hallucination_risk", "MEDIUM")).upper().strip()
        if risk not in {"LOW", "MEDIUM", "HIGH"}:
            score_val = float(parsed.get("grounded_score", 0.5))
            risk = "LOW" if score_val >= 0.75 else "MEDIUM" if score_val >= 0.45 else "HIGH"
        parsed["hallucination_risk"] = risk

        return EvaluationResult.model_validate(parsed)
    except Exception as exc:
        return EvaluationResult(
            grounded_score=0.5,
            hallucination_risk="MEDIUM",
            unsupported_claims=[],
            summary=f"Evaluation fallback triggered: {exc}",
        )
