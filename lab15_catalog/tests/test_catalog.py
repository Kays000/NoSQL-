"""Функциональные тесты. Нужен запущенный MongoDB и переменные из .env.

Тесты работают в отдельной БД lab15_catalog_test и не трогают рабочие данные.
"""
import os
import pytest
from pymongo import MongoClient

from src import catalog as c
from src.db import get_client

TEST_DB = "lab15_catalog_test"


@pytest.fixture(scope="module")
def client():
    cl = get_client()
    cl.admin.command("ping")
    yield cl
    cl.drop_database(TEST_DB)
    cl.close()


@pytest.fixture()
def coll(client):
    col = client[TEST_DB]["products"]
    col.delete_many({})
    c.ensure_unique_index(col)
    return col


def _add(coll, sku="T-1", cat="phones", price=100.0):
    c.create_product(coll, sku, f"Name {sku}", cat, price, 5)


def test_create(coll):
    _add(coll)
    assert coll.count_documents({"sku": "T-1"}) == 1


def test_duplicate_sku_e11000(coll):
    _add(coll)
    with pytest.raises(c.DuplicateSku) as e:
        _add(coll)
    assert "E11000" in str(e.value)


def test_read_and_update(coll):
    _add(coll, price=100.0)
    assert c.get_by_sku(coll, "T-1")["price"] == 100.0
    assert c.update_price(coll, "T-1", 150.5) == 1
    assert c.get_by_sku(coll, "T-1")["price"] == 150.5
    assert c.update_price(coll, "NO-SUCH", 1) == 0


def test_delete(coll):
    _add(coll)
    assert c.delete_product(coll, "T-1") == 1
    assert c.get_by_sku(coll, "T-1") is None


def test_invalid_price_rejected(coll):
    with pytest.raises(ValueError):
        c.create_product(coll, "T-9", "x", "phones", -1)


def test_filter_category_and_price(coll):
    _add(coll, "A", "phones", 50)
    _add(coll, "B", "phones", 150)
    _add(coll, "C", "phones", 250)
    _add(coll, "D", "tv", 150)
    res = c.find_by_category_and_price(coll, "phones", 100, 300)
    assert [r["sku"] for r in res] == ["B", "C"]          # только phones, по возрастанию цены
    assert all(100 <= r["price"] <= 300 for r in res)
    assert c.find_by_category_and_price(coll, "garden", 0, 9999) == []


def test_category_summary(coll):
    _add(coll, "A", "phones", 100)
    _add(coll, "B", "phones", 200)
    _add(coll, "C", "tv", 300)
    s = {r["_id"]: r for r in c.category_summary(coll)}
    assert s["phones"]["count"] == 2 and s["phones"]["avgPrice"] == 150
    assert s["tv"]["count"] == 1


def test_index_changes_plan(coll):
    for i in range(300):
        _add(coll, f"P{i}", "phones" if i % 2 else "tv", float(i))
    c.drop_index_category_price(coll)
    before = c.explain_ap1(coll, "phones", 10, 50)
    c.create_index_category_price(coll)
    after = c.explain_ap1(coll, "phones", 10, 50)
    assert before["stage"] == "COLLSCAN"
    assert after["stage"] == "IXSCAN"
    assert after["totalDocsExamined"] < before["totalDocsExamined"]


def test_unique_index_not_dropped_by_optimization(coll):
    c.drop_index_category_price(coll)
    assert c.IDX_SKU in coll.index_information()


@pytest.mark.skipif("MONGO_RO_URI" not in os.environ, reason="MONGO_RO_URI не задан")
def test_readonly_user_cannot_write(client):
    ro = MongoClient(os.environ["MONGO_RO_URI"], serverSelectionTimeoutMS=3000)
    col = ro[os.environ.get("MONGO_DB", "lab15_catalog")]["products"]
    col.find_one({})                                       # чтение разрешено (без исключения)
    from pymongo.errors import OperationFailure
    with pytest.raises(OperationFailure) as e:
        col.insert_one({"sku": "RO-FAIL", "category": "x", "price": 1})
    assert e.value.code == 13                              # Unauthorized, а не "нет ресурса"
    ro.close()


def test_db_unavailable_controlled_error():
    bad = MongoClient("mongodb://127.0.0.1:1/", serverSelectionTimeoutMS=500)
    with pytest.raises(c.CatalogUnavailable):
        c.get_by_sku(bad[TEST_DB]["products"], "T-1")
    bad.close()
