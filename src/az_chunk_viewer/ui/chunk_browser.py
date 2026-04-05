from __future__ import annotations

from nicegui import ui

from az_chunk_viewer.providers.base import BaseProvider
from az_chunk_viewer.ui.chunk_card import render_chunk_card


class ChunkBrowser:
    """Manages a paginated list of chunk cards."""

    def __init__(self, provider: BaseProvider, per_page: int = 50, max_preview: int = 500) -> None:
        self.provider = provider
        self.per_page = per_page
        self.max_preview = max_preview
        self.page = 0
        self.total = 0
        self._container: ui.column | None = None
        self._status_label: ui.label | None = None

    def render(self) -> None:
        """Build the browser UI and load the first page."""
        with ui.column().classes("w-full"):
            # Status bar
            with ui.row().classes("w-full items-center justify-between"):
                self._status_label = ui.label("Loading...").classes("text-sm text-gray-400")
                with ui.row().classes("gap-2"):
                    ui.button("Prev", on_click=self._prev).props("flat dense")
                    ui.button("Next", on_click=self._next).props("flat dense")

            # Chunk cards container
            self._container = ui.column().classes("w-full")

        self._load_page()

    def _load_page(self) -> None:
        """Fetch chunks for the current page and re-render cards."""
        if self._container is None:
            return

        self._container.clear()
        skip = self.page * self.per_page
        chunks, self.total = self.provider.fetch_chunks(top=self.per_page, skip=skip)

        start = skip + 1
        end = skip + len(chunks)
        if self._status_label is not None:
            if self.total > 0:
                self._status_label.set_text(
                    f"Showing {start}\u2013{end} of {self.total}"
                )
            else:
                self._status_label.set_text("No chunks found")

        with self._container:
            if not chunks:
                ui.label("No chunks to display.").classes("text-gray-500 py-8")
            else:
                for chunk in chunks:
                    render_chunk_card(chunk, max_preview=self.max_preview)

    def _prev(self) -> None:
        if self.page > 0:
            self.page -= 1
            self._load_page()

    def _next(self) -> None:
        max_page = max(0, (self.total - 1) // self.per_page)
        if self.page < max_page:
            self.page += 1
            self._load_page()
