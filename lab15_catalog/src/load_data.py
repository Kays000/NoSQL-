"""Загрузка синтетических данных (фиксированный seed => воспроизводимо).

Запуск:  python -m src.load_data --count 20000
"""
import argparse
import random
from datetime import datetime, timezone

from .catalog import ensure_unique_index
from .db import get_client, get_products

CATEGORIES = ["phones", "laptops", "tv", "audio", "cameras",
              "books", "toys", "kitchen", "sport", "garden"]
SEED = 15


def generate(count: int):
    rnd = random.Random(SEED)
    now = datetime.now(timezone.utc)
    for i in range(count):
        cat = CATEGORIES[i % len(CATEGORIES)]
        yield {
            "sku": f"SKU-{i:07d}",
            "name": f"Product {i}",
            "category": cat,
            "price": round(rnd.uniform(5, 2000), 2),
            "stock": rnd.randint(0, 500),
            "createdAt": now,
        }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=20000)
    ap.add_argument("--reset", action="store_true",
                    help="очистить коллекцию products перед загрузкой")
    args = ap.parse_args()

    client = get_client()
    coll = get_products(client)
    client.admin.command("ping")
    if args.reset:
        coll.delete_many({})
    ensure_unique_index(coll)
    batch, total = [], 0
    for doc in generate(args.count):
        batch.append(doc)
        if len(batch) == 1000:
            coll.insert_many(batch)
            total += len(batch)
            batch = []
    if batch:
        coll.insert_many(batch)
        total += len(batch)
    print(f"Загружено: {total}; всего в коллекции: {coll.count_documents({})}")
    print("Версия сервера:", client.server_info()["version"])
    client.close()


if __name__ == "__main__":
    main()
