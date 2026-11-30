import csv
import matplotlib.pyplot as plt
from pathlib import Path

with open("metrics.csv", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

lat = [float(r["latency_ms"]) for r in rows if r["success"] == "1"]
errors = sum(r["success"] != "1" for r in rows)
total = len(rows)
error_rate = (errors / total * 100) if total > 0 else 0

lat_sorted = sorted(lat)

def pct(values, q):
    if not values:
        return None
    idx = min(len(values) - 1, max(0, int((len(values) - 1) * q + 0.5)))
    return values[idx]

print(f"Всего запросов: {total} | Ошибок: {errors} | Error rate: {error_rate:.2f}%")
print(f"P50: {pct(lat_sorted, 0.50)} мс")
print(f"P95: {pct(lat_sorted, 0.95)} мс")
print(f"P99: {pct(lat_sorted, 0.99)} мс")

Path("charts").mkdir(exist_ok=True)

# График 1: Задержка по номерам запросов
plt.figure(figsize=(8, 4))
plt.plot(range(1, len(lat) + 1), lat, color="#1f77b4", linewidth=1.2)
plt.xlabel("Номер запроса")
plt.ylabel("Latency, мс")
plt.title("Задержка просмотра карточки видео (Вариант 8)")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("charts/latency.png", dpi=160)
plt.close()

# График 2: Гистограмма распределения задержек
plt.figure(figsize=(8, 4))
plt.hist(lat, bins=15, color="#2ca02c", edgecolor="black", alpha=0.8)
plt.xlabel("Latency, мс")
plt.ylabel("Число запросов")
plt.title("Распределение задержек (Гистограмма)")
plt.grid(True, linestyle="--", alpha=0.5)
plt.tight_layout()
plt.savefig("charts/histogram.png", dpi=160)
plt.close()

# График 3: Успешные запросы vs Ошибки
plt.figure(figsize=(6, 4))
plt.bar(["Успех", "Ошибка"], [total - errors, errors], color=["#2ca02c", "#d62728"])
plt.ylabel("Количество запросов")
plt.title("Соотношение успешных и ошибочных запросов")
plt.tight_layout()
plt.savefig("charts/results.png", dpi=160)
plt.close()
