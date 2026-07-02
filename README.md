# Chunk Service

Веб-сервис на FastAPI для приёма и корректной записи входящих данных чанками произвольного размера, приходящими в произвольном порядке и в произвольные моменты времени.

## Идея решения

Данные могут приходить:
- **маленькими чанками** — точечные обновления;
- **большими чанками** — массовая перезаливка данных;
- в любом порядке, параллельно, несколько штук в минуту.

Стратегия обработки выбирается по размеру чанка (`CHUNK_SIZE_THRESHOLD` в `app/config.py`, по умолчанию 1000 записей):

- **Маленький чанк (< threshold)** — `UPSERT` (`INSERT ... ON CONFLICT (id) DO UPDATE`). Быстро обновляет/добавляет только пришедшие записи, не трогая остальную таблицу.
- **Большой чанк (>= threshold)** — данные сначала заливаются пачками по 500 строк во временную таблицу `records_staging`, после чего основная таблица `records` атомарно подменяется на неё (`DROP` + `RENAME`). Это быстрее построчного апдейта на больших объёмах и не блокирует читателей до самого момента подмены.

Чтобы конкурентные запросы (например, два больших чанка одновременно) не приводили к гонкам и повреждению данных, вся обработка чанка оборачивается в `asyncio.Lock()` — чанки обрабатываются строго последовательно, без потерь данных.

## Стек

- **FastAPI** — веб-фреймворк
- **SQLAlchemy** — работа с БД
- **PostgreSQL** — хранилище (upsert через `sqlalchemy.dialects.postgresql.insert`)
- **Docker / docker-compose** — запуск сервиса и БД

## Структура проекта
app/
main.py       — эндпоинты FastAPI
service.py    — логика обработки чанков (upsert / staging-swap)
models.py     — модель Record (SQLAlchemy)
database.py   — подключение к БД, сессии
config.py     — настройки (DATABASE_URL, CHUNK_SIZE_THRESHOLD)
Dockerfile
docker-compose.yml
requirements.txt
smalldata.json  — пример маленького чанка
bigdata.json    — пример большого чанка

## Модель данных

```python
class Record(Base):
    __tablename__ = "records"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    language = Column(String, nullable=False)
    bio = Column(String, nullable=True)
    version = Column(Float, nullable=False)
```

## Запуск

```bash
docker-compose up --build
```

Сервис поднимется на `http://localhost:8000`, PostgreSQL — на `localhost:5432`.

## API

### `POST /chunk`
Принимает список записей (чанк). Пример тела запроса — см. `smalldata.json` / `bigdata.json`.

```json
[
  {
    "id": "V59OF92YF627HFY0",
    "name": "Adeel Solangi",
    "language": "Sindhi",
    "bio": "...",
    "version": 6.1
  }
]
```

Ответ:
```json
{ "ok": true, "strategy": "upsert", "count": 197 }
```
`strategy` — `"upsert"` для маленьких чанков или `"staging_swap"` для больших.

### `GET /records?offset=0&limit=100`
Постраничный список записей.

### `GET /records/count`
Количество записей в таблице.

### `GET /`
Health-check.

## Пример запроса

```bash
curl -X POST http://localhost:8000/chunk \
  -H "Content-Type: application/json" \
  -d @smalldata.json

curl -X POST http://localhost:8000/chunk \
  -H "Content-Type: application/json" \
  -d @bigdata.json
```

## Возможные дальнейшие улучшения

- Вынести порог `CHUNK_SIZE_THRESHOLD` и параметры БД в `.env`.
- Добавить очередь (например, Redis/Celery) вместо `asyncio.Lock`, если нагрузка вырастет и потребуется обработка чанков на нескольких инстансах сервиса.
- Логирование и метрики по времени обработки чанков.