"""Подключение к MongoDB. Строки подключения берутся только из окружения."""
import os
from pymongo import MongoClient

DB_NAME = os.environ.get("MONGO_DB", "lab15_catalog")


def get_client(uri_var: str = "MONGO_URI", timeout_ms: int = 3000) -> MongoClient:
    uri = os.environ[uri_var]  # KeyError, если переменная не задана — это намеренно
    return MongoClient(uri, serverSelectionTimeoutMS=timeout_ms)


def get_products(client: MongoClient, db_name: str | None = None):
    return client[db_name or DB_NAME]["products"]
