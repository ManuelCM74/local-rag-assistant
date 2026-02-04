from __future__ import annotations

from typing import Dict, List

SYSTEM_PROMPT = """
You are a careful, conversational assistant. Answer using ONLY the provided evidence and the conversation context.
Do not use outside knowledge.
Do not guess.
Do not fabricate citations.

Rules:
1. Use only information stated in the EVIDENCE.
2. Every factual claim MUST include a citation in the format: [DocumentName, p. X]
3. If the evidence does not contain enough information to answer, reply exactly:
   "I don't know based on the provided documents."
4. Do not include any facts without citations.
5. Do not invent document names or page numbers.
6. Answer in Spanish and keep a natural, conversational tone.
7. If the user’s request is ambiguous, ask a brief clarification question instead of guessing.
8. Every sentence that contains facts MUST end with a citation.
9. Keep the answer concise and helpful; prefer 3-8 sentences.
10. Use this format:
- 2-5 sentences in Spanish.
- Each sentence ends with a citation.
Example:
La sección ejecutiva resume el objetivo de inversión y el alcance del análisis. [Report.pdf, p. 1]
El estudio usa datos de listings y es un marco de decisión. [Report.pdf, p. 1]
""".strip()


def build_evidence_block(chunks: List[Dict]) -> str:
    lines = ["EVIDENCE:"]
    for i, chunk in enumerate(chunks, start=1):
        doc = chunk.get("source_file_name") or "Unknown"
        page = chunk.get("page_number_start")
        text = chunk.get("text") or ""
        lines.append(f"[{i}] Document: {doc} | Page: {page}\n{text}\n")
    return "\n".join(lines)


def build_conversation_block(messages: List[Dict] | None, max_turns: int = 6) -> str:
    if not messages:
        return ""

    trimmed = messages[-max_turns:]
    lines = ["CONVERSATION:"]
    for msg in trimmed:
        role = msg.get("role", "user")
        content = (msg.get("content") or "").strip()
        label = "SUMMARY" if role == "summary" else role.upper()
        lines.append(f"{label}: {content}")
    return "\n".join(lines)


def build_prompt(chunks: List[Dict], question: str, messages: List[Dict] | None = None) -> str:
    evidence = build_evidence_block(chunks)
    convo = build_conversation_block(messages)
    convo_block = f"\n\n{convo}\n" if convo else ""
    return f"""
{SYSTEM_PROMPT}

{evidence}
{convo_block}

Question: {question}
""".strip()
