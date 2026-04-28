"""CSV → TestCase row parser.

Supported columns:
  required: input, expected_output
  optional: context              (string)
            retrieval_context    (pipe-separated list of chunks)
            <any extra>          (kept in metadata_)
"""
import csv
import io
from dataclasses import dataclass


REQUIRED = {"input", "expected_output"}
RESERVED = REQUIRED | {"context", "retrieval_context"}


class CSVImportError(ValueError):
    pass


@dataclass
class ParsedTestCase:
    input: str
    expected_output: str
    context: str | None
    retrieval_context: list[str] | None
    extra_metadata: dict


@dataclass
class ParseResult:
    rows: list[ParsedTestCase]
    has_context: bool
    has_retrieval_context: bool
    extra_columns: list[str]


def parse_csv(text: str) -> ParseResult:
    """Parse CSV text into ParsedTestCase rows. Raises CSVImportError on bad input."""
    if not text.strip():
        raise CSVImportError("CSV is empty")

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise CSVImportError("CSV has no header row")

    fieldnames = [f.strip() for f in reader.fieldnames]
    missing = REQUIRED - set(fieldnames)
    if missing:
        raise CSVImportError(
            f"CSV missing required columns: {sorted(missing)}. "
            f"Got: {fieldnames}"
        )

    extra_columns = [f for f in fieldnames if f not in RESERVED]
    has_context = "context" in fieldnames
    has_retrieval = "retrieval_context" in fieldnames
    rows: list[ParsedTestCase] = []

    for line_no, row in enumerate(reader, start=2):
        input_val = (row.get("input") or "").strip()
        expected_val = (row.get("expected_output") or "").strip()
        if not input_val or not expected_val:
            raise CSVImportError(
                f"Row {line_no}: 'input' and 'expected_output' must be non-empty"
            )
        ctx_raw = row.get("context")
        ctx = ctx_raw.strip() if ctx_raw and ctx_raw.strip() else None

        retrieval: list[str] | None = None
        rc_raw = row.get("retrieval_context")
        if rc_raw and rc_raw.strip():
            retrieval = [
                chunk.strip() for chunk in rc_raw.split("|") if chunk.strip()
            ] or None

        extras = {col: row[col] for col in extra_columns if col in row and row[col] != ""}

        rows.append(
            ParsedTestCase(
                input=input_val,
                expected_output=expected_val,
                context=ctx,
                retrieval_context=retrieval,
                extra_metadata=extras,
            )
        )

    if not rows:
        raise CSVImportError("CSV has no data rows")

    return ParseResult(
        rows=rows,
        has_context=has_context,
        has_retrieval_context=has_retrieval,
        extra_columns=extra_columns,
    )
