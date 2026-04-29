# Telegram-бот для мастера по маникюру

Готовый Telegram-бот на `Python`, `aiogram 3.27.0` и `SQLite` для записи клиентов на ближайший месяц.

## Возможности

- запись на свободные слоты через inline-календарь;
- запрет на несколько одновременных записей для одного пользователя;
- проверка подписки на канал до начала записи;
- отмена записи пользователем и возврат слота в доступные;
- HTML-форматирование сообщений;
- отправка уведомления администратору о новой записи;
- публикация расписания в Telegram-канал;
- админ-панель для управления днями, слотами и записями;
- автонапоминание за 24 часа через `APScheduler`;
- восстановление задач напоминаний после перезапуска бота.

## Установка

1. Установите Python `3.10` - `3.14`.
2. Создайте и активируйте виртуальное окружение:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

3. Установите зависимости:

```powershell
pip install -r requirements.txt
```

4. Создайте файл `.env` на основе `.env.example` и заполните значения:

```env
BOT_TOKEN=...
ADMIN_ID=...
CHANNEL_ID=...
CHANNEL_LINK=...
TIMEZONE=Europe/Moscow
WORK_START_HOUR=9
WORK_END_HOUR=20
SLOT_INTERVAL_MINUTES=60
```

## Важные замечания

- Бот должен быть добавлен в канал и иметь права на чтение участников и отправку сообщений.
- `CHANNEL_ID` используется и для проверки подписки, и для публикации расписания.
- Если запись создаётся меньше чем за 24 часа до визита, напоминание не планируется.

## Запуск

```powershell
python bot.py
```

## Структура проекта

```text
.
├── bot.py
├── config.py
├── requirements.txt
├── README.md
├── .env.example
├── database
│   ├── __init__.py
│   └── database.py
├── handlers
│   ├── __init__.py
│   ├── admin.py
│   ├── booking.py
│   └── common.py
├── keyboards
│   ├── __init__.py
│   ├── calendar.py
│   └── common.py
├── services
│   ├── __init__.py
│   ├── channel_schedule.py
│   ├── reminders.py
│   └── subscription.py
├── states
│   ├── __init__.py
│   ├── admin.py
│   └── booking.py
└── utils
    ├── __init__.py
    ├── datetime_helpers.py
    └── formatters.py
```
