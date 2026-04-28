"""Simple {{variable}} substitution for prompt templates.

Intentionally not Jinja2 — no loops or conditionals — so prompt text remains 100%
inspectable for an evaluation framework.
"""
import re
from dataclasses import dataclass

_TOKEN_RE = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class TemplateError(ValueError):
    pass


@dataclass(frozen=True)
class TemplateValidation:
    variables: set[str]
    has_input: bool
    warnings: list[str]


def extract_variables(template: str) -> set[str]:
    """Return the set of {{variable}} names in the template."""
    return set(_TOKEN_RE.findall(template))


def validate(template: str) -> TemplateValidation:
    """Validate a template; raise TemplateError if {{input}} is missing."""
    variables = extract_variables(template)
    has_input = "input" in variables
    warnings: list[str] = []
    if not has_input:
        raise TemplateError("Template must reference {{input}} at least once.")
    return TemplateValidation(variables=variables, has_input=has_input, warnings=warnings)


def render(template: str, variables: dict[str, str], strict: bool = False) -> str:
    """Substitute {{variable}} tokens with values from `variables`.

    If `strict=True`, raises TemplateError when a referenced variable is missing.
    Otherwise leaves unresolved tokens unchanged.
    """
    missing: list[str] = []

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in variables:
            value = variables[name]
            return "" if value is None else str(value)
        missing.append(name)
        return match.group(0)

    rendered = _TOKEN_RE.sub(replace, template)
    if strict and missing:
        raise TemplateError(
            f"Missing variables for template: {sorted(set(missing))}"
        )
    return rendered
