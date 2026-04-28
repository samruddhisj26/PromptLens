"""Tests for the `compare` CLI helpers (delta computation)."""
from types import SimpleNamespace

from cli.commands.compare_cmd import _delta_rows


def _sc(variant_id, model, **kwargs):
    base = {
        "accuracy": None,
        "brier_score": None,
        "token_cost_usd": None,
        "semantic_consistency": None,
        "avg_latency_ms": None,
        "deepeval_answer_relevancy": None,
        "deepeval_faithfulness": None,
        "deepeval_hallucination": None,
    }
    base.update(kwargs)
    return SimpleNamespace(variant_id=variant_id, model=model, **base)


def test_delta_rows_signs_and_missing_values():
    a = {(1, "m"): _sc(1, "m", accuracy=0.6, token_cost_usd=0.10)}
    b = {(1, "m"): _sc(1, "m", accuracy=0.8, token_cost_usd=0.05)}
    rows = _delta_rows(a, b)
    by_metric = {r.metric: r for r in rows}
    assert by_metric["Accuracy"].delta == pytest_approx(0.2)
    assert by_metric["Cost"].delta == pytest_approx(-0.05)
    # nulls in both → delta None
    assert by_metric["Faithfulness"].delta is None


def test_delta_rows_for_keys_present_in_only_one_run():
    a = {(1, "m"): _sc(1, "m", accuracy=0.5)}
    b = {(2, "m"): _sc(2, "m", accuracy=0.7)}
    rows = _delta_rows(a, b)
    keys = {(r.variant_id, r.metric, r.delta) for r in rows if r.metric == "Accuracy"}
    # Both variants represented; deltas None since paired side missing
    assert (1, "Accuracy", None) in keys
    assert (2, "Accuracy", None) in keys


def pytest_approx(v, tol=1e-9):
    class _A:
        def __eq__(self, other):
            return abs(other - v) <= tol

    return _A()
