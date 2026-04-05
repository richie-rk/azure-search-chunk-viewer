from __future__ import annotations

import logging

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient

from az_chunk_viewer.core.metadata_parser import parse_metadata
from az_chunk_viewer.providers.base import BaseProvider, Chunk

logger = logging.getLogger(__name__)


class AzureSearchProvider(BaseProvider):
    """Provider for Azure Cognitive Search."""

    def __init__(self) -> None:
        self._search_client: SearchClient | None = None
        self._index_client: SearchIndexClient | None = None
        self._settings: dict = {}
        self._schema: list[dict] | None = None

    # ------------------------------------------------------------------
    # Connection
    # ------------------------------------------------------------------

    def connect(self, settings: dict) -> bool:
        self._settings = settings
        service = settings["service_name"]
        index = settings["index_name"]
        key = settings["api_key"]
        endpoint = f"https://{service}.search.windows.net"
        credential = AzureKeyCredential(key)

        try:
            self._index_client = SearchIndexClient(
                endpoint=endpoint, credential=credential
            )
            self._search_client = SearchClient(
                endpoint=endpoint,
                index_name=index,
                credential=credential,
            )
            # Quick connectivity test: fetch count
            result = self._search_client.search("*", top=0, include_total_count=True)
            _ = result.get_count()
            logger.info("Connected to Azure Search index '%s'", index)
            return True
        except Exception:
            logger.exception("Failed to connect to Azure Search")
            self._search_client = None
            self._index_client = None
            return False

    # ------------------------------------------------------------------
    # Schema
    # ------------------------------------------------------------------

    def get_index_schema(self) -> list[dict]:
        if self._schema is not None:
            return self._schema

        if self._index_client is None:
            return []

        index_name = self._settings["index_name"]
        try:
            index_def = self._index_client.get_index(index_name)
            self._schema = [
                {
                    "name": f.name,
                    "type": str(f.type),
                    "filterable": f.filterable,
                    "sortable": f.sortable,
                    "searchable": f.searchable,
                }
                for f in index_def.fields
            ]
        except Exception:
            logger.exception("Failed to get index schema")
            self._schema = []

        return self._schema

    def get_filterable_fields(self) -> list[str]:
        return [f["name"] for f in self.get_index_schema() if f.get("filterable")]

    # ------------------------------------------------------------------
    # Fetch
    # ------------------------------------------------------------------

    def fetch_chunks(
        self,
        filter_expr: str | None = None,
        top: int = 50,
        skip: int = 0,
    ) -> tuple[list[Chunk], int]:
        if self._search_client is None:
            return [], 0

        select = self._build_select()
        kwargs: dict = {
            "search_text": "*",
            "top": top,
            "skip": skip,
            "include_total_count": True,
        }
        if select:
            kwargs["select"] = select
        if filter_expr:
            kwargs["filter"] = filter_expr

        try:
            results = self._search_client.search(**kwargs)
            total = results.get_count() or 0
            chunks = [self._doc_to_chunk(doc) for doc in results]
            return chunks, int(total)
        except Exception:
            logger.exception("Failed to fetch chunks")
            return [], 0

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search_chunks(
        self,
        query: str,
        filter_expr: str | None = None,
        top: int = 50,
    ) -> tuple[list[Chunk], int]:
        if self._search_client is None:
            return [], 0

        select = self._build_select()
        kwargs: dict = {
            "search_text": query,
            "top": top,
            "include_total_count": True,
        }
        if select:
            kwargs["select"] = select
        if filter_expr:
            kwargs["filter"] = filter_expr

        try:
            results = self._search_client.search(**kwargs)
            total = results.get_count() or 0
            chunks = [self._doc_to_chunk(doc) for doc in results]
            return chunks, int(total)
        except Exception:
            logger.exception("Failed to search chunks")
            return [], 0

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _build_select(self) -> list[str] | None:
        """Build the list of fields to fetch, excluding vectors etc."""
        explicit = self._settings.get("fields")
        if explicit:
            return explicit

        schema = self.get_index_schema()
        if not schema:
            return None

        exclude = set(self._settings.get("exclude_fields", []))
        # Also exclude Collection(Edm.Single) vector fields automatically
        return [
            f["name"]
            for f in schema
            if f["name"] not in exclude
            and "Collection(Edm.Single)" not in f["type"]
        ]

    def _doc_to_chunk(self, doc: dict) -> Chunk:
        """Convert an Azure Search document dict to a Chunk."""
        content_field = self._settings.get("content_field", "content")
        metadata_field = self._settings.get("metadata_field", "metadata_info")

        content = doc.get(content_field, "") or ""
        raw_meta = doc.get(metadata_field, "")
        metadata = parse_metadata(raw_meta)

        # Merge top-level source fields into metadata
        source_fields = {}
        skip_keys = {content_field, metadata_field, "id", "@search.score"}
        for k, v in doc.items():
            if k not in skip_keys and v is not None:
                source_fields[k] = v
                # Also put them into metadata for display if not already there
                if k not in metadata:
                    metadata[k] = v

        return Chunk(
            id=doc.get("id", ""),
            content=content,
            metadata=metadata,
            raw_metadata=str(raw_meta),
            source_fields=source_fields,
        )
