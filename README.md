# ContextAI Bot

Telegram-бот с YandexGPT, который сохраняет контекст диалога и может менять роли.

## Возможности

- **Диалог с памятью** — бот помнит предыдущие сообщения в рамках сессии
- **Смена роли** — ассистент, репетитор, переводчик, программист, писатель
- **Настройка креативности** — регулировка температуры ответов
- **Экспорт диалога** — сохранение истории в файл
- **Статистика** — подсчёт токенов и сообщений

## Команды

| Команда | Описание |
|---------|----------|
| `/start` | Приветствие и инструкция |
| `/help` | Список команд |
| `/role <роль>` | Сменить роль (assistant, tutor, translator, coder, creative) |
| `/roles` | Показать доступные роли |
| `/clear` | Очистить историю диалога |
| `/temp <0.0-1.0>` | Установить температуру |
| `/stats` | Статистика диалога |
| `/export` | Экспортировать диалог в файл |


## Архитектура

```
llm_bot/
├── bot/
│   ├── main.py          # Точка входа
│   ├── handlers.py      # Обработчики команд
│   ├── keyboards.py     # Inline-клавиатуры
│   └── middlewares.py   # Middleware
├── llm/
│   ├── client.py        # Клиент YandexGPT API
│   ├── context.py       # Управление контекстом
│   └── prompts.py       # Системные промпты
├── storage/
│   ├── base.py          # Абстрактный интерфейс
│   ├── memory.py        # In-memory хранилище
│   └── redis_storage.py # Redis хранилище
├── config.py            # Конфигурация
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## Конфигурация

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `BOT_TOKEN` | Токен Telegram бота | — |
| `YANDEX_API_KEY` | API-ключ Yandex Cloud | — |
| `YANDEX_FOLDER_ID` | ID каталога в Yandex Cloud | — |
| `LLM_MODEL` | Модель YandexGPT | yandexgpt-lite |
| `DEFAULT_TEMPERATURE` | Температура по умолчанию | 0.6 |
| `MAX_CONTEXT_TOKENS` | Максимум токенов в контексте | 4000 |
| `MAX_RESPONSE_TOKENS` | Максимум токенов в ответе | 1000 |
| `REDIS_URL` | URL Redis | redis://localhost:6379/0 |
| `CONTEXT_TTL` | Время жизни контекста (сек) | 3600 |

## Модели YandexGPT

| Модель | Описание |
|--------|----------|
| `yandexgpt-lite` | Быстрая и экономичная |
| `yandexgpt` | Основная модель (Pro) |
| `yandexgpt-32k` | Расширенный контекст |

## Стек технологий

- Python 3.11+
- aiogram 3.x (Telegram Bot API)
- YandexGPT API
- Redis (опционально)
- tiktoken (подсчёт токенов)
- Docker
