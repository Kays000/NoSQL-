# Лабораторная №15 — Каталог товаров (MongoDB), вариант 1

Подсистема каталога: фильтрация по категории и цене, индекс `(category, price)`,
уникальность `sku`, CRUD, тесты, микробенчмарк «до/после».

## Требования
Python 3.10+, MongoDB 7.x (локально или через Docker), `mongosh`.

## Запуск
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env        # впишите свои пароли; .env не коммитить
set -a; source .env; set +a # Windows PowerShell: задайте переменные вручную

docker compose up -d        # локальный MongoDB (порт только на 127.0.0.1)
mongosh "mongodb://$MONGO_ROOT_USER:$MONGO_ROOT_PASSWORD@localhost:27017/admin" scripts/setup_roles.js

python -m src.load_data --count 20000 --reset   # синтетические данные, seed=15
pytest -v                                        # функциональные тесты
python -m src.benchmark                          # замеры -> metrics/*.csv
python -m src.plot                               # график -> metrics/p95.png
```
Демонстрация CRUD в оболочке: `mongosh "$MONGO_URI" scripts/demo.js`.

## Структура
| Путь | Назначение |
|---|---|
| `src/catalog.py` | CRUD, сценарии доступа, индексы, explain |
| `src/load_data.py` | генерация данных (воспроизводимо) |
| `src/benchmark.py` | 3 повтора × 200 операций, режимы before/after |
| `tests/test_catalog.py` | протокол функциональных тестов |
| `scripts/` | роли доступа, демонстрация в mongosh |
| `docs/` | ADR и модель данных |
| `metrics/` | сырые измерения и график (создаются после запуска) |

## Сценарии доступа
1. AP1: товары категории в диапазоне цен, сортировка по цене (`find` + `sort` + `limit`).
2. AP2: карточка по `sku`.
3. AP3: сводка по категориям (`aggregate`).

## Ограничения
- Бенчмарк последовательный, не конкурентный (для нагрузки — методика ЛР №12).
- Одиночный узел без репликации; план восстановления — в отчёте.
- Тестируйте отказ только на локальном стенде.
