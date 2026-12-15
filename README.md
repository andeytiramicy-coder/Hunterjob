# Hunterjob — Automated Job & Freelance Aggregator

![Stack](https://shields.ioPython-FastAPI-009688?logo=fastapi&logoColor=white) ![Type](https://shields.ioStorage-SQLite-003B57) ![Build](https://shields.iobuild-passing-brightgreen)

High-speed job aggregation service with multi-source API/RSS scrapers, deduplication, and interactive filtering UI.

## Key Features

- **Multi-Source Ingestion** — concurrent scrapers for remote tech boards and RSS feeds.
- **Deduplication Engine** — URL and hash normalization inside SQLite.
- **Web Dashboard** — instant keyword filtering and bookmark tracking.

## System Architecture

| Module | Responsibility |
| :--- | :--- |
| `app.py` | FastAPI endpoints and web dashboard server |
| `database.py` | Indexed SQLite storage and duplicate prevention |
| `parsers/` | Resilient HTTP/XML feed extractors |

## Quick Start

```bash
git clone https://github.comHunterjob.git
cd Hunterjob
python app.py
```
