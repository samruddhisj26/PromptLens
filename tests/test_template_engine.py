import pytest

from backend.services import template_engine as te


class TestExtractVariables:
    def test_extracts_single_variable(self):
        assert te.extract_variables("Hello {{name}}") == {"name"}

    def test_extracts_multiple_variables(self):
        assert te.extract_variables("{{a}} and {{b}} and {{c}}") == {"a", "b", "c"}

    def test_handles_whitespace(self):
        assert te.extract_variables("{{ name }}") == {"name"}

    def test_dedupes(self):
        assert te.extract_variables("{{x}} {{x}} {{x}}") == {"x"}

    def test_empty_when_none(self):
        assert te.extract_variables("plain string") == set()


class TestValidate:
    def test_passes_with_input(self):
        result = te.validate("Answer this: {{input}}")
        assert result.has_input is True
        assert "input" in result.variables

    def test_raises_without_input(self):
        with pytest.raises(te.TemplateError, match="must reference"):
            te.validate("No variables here")

    def test_raises_with_other_vars_only(self):
        with pytest.raises(te.TemplateError):
            te.validate("Use {{context}} only")


class TestRender:
    def test_substitutes_variable(self):
        assert te.render("Hello {{name}}", {"name": "World"}) == "Hello World"

    def test_substitutes_multiple(self):
        result = te.render("{{a}}-{{b}}", {"a": "1", "b": "2"})
        assert result == "1-2"

    def test_leaves_unresolved_in_lenient_mode(self):
        assert te.render("{{a}}-{{b}}", {"a": "1"}) == "1-{{b}}"

    def test_strict_raises_on_missing(self):
        with pytest.raises(te.TemplateError, match="Missing variables"):
            te.render("{{a}}-{{b}}", {"a": "1"}, strict=True)

    def test_handles_whitespace_in_token(self):
        assert te.render("{{ name }}", {"name": "X"}) == "X"

    def test_none_value_becomes_empty(self):
        assert te.render("[{{x}}]", {"x": None}) == "[]"

    def test_non_string_values_coerced(self):
        assert te.render("n={{x}}", {"x": 42}) == "n=42"
