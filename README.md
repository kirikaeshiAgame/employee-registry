# Реестр сотрудников

Тестовое задание: веб-модуль для ведения реестра сотрудников (список с поиском/фильтрами/пагинацией + создание/редактирование).

## Стек

Python, FastAPI, SQLAlchemy, SQLite (локально) / PostgreSQL (прод), Jinja2, Tailwind CSS (CDN), немного vanilla JS.

## Демо

- Демо: [https://employee-registry-1vpc.onrender.com](https://employee-registry-1vpc.onrender.com)
- Примечание: на бесплатном тарифе хостинга сервис "засыпает" при простое — первый запрос после паузы может занять 30-60 секунд.
- Известное ограничение: файловая система бесплатного веб-сервиса эфемерна — загруженные фото сотрудников не переживают редеплой (см. раздел «Деплой» ниже).

## Структура проекта

```
app/
├── main.py            # инициализация FastAPI, статика, /media
├── config.py          # настройки (DATABASE_URL, UPLOAD_DIR, MAX_PHOTO_SIZE_KB)
├── database.py         # engine, SessionLocal, Base, get_db
├── models.py           # ORM-модель Employee, вычисляемый возраст
├── schemas.py           # Pydantic-валидация формы
├── crud.py               # поиск/фильтрация/пагинация, CRUD
├── routers/employees.py  # HTTP-маршруты
└── utils/
    ├── age.py            # расчёт возраста и границ для фильтра
    └── photos.py         # загрузка/удаление фото с проверкой размера/типа
templates/               # Jinja2-шаблоны
static/                  # CSS, JS, плейсхолдер-аватар
scripts/seed_demo_data.py  # засеивает 2 примера сотрудников из макета
tests/                    # pytest-тесты (CRUD, роуты, валидация)
```

## Локальный запуск

Требуется Python 3.11+ (SQLAlchemy на момент написания несовместим с новейшими сборками Python 3.14 — используйте 3.11-3.13).

**Windows (PowerShell):**
```powershell
git clone https://github.com/kirikaeshiAgame/employee-registry.git
cd employee-registry
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload
```

**macOS / Linux:**
```bash
git clone https://github.com/kirikaeshiAgame/employee-registry.git
cd employee-registry
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Открыть [http://127.0.0.1:8000](http://127.0.0.1:8000) — редиректит на `/employees`.

Заполнить реестр примерами из макета (опционально):
```bash
python scripts/seed_demo_data.py
```

## Переменные окружения (`.env`)

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./app.db` | Строка подключения к БД (SQLite локально, Postgres в проде) |
| `UPLOAD_DIR` | `static/uploads` | Директория для загруженных фото |
| `MAX_PHOTO_SIZE_KB` | `200` | Максимальный размер фото |

## Тесты

```bash
pip install -r requirements-dev.txt
pytest
```

## Деплой

Приложение не привязано к конкретному хостингу — `DATABASE_URL` переключает SQLite↔PostgreSQL, `UPLOAD_DIR` задаёт путь для фото. Пример для Render.com free tier:

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Переменные окружения в дашборде: `DATABASE_URL` (указать на бесплатный Postgres от провайдера), `UPLOAD_DIR`, `MAX_PHOTO_SIZE_KB`

**Риск:** у бесплатных веб-сервисов файловая система эфемерна — SQLite-файл и загруженные фото не переживают редеплой/перезапуск. Для БД решение — использовать бесплатный managed Postgres. Для фото — на масштаб тестового задания принято как известное ограничение демо; для реальной персистентности следующим шагом было бы подключить постоянный volume (например, на Fly.io) либо объектное хранилище (S3-совместимое).

## Известные ограничения / возможные следующие шаги

- Миграции схемы через Alembic не подключены — для единственной таблицы `Base.metadata.create_all()` при старте достаточно; если схема начнёт эволюционировать в проде, это первое, что стоит добавить.
- Загруженные фото хранятся на файловой системе, не переживают редеплой на большинстве бесплатных хостингов (см. «Деплой»).
