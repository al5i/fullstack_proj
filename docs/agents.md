# Support Agents

## Roles

### Security Agent

- следит за безопасной обработкой `VK_SERVICE_TOKEN`;
- проверяет CORS allowlist, валидацию входных данных и безопасность экспортов;
- публикует замечания в `findings/security.json`.

### Tests Agent

- отвечает за unit, integration, component и smoke проверки;
- публикует тестовые рекомендации и пробелы в `findings/tests.json`.

### Docs Agent

- отвечает за `README.md`, `PERF.md`, `openapi.yaml` и `docs/decision-log.md`;
- синхронизирует документацию с решениями и ограничениями остальных ролей.

### Code Review Agent

- проверяет согласованность API, UI-состояний, кэша, экспортов и архитектуры;
- публикует итоговую оценку в `findings/review.json`.

## Communication Model

- Агенты не редактируют чужую зону ответственности напрямую.
- Обмен идёт через артефакты:
  - `findings/security.json`
  - `findings/tests.json`
  - `findings/review.json`
  - `docs/decision-log.md`
- `Docs Agent` забирает ограничения и сценарии из security/tests/review и отражает их в документации.
- `Code Review Agent` агрегирует вывод остальных ролей и возвращает финальные рекомендации.

