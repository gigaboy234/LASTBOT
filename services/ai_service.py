from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

from services.rag_service import LocalPdfKnowledgeBase, SearchChunk

logger = logging.getLogger(__name__)


class GenApiPdfQAService:
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str,
        knowledge_base: LocalPdfKnowledgeBase,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.knowledge_base = knowledge_base

    async def answer_question(self, question: str) -> tuple[str, list[SearchChunk]] | None:
        question = (question or "").strip()
        if not question:
            logger.warning("AI question is empty")
            return None

        if not self.api_key:
            logger.warning("GENAPI_API_KEY is empty, AI answer skipped")
            return None

        logger.info("AI question received: %s", question)

        chunks = await asyncio.to_thread(self.knowledge_base.search, question, 4)
        logger.info("RAG search finished: found_chunks=%s", len(chunks))

        if not chunks:
            logger.warning("No relevant PDF chunks found for question: %s", question)
            return None

        for idx, chunk in enumerate(chunks, start=1):
            logger.info(
                "Chunk %s | page=%s | score=%.3f | preview=%s",
                idx,
                chunk.page,
                chunk.score,
                chunk.text[:180].replace("\n", " "),
            )

        prompt_context = self._build_context(chunks)
        answer = await self._call_genapi(question=question, context=prompt_context)

        if not answer:
            logger.warning("GenAPI returned empty answer")
            return None

        logger.info("AI answer generated successfully")
        return answer, chunks

    def _build_context(self, chunks: list[SearchChunk]) -> str:
        parts = []
        for idx, chunk in enumerate(chunks, start=1):
            parts.append(f"[Фрагмент {idx} | страница {chunk.page}]\n{chunk.text}")
        return "\n\n".join(parts)

    async def _call_genapi(self, question: str, context: str) -> str | None:
        url = f"{self.base_url}/chat/completions"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        system_prompt = (
            "Ты HR-ассистент компании. "
            "Отвечай только на русском языке. "
            "Отвечай только на основе переданного контекста из внутреннего PDF-документа. "
            "Не выдумывай факты и не добавляй информацию, которой нет в контексте. "
            "Если в контексте есть хотя бы частично релевантная информация, "
            "сделай краткий и понятный ответ на её основе, можно аккуратно обобщать. "
            "Не пиши, что нет точного ответа, если по контексту можно дать полезное краткое описание. "
            "Фразу 'В предоставленном документе нет точного ответа на этот вопрос' используй "
            "только если контекст действительно не помогает ответить по существу. "
            "Отвечай кратко и ясно, максимум 4 предложения."
        )

        user_prompt = (
            f"Контекст:\n{context}\n\n"
            f"Вопрос сотрудника:\n{question}\n\n"
            "Ответь кратко и по существу."
        )

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "max_tokens": 220,
            "stream": False,
        }

        logger.info("Sending request to GenAPI: model=%s max_tokens=%s", self.model, payload["max_tokens"])

        timeout = aiohttp.ClientTimeout(total=60)

        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.post(url, headers=headers, json=payload) as response:
                    response_text = await response.text()
                    logger.info("GenAPI response status: %s", response.status)

                    if response.status >= 400:
                        logger.error("GenAPI error %s: %s", response.status, response_text)
                        return None

                    data = await response.json()
        except Exception:
            logger.exception("GenAPI request failed")
            return None

        try:
            content = data["choices"][0]["message"]["content"].strip()
        except Exception:
            logger.exception("Failed to parse GenAPI response: %s", data)
            return None

        if not content:
            return None

        return content