# Decision Log

## 2026-04-17 - FastAPI + Vue 3 stack

- Status: accepted
- Context: пользователь зафиксировал `Python 3 + Vue 3`.
- Decision: backend реализуется на FastAPI, frontend на Vue 3 + Vite + TypeScript.

## 2026-04-17 - In-memory cache for v1

- Status: accepted
- Context: README допускает in-memory или Redis.
- Decision: использовать in-memory TTL cache на backend.
- Consequences: проще localhost и Docker запуск, но кэш не разделяется между инстансами.

## 2026-04-17 - Agent communication through shared artifacts

- Status: accepted
- Context: роли Security, Tests, Docs и Code Review должны обмениваться информацией.
- Decision: обмен строится через `findings/*.json` и `docs/decision-log.md`.

## 2026-04-17 - Demo fallback for invalid or missing VK token

- Status: accepted
- Context: локальная разработка и тестовые прогоны могут идти без валидного VK токена, а raw auth failures ломают сценарий `Запустить Анализ`.
- Decision: трактовать missing, placeholder и invalid VK token как нефатальное auth-состояние и возвращать детерминированные demo-данные; live VK path сохраняется для валидных токенов.
- Consequences: UI всегда может показать дашборд, экспорт остаётся доступным, API-ответ включает `meta.data_source` и `meta.fallback_reason`.
- Constraint: fallback применяется только к token/auth ошибкам VK и не маскирует `404`, `429`, timeout и другие upstream-сбои.
