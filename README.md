# Prumo

Decision intelligence for construction companies bidding on Brazilian public works.

> Work in progress. Full README (architecture, data sources, decisions) comes as the project grows.

## Layout

| Folder | What lives there |
|---|---|
| `ingestion/` | Python clients that pull data from public APIs (PNCP, SINAPI, TCEs) |
| `tests/` | pytest tests |
| `explore/` | Exploration scripts for each data source (prototypes before production code) |
| `docs/` | Architecture and design notes |
| `mockup/` | UI prototype used for user validation (fake data) |

## Dev setup

```bash
uv sync          # creates .venv and installs dependencies
uv run pytest    # runs tests
```
