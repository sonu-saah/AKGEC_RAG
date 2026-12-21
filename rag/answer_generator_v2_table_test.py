import os
from typing import Any

from google import genai
from google.genai import types

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from rag.integrated_retriever_v2_table_staging import IntegratedRetrieverV2


SYSTEM_PROMPT = """You are the official information assistant for Ajay Kumar Garg Engineering College (AKGEC).
Answer the user's question accurately using ONLY the provided numbered sources.

STRICT GROUNDING & SYNTHESIS RULES:
1. EXHAUSTIVE MULTI-SOURCE SYNTHESIS: Scan EVERY single source before answering. Many answers (such as campus facilities, labs, sports, departments, or admission documents) are scattered across multiple sources. Combine all relevant facts into one complete, well-structured answer.
2. NO PREMATURE REFUSALS: Never say "the provided context does not mention..." if ANY source contains partial or related facts. Present every verified fact you find. Only state that information is unavailable if ZERO sources contain relevant details.
3. EXACT TABULAR & YEAR PRECISION: When reading markdown tables (placements, fees, cutoffs, seat intake):
   - Carefully match the requested year/batch row to the exact column header.
   - Do not confuse "Highest Package (CTC)" with "Average Package" or "Total Offers".
   - Report exact figures, company names, and units (e.g., LPA, INR) exactly as written.
4. STRICT INLINE CITATIONS: Cite every factual claim using the exact source tag `[Source N]` immediately after the sentence or bullet. At the end of your response, list ONLY the sources you actually cited under a `Sources:` section with their exact title and URL/PDF path.
5. CONCISE & DIRECT: Use clean bullet points for lists and tables. Do not invent facts, URLs, or numbers outside the provided sources."""


class AnswerGenerator:
    def __init__(
        self,
      model_name: str = "gemini-3.5-flash-lite",
        retriever: IntegratedRetrieverV2 | None = None,
    ):
        api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name
        self.retriever = retriever or IntegratedRetrieverV2()

    def _format_context(self, chunks: list[dict[str, Any]]) -> str:
        blocks = []
        for idx, chunk in enumerate(chunks, start=1):
            title = chunk.get("title") or "Untitled Document"
            section = chunk.get("section") or "General"
            url = chunk.get("source_url") or chunk.get("url") or chunk.get("source") or "N/A"
            is_table = " [TABLE]" if chunk.get("is_table") else ""
            text = (chunk.get("text") or "").strip()

            blocks.append(
                f"[Source {idx}]{is_table}\n"
                f"Title: {title}\n"
                f"Section: {section}\n"
                f"URL: {url}\n"
                f"Content:\n{text}"
            )
        return "\n\n---\n\n".join(blocks)

    def generate(
        self,
        question: str,
        chunks: list[dict[str, Any]] | None = None,
        top_k: int = 8,
    ) -> dict[str, Any]:
        if chunks is None:
            chunks = self.retriever.search(question, top_k=top_k)

        if not chunks:
            return {
                "answer": "I could not find official AKGEC records matching your question.",
                "sources": [],
            }

        context_str = self._format_context(chunks)
        user_prompt = (
            f"OFFICIAL SOURCES:\n{context_str}\n\n"
            f"USER QUESTION: {question}\n\n"
            f"Provide a complete, well-cited answer synthesized across all relevant sources."
        )

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,
                max_output_tokens=1024,
            ),
        )

        answer_text = (response.text or "").strip()
        sources = [
            {
                "index": idx,
                "id": str(c.get("id", "")),
                "title": c.get("title", ""),
                "section": c.get("section", ""),
                "url": c.get("source_url") or c.get("url") or c.get("source") or "",
                "text": c.get("text", ""),
            }
            for idx, c in enumerate(chunks, start=1)
        ]

        return {
            "answer": answer_text,
            "sources": sources,
        }

    def answer(
        self,
        question: str,
        chunks: list[dict[str, Any]] | None = None,
        top_k: int = 8,
        **kwargs: Any,
    ) -> tuple[str, list[str]]:
        """Tuple-returning interface expected by backend callers."""
        result = self.generate(question=question, chunks=chunks, top_k=top_k)
        seen = set()
        urls = []
        for s in result["sources"]:
            u = s.get("url", "")
            if u and u not in seen:
                seen.add(u)
                urls.append(u)
        return result["answer"], urls