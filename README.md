# Task Tracker

REST API трекера задач на FastAPI с PostgreSQL, миграциями Alembic, аналитикой (pandas/seaborn) и автотестами (pytest).

## Возможности
- CRUD для задач и тем, смена статуса (`new`, `in_progress`, `done`, `blocked`)
- Фильтрация, поиск по названию и пагинация списка задач
- JWT-аутентификация, пароли хранятся в виде хеша PBKDF2-SHA256 с солью
- Аналитика: сводка и графики по статусам, темам и исполнителям

## Запуск
1. Создать окружение и установить зависимости:
   ```
   python -m venv .venv
   .venv\Scripts\activate        # Windows
   source .venv/bin/activate     # Linux/macOS
   pip install -r requirements.txt
   ```
2. Запустить PostgreSQL: `docker compose up -d db`
3. Указать адрес базы:
   ```
   $env:DATABASE_URL="postgresql+psycopg2://tracker:tracker@localhost:5432/tracker"   # PowerShell
   export DATABASE_URL=postgresql+psycopg2://tracker:tracker@localhost:5432/tracker   # Linux/macOS
   ```
4. Применить миграции: `python -m alembic upgrade head`
5. Запустить сервер: `uvicorn app.main:app --reload`
6. Открыть документацию: http://localhost:8000/docs

Необязательно: `SECRET_KEY` - ключ подписи JWT (по умолчанию задан для разработки).

## Первые шаги в Swagger
1. `POST /auth/register` - создать пользователя, например `{"username": "evgeniy", "password": "secret123"}`
2. Кнопка **Authorize** - ввести логин и пароль (поля client_id и client_secret оставить пустыми)
3. Создать тему (`POST /topics`) и задачи (`POST /tasks`)

## Тесты
`python -m pytest` - 11 тестов (CRUD, авторизация, фильтры, внешние ключи, защита от SQL-инъекций, аналитика). Тесты используют SQLite в памяти.

## Структура
- `app/` - API, модели, аутентификация, аналитика
- `alembic/` - миграции
- `tests/` - автотесты
- `docs/` - ERD и презентация

## Аналитика
- `GET /analytics/summary` - сводка
- `GET /analytics/chart?by=status|topic|assignee` - график в PNG
