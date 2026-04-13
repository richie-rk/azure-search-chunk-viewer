"""Tests for az_chunk_viewer.core.config."""
from __future__ import annotations

from pathlib import Path

import yaml

from az_chunk_viewer.core.config import (
    Config,
    ConnectionConfig,
    load_config,
)


class TestLoadConfig:
    def test_generates_default_when_missing(self, tmp_path: Path):
        config_path = tmp_path / "config.yaml"
        config = load_config(config_path)

        assert config_path.exists()
        assert isinstance(config, Config)
        assert len(config.connections) == 1
        assert config.connections[0].name == "My Azure Search Index"

    def test_loads_valid_yaml(self, tmp_path: Path):
        config_path = tmp_path / "config.yaml"
        data = {
            "app": {
                "title": "Test App",
                "theme": "light",
                "chunks_per_page": 25,
                "max_content_preview": 300,
            },
            "connections": [
                {
                    "name": "test-conn",
                    "provider": "azure_search",
                    "default": True,
                    "settings": {
                        "service_name": "my-svc",
                        "index_name": "my-idx",
                        "api_key": "key123",
                    },
                }
            ],
        }
        with open(config_path, "w") as f:
            yaml.dump(data, f)

        config = load_config(config_path)
        assert config.app.title == "Test App"
        assert config.app.theme == "light"
        assert config.app.chunks_per_page == 25
        assert config.connections[0].name == "test-conn"
        assert config.connections[0].settings["service_name"] == "my-svc"

    def test_missing_app_section_uses_defaults(self, tmp_path: Path):
        config_path = tmp_path / "config.yaml"
        data = {"connections": []}
        with open(config_path, "w") as f:
            yaml.dump(data, f)

        config = load_config(config_path)
        assert config.app.title == "Chunk Visualizer"
        assert config.app.chunks_per_page == 50

    def test_missing_connections_returns_empty(self, tmp_path: Path):
        config_path = tmp_path / "config.yaml"
        data = {"app": {"title": "Hello"}}
        with open(config_path, "w") as f:
            yaml.dump(data, f)

        config = load_config(config_path)
        assert config.connections == []


class TestGetDefaultConnection:
    def test_returns_marked_default(self):
        c1 = ConnectionConfig(name="a", default=False)
        c2 = ConnectionConfig(name="b", default=True)
        config = Config(connections=[c1, c2])
        assert config.get_default_connection() is c2

    def test_returns_first_when_none_marked(self):
        c1 = ConnectionConfig(name="a", default=False)
        c2 = ConnectionConfig(name="b", default=False)
        config = Config(connections=[c1, c2])
        assert config.get_default_connection() is c1

    def test_returns_none_on_empty(self):
        config = Config(connections=[])
        assert config.get_default_connection() is None


class TestValidate:
    def test_valid_config_no_errors(self):
        conn = ConnectionConfig(
            name="test",
            provider="azure_search",
            settings={
                "service_name": "svc",
                "index_name": "idx",
                "api_key": "key",
            },
        )
        config = Config(connections=[conn])
        assert config.validate() == []

    def test_no_connections(self):
        config = Config(connections=[])
        errors = config.validate()
        assert len(errors) == 1
        assert "No connections" in errors[0]

    def test_empty_name(self):
        conn = ConnectionConfig(
            name="  ",
            settings={
                "service_name": "svc",
                "index_name": "idx",
                "api_key": "key",
            },
        )
        config = Config(connections=[conn])
        errors = config.validate()
        assert any("'name' is required" in e for e in errors)

    def test_placeholder_values_detected(self):
        conn = ConnectionConfig(
            name="test",
            settings={
                "service_name": "YOUR_SERVICE_NAME",
                "index_name": "YOUR_INDEX_NAME",
                "api_key": "YOUR_API_KEY",
            },
        )
        config = Config(connections=[conn])
        errors = config.validate()
        assert len(errors) == 3
        assert all("placeholder" in e for e in errors)

    def test_missing_settings_keys(self):
        conn = ConnectionConfig(name="test", settings={})
        config = Config(connections=[conn])
        errors = config.validate()
        assert len(errors) == 3
        assert any("service_name" in e for e in errors)
        assert any("index_name" in e for e in errors)
        assert any("api_key" in e for e in errors)


class TestConfigPath:
    def test_path_property(self, tmp_path: Path):
        config = load_config(tmp_path / "config.yaml")
        assert config.path == tmp_path / "config.yaml"

    def test_path_none_by_default(self):
        config = Config()
        assert config.path is None


class TestSaveRoundTrip:
    def test_save_and_reload(self, tmp_path: Path):
        config_path = tmp_path / "config.yaml"
        original = load_config(config_path)
        original.app.title = "Modified Title"
        original.save()

        reloaded = load_config(config_path)
        assert reloaded.app.title == "Modified Title"
