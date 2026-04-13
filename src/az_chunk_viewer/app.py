from __future__ import annotations

import logging

from nicegui import ui

from az_chunk_viewer.core.config import load_config
from az_chunk_viewer.ui.layout import AppLayout

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)


def create_app() -> None:
    """Set up the NiceGUI page."""
    config = load_config()

    @ui.page("/")
    def index():
        layout = AppLayout(config)
        layout.build()


def main() -> None:
    """CLI entry point (``chunk-visualizer`` command)."""
    create_app()
    ui.run(title="Chunk Visualizer", port=8081, reload=False)


if __name__ == "__main__":
    main()
