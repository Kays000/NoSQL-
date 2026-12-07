"""График P95 по режимам и повторам из metrics/summary.csv."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    rows = list(csv.DictReader(open("metrics/summary.csv")))
    labels = [f"{r['mode']}-{r['repeat']}" for r in rows]
    p95 = [float(r["p95_ms"]) for r in rows]
    colors = ["#c0504d" if r["mode"] == "before" else "#4f81bd" for r in rows]
    plt.figure(figsize=(7, 4))
    plt.bar(labels, p95, color=colors)
    plt.ylabel("P95, мс")
    plt.title("AP1: P95 до и после индекса (category, price)")
    plt.tight_layout()
    Path("metrics").mkdir(exist_ok=True)
    plt.savefig("metrics/p95.png", dpi=150)
    print("Сохранено: metrics/p95.png")


if __name__ == "__main__":
    main()
