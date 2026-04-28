"""Anthropic Claude pricing per 1M tokens (USD).

Source: https://docs.anthropic.com/en/docs/about-claude/pricing
Conservative defaults; caller can override via PROMPTLENS_PRICING env var if needed.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPricing:
    input_per_mtok: float
    output_per_mtok: float


# Per 1,000,000 tokens (USD)
PRICING: dict[str, ModelPricing] = {
    "claude-3-5-sonnet-20241022": ModelPricing(3.00, 15.00),
    "claude-3-5-sonnet-latest": ModelPricing(3.00, 15.00),
    "claude-3-5-haiku-20241022": ModelPricing(0.80, 4.00),
    "claude-3-5-haiku-latest": ModelPricing(0.80, 4.00),
    "claude-3-opus-20240229": ModelPricing(15.00, 75.00),
    "claude-3-haiku-20240307": ModelPricing(0.25, 1.25),
    "claude-sonnet-4-6": ModelPricing(3.00, 15.00),
    "claude-opus-4-7": ModelPricing(15.00, 75.00),
    "claude-haiku-4-5-20251001": ModelPricing(0.80, 4.00),
}

DEFAULT_PRICING = ModelPricing(3.00, 15.00)


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Compute cost in USD for a single call."""
    p = PRICING.get(model, DEFAULT_PRICING)
    return (input_tokens / 1_000_000.0) * p.input_per_mtok + (
        output_tokens / 1_000_000.0
    ) * p.output_per_mtok
