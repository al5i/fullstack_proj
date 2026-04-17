# VK Community Insights Dashboard

Мини-приложение на `Python 3 + FastAPI + Vue 3 + Vite`, которое анализирует публичное сообщество VK по ссылке, short name или numeric ID и показывает дашборд по постам за выбранный период.

## Что умеет проект

- анализировать посты сообщества VK по `group_id`, `screen_name` или полной ссылке;
- считать топ постов по вовлечённости, средние метрики, динамику по дням и распределение по типам контента;
- экспортировать отчёт в `JSON` и `CSV`;
- кэшировать результаты на `15–20` минут;
- запускаться локально через консоль на `localhost`;
- запускаться через Docker Compose;
- публиковать Swagger UI и отдельный `openapi.yaml`;
- автоматически переключаться в demo fallback, если `VK_SERVICE_TOKEN` пустой, placeholder или невалидный.

## Режимы данных

Приложение работает в двух режимах:

- `live`: если `VK_SERVICE_TOKEN` валидный, backend идёт в реальный VK API;
- `demo`: если токен отсутствует, placeholder или VK возвращает auth-ошибку, backend отдаёт демонстрационный отчёт.

Важно:

- demo fallback включается только для token/auth ошибок;
- `404`, `429`, timeout и прочие ошибки VK не маскируются демо-режимом;
- токен используется только на backend и не попадает во frontend bundle.

## Стек

- Backend: `FastAPI`, `httpx`, `pydantic-settings`, `pytest`
- Frontend: `Vue 3`, `Vite`, `TypeScript`, `Chart.js`, `Vitest`
- Инфраструктура: `Docker`, `docker-compose`

## Структура

- `backend/` — API, интеграция с VK, кэш, demo fallback, экспорт, тесты
- `frontend/` — интерфейс, графики, таблица, demo banner, frontend-тесты
- `docs/decision-log.md` — журнал архитектурных решений
- `docs/agents.md` — роли 4 support agents и модель их обмена
- `findings/*.json` — артефакты Security / Tests / Code Review
- `openapi.yaml` — standalone OpenAPI схема
- `PERF.md` — оптимизации и измеримый эффект

## Переменные окружения

Скопируйте `.env.example` в `.env` и заполните значения:

```env
VK_SERVICE_TOKEN=your_real_vk_token
VK_API_VERSION=5.199
CACHE_TTL_SECONDS=1200
LOG_LEVEL=INFO
BACKEND_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
VITE_API_BASE_URL=http://localhost:8000
```

Поведение `VK_SERVICE_TOKEN`:

- валидный токен -> live VK API;
- пустой токен -> demo fallback;
- placeholder `test_service_token_replace_me` -> demo fallback;
- невалидный токен -> demo fallback после auth-ошибки VK.

## Локальный запуск через консоль

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Адреса:

- API: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Адреса:

- UI: [http://127.0.0.1:5173](http://127.0.0.1:5173)

Кнопка `Запустить Анализ` работает и без валидного VK токена: в этом случае backend вернёт демонстрационный отчёт, а на экране появится плашка `Демо-режим`.

## Docker

```powershell
docker compose up --build
```

После запуска:

- frontend: [http://127.0.0.1:4173](http://127.0.0.1:4173)
- backend API: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## Swagger и OpenAPI

- встроенная документация доступна по `/docs`;
- файл `openapi.yaml` можно открыть в [editor.swagger.io](https://editor.swagger.io/).

В ответе отчёта используйте `meta.data_source`, чтобы понимать, откуда пришли данные:

- `vk` — реальные данные из VK API;
- `demo` — демонстрационные данные из fallback-режима.

Также `meta.fallback_reason` объясняет, почему включился demo fallback, например `missing_token`, `placeholder_token` или `invalid_token`.

## Примеры запросов

```bash
curl -X POST http://127.0.0.1:8000/analyze \
  -H "Content-Type: application/json" \
  -d "{\"group\":\"vk\",\"date_from\":\"2026-04-01\",\"date_to\":\"2026-04-10\"}"
```

```bash
curl "http://127.0.0.1:8000/report/vk?from=2026-04-01&to=2026-04-10"
curl "http://127.0.0.1:8000/report/vk?from=2026-04-01&to=2026-04-10&format=csv"
```

## Тестирование

```powershell
cd backend
pytest tests
```

```powershell
cd frontend
npm test
```

Smoke checks:

- открыть `http://127.0.0.1:5173`
- проверить `http://127.0.0.1:8000/health`
- проверить `http://127.0.0.1:8000/docs`
- проверить `docker compose up --build`

Unit/integration тесты не должны ходить в реальный VK API. Для этих сценариев используются стабы, моки и demo fixture.

## Troubleshooting

### Ошибка `invalid access_token (4)`

Если VK возвращает `invalid access_token (4)`, backend не должен ломать сценарий анализа. Вместо fatal-ошибки сервис переключается в demo fallback, а frontend показывает рабочий дашборд с плашкой `Демо-режим`.

Чтобы перейти обратно на live-данные:

1. укажите валидный `VK_SERVICE_TOKEN` в `.env`;
2. перезапустите backend;
3. повторите анализ.

### Когда demo fallback не включается

Для `404`, `429`, timeout и других ошибок VK demo fallback не включается, потому что такие ошибки нельзя безопасно маскировать демонстрационными данными.

## Безопасность

- `VK_SERVICE_TOKEN` передаётся только в runtime backend;
- во frontend нет доступа к токену и не должно быть `VITE_*` переменной с секретом;
- CSV экспорт защищён от formula injection префиксом `'` для опасных значений;
- диапазон анализа ограничен `93` днями;
- имена экспортных файлов генерируются только сервером.

## Полезные файлы

- `PERF.md`
- `docs/decision-log.md`
- `docs/agents.md`
- `findings/security.json`
- `findings/tests.json`
- `findings/review.json`
