"""Provider registry — maps provider names to their classes."""

from az_chunk_viewer.providers.azure_search import AzureSearchProvider
from az_chunk_viewer.providers.base import BaseProvider, Chunk

PROVIDER_REGISTRY: dict[str, type[BaseProvider]] = {
    "azure_search": AzureSearchProvider,
}


def get_provider(name: str) -> BaseProvider:
    """Instantiate and return a provider by registry name."""
    cls = PROVIDER_REGISTRY.get(name)
    if cls is None:
        raise ValueError(
            f"Unknown provider '{name}'. "
            f"Available: {', '.join(PROVIDER_REGISTRY)}"
        )
    return cls()


__all__ = [
    "PROVIDER_REGISTRY",
    "get_provider",
    "BaseProvider",
    "Chunk",
    "AzureSearchProvider",
]
