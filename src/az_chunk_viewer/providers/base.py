from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Chunk:
    """Universal chunk representation across all providers."""

    id: str
    content: str
    metadata: dict = field(default_factory=dict)
    raw_metadata: str = ""
    source_fields: dict = field(default_factory=dict)


class BaseProvider(ABC):
    """Every vector-store provider must implement these methods."""

    @abstractmethod
    def connect(self, settings: dict) -> bool:
        """Test connection and return True on success."""

    @abstractmethod
    def list_indexes(self) -> list[str]:
        """Return all index names available in this service."""

    @abstractmethod
    def switch_index(self, index_name: str) -> None:
        """Point the provider at a different index."""

    @abstractmethod
    def fetch_chunks(
        self,
        filter_expr: str | None = None,
        top: int = 50,
        skip: int = 0,
    ) -> tuple[list[Chunk], int]:
        """Fetch chunks with optional filter.

        Returns (chunks, total_count).
        """

    @abstractmethod
    def get_index_schema(self) -> list[dict]:
        """Return field definitions.

        Each dict: {"name": str, "type": str, "filterable": bool, ...}
        """

    @abstractmethod
    def get_filterable_fields(self) -> list[str]:
        """Return field names that support OData filtering."""

    @abstractmethod
    def search_chunks(
        self,
        query: str,
        filter_expr: str | None = None,
        top: int = 50,
    ) -> tuple[list[Chunk], int]:
        """Full-text search within chunks."""
