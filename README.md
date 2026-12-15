# 🎯 Hunterjob — Automated Job & Freelance Aggregator

![Python](https://shields.ioPython-3.11+-3776AB?logo=python&logoColor=white) ![FastAPI](https://shields.ioFastAPI-Async-009688?logo=fastapi&logoColor=white) ![SQLite](https://shields.ioSQLite-Storage-003B57?logo=sqlite&logoColor=white) ![ETL](https://shields.ioPipeline-Automated-2EA043)

> 🇬🇧 **English** | 🇷🇺 [Русская версия](README.ru.md)

**Hunterjob** is a full-stack automated job and freelance aggregation platform engineered with **Python**, **FastAPI**, and **SQLite**. It continuously harvests remote software engineering vacancies and freelance contracts from heterogeneous REST APIs and RSS/XML feeds, normalizes salary and tag metadata, eliminates cross-source duplicates, and serves a fast interactive filtering dashboard.

---

## 🚀 Key Features

- **Multi-Source API & RSS Ingestion (`parsers/`)**
  - Concurrent HTTP/XML scrapers with custom SSL context handling, rotating User-Agents, and fault-tolerant retry backoff.
  - Parses structured JSON endpoints alongside unstructured HTML/RSS feeds into a unified vacancy schema.
- **Smart Deduplication & Normalization (`database.py`)**
  - Canonical URL hashing and title/company fingerprinting prevent duplicate listings across multiple job boards.
  - Indexed SQLite persistence supports instant full-text keyword queries, stack tag filtering, and bookmark states.
- **Interactive Web Dashboard & REST API (`app.py` & `static/`)**
  - High-concurrency FastAPI backend exposing filterable JSON endpoints and a responsive single-page search UI.
  - One-click favorite/archive toggles, source badges, and direct application links.
- **Background Scheduler & Health Monitoring**
  - Periodic background refresh loops keep listings fresh without blocking user requests.

---

## 🏗 System Architecture

| Layer | Component | Responsibility |
| :--- | :--- | :--- |
| **Web & API Gateway** | `app.py` | FastAPI application, REST endpoints, query pagination, and static asset serving |
| **Ingestion & Scrapers** | `parsers/` | Source-specific API/RSS extractors, HTML cleaners, and rate-limit controllers |
| **Persistence & Dedup** | `database.py` | SQLite schema management, indexing, URL hash deduplication, and bookmark storage |
| **Frontend Dashboard** | `static/` | Lightweight responsive UI for live search, tag filtering, and vacancy inspection |

---

## 🛠 Quick Start

### 1. Clone & Install Dependencies

```bash
git clone https://github.com/andeytiramicy-coder/Hunterjob.git
Hunterjob.git
cd Hunterjob
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file in the project root:

```env
APP_HOST=127.0.0.1
APP_PORT=8000
DB_PATH=hunterjob.db
FETCH_INTERVAL_MIN=30
```

### 3. Run the Server

```bash
python app.py
```

Open `http://127.0.0.1:8000` in your browser to explore aggregated vacancies.

---

## 📂 Project Structure

```text
Hunterjob/
├── data/
├── ai_advisor.py
├── app.py
├── config.py
├── contact_extractor.py
├── database.py
├── freelance_parsers.py
├── gigachat_client.py
├── index.html
├── international_parsers.py
├── legal_api_parsers.py
├── local_hunter.py
├── mini.js
├── PROFILE_README.md
├── PROJECT_CONTEXT.txt
├── README.md
├── README.ru.md
├── README_HUNTER.md
├── run.log
├── scraper.py
├── tasks.txt
├── techlead_finder.py
└── update_gh_meta.py
```
