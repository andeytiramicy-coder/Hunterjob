🇬🇧 **English** | 🇷🇺 [Русская версия](README.ru.md)

# 🎯 HunterJob Global — AI-Powered Remote Job & Freelance Aggregator

![Python](https://shields.io)
![FastAPI](https://shields.io)
![JavaScript](https://shields.io)
![SQLite](https://shields.io)
![GigaChat AI](https://shields.io)

A multilingual remote job and freelance task aggregator built with **Python (FastAPI)** and **Vanilla JavaScript**. It unifies official APIs, RSS feeds, and web scrapers across the US, Europe, Russia, and CIS into a single high-speed dashboard featuring instant AI translation, tailored RU/EN cover letter & resume generation, and 1-click direct outreach via Telegram, WhatsApp, or Email.

---

## ✨ Key Features

* **🌍 Multi-Region Job & Freelance Aggregation**
  * **US & Global (`international_parsers.py`):** Public JSON APIs and RSS feeds from `Remotive`, `RemoteOK`, `Arbeitnow`, and `WeWorkRemotely`.
  * **Russia & CIS (`legal_api_parsers.py` + `freelance_parsers.py`):** Official `api.hh.ru` REST API alongside `FL.ru` and `Habr Freelance` feeds.
  * **Custom Scraper Engine (`scraper.py` + `local_hunter.py`):** Targeted parsing and deduplication stored in local SQLite (`database.py`).
* **✈️ 1-Click Direct Client Outreach (`contact_extractor.py`)**
  * Automatically extracts direct client contacts (`Telegram @username`, `WhatsApp`, `Email`) from vacancy texts.
  * Launches pre-filled direct messages with a tailored pitch ready to send.
* **🤖 AI Translator & Pitch Generator (`ai_advisor.py` + `gigachat_client.py`)**
  * Instant translation of foreign job specs and requirements.
  * Context-aware generation of tailored resumes, cover letters, and HR-bot replies in English or Russian.
* **⚡ High-Speed Candidate Dashboard (`index.html` + `mini.js`)**
  * Instant filtering by region (**All / US & Global / RU & CIS**), status tracking, and keyboard shortcuts (`Space` to copy pitch & open listing, `→` to skip).

---

## 🏗 System Architecture

```mermaid
flowchart LR
    Intl[international_parsers.py\nRemotive / RemoteOK / Arbeitnow] --> DB[(database.py\nSQLite Storage)]
    CIS[legal_api_parsers.py & freelance_parsers.py\nhh.ru API / Habr / FL.ru] --> DB
    Scraper[scraper.py & local_hunter.py] --> DB

    DB --> App[app.py\nFastAPI REST Server]
    App <--> AI[ai_advisor.py & gigachat_client.py\nTranslation & Cover Letters]
    App --> Contacts[contact_extractor.py\nTG / WhatsApp / Email]
    App <--> UI[index.html + mini.js\nInteractive Web Dashboard]
```

### Project Structure

```text
Hunterjob/
├── ai_advisor.py             # Prompt orchestration for translation & resume tailoring
├── app.py                    # FastAPI server, REST endpoints & static UI host
├── config.py                 # API keys, search queries & parser intervals
├── contact_extractor.py      # Regex/NLP extraction of Telegram, WhatsApp & Email
├── database.py               # SQLite schema, deduplication & candidate status tracking
├── freelance_parsers.py      # Habr Freelance & FL.ru feed parsers
├── gigachat_client.py        # LLM / GigaChat API integration wrapper
├── index.html                # Single-page candidate dashboard layout
├── international_parsers.py  # Remotive, RemoteOK, Arbeitnow & WeWorkRemotely parsers
├── legal_api_parsers.py      # Official HeadHunter (api.hh.ru) REST API client
├── local_hunter.py           # Local background sync & task runner
├── mini.js                   # Frontend state, filters, hotkeys & 1-click pitch actions
├── scraper.py                # Supplementary HTML page & contact scraper
├── README.md                 # English documentation
└── README.ru.md              # Russian documentation
```

---

## ⚡ Quick Start

### 1. Clone & Create Virtual Environment

    git clone https://github.com
    cd Hunterjob
    python -m venv .venv
    .venv\Scripts\activate

### 2. Install Dependencies

    pip install fastapi uvicorn requests beautifulsoup4 playwright

### 3. Configure Environment (`config.py` / `.env`)

Set your LLM credentials (e.g., `GIGACHAT_CREDENTIALS`) and target search keywords in `config.py` or `.env`.

### 4. Launch Dashboard

    python app.py

Open **http://127.0.0.1:8000** in your browser.

---

## 👤 Author & Contact

* **Developer:** Ivan ([@andeytiramicy-coder](https://github.com))
* **Telegram:** [@aoriastra](https://t.me)

## 📂 Архитектура проекта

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
├── README.md
├── README.ru.md
├── README_HUNTER.md
├── run.log
├── scraper.py
├── techlead_finder.py
└── update_gh_meta.py
```
