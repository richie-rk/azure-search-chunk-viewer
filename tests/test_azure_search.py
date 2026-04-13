"""Tests for az_chunk_viewer.providers.azure_search."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest

from az_chunk_viewer.providers.azure_search import AzureSearchProvider

VALID_SETTINGS = {
    "service_name": "test-svc",
    "index_name": "test-idx",
    "api_key": "test-key",
    "api_version": "2024-07-01",
    "fields": [],
    "content_field": "content",
    "metadata_field": "metadata_info",
    "exclude_fields": [],
}


class TestConnect:
    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_success(self, mock_index_cls, mock_search_cls):
        mock_search = MagicMock()
        mock_result = MagicMock()
        mock_result.get_count.return_value = 100
        mock_search.search.return_value = mock_result
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        ok = provider.connect(VALID_SETTINGS.copy())

        assert ok is True
        assert provider.connection_error is None

    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_auth_failure(self, mock_index_cls, mock_search_cls):
        from azure.core.exceptions import ClientAuthenticationError

        mock_search = MagicMock()
        mock_search.search.side_effect = ClientAuthenticationError("bad key")
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        ok = provider.connect(VALID_SETTINGS.copy())

        assert ok is False
        assert "Authentication failed" in provider.connection_error

    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_service_unreachable(self, mock_index_cls, mock_search_cls):
        from azure.core.exceptions import ServiceRequestError

        mock_search = MagicMock()
        mock_search.search.side_effect = ServiceRequestError("timeout")
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        ok = provider.connect(VALID_SETTINGS.copy())

        assert ok is False
        assert "unreachable" in provider.connection_error.lower()


class TestFetchChunks:
    def test_returns_empty_when_not_connected(self):
        provider = AzureSearchProvider()
        chunks, total = provider.fetch_chunks()
        assert chunks == []
        assert total == 0

    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_returns_mapped_chunks(self, mock_index_cls, mock_search_cls, mock_search_results):
        docs = [
            {"id": "1", "content": "Hello", "metadata_info": '{"page": 1}'},
            {"id": "2", "content": "World", "metadata_info": "{}"},
        ]

        mock_search = MagicMock()
        mock_search.search.return_value = mock_search_results(docs, 2)
        mock_search_cls.return_value = mock_search

        # Also mock the connectivity test in connect()
        connect_result = MagicMock()
        connect_result.get_count.return_value = 0
        mock_search.search.side_effect = [connect_result, mock_search_results(docs, 2)]

        provider = AzureSearchProvider()
        provider.connect(VALID_SETTINGS.copy())

        chunks, total = provider.fetch_chunks(top=10)
        assert total == 2
        assert len(chunks) == 2
        assert chunks[0].id == "1"
        assert chunks[0].content == "Hello"

    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_passes_filter_expr(self, mock_index_cls, mock_search_cls, mock_search_results):
        mock_search = MagicMock()
        connect_result = MagicMock()
        connect_result.get_count.return_value = 0
        mock_search.search.side_effect = [connect_result, mock_search_results([], 0)]
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        provider.connect(VALID_SETTINGS.copy())
        provider.fetch_chunks(filter_expr="type eq 'text'")

        # The second call to search should have the filter
        call_kwargs = mock_search.search.call_args_list[1][1]
        assert call_kwargs.get("filter") == "type eq 'text'"


class TestSearchChunks:
    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_passes_query_text(self, mock_index_cls, mock_search_cls, mock_search_results):
        mock_search = MagicMock()
        connect_result = MagicMock()
        connect_result.get_count.return_value = 0
        mock_search.search.side_effect = [connect_result, mock_search_results([], 0)]
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        provider.connect(VALID_SETTINGS.copy())
        provider.search_chunks("hello world")

        call_kwargs = mock_search.search.call_args_list[1][1]
        assert call_kwargs["search_text"] == "hello world"


class TestGetIndexSchema:
    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_caches_schema(self, mock_index_cls, mock_search_cls):
        mock_field = MagicMock()
        mock_field.name = "content"
        mock_field.type = "Edm.String"
        mock_field.filterable = False
        mock_field.sortable = False
        mock_field.searchable = True

        mock_index = MagicMock()
        mock_index.fields = [mock_field]

        mock_idx_client = MagicMock()
        mock_idx_client.get_index.return_value = mock_index
        mock_index_cls.return_value = mock_idx_client

        mock_search = MagicMock()
        connect_result = MagicMock()
        connect_result.get_count.return_value = 0
        mock_search.search.return_value = connect_result
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        provider.connect(VALID_SETTINGS.copy())

        schema1 = provider.get_index_schema()
        schema2 = provider.get_index_schema()

        assert schema1 == schema2
        # get_index should only be called once (cached)
        assert mock_idx_client.get_index.call_count == 1

    def test_returns_empty_when_not_connected(self):
        provider = AzureSearchProvider()
        assert provider.get_index_schema() == []


class TestBuildSelect:
    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_excludes_vector_fields(self, mock_index_cls, mock_search_cls):
        mock_fields = []
        for name, ftype in [("content", "Edm.String"), ("vec", "Collection(Edm.Single)")]:
            f = MagicMock()
            f.name = name
            f.type = ftype
            f.filterable = False
            f.sortable = False
            f.searchable = True
            mock_fields.append(f)

        mock_index = MagicMock()
        mock_index.fields = mock_fields

        mock_idx_client = MagicMock()
        mock_idx_client.get_index.return_value = mock_index
        mock_index_cls.return_value = mock_idx_client

        mock_search = MagicMock()
        connect_result = MagicMock()
        connect_result.get_count.return_value = 0
        mock_search.search.return_value = connect_result
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        provider.connect(VALID_SETTINGS.copy())

        select = provider._build_select()
        assert "content" in select
        assert "vec" not in select

    def test_uses_explicit_fields(self):
        provider = AzureSearchProvider()
        provider._settings = {"fields": ["a", "b"]}
        assert provider._build_select() == ["a", "b"]


class TestListIndexes:
    def test_returns_empty_when_not_connected(self):
        provider = AzureSearchProvider()
        assert provider.list_indexes() == []

    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_returns_index_names(self, mock_index_cls, mock_search_cls):
        idx1 = MagicMock()
        idx1.name = "index-a"
        idx2 = MagicMock()
        idx2.name = "index-b"

        mock_idx_client = MagicMock()
        mock_idx_client.list_indexes.return_value = [idx1, idx2]
        mock_index_cls.return_value = mock_idx_client

        mock_search = MagicMock()
        connect_result = MagicMock()
        connect_result.get_count.return_value = 0
        mock_search.search.return_value = connect_result
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        provider.connect(VALID_SETTINGS.copy())

        indexes = provider.list_indexes()
        assert indexes == ["index-a", "index-b"]


class TestSwitchIndex:
    def test_raises_when_not_connected(self):
        provider = AzureSearchProvider()
        with pytest.raises(RuntimeError, match="Not connected"):
            provider.switch_index("new-index")

    @patch("az_chunk_viewer.providers.azure_search.SearchClient")
    @patch("az_chunk_viewer.providers.azure_search.SearchIndexClient")
    def test_clears_schema_cache(self, mock_index_cls, mock_search_cls):
        mock_search = MagicMock()
        connect_result = MagicMock()
        connect_result.get_count.return_value = 0
        mock_search.search.return_value = connect_result
        mock_search_cls.return_value = mock_search

        provider = AzureSearchProvider()
        provider.connect(VALID_SETTINGS.copy())
        provider._schema = [{"name": "old"}]

        provider.switch_index("new-index")
        assert provider._schema is None
        assert provider._settings["index_name"] == "new-index"
