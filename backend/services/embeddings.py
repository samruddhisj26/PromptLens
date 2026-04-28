"""Embedding utilities — lazy-loaded sentence-transformers.

The actual model loads on first use to keep startup fast and to avoid the
PyTorch dependency at import time. Tests can swap in a stub via `set_encoder`.
"""
from __future__ import annotations

import asyncio
import math
from collections.abc import Callable
from typing import Sequence

EncoderFn = Callable[[Sequence[str]], list[list[float]]]

_encoder: EncoderFn | None = None
_lock = asyncio.Lock()


def set_encoder(encoder: EncoderFn | None) -> None:
    """Inject an encoder (used by tests)."""
    global _encoder
    _encoder = encoder


def _default_encoder() -> EncoderFn:
    """Lazy-import sentence-transformers and return its encode function."""
    from sentence_transformers import SentenceTransformer  # type: ignore

    model = SentenceTransformer("all-MiniLM-L6-v2")

    def encode(texts: Sequence[str]) -> list[list[float]]:
        arr = model.encode(list(texts), show_progress_bar=False, normalize_embeddings=True)
        return arr.tolist()

    return encode


async def get_encoder() -> EncoderFn:
    global _encoder
    if _encoder is not None:
        return _encoder
    async with _lock:
        if _encoder is None:
            _encoder = await asyncio.to_thread(_default_encoder)
    return _encoder


async def embed(texts: Sequence[str]) -> list[list[float]]:
    if not texts:
        return []
    encoder = await get_encoder()
    return await asyncio.to_thread(encoder, list(texts))


def cosine(a: list[float], b: list[float]) -> float:
    """Cosine similarity between two vectors."""
    if not a or not b:
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


async def cosine_sim(text_a: str, text_b: str) -> float:
    vecs = await embed([text_a, text_b])
    return cosine(vecs[0], vecs[1])


async def avg_pairwise_cosine(texts: Sequence[str]) -> float:
    """Average pairwise cosine similarity across a list of texts."""
    if len(texts) < 2:
        return 1.0
    vecs = await embed(list(texts))
    sims: list[float] = []
    for i in range(len(vecs)):
        for j in range(i + 1, len(vecs)):
            sims.append(cosine(vecs[i], vecs[j]))
    return sum(sims) / len(sims) if sims else 1.0
