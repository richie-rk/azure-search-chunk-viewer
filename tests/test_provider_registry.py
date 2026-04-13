"""Tests for az_chunk_viewer.providers registry."""
from __future__ import annotations

import pytest

from az_chunk_viewer.providers import PROVIDER_REGISTRY, get_provider
from az_chunk_viewer.providers.azure_search import AzureSearchProvider


class TestGetProvider:
    def test_azure_search_returns_instance(self):
        provider = get_provider("azure_search")
        assert isinstance(provider, AzureSearchProvider)

    def test_unknown_raises_value_error(self):
        with pytest.raises(ValueError, match="Unknown provider 'nonexistent'"):
            get_provider("nonexistent")


class TestRegistry:
    def test_contains_azure_search(self):
        assert "azure_search" in PROVIDER_REGISTRY
