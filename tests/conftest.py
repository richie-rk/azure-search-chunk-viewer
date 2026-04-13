from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from az_chunk_viewer.providers.base import Chunk


@pytest.fixture
def sample_chunks() -> list[Chunk]:
    """A small batch of chunks for metadata analysis tests."""
    return [
        Chunk(
            id="1",
            content="Hello world",
            metadata={"page": 1, "type": "text", "source": "doc.pdf"},
        ),
        Chunk(
            id="2",
            content="Foo bar baz",
            metadata={"page": 2, "type": "table_row", "source": "doc.pdf"},
        ),
        Chunk(
            id="3",
            content="Lorem ipsum",
            metadata={"page": 3, "type": "text", "source": "other.pdf"},
        ),
    ]


@pytest.fixture
def mock_search_results():
    """Factory for mock Azure Search results with get_count()."""
    def _make(docs: list[dict], count: int):
        results = MagicMock()
        results.get_count.return_value = count
        results.__iter__ = lambda self: iter(docs)
        return results
    return _make
