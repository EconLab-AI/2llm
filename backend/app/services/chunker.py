import re
from typing import Any

import numpy as np
from sentence_transformers import SentenceTransformer


class Chunker:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self._model = SentenceTransformer(model_name)
        self._tokenizer = self._model.tokenizer

    def _count_tokens(self, text: str) -> int:
        return len(self._tokenizer.encode(text, add_special_tokens=False))

    def _split_paragraph(self, para: str, max_tokens: int) -> list[str]:
        """Split a single paragraph into sub-chunks when it exceeds max_tokens."""
        para_tokens = self._count_tokens(para)
        if para_tokens <= max_tokens:
            return [para]

        sentences = re.split(r"(?<=[.!?])\s+", para)
        sub_chunks: list[str] = []
        current = ""
        current_tokens = 0

        for sentence in sentences:
            sentence_tokens = self._count_tokens(sentence)
            if current and current_tokens + sentence_tokens > max_tokens:
                sub_chunks.append(current.strip())
                current = sentence
                current_tokens = sentence_tokens
            else:
                current = f"{current} {sentence}" if current else sentence
                current_tokens += sentence_tokens

        if current.strip():
            sub_chunks.append(current.strip())

        return sub_chunks if sub_chunks else [para]

    def split_text(self, text: str, max_tokens: int = 500) -> list[dict[str, Any]]:
        paragraphs = re.split(r"\n{2,}", text.strip())
        chunks: list[dict[str, Any]] = []
        current = ""
        current_tokens = 0

        for para in paragraphs:
            # If para itself exceeds max_tokens, split it further at sentence level
            sub_paras = self._split_paragraph(para, max_tokens)
            for sub in sub_paras:
                sub_tokens = self._count_tokens(sub)
                if current and current_tokens + sub_tokens > max_tokens:
                    chunks.append({
                        "content": current.strip(),
                        "index": len(chunks),
                        "token_count": current_tokens,
                    })
                    current = sub
                    current_tokens = sub_tokens
                else:
                    current = f"{current}\n\n{sub}" if current else sub
                    current_tokens += sub_tokens

        if current.strip():
            chunks.append({
                "content": current.strip(),
                "index": len(chunks),
                "token_count": self._count_tokens(current.strip()),
            })

        return chunks

    def embed(self, text: str) -> np.ndarray:
        return self._model.encode(text, normalize_embeddings=True)

    def embed_batch(self, texts: list[str]) -> np.ndarray:
        return self._model.encode(texts, normalize_embeddings=True, batch_size=32)
