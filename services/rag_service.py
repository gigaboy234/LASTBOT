from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from services.pdf_service import extract_pdf_pages


STOP_WORDS = {
    'и', 'в', 'во', 'на', 'с', 'со', 'по', 'к', 'ко', 'о', 'об', 'от', 'за', 'из', 'для',
    'что', 'это', 'как', 'а', 'но', 'или', 'у', 'не', 'да', 'же', 'ли', 'бы', 'при',
    'мы', 'вы', 'они', 'он', 'она', 'оно', 'их', 'его', 'ее', 'её', 'ты', 'я',
    'до', 'после', 'над', 'под', 'через', 'между', 'если', 'то', 'так', 'ну',
    'какие', 'какая', 'какой', 'какое', 'каких', 'кто', 'где', 'куда', 'зачем',
    'можно', 'нужно', 'есть', 'быть', 'такой', 'такая', 'такие',
    'компания', 'компании',
}


@dataclass(frozen=True)
class SearchChunk:
    chunk_id: str
    page: int
    text: str
    score: float


class LocalPdfKnowledgeBase:
    def __init__(self, pdf_path: Path, max_chunk_size: int = 1100, overlap_size: int = 180) -> None:
        self.pdf_path = pdf_path
        self.max_chunk_size = max_chunk_size
        self.overlap_size = overlap_size
        self._chunks: list[dict] = []
        self._loaded = False

    def expand_query(self, query: str) -> str:
        query = query.lower().strip()

        mappings = {
            'кто мы': 'компания т плюс описание компания чем занимается миссия ценности',
            'о компании': 'описание компании чем занимается компания миссия ценности деятельность',
            'что за компания': 'описание компании деятельность миссия ценности',
            'расскажи про компанию': 'описание компании чем занимается миссия ценности деятельность',
            'расскажи мне про компанию': 'описание компании чем занимается миссия ценности деятельность',
            'чем занимается компания': 'описание компании деятельность миссия',
            'что делает компания': 'описание компании деятельность миссия',
            'есть ли стажировки': 'стажировка стажировки практика практики студент студенты молодой специалист молодые специалисты обучение развитие',
            'есть ли стажировки в компании': 'стажировка стажировки практика практики студент студенты молодой специалист молодые специалисты обучение развитие',
            'а есть стажировки': 'стажировка стажировки практика практики студент студенты молодой специалист молодые специалисты обучение развитие',
            'стажировка': 'стажировка стажировки практика практики студент студенты молодой специалист молодые специалисты обучение',
            'стажировки': 'стажировка стажировки практика практики студент студенты молодой специалист молодые специалисты обучение',
            'практика': 'практика практики стажировка стажировки студент студенты молодой специалист обучение',
            'практики': 'практика практики стажировка стажировки студент студенты молодой специалист обучение',
            'студенты': 'студент студенты практика стажировка молодой специалист обучение',
            'студентам': 'студент студенты практика стажировка молодой специалист обучение',
            'молодые специалисты': 'молодой специалист молодые специалисты обучение развитие практика стажировка',
            'молодой специалист': 'молодой специалист молодые специалисты обучение развитие практика стажировка',
            'обучение': 'обучение развитие молодой специалист молодые специалисты практика стажировка',
            'развитие': 'развитие обучение молодой специалист молодые специалисты практика стажировка',
            'есть ли обучение': 'обучение развитие молодой специалист молодые специалисты практика стажировка',
        }

        for key, value in mappings.items():
            if key in query:
                print(f'EXPANDED QUERY: {value}')
                return value

        print(f'EXPANDED QUERY: {query}')
        return query

    def load(self) -> None:
        pages = extract_pdf_pages(self.pdf_path)
        chunks: list[dict] = []

        for page_data in pages:
            page_number = page_data['page']
            page_text = page_data['text']
            page_chunks = self._split_into_chunks(page_text)

            for idx, chunk_text in enumerate(page_chunks, start=1):
                chunks.append(
                    {
                        'chunk_id': f'p{page_number}_c{idx}',
                        'page': page_number,
                        'text': chunk_text,
                        'tokens': self._tokenize(chunk_text),
                        'normalized_text': self._normalize_text(chunk_text),
                    }
                )

        self._chunks = chunks
        self._loaded = True

    def is_loaded(self) -> bool:
        return self._loaded

    def chunk_count(self) -> int:
        return len(self._chunks)

    def search(self, query: str, top_k: int = 4) -> list[SearchChunk]:
        if not self._loaded:
            self.load()

        query = (query or '').strip()
        query = self.expand_query(query)
        if not query:
            return []

        query_tokens = self._tokenize(query)
        if not query_tokens:
            return []

        scored: list[SearchChunk] = []

        for chunk in self._chunks:
            score = self._score_chunk(query=query, query_tokens=query_tokens, chunk=chunk)
            if score < 2.8:
                continue

            scored.append(
                SearchChunk(
                    chunk_id=chunk['chunk_id'],
                    page=chunk['page'],
                    text=chunk['text'],
                    score=score,
                )
            )

        scored.sort(key=lambda item: item.score, reverse=True)

        if not scored:
            return []

        best_score = scored[0].score
        threshold = max(2.8, best_score * 0.55)

        filtered = [item for item in scored if item.score >= threshold]
        return filtered[:top_k]

    def _split_into_chunks(self, text: str) -> list[str]:
        paragraphs = [p.strip() for p in text.split('\n') if p.strip()]
        if not paragraphs:
            return []

        chunks: list[str] = []
        current = ''

        for paragraph in paragraphs:
            candidate = f'{current}\n{paragraph}'.strip() if current else paragraph

            if len(candidate) <= self.max_chunk_size:
                current = candidate
                continue

            if current:
                chunks.append(current)

            if len(paragraph) <= self.max_chunk_size:
                current = paragraph
                continue

            start = 0
            while start < len(paragraph):
                end = start + self.max_chunk_size
                piece = paragraph[start:end].strip()
                if piece:
                    chunks.append(piece)
                start += max(1, self.max_chunk_size - self.overlap_size)
            current = ''

        if current:
            chunks.append(current)

        return chunks

    def _normalize_text(self, text: str) -> str:
        text = text.lower().replace('ё', 'е')
        text = re.sub(r'[^a-zа-я0-9\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _tokenize(self, text: str) -> set[str]:
        normalized = self._normalize_text(text)
        tokens = re.findall(r'[a-zа-я0-9]{2,}', normalized)
        return {token for token in tokens if token not in STOP_WORDS}

    def _score_chunk(self, query: str, query_tokens: set[str], chunk: dict) -> float:
        chunk_text = chunk['normalized_text']
        chunk_tokens: set[str] = chunk['tokens']

        common_tokens = query_tokens & chunk_tokens
        if not common_tokens:
            return 0.0

        overlap_score = float(len(common_tokens)) * 4.0
        density_score = float(len(common_tokens)) / max(1.0, math.sqrt(len(chunk_tokens)))
        exact_phrase_score = 0.0
        heading_bonus = 0.0

        query_normalized = self._normalize_text(query)
        if query_normalized and query_normalized in chunk_text:
            exact_phrase_score += 10.0

        query_words = [w for w in query_normalized.split() if w not in STOP_WORDS]
        if len(query_words) >= 2:
            joined = ' '.join(query_words)
            if joined in chunk_text:
                exact_phrase_score += 6.0

        first_line = chunk['text'].split('\n', 1)[0].lower()
        for token in common_tokens:
            if token in first_line:
                heading_bonus += 1.2

        short_chunk_penalty = 0.0
        if len(chunk['text']) < 120:
            short_chunk_penalty = 1.5

        return overlap_score + density_score + exact_phrase_score + heading_bonus - short_chunk_penalty