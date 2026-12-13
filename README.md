# 🎯 HunterJob Global — Агрегатор вакансий и заказов (РФ + США/Мир) с ИИ-ассистентом

![Python](https://shields.io)
![FastAPI](https://shields.io)
![JavaScript](https://shields.io)
![SQLite](https://shields.io)

Мультиязычный агрегатор удалённых вакансий и фриланс-заданий на **Python (FastAPI)** и **JavaScript**, объединяющий легальные API и RSS-источники России, СНГ, США и Европы в одном окне с мгновенным ИИ-переводом, генератором резюме (RU/EN) и прямым выходом на заказчика в Telegram, WhatsApp или Email в один клик.

---

### ✨ Ключевые возможности

* **🌍 Глобальный сбор через официальные API и RSS без обхода капч:**
  * **РФ и СНГ (`legal_api_parsers.py`):** официальное публичное API `api.hh.ru/vacancies`, открытые RSS-ленты `FL.ru` и `Habr Freelance`.
  * **США и Европа (`international_parsers.py`):** открытые JSON API и RSS-потоки `Remotive`, `RemoteOK`, `Arbeitnow` и `WeWorkRemotely`.
* **✈️ Прямой выход на заказчика в 1 клик (`contact_extractor.py`):**
  * Автоматическое извлечение прямых контактов (`Telegram @username`, `WhatsApp`, `Email`) из описания и страницы заказа.
  * Мгновенное открытие диалога с заказчиком с уже подставленным текстом вашего отклика.
* **🤖 Встроенный ИИ-переводчик и генератор резюме (`ai_advisor.py`):**
  * Перевод зарубежных вакансий и технических заданий на русский язык одной кнопкой.
  * Автоматическая сборка адаптированного резюме и сопроводительного письма на русском или английском языке строго под требования задачи.
* **⚡ Компактная «Миникарта» соискателя (`index.html` + `mini.js`):**
  * Фильтрация по регионам (**Все / РФ и СНГ / США и Мир**), горячие клавиши (`Space` — скопировать отклик и открыть заказ, `→` — пропустить) и автоответчик на вопросы HR-ботов.

---

### ⚡ Быстрый старт

1. **Клонируйте репозиторий и создайте виртуальное окружение:**
   git clone https://github.com
   cd Hunterjob
   python -m venv .venv
   .venv\Scripts\activate

2. **Установите зависимости:**
   pip install fastapi uvicorn playwright requests beautifulsoup4

3. **Запустите веб-сервер и откройте интерфейс:**
   python app.py
   # Откройте в браузере http://127.0.0.1:8000

---

### 👤 Автор

* **Разработчик:** Иван ([https://github.com](https://github.com))
* **Telegram для связи:** [@aoriastra](https://t.me)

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
