# Chunk Visualizer

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A Python-native web tool purpose-built for browsing, searching, and analyzing chunks stored in Azure AI Search indexes, with intelligent metadata parsing and a zero-JavaScript UI.

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)

## Overview

Chunk Visualizer is a dedicated tool for exploring the contents of Azure AI Search indexes visually. It connects directly to your Azure Search service, retrieves chunks page by page using the official SDK, and renders each document as an interactive card showing its full content and all associated metadata fields — no queries, no code, no Azure Portal.

The application is built entirely in Python using NiceGUI — no JavaScript or frontend build step required. A YAML config file controls all connection settings and supports multiple named index connections with a configurable default.

## Features

- **Azure AI Search Native**: Built specifically for Azure AI Search using the official `azure-search-documents` SDK — no generic abstractions, full access to Azure-specific capabilities
- **Intelligent Metadata Parsing**: Handles JSON strings, Python dict literals, and deeply nested structures — flattened automatically with dot notation (e.g. `parent.child`)
- **Dynamic Field Analysis**: Auto-detects metadata field types (categorical, numeric, text, date) and calculates field coverage across all chunks
- **Schema Introspection**: Reads the index field definitions directly from Azure to drive the UI — no manual field configuration required
- **Server-Side Pagination**: Efficient `skip`/`top` pagination via the Azure Search SDK — handles large indexes without loading everything into memory
- **Automatic Vector Field Exclusion**: Detects and hides embedding vector fields (e.g. `content_vector`) from display automatically
- **Expandable Chunk Cards**: Each chunk shows a content preview with a toggle to reveal the full text, plus color-coded metadata key/value badges
- **Multi-Index Support**: Configure multiple Azure Search indexes in `config.yaml` and switch between them via a header dropdown
- **Pure Python UI**: NiceGUI-powered interface — no JavaScript, no build tools, just `uv run chunk-visualizer`

## Architecture

The system is organized into three independent layers: config, Azure Search integration, and UI.

### **Config System**

- **`core/config.py`**: Loads and validates `config.yaml` at startup; generates a default config on first run; supports save-back for future UI-based editing
- **`config.yaml`**: Single file in the working directory; supports multiple named Azure Search connections each with their own service, index, and field settings

### **Azure Search Integration**

- **`providers/azure_search.py`**: Core integration layer using `azure-search-documents`; handles authentication via `AzureKeyCredential`, paginated document fetch, index schema introspection, full-text search, and automatic field type detection
- **`providers/base.py`**: Defines the `Chunk` dataclass (id, content, metadata, source fields) that the Azure provider produces and the UI consumes

### **Metadata Engine**

- **`core/metadata_parser.py`**: Recursive parser that tries JSON → `ast.literal_eval()` → nested dict flattening; `analyze_metadata_fields()` scans chunks to classify field types and compute coverage statistics across the index

### **UI Layer**

- **`ui/layout.py`**: Top-level page structure — header with app title and connection selector dropdown; manages Azure Search connection lifecycle and error states
- **`ui/chunk_browser.py`**: Stateful pagination component; renders Prev/Next controls and fetches the correct page from Azure Search
- **`ui/chunk_card.py`**: Individual chunk card — truncated content with "Show more" toggle, metadata rendered as color-coded key/value badges

## Installation

### Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- An Azure AI Search service with at least one index and an API key

### Setup

1. Clone the repository:
```bash
git clone https://github.com/richie-rk/chunk-visualizer.git
cd chunk-visualizer
```

2. Install dependencies:

**Option A: Modern approach with uv (Recommended)**
```bash
# Creates venv automatically and installs all dependencies
uv sync --all-extras
```

**Option B: Traditional pip approach**
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

> **💡 Which method to choose?**
>
> - **uv (Option A)**: Significantly faster, automatically creates the venv, resolves dependencies from the lock file for reproducible installs
> - **pip (Option B)**: Traditional approach, works with any Python toolchain

3. Configure your Azure Search connection:

On first run, `config.yaml` is generated automatically in the working directory. Edit it with your Azure Search service details:
```bash
# Edit the generated config with your Azure Search credentials
notepad config.yaml  # or your preferred editor
```

4. Run the app:
```bash
uv run chunk-visualizer
```

## Usage

### **Quick Start**

1. **Install and configure** (see Installation above)

2. **Start the app**:
```bash
uv run chunk-visualizer
```

3. **Access the UI**:
   - **Chunk Visualizer**: http://localhost:8081

4. **Browse your index**:
   - The app auto-connects to your default Azure Search index on startup
   - Use **Prev / Next** to page through chunks
   - Click **Show more** on any card to expand the full document content
   - Switch between configured indexes using the dropdown in the header

### **Running as a module**

```bash
python -m az_chunk_viewer
```

## Configuration

All settings live in `config.yaml` in the working directory. The file is generated automatically on first run.

### **Config Structure**

```yaml
app:
  title: Chunk Visualizer
  theme: dark                  # dark | light
  chunks_per_page: 50          # results per page
  max_content_preview: 500     # chars shown before "Show more"

connections:
  - name: My Index             # display name in the UI dropdown
    provider: azure_search
    default: true              # auto-connect on startup
    settings:
      service_name: my-search-service    # Azure Search service name (without .search.windows.net)
      index_name: my-index               # index to connect to
      api_key: your_api_key_here         # Azure Search admin or query key
      api_version: "2024-07-01"          # Azure Search REST API version
      fields: []                         # leave empty to auto-detect from index schema
      content_field: content             # field containing the main chunk text
      metadata_field: metadata_info      # field containing metadata (JSON string or dict)
      exclude_fields:
        - content_vector                 # fields to hide (embedding vectors, etc.)
```

### **Adding Multiple Indexes**

```yaml
connections:
  - name: UAT Index
    provider: azure_search
    default: true
    settings:
      service_name: my-search-uat
      index_name: uat-index
      api_key: uat_key_here
      api_version: "2024-07-01"
      fields: []
      content_field: content
      metadata_field: metadata_info
      exclude_fields:
        - content_vector

  - name: Production Index
    provider: azure_search
    default: false
    settings:
      service_name: my-search-prod
      index_name: prod-index
      api_key: prod_key_here
      api_version: "2024-07-01"
      fields: []
      content_field: content
      metadata_field: metadata_info
      exclude_fields:
        - content_vector
```

## Building the Package

```bash
# Build wheel and source distribution
python -m build

# Or with uv (faster)
uv build
```

---

Built with ❤️ for Azure AI Search exploration
