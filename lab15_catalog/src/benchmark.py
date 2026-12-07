"""Микробенчмарк AP1: до (нет индекса category+price) и после (есть индекс).

Последовательный, не конкурентный тест. 3 повтора по 200 операций в режиме.
Запуск:  python -m src.benchmark
Выход:   metrics/raw_latencies.csv, metrics/summary.csv
"""
import csv
import os
import platform
import random
from math import ceil
from pathlib import Path
from time import perf_counter

import pymongo

from .catalog import (create_index_category_price, drop_index_category_price,
                      explain_ap1, find_by_category_and_price)
from .db import get_client, get_products
from .load_data import CATEGORIES

REPEATS, OPS, WARMUP = 3, 200, 30
OUT = Path("metrics")


def make_queries(n: int, seed: int = 42):
    """Один и тот же набор запросов для обоих режимов."""
    rnd = random.Random(seed)
    qs = []
    for _ in range(n):
        lo = round(rnd.uniform(5, 1500), 2)
        qs.append((rnd.choice(CATEGORIES), lo, round(lo + 100, 2)))
    return qs


def percentile(sorted_vals, q):
    return sorted_vals[ceil(q * len(sorted_vals)) - 1] if sorted_vals else None


def run_mode(coll, queries):
    for q in queries[:WARMUP]:
        find_by_category_and_price(coll, *q)
    lat, errors = [], 0
    start = perf_counter()
    for q in queries[:OPS]:
        t = perf_counter()
        try:
            find_by_category_and_price(coll, *q)
            lat.append((perf_counter() - t) * 1000)
        except Exception:
            errors += 1
    elapsed = perf_counter() - start
    return lat, errors, elapsed


def main():
    OUT.mkdir(exist_ok=True)
    client = get_client()
    client.admin.command("ping")
    coll = get_products(client)
    queries = make_queries(max(OPS, WARMUP))

    print("Среда:", platform.platform(), "| Python", platform.python_version(),
          "| pymongo", pymongo.version, "| MongoDB", client.server_info()["version"])
    print("Документов:", coll.count_documents({}))

    raw_rows, summary_rows = [], []
    for mode in ("before", "after"):
        if mode == "before":
            drop_index_category_price(coll)
        else:
            create_index_category_price(coll)
        plan = explain_ap1(coll, *queries[0])
        print(f"[{mode}] план:", plan)
        for rep in range(1, REPEATS + 1):
            lat, errors, elapsed = run_mode(coll, queries)
            raw_rows += [(mode, rep, i, round(v, 4)) for i, v in enumerate(lat)]
            s = sorted(lat)
            row = (mode, rep,
                   round(percentile(s, .5), 3), round(percentile(s, .95), 3),
                   round(percentile(s, .99), 3),
                   round(len(lat) / elapsed, 1), errors, plan["stage"])
            summary_rows.append(row)
            print(row)

    with open(OUT / "raw_latencies.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mode", "repeat", "op", "latency_ms"])
        w.writerows(raw_rows)
    with open(OUT / "summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["mode", "repeat", "p50_ms", "p95_ms", "p99_ms",
                    "ops_per_s", "errors", "plan_stage"])
        w.writerows(summary_rows)
    client.close()
    print("Готово: metrics/raw_latencies.csv, metrics/summary.csv")


if __name__ == "__main__":
    main()
