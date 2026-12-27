"""Core conversion logic for tableforge. Standard library only."""
from __future__ import annotations

import csv
import html
import io
import json
from typing import Iterable, Sequence

Row = list[str]
ALIGNMENTS = ("left", "center", "right")


def _stringify(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def parse_delimited(text: str, delimiter: str | None = None) -> list[Row]:
    """Parse CSV/TSV text. Delimiter is sniffed (tab/comma/semicolon) if omitted."""
    if delimiter is None:
        first = next((ln for ln in text.splitlines() if ln.strip()), "")
        delimiter = max(("\t", ",", ";"), key=first.count)
    rows = [row for row in csv.reader(io.StringIO(text), delimiter=delimiter)]
    rows = [r for r in rows if any(cell.strip() for cell in r)]
    return normalize(rows)


def parse_json(text: str) -> list[Row]:
    """Parse JSON: a list of objects, or a list of lists (first row = header)."""
    data = json.loads(text)
    if not isinstance(data, list) or not data:
        raise ValueError("JSON input must be a non-empty array")
    if all(isinstance(item, dict) for item in data):
        headers: list[str] = []
        for item in data:
            for key in item:
                if key not in headers:
                    headers.append(key)
        rows = [headers] + [[_stringify(item.get(h)) for h in headers] for item in data]
        return normalize(rows)
    if all(isinstance(item, list) for item in data):
        return normalize([[_stringify(c) for c in row] for row in data])
    raise ValueError("JSON array items must be all objects or all arrays")


def parse_input(text: str, fmt: str = "auto", delimiter: str | None = None) -> list[Row]:
    if fmt == "json" or (fmt == "auto" and text.lstrip()[:1] in ("[", "{")):
        return parse_json(text)
    return parse_delimited(text, delimiter)


def normalize(rows: Sequence[Sequence[str]]) -> list[Row]:
    """Pad ragged rows to the widest row so every row has the same length."""
    width = max((len(r) for r in rows), default=0)
    return [list(r) + [""] * (width - len(r)) for r in rows]


def sort_rows(rows: list[Row], column: str | int, descending: bool = False,
              header: bool = True) -> list[Row]:
    if not rows:
        return rows
    head, body = (rows[0], rows[1:]) if header else (None, list(rows))
    if isinstance(column, str):
        if head is None or column not in head:
            raise ValueError(f"sort column not found: {column!r}")
        idx = head.index(column)
    else:
        idx = column - 1  # 1-based for CLI users
        if not 0 <= idx < len(rows[0]):
            raise ValueError(f"sort column out of range: {column}")

    def key(row: Row):
        cell = row[idx].strip()
        try:
            return (0, float(cell.replace(",", "")), "")
        except ValueError:
            return (1, 0.0, cell.lower())

    body = sorted(body, key=key, reverse=descending)
    return ([head] if head is not None else []) + body


def _truncate(cell: str, max_width: int | None) -> str:
    cell = cell.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    if max_width and len(cell) > max_width:
        return cell[: max_width - 1].rstrip() + "…" if max_width > 1 else "…"
    return cell


def _is_number(cell: str) -> bool:
    try:
        float(cell.strip().replace(",", ""))
        return bool(cell.strip())
    except ValueError:
        return False


def infer_alignments(rows: list[Row], header: bool = True) -> list[str]:
    """Right-align columns whose body cells are mostly numbers."""
    if not rows:
        return []
    body = rows[1:] if header else rows
    result = []
    for col in range(len(rows[0])):
        cells = [r[col] for r in body if r[col].strip()]
        numeric = sum(1 for c in cells if _is_number(c))
        result.append("right" if cells and numeric / len(cells) >= 0.8 else "left")
    return result


def to_markdown(rows: list[Row], aligns: Sequence[str] | None = None,
                max_width: int | None = None, header: bool = True) -> str:
    if not rows:
        return ""
    if not header:
        rows = [[f"col{i + 1}" for i in range(len(rows[0]))]] + rows
    if aligns is None:
        aligns = infer_alignments(rows)
    marks = {"left": ":---", "center": ":---:", "right": "---:"}
    lines = []
    for i, row in enumerate(rows):
        cells = [_truncate(c, max_width).replace("|", "\\|") for c in row]
        lines.append("| " + " | ".join(cells) + " |")
        if i == 0:
            lines.append("| " + " | ".join(marks[a] for a in aligns) + " |")
    return "\n".join(lines) + "\n"


def to_html(rows: list[Row], aligns: Sequence[str] | None = None,
            max_width: int | None = None, header: bool = True) -> str:
    if not rows:
        return ""
    if aligns is None:
        aligns = infer_alignments(rows, header=header)
    out = ["<table>"]
    body = rows
    if header:
        out.append("  <thead>")
        cells = "".join(
            f'<th style="text-align:{aligns[i]}">{html.escape(_truncate(c, max_width))}</th>'
            for i, c in enumerate(rows[0]))
        out.append(f"    <tr>{cells}</tr>")
        out.append("  </thead>")
        body = rows[1:]
    out.append("  <tbody>")
    for row in body:
        cells = "".join(
            f'<td style="text-align:{aligns[i]}">{html.escape(_truncate(c, max_width))}</td>'
            for i, c in enumerate(row))
        out.append(f"    <tr>{cells}</tr>")
    out += ["  </tbody>", "</table>"]
    return "\n".join(out) + "\n"


def to_csv(rows: Iterable[Row], delimiter: str = ",") -> str:
    buf = io.StringIO()
    csv.writer(buf, delimiter=delimiter, lineterminator="\n").writerows(rows)
    return buf.getvalue()
