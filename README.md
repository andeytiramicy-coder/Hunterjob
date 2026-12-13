🇬🇧 **English** | 🇷🇺 [Русская версия](README.ru.md)

# 🎯 HunterJob Global — AI-Powered Remote Job & Freelance Aggregator

![Python](https://shields.io)
![FastAPI](https://shields.io)
![JavaScript](https://shields.io)
![SQLite](https://shields.io)

A multilingual remote job and freelance task aggregator built with **Python (FastAPI)** and **JavaScript**. It unifies official APIs and RSS feeds across the US, Europe, Russia, and CIS in a single compact workspace featuring instant AI translation, tailored RU/EN resume generation, and 1-click direct outreach via Telegram, WhatsApp, or Email.

---

### ✨ Key Features

* **🌍 Legal Multi-Region Aggregation via Official APIs & RSS:**
  * **US & Europe (`international_parsers.py`):** Public JSON APIs and RSS feeds from `Remotive`, `RemoteOK`, `Arbeitnow`, and `WeWorkRemotely`.
  * **Russia & CIS (`legal_api_parsers.py`):** Official `api.hh.ru` REST API along with open `FL.ru` and `Habr Freelance` RSS feeds.
* **✈️ 1-Click Direct Client Outreach (`contact_extractor.py`):**
  * Automatically extracts direct contacts (`Telegram @username`, `WhatsApp`, `Email`) from job descriptions and target pages.
  * Opens pre-filled direct messages with your tailored cover letter ready to send.
* **🤖 Built-in AI Translator & Resume Builder (`ai_advisor.py`):**
  * One-click translation of international job posts and technical specs.
  * Context-aware generation of tailored resumes and cover letters in English or Russian matched to your real portfolio.
* **⚡ Compact Candidate Dashboard (`index.html` + `mini.js`):**
  * Region and source tabs (**All / US & Global / RU & CIS**), keyboard shortcuts (`Space` to copy pitch & open listing, `→` to skip), and an AI HR-bot reply assistant.

---

### ⚡ Quick Start

1. **Clone the repository and create a virtual environment:**
   git clone https://github.com
   cd Hunterjob
   python -m venv .venv
   .venv\Scripts\activate

2. **Install dependencies:**
   pip install fastapi uvicorn playwright requests beautifulsoup4

3. **Start the web server:**
   python app.py
   # Open http://127.0.0.1:8000 in your browser

---

### 👤 Author

* **Developer:** Ivan ([https://github.com](https://github.com))
* **Telegram:** [@aoriastra](https://t.me)

## 📂 Архитектура проекта

```text
Hunterjob/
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
├── README_HUNTER.md
├── run.log
└── scraper.py
```
