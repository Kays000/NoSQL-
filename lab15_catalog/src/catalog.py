"""Сервисный слой каталога товаров (вариант 1, MongoDB).

Сценарии доступа (access patterns):
  AP1. Список товаров категории в диапазоне цен, сортировка по цене.
  AP2. Карточка товара по sku.
  AP3. Сводка по категориям (количество, средняя цена) — агрегация.
CRUD: create_product, get_by_sku, update_price, delete_product.
"""
from __future__ import annotations

from datetime import datetime, timezone

from pymongo.collection import Collection
from pymongo.errors import (
    AutoReconnect,
    DuplicateKeyError,
    NetworkTimeout,
    ServerSelectionTimeoutError,
)

IDX_SKU = "uniq_sku"
IDX_CAT_PRICE = "idx_category_price"


class CatalogUnavailable(Exception):
    """БД недоступна — контролируемая ошибка для вызывающего кода."""


class DuplicateSku(Exception):
    """Товар с таким sku уже существует (E11000)."""


def _guard(fn):
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except DuplicateKeyError as e:
            raise DuplicateSku(str(e)) from e
        except (ServerSelectionTimeoutError, AutoReconnect, NetworkTimeout) as e:
            raise CatalogUnavailable("База данных недоступна") from e
    wrapper.__name__ = fn.__name__
    wrapper.__doc__ = fn.__doc__
    return wrapper


@_guard
def ensure_unique_index(coll: Collection) -> None:
    """Обязательный индекс уникальности sku. Его нельзя удалять."""
    coll.create_index("sku", unique=True, name=IDX_SKU)


@_guard
def create_index_category_price(coll: Collection) -> None:
    """Оптимизация: ESR — равенство (category), затем сортировка/диапазон (price)."""
    coll.create_index([("category", 1), ("price", 1)], name=IDX_CAT_PRICE)


@_guard
def drop_index_category_price(coll: Collection) -> None:
    """Удаляет только оптимизационный индекс; uniq_sku остаётся."""
    if IDX_CAT_PRICE in coll.index_information():
        coll.drop_index(IDX_CAT_PRICE)


# ---------- CRUD ----------
@_guard
def create_product(coll: Collection, sku: str, name: str, category: str,
                   price: float, stock: int = 0) -> None:
    if price < 0 or stock < 0:
        raise ValueError("price и stock не могут быть отрицательными")
    coll.insert_one({
        "sku": sku, "name": name, "category": category,
        "price": price, "stock": stock,
        "createdAt": datetime.now(timezone.utc),
    })


@_guard
def get_by_sku(coll: Collection, sku: str) -> dict | None:
    return coll.find_one({"sku": sku}, {"_id": 0})


@_guard
def update_price(coll: Collection, sku: str, new_price: float) -> int:
    if new_price < 0:
        raise ValueError("price не может быть отрицательной")
    return coll.update_one({"sku": sku}, {"$set": {"price": new_price}}).matched_count


@_guard
def delete_product(coll: Collection, sku: str) -> int:
    return coll.delete_one({"sku": sku}).deleted_count


# ---------- Сценарии доступа ----------
def _filter(category: str, min_price: float, max_price: float) -> dict:
    return {"category": category, "price": {"$gte": min_price, "$lte": max_price}}


@_guard
def find_by_category_and_price(coll: Collection, category: str,
                               min_price: float, max_price: float,
                               limit: int = 20) -> list[dict]:
    """AP1."""
    cur = (coll.find(_filter(category, min_price, max_price), {"_id": 0})
           .sort("price", 1).limit(limit))
    return list(cur)


@_guard
def category_summary(coll: Collection) -> list[dict]:
    """AP3."""
    return list(coll.aggregate([
        {"$group": {"_id": "$category", "count": {"$sum": 1},
                    "avgPrice": {"$avg": "$price"}}},
        {"$sort": {"_id": 1}},
    ]))


@_guard
def explain_ap1(coll: Collection, category: str, min_price: float,
                max_price: float) -> dict:
    """Возвращает ключевые поля executionStats для AP1."""
    cur = (coll.find(_filter(category, min_price, max_price))
           .sort("price", 1).limit(20))
    plan = cur.explain()
    stats = plan["executionStats"]
    winning = plan["queryPlanner"]["winningPlan"]
    return {
        "stage": _find_stage(winning),
        "totalDocsExamined": stats["totalDocsExamined"],
        "totalKeysExamined": stats["totalKeysExamined"],
        "nReturned": stats["nReturned"],
        "executionTimeMillis": stats["executionTimeMillis"],
    }


def _find_stage(plan: dict) -> str:
    """Ищет COLLSCAN/IXSCAN во вложенном плане."""
    if plan.get("stage") in ("COLLSCAN", "IXSCAN"):
        return plan["stage"]
    for key in ("inputStage", "queryPlan"):
        if key in plan:
            return _find_stage(plan[key])
    for child in plan.get("inputStages", []):
        found = _find_stage(child)
        if found:
            return found
    return plan.get("stage", "UNKNOWN")
