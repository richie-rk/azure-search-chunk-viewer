"""Dynamic metadata parser and field analyzer.

Handles JSON strings, Python dict literals, nested metadata_info,
and any other shape that might come back from a vector store.
"""

from __future__ import annotations

import ast
import json
from collections import defaultdict
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from az_chunk_viewer.providers.base import Chunk

def parse_metadata(raw_value: str | dict | None) -> dict[str, Any]:
    """Parse metadata from any format into a flat dict.

    Handles:
    1. Already a dict -> flatten and return
    2. JSON string -> json.loads()
    3. Python dict string (single quotes) -> ast.literal_eval()
    4. Nested metadata_info strings inside the dict -> recursively flatten
    5. None / empty -> {}
    6. Unparseable -> {"_raw": original_string}
    """
    if raw_value is None:
        return {}

    if isinstance(raw_value, dict):
        return _flatten(raw_value)

    if not isinstance(raw_value, str):
        return {"_raw": str(raw_value)}

    raw_value = raw_value.strip()
    if not raw_value:
        return {}

    # Try JSON first
    try:
        parsed = json.loads(raw_value)
        if isinstance(parsed, dict):
            return _flatten(parsed)
        return {"_raw": raw_value}
    except (json.JSONDecodeError, ValueError):
        pass

    # Try Python literal
    try:
        parsed = ast.literal_eval(raw_value)
        if isinstance(parsed, dict):
            return _flatten(parsed)
        return {"_raw": raw_value}
    except (ValueError, SyntaxError):
        pass

    return {"_raw": raw_value}


def _flatten(d: dict, parent_key: str = "", sep: str = ".") -> dict:
    """Flatten nested dicts, recursively parsing string-encoded sub-dicts."""
    items: list[tuple[str, object]] = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k

        # If the value is itself a JSON / Python-dict string, parse it first
        if isinstance(v, str):
            inner = _try_parse_string(v)
            if inner is not None:
                items.extend(_flatten(inner, new_key, sep).items())
                continue

        if isinstance(v, dict):
            items.extend(_flatten(v, new_key, sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def _try_parse_string(s: str) -> dict | None:
    """Attempt to parse a string as a JSON or Python dict; return None on failure."""
    s = s.strip()
    if not s.startswith("{"):
        return None
    try:
        parsed = json.loads(s)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, ValueError):
        pass
    try:
        parsed = ast.literal_eval(s)
        if isinstance(parsed, dict):
            return parsed
    except (ValueError, SyntaxError):
        pass
    return None


# Field analysis

_CATEGORICAL_THRESHOLD = 50  # max unique values to treat as categorical


def analyze_metadata_fields(chunks: list[Chunk]) -> dict[str, dict[str, Any]]:
    """Scan chunks and return per-field analysis.

    Returns a dict like::

        {
            "chunk_type": {
                "type": "categorical",
                "unique_values": ["table_row", "text", ...],
                "count": 286,
                "coverage": 1.0,
                "filterable": True,
            },
            "page": {
                "type": "numeric",
                "min": 1,
                "max": 53,
                "count": 286,
                "coverage": 1.0,
                "filterable": True,
            },
        }
    """
    if not chunks:
        return {}

    field_values: dict[str, list] = defaultdict(list)
    total = len(chunks)

    for chunk in chunks:
        for key, value in chunk.metadata.items():
            field_values[key].append(value)

    analysis: dict[str, dict] = {}
    for field_name, values in field_values.items():
        info = _analyze_single_field(field_name, values, total)
        analysis[field_name] = info

    return analysis


def _analyze_single_field(name: str, values: list, total: int) -> dict:
    count = len(values)
    coverage = count / total if total else 0.0

    # Try numeric
    numeric_vals = []
    for v in values:
        if isinstance(v, (int, float)):
            numeric_vals.append(v)
        elif isinstance(v, str):
            try:
                numeric_vals.append(float(v))
            except ValueError:
                pass

    if numeric_vals and len(numeric_vals) >= count * 0.8:
        return {
            "type": "numeric",
            "min": min(numeric_vals),
            "max": max(numeric_vals),
            "count": count,
            "coverage": coverage,
            "filterable": True,
        }

    # Categorical vs text
    unique = set(str(v) for v in values)
    if len(unique) <= _CATEGORICAL_THRESHOLD:
        return {
            "type": "categorical",
            "unique_values": sorted(unique),
            "count": count,
            "coverage": coverage,
            "filterable": True,
        }

    return {
        "type": "text",
        "unique_count": len(unique),
        "count": count,
        "coverage": coverage,
        "filterable": False,
    }
