from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_CONFIG = {
    "app": {
        "title": "Chunk Visualizer",
        "theme": "dark",
        "chunks_per_page": 50,
        "max_content_preview": 500,
    },
    "connections": [
        {
            "name": "My Azure Search Index",
            "provider": "azure_search",
            "default": True,
            "settings": {
                "service_name": "YOUR_SERVICE_NAME",
                "index_name": "YOUR_INDEX_NAME",
                "api_key": "YOUR_API_KEY",
                "api_version": "2024-07-01",
                "fields": [],
                "content_field": "content",
                "metadata_field": "metadata_info",
                "exclude_fields": ["content_vector"],
            },
        }
    ],
}


@dataclass
class AppConfig:
    title: str = "Chunk Visualizer"
    theme: str = "dark"
    chunks_per_page: int = 50
    max_content_preview: int = 500


@dataclass
class ConnectionConfig:
    name: str = ""
    provider: str = "azure_search"
    default: bool = False
    settings: dict = field(default_factory=dict)


@dataclass
class Config:
    app: AppConfig = field(default_factory=AppConfig)
    connections: list[ConnectionConfig] = field(default_factory=list)
    _path: Path | None = field(default=None, repr=False)

    def get_default_connection(self) -> ConnectionConfig | None:
        """Return the connection marked as default, or the first one."""
        for conn in self.connections:
            if conn.default:
                return conn
        return self.connections[0] if self.connections else None

    @property
    def path(self) -> Path | None:
        """Public accessor for the config file path."""
        return self._path

    def validate(self) -> list[str]:
        """Return a list of validation error messages (empty = valid)."""
        errors: list[str] = []
        if not self.connections:
            errors.append("No connections defined in config.yaml")
            return errors

        for i, conn in enumerate(self.connections):
            prefix = f"connections[{i}] ({conn.name or 'unnamed'})"
            if not conn.name.strip():
                errors.append(f"{prefix}: 'name' is required")

            settings = conn.settings
            for key in ("service_name", "index_name", "api_key"):
                val = settings.get(key, "")
                if not val or str(val).startswith("YOUR_"):
                    errors.append(
                        f"{prefix}: settings.{key} is missing or still has "
                        f"a placeholder value"
                    )
        return errors

    def save(self) -> None:
        """Write current config back to the YAML file."""
        if self._path is None:
            return
        data = {
            "app": {
                "title": self.app.title,
                "theme": self.app.theme,
                "chunks_per_page": self.app.chunks_per_page,
                "max_content_preview": self.app.max_content_preview,
            },
            "connections": [
                {
                    "name": c.name,
                    "provider": c.provider,
                    "default": c.default,
                    "settings": c.settings,
                }
                for c in self.connections
            ],
        }
        with open(self._path, "w", encoding="utf-8") as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)


def _generate_default_config(path: Path) -> None:
    """Write a starter config.yaml so the user knows what to fill in."""
    with open(path, "w", encoding="utf-8") as f:
        f.write("# Chunk Visualizer configuration\n")
        f.write("# Edit the connection settings below, then restart the app.\n\n")
        yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False)


def load_config(path: str | Path | None = None) -> Config:
    """Load config.yaml from *path* (default: ./config.yaml).

    If the file doesn't exist, a default one is generated.
    """
    if path is None:
        path = Path(os.getcwd()) / "config.yaml"
    path = Path(path)

    if not path.exists():
        _generate_default_config(path)

    with open(path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    app_raw = raw.get("app", {})
    app = AppConfig(
        title=app_raw.get("title", "Chunk Visualizer"),
        theme=app_raw.get("theme", "dark"),
        chunks_per_page=app_raw.get("chunks_per_page", 50),
        max_content_preview=app_raw.get("max_content_preview", 500),
    )

    connections = []
    for c in raw.get("connections", []):
        connections.append(
            ConnectionConfig(
                name=c.get("name", ""),
                provider=c.get("provider", "azure_search"),
                default=c.get("default", False),
                settings=c.get("settings", {}),
            )
        )

    config = Config(app=app, connections=connections, _path=path)
    errors = config.validate()
    if errors:
        logger = logging.getLogger(__name__)
        for err in errors:
            logger.warning("Config validation: %s", err)
    return config
