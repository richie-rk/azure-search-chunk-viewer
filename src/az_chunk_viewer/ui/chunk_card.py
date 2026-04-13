from __future__ import annotations

from nicegui import ui

from az_chunk_viewer.providers.base import Chunk


def render_chunk_card(chunk: Chunk, max_preview: int = 500) -> None:
    """Render one chunk as a NiceGUI card."""
    with ui.card().classes("w-full mb-4"):
        # ---- Header row ----
        with ui.row().classes("w-full items-center justify-between"):
            ui.label(f"Chunk: {chunk.id[:60]}{'...' if len(chunk.id) > 60 else ''}").classes(
                "text-sm font-bold text-gray-300"
            )
            content_len = len(chunk.content)
            ui.badge(f"{content_len} chars", color="blue-grey").classes("text-xs")

        ui.separator()

        # ---- Metadata chips ----
        if chunk.metadata:
            with ui.row().classes("w-full flex-wrap gap-1"):
                for key, value in chunk.metadata.items():
                    display_val = str(value)
                    if len(display_val) > 80:
                        display_val = display_val[:77] + "..."
                    with ui.element("div").classes(
                        "bg-blue-900 text-blue-200 rounded px-2 py-0.5 text-xs"
                    ):
                        ui.label(f"{key}: {display_val}")

            ui.separator()

        # ---- Content ----
        content = chunk.content
        is_long = len(content) > max_preview
        truncated = content[:max_preview] + "..." if is_long else content

        content_label = ui.label(truncated).classes(
            "text-sm whitespace-pre-wrap text-gray-200"
        )

        if is_long:
            expanded = {"value": False}

            def toggle(
                label=content_label, chunk_data=chunk, state=expanded, preview_len=max_preview,
            ):
                state["value"] = not state["value"]
                label.set_text(
                    chunk_data.content
                    if state["value"]
                    else chunk_data.content[:preview_len] + "..."
                )

            ui.button(
                "Show more", on_click=toggle
            ).props("flat dense size=sm").classes("self-end mt-1")
