"""Tests for az_chunk_viewer.core.metadata_parser."""
from __future__ import annotations

import json

import pytest

from az_chunk_viewer.core.metadata_parser import (
    _flatten,
    analyze_metadata_fields,
    parse_metadata,
)
from az_chunk_viewer.providers.base import Chunk

# ---------------------------------------------------------------
# parse_metadata
# ---------------------------------------------------------------

class TestParseMetadata:
    def test_none_returns_empty(self):
        assert parse_metadata(None) == {}

    def test_empty_string_returns_empty(self):
        assert parse_metadata("") == {}
        assert parse_metadata("   ") == {}

    def test_valid_json_dict(self):
        raw = json.dumps({"page": 1, "source": "a.pdf"})
        result = parse_metadata(raw)
        assert result == {"page": 1, "source": "a.pdf"}

    def test_python_dict_literal(self):
        raw = "{'page': 1, 'source': 'a.pdf'}"
        result = parse_metadata(raw)
        assert result == {"page": 1, "source": "a.pdf"}

    def test_already_a_dict(self):
        d = {"page": 1, "type": "text"}
        result = parse_metadata(d)
        assert result == d

    def test_nested_dict_flattened(self):
        d = {"meta": {"page": 1, "section": {"title": "Intro"}}}
        result = parse_metadata(d)
        assert result == {
            "meta.page": 1,
            "meta.section.title": "Intro",
        }

    def test_nested_json_string_inside_dict(self):
        inner = json.dumps({"page": 5, "author": "Alice"})
        d = {"info": inner, "type": "text"}
        result = parse_metadata(d)
        assert result == {
            "info.page": 5,
            "info.author": "Alice",
            "type": "text",
        }

    def test_non_dict_json_returns_raw(self):
        raw = json.dumps([1, 2, 3])
        result = parse_metadata(raw)
        assert result == {"_raw": raw}

    def test_non_string_non_dict_returns_raw(self):
        result = parse_metadata(42)
        assert result == {"_raw": "42"}

    def test_unparseable_string_returns_raw(self):
        raw = "not a dict at all"
        result = parse_metadata(raw)
        assert result == {"_raw": raw}

    def test_deeply_nested_flattening(self):
        d = {"a": {"b": {"c": {"d": "deep"}}}}
        result = parse_metadata(d)
        assert result == {"a.b.c.d": "deep"}


# ---------------------------------------------------------------
# _flatten
# ---------------------------------------------------------------

class TestFlatten:
    def test_simple_flat_dict(self):
        assert _flatten({"a": 1, "b": 2}) == {"a": 1, "b": 2}

    def test_nested_produces_dotted_keys(self):
        result = _flatten({"x": {"y": 10}})
        assert result == {"x.y": 10}

    def test_string_encoded_sub_dict_parsed(self):
        inner = json.dumps({"key": "val"})
        result = _flatten({"outer": inner})
        assert result == {"outer.key": "val"}

    def test_non_dict_string_kept_as_value(self):
        result = _flatten({"name": "hello"})
        assert result == {"name": "hello"}

    def test_mixed_nesting(self):
        inner = json.dumps({"nested": True})
        d = {"a": {"b": 1}, "c": inner, "d": "plain"}
        result = _flatten(d)
        assert result == {"a.b": 1, "c.nested": True, "d": "plain"}


# ---------------------------------------------------------------
# analyze_metadata_fields
# ---------------------------------------------------------------

class TestAnalyzeMetadataFields:
    def test_empty_list(self):
        assert analyze_metadata_fields([]) == {}

    def test_numeric_field_detection(self, sample_chunks):
        analysis = analyze_metadata_fields(sample_chunks)
        assert analysis["page"]["type"] == "numeric"
        assert analysis["page"]["min"] == 1
        assert analysis["page"]["max"] == 3
        assert analysis["page"]["count"] == 3
        assert analysis["page"]["coverage"] == 1.0

    def test_categorical_field_detection(self, sample_chunks):
        analysis = analyze_metadata_fields(sample_chunks)
        assert analysis["type"]["type"] == "categorical"
        assert set(analysis["type"]["unique_values"]) == {"text", "table_row"}
        assert analysis["type"]["count"] == 3

    def test_coverage_calculation(self):
        chunks = [
            Chunk(id="1", content="a", metadata={"x": 1}),
            Chunk(id="2", content="b", metadata={}),
            Chunk(id="3", content="c", metadata={"x": 3}),
        ]
        analysis = analyze_metadata_fields(chunks)
        assert analysis["x"]["coverage"] == pytest.approx(2 / 3)

    def test_text_field_detection(self):
        """Fields with > 50 unique values are classified as 'text'."""
        chunks = [
            Chunk(id=str(i), content="c", metadata={"uid": f"unique-{i}"})
            for i in range(60)
        ]
        analysis = analyze_metadata_fields(chunks)
        assert analysis["uid"]["type"] == "text"
        assert analysis["uid"]["unique_count"] == 60
        assert analysis["uid"]["filterable"] is False

    def test_numeric_threshold(self):
        """At least 80% of values must be numeric to classify as numeric."""
        chunks = [
            Chunk(id="1", content="a", metadata={"val": 10}),
            Chunk(id="2", content="b", metadata={"val": 20}),
            Chunk(id="3", content="c", metadata={"val": "not a number"}),
            Chunk(id="4", content="d", metadata={"val": 40}),
            Chunk(id="5", content="e", metadata={"val": 50}),
        ]
        analysis = analyze_metadata_fields(chunks)
        # 4/5 = 80%, should still be numeric
        assert analysis["val"]["type"] == "numeric"

    def test_below_numeric_threshold_is_categorical(self):
        """If < 80% are numeric, treat as categorical."""
        chunks = [
            Chunk(id="1", content="a", metadata={"val": 10}),
            Chunk(id="2", content="b", metadata={"val": "x"}),
            Chunk(id="3", content="c", metadata={"val": "y"}),
            Chunk(id="4", content="d", metadata={"val": 40}),
            Chunk(id="5", content="e", metadata={"val": "z"}),
        ]
        analysis = analyze_metadata_fields(chunks)
        # 2/5 = 40% numeric → not numeric
        assert analysis["val"]["type"] == "categorical"
