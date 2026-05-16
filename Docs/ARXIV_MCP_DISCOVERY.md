# arXiv MCP Discovery and Selection

## Result

A suitable arXiv MCP server exists in MCP registry lists.

Selected server:
- Repository: https://github.com/blazickjp/arxiv-mcp-server
- Package: arxiv-mcp-server (PyPI)
- Registry references found in community MCP indexes (awesome lists)

Alternative server also found:
- Repository: https://github.com/andybrandt/mcp-simple-arxiv

## Why this selection

The selected server is actively packaged and documented for MCP clients, with:
- direct package install path
- standard MCP tool interface
- documented MCP client configuration for local use

## What was done in this workspace

1. Installed the existing registry server package into the project venv:
   - arxiv-mcp-server

2. Added MCP client config at workspace root:
   - .mcp.json

The config uses the installed executable over stdio:
- command: c:/AI_Forge/.venv/Scripts/arxiv-mcp-server.exe
- args: --storage-path C:/AI_Forge/backend/arxiv_registry_storage

## Note

This follows the requested decision path:
- since a suitable arXiv MCP server exists, use it
- do not create a new local arXiv MCP wrapper server
