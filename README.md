# Аналитическая система оценки активности компаний в социальных сетях

Курсовой проект (Финансовый университет при Правительстве РФ, гр. ПрИнж25-2).
Система связывает содержательные параметры публикаций (формат, тематика, длина текста, время выхода) с поведенческим откликом аудитории (ER, охваты, реакции) и показателями рекламной окупаемости (CPL, ROMI).

## Стек технологий

- **СУБД:** PostgreSQL (нормализованная схема в 3НФ, `JSONB`, покрывающие индексы, материализованное представление)
- **ETL и генерация данных:** Python, `pandas`, `SQLAlchemy`, менеджер зависимостей `uv`
- **BI-визуализация:** Apache Superset
- **Инфраструктура:** Docker Compose (`compose.yaml`), Bash (`pg_dump` / `pg_restore`)

## Структура проекта

```text
.
├── compose.yaml                  # Контейнеры PostgreSQL и Apache Superset
├── .env.example                  # Шаблон переменных окружения и паролей ролей
├── pyproject.toml / uv.lock      # Зависимости Python (uv)
├── etl/                          # ETL-конвейер (синтетические выгрузки VK API -> PostgreSQL)
│   ├── config.py                 # Настройки подключения к БД
│   ├── generate_data.py          # Генерация синтетических данных (4 000 постов, 40 000 срезов)
│   ├── transform.py              # Разбор JSON, очистка, дедупликация
│   ├── load.py                   # Батчевая загрузка и обновление витрины
│   ├── verify.py                 # Контрольная сверка загруженных данных
│   └── run_pipeline.py           # Точка входа ETL-конвейера
├── sql/
│   ├── init/                     # Инициализация БД (применяется автоматически при первом старте)
│   │   ├── 01_schema.sql         # DDL: типы ENUM, 9 таблиц, ограничения целостности
│   │   ├── 02_indexes.sql        # Вторичные B-tree и GIN-индексы
│   │   ├── 03_roles.sql          # Роли analytics_admin, etl_loader, bi_reader и права доступа
│   │   ├── 04_optimization.sql   # Покрывающий индекс idx_snapshots_latest_cov
│   │   └── 05_matview.sql        # Витрина mv_latest_post_metrics и SECURITY DEFINER функция
│   ├── queries/                  # Аналитические SQL-запросы (KPI, реклама, тематики, форматы, heatmap)
│   └── benchmarks/
│       └── explain_plans.sql     # Замеры производительности через EXPLAIN (ANALYZE, BUFFERS)
├── scripts/
│   └── backup_and_verify.sh      # Логический бэкап (pg_dump -Fc) и проверка восстановления (pg_restore)
└── superset/                     # Конфигурация Apache Superset и экспорт дашборда
    ├── Dockerfile
    ├── superset_config.py
    ├── init_superset.sh
    └── exports/
        └── dashboard_export_20261207T091914.zip
```
