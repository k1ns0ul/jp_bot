# jp_pap_bot

Telegram-бот на aiogram 3.

## Запуск локально

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # заполнить BOT_TOKEN
python bot.py
```

## Переменные окружения

См. `.env.example`. Обязательная — `BOT_TOKEN`.

## Деплой

Контейнеризован через `Dockerfile`, конфигурация Amvera — в `amvera.yml`.
База SQLite хранится в `/data` (постоянное хранилище).
