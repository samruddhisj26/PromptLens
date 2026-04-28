import pytest

from backend.services.csv_import import CSVImportError, parse_csv


def test_parses_minimal():
    csv = "input,expected_output\nhi,hello\n"
    result = parse_csv(csv)
    assert len(result.rows) == 1
    assert result.rows[0].input == "hi"
    assert result.rows[0].expected_output == "hello"
    assert result.rows[0].context is None
    assert result.rows[0].retrieval_context is None
    assert result.has_context is False
    assert result.has_retrieval_context is False


def test_parses_with_context():
    csv = "input,expected_output,context\nq,a,some ctx\n"
    result = parse_csv(csv)
    assert result.has_context is True
    assert result.rows[0].context == "some ctx"


def test_parses_retrieval_context_pipe_separated():
    csv = "input,expected_output,retrieval_context\nq,a,chunk1|chunk2|chunk3\n"
    result = parse_csv(csv)
    assert result.has_retrieval_context is True
    assert result.rows[0].retrieval_context == ["chunk1", "chunk2", "chunk3"]


def test_extra_columns_go_to_metadata():
    csv = "input,expected_output,topic,difficulty\nq,a,math,hard\n"
    result = parse_csv(csv)
    assert result.extra_columns == ["topic", "difficulty"]
    assert result.rows[0].extra_metadata == {"topic": "math", "difficulty": "hard"}


def test_empty_retrieval_context_is_none():
    csv = "input,expected_output,retrieval_context\nq,a,\n"
    result = parse_csv(csv)
    assert result.rows[0].retrieval_context is None


def test_missing_required_column_raises():
    with pytest.raises(CSVImportError, match="missing required columns"):
        parse_csv("input,foo\nhi,bar\n")


def test_empty_csv_raises():
    with pytest.raises(CSVImportError, match="empty"):
        parse_csv("   \n")


def test_no_data_rows_raises():
    with pytest.raises(CSVImportError, match="no data rows"):
        parse_csv("input,expected_output\n")


def test_blank_input_raises():
    with pytest.raises(CSVImportError, match="non-empty"):
        parse_csv("input,expected_output\n,a\n")


def test_blank_expected_output_raises():
    with pytest.raises(CSVImportError, match="non-empty"):
        parse_csv("input,expected_output\nq,\n")


def test_multiple_rows():
    csv = "input,expected_output\nq1,a1\nq2,a2\nq3,a3\n"
    result = parse_csv(csv)
    assert len(result.rows) == 3
    assert [r.input for r in result.rows] == ["q1", "q2", "q3"]
