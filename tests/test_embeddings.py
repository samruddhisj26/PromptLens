"""Tests for embeddings using a deterministic stub encoder.

We don't load sentence-transformers in tests — it's heavy and slow.
A simple bag-of-tokens hashing encoder is sufficient to verify the math.
"""
import hashlib
from collections.abc import Sequence

import pytest

from backend.services import embeddings


def _stub_encode(texts: Sequence[str]) -> list[list[float]]:
    """Hash each token to a position in a 64-d vector. Fully deterministic."""
    DIM = 64
    out: list[list[float]] = []
    for t in texts:
        vec = [0.0] * DIM
        tokens = t.lower().split()
        if not tokens:
            out.append(vec)
            continue
        for tok in tokens:
            idx = int(hashlib.md5(tok.encode()).hexdigest(), 16) % DIM
            vec[idx] += 1.0
        # L2 normalize
        norm = sum(x * x for x in vec) ** 0.5
        if norm > 0:
            vec = [x / norm for x in vec]
        out.append(vec)
    return out


@pytest.fixture(autouse=True)
def use_stub_encoder():
    embeddings.set_encoder(_stub_encode)
    yield
    embeddings.set_encoder(None)


def test_cosine_identical_vectors():
    assert embeddings.cosine([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)


def test_cosine_orthogonal():
    assert embeddings.cosine([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)


def test_cosine_zero_vector():
    assert embeddings.cosine([0.0, 0.0], [1.0, 1.0]) == 0.0


async def test_cosine_sim_identical_strings():
    sim = await embeddings.cosine_sim("hello world", "hello world")
    assert sim == pytest.approx(1.0)


async def test_cosine_sim_disjoint():
    sim = await embeddings.cosine_sim("apple banana", "carrot dog")
    assert sim == pytest.approx(0.0)


async def test_avg_pairwise_single():
    # With one item, consistency is perfect (no variance to measure)
    avg = await embeddings.avg_pairwise_cosine(["only"])
    assert avg == 1.0


async def test_avg_pairwise_identical():
    avg = await embeddings.avg_pairwise_cosine(["a b", "a b", "a b"])
    assert avg == pytest.approx(1.0)


async def test_avg_pairwise_distinct_lower():
    avg_same = await embeddings.avg_pairwise_cosine(["x y", "x y"])
    avg_diff = await embeddings.avg_pairwise_cosine(["x y", "p q"])
    assert avg_diff < avg_same
