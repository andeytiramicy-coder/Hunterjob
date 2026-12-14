🇬🇧 [English version](README.md) | 🇷🇺 **Русская версия**

# 🎯 HunterJob Global — ИИ-агрегатор удалённых вакансий и фриланс-заказов

![Python](https://shields.io)
![FastAPI](https://shields.io)
![JavaScript](https://shields.io)
![SQLite](https://shields.io)
![GigaChat AI](https://shields.io)

Мультиязычный агрегатор удалённых вакансий и фриланс-проектов на **Python (FastAPI)** и **JavaScript**. Объединяет официальные API и RSS-ленты США, Европы, России и СНГ в едином скоростном веб-дашборде с мгновенным ИИ-переводом, генерацией резюме и сопроводительных писем (RU/EN), а также отправкой откликов в 1 клик через Telegram, WhatsApp или Email.

---

## ✨ Основные возможности

* **🌍 Мультирегиональный сбор вакансий и заказов**
  * **США и Европа (`international_parsers.py`):** публичные JSON API и RSS-фиды `Remotive`, `RemoteOK`, `Arbeitnow` и `WeWorkRemotely`.
  * **Россия и СНГ (`legal_api_parsers.py` + `freelance_parsers.py`):** официальный REST API `api.hh.ru`, а также ленты `FL.ru` и `Habr Freelance`.
  * **Парсер и дедупликация (`scraper.py` + `local_hunter.py`):** фоновый сбор, фильтрация дублей и хранение в локальной базе SQLite (`database.py`).
* **✈️ Прямой выход на заказчика в 1 клик (`contact_extractor.py`)**
  * Автоматическое извлечение прямых контактов (`Telegram @username`, `WhatsApp`, `Email`) из описания вакансии.
  * Мгновенное открытие диалога с предзаполненным сопроводительным письмом.
* **🤖 ИИ-переводчик и генератор откликов (`ai_advisor.py` + `gigachat_client.py`)**
  * Быстрый перевод зарубежных ТЗ и требований работодателя.
  * Адаптация резюме, генерация персонализированных писем и ответов HR-ботам на русском или английском языке.
* **⚡ Компактный дашборд кандидата (`index.html` + `mini.js`)**
  * Фильтрация по регионам (**Все / США и Мир / РФ и СНГ**), трекинг статусов и горячие клавиши (`Space` — скопировать отклик и открыть вакансию, `→` — пропустить).

---

## 🏗 Архитектура системы

```mermaid
flowchart LR
    Intl[international_parsers.py\nRemotive / RemoteOK / Arbeitnow] --> DB[(database.py\nБаза SQLite)]
    CIS[legal_api_parsers.py & freelance_parsers.py\nhh.ru API / Habr / FL.ru] --> DB
    Scraper[scraper.py & local_hunter.py] --> DB

    DB --> App[app.py\nFastAPI сервер]
    App <--> AI[ai_advisor.py & gigachat_client.py\nПеревод и генерация откликов]
    App --> Contacts[contact_extractor.py\nПоиск TG / WhatsApp / Email]
    App <--> UI[index.html + mini.js\nВеб-дашборд кандидата]
```

### Структура проекта

```text
Hunterjob/
├── ai_advisor.py             # Оркестрация промптов для перевода и генерации писем
├── app.py                    # FastAPI-сервер, REST-эндпоинты и раздача интерфейса
├── config.py                 # Ключи API, поисковые запросы и интервалы парсинга
├── contact_extractor.py      # Извлечение Telegram, WhatsApp и Email из текста
├── database.py               # Схема SQLite, дедупликация и статусы откликов
├── freelance_parsers.py      # Парсеры заказов с Habr Freelance и FL.ru
├── gigachat_client.py        # Клиент интеграции с GigaChat API
├── index.html                # Одностраничный веб-интерфейс дашборда
├── international_parsers.py  # Парсеры Remotive, RemoteOK, Arbeitnow и WeWorkRemotely
├── legal_api_parsers.py      # Клиент официального REST API HeadHunter (api.hh.ru)
├── local_hunter.py           # Фоновый планировщик сбора и обновления вакансий
├── mini.js                   # Логика фронтенда, фильтры, хоткеи и копирование питчей
├── scraper.py                # Дополнительный парсер веб-страниц и контактов
├── README.md                 # Документация на английском языке
└── README.ru.md              # Документация на русском языке
```

---

## ⚡ Установка и запуск

### 1. Клонирование и создание виртуального окружения

    git clone https://github.com
    cd Hunterjob
    python -m venv .venv
    .venv\Scripts\activate

### 2. Установка зависимостей

    pip install fastapi uvicorn requests beautifulsoup4 playwright

### 3. Настройка параметров (`config.py` / `.env`)

Укажите ключ доступа к LLM (`GIGACHAT_CREDENTIALS`) и ключевые слова для поиска вакансий в `config.py` или файле `.env`.

### 4. Запуск веб-дашборда

    python app.py

Откройте **http://127.0.0.1:8000** в браузере.

---

## 👤 Автор и контакты

* **Разработчик:** Иван ([@andeytiramicy-coder](https://github.com))
* **Telegram:** [@aoriastra](https://t.me)
