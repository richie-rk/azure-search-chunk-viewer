from __future__ import annotations

import logging

from nicegui import ui

from az_chunk_viewer.core.config import Config, ConnectionConfig
from az_chunk_viewer.providers import get_provider
from az_chunk_viewer.providers.base import BaseProvider
from az_chunk_viewer.ui.chunk_browser import ChunkBrowser

logger = logging.getLogger(__name__)


class AppLayout:
    """Builds and manages the top-level page layout."""

    def __init__(self, config: Config) -> None:
        self.config = config
        self.provider: BaseProvider | None = None
        self.active_conn: ConnectionConfig | None = None
        self._content_area: ui.column | None = None

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------

    def build(self) -> None:
        """Render the full page."""
        ui.dark_mode(self.config.app.theme == "dark")

        # ---- Header ----
        with ui.header().classes("items-center justify-between px-4"):
            ui.label(self.config.app.title).classes("text-xl font-bold")
            if len(self.config.connections) > 1:
                names = [c.name for c in self.config.connections]
                default_name = ""
                default_conn = self.config.get_default_connection()
                if default_conn:
                    default_name = default_conn.name
                ui.select(
                    names,
                    value=default_name,
                    on_change=lambda e: self._switch_connection(e.value),
                ).props("dense outlined dark").classes("min-w-[200px]")

        # ---- Main content ----
        with ui.column().classes("w-full max-w-6xl mx-auto p-4"):
            self._content_area = ui.column().classes("w-full")

        # Auto-connect to default
        default = self.config.get_default_connection()
        if default:
            self._connect(default)

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def _switch_connection(self, name: str) -> None:
        for c in self.config.connections:
            if c.name == name:
                self._connect(c)
                return

    def _connect(self, conn: ConnectionConfig) -> None:
        self.active_conn = conn

        if self._content_area is None:
            return
        self._content_area.clear()

        with self._content_area:
            spinner = ui.spinner("dots", size="lg")

        try:
            provider = get_provider(conn.provider)
            ok = provider.connect(conn.settings)
        except Exception:
            logger.exception("Provider init failed")
            ok = False
            provider = None

        spinner.delete()
        self._content_area.clear()

        if ok and provider:
            self.provider = provider
            with self._content_area:
                ui.label(f"Connected to {conn.name}").classes(
                    "text-green-400 text-sm mb-2"
                )
                browser = ChunkBrowser(
                    provider=provider,
                    per_page=self.config.app.chunks_per_page,
                    max_preview=self.config.app.max_content_preview,
                )
                browser.render()
        else:
            detail = ""
            if provider and hasattr(provider, "connection_error") and provider.connection_error:
                detail = provider.connection_error
            else:
                detail = (
                    "Check your config.yaml and ensure the service name, "
                    "index name, and API key are correct."
                )
            with self._content_area:
                ui.label("Connection failed").classes("text-red-400 text-lg mb-2")
                ui.label(
                    f"Could not connect to '{conn.name}'. {detail}"
                ).classes("text-gray-400")
                ui.label(
                    f"Config path: {self.config.path}"
                ).classes("text-gray-500 text-xs mt-2")
