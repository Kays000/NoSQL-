import os
import csv
import time
import random
from datetime import datetime, timezone
from pymongo import MongoClient

# Подключение к БД
uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
client = MongoClient(uri, serverSelectionTimeoutMS=3000)
client.admin.command("ping")

# База и коллекция для варианта 8 (Медиатека)
db = client.lab14_monitoring
coll = db.videos

# Очистка старых тестовых данных и генерация 500 синтетических карточек видео
coll.delete_many({"source": "lab14_var8"})
docs = [
    {
        "source": "lab14_var8",
        "video_id": i,
        "title": f"Учебный видеоролик №{i}",
        "duration_sec": random.randint(60, 3600),
        "status": "published"
    }
    for i in range(500)
]
coll.insert_many(docs)

# Прогрев (warm-up): 15 холостых запросов, чтобы исключить эффект первого подключения
for _ in range(15):
    coll.find_one({"source": "lab14_var8", "video_id": random.randrange(500)})

# Основной замер: 150 операций просмотра карточки видео
random.seed(8)
total_requests = 150
batch_start = time.perf_counter()

with open("metrics.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["timestamp", "latency_ms", "success"])
    
    for _ in range(total_requests):
        vid = random.randrange(500)
        started = time.perf_counter()
        success = 1
        try:
            res = coll.find_one({"source": "lab14_var8", "video_id": vid})
            if res is None:
                success = 0
        except Exception:
            success = 0
            
        elapsed_ms = (time.perf_counter() - started) * 1000
        writer.writerow([
            datetime.now(timezone.utc).isoformat(),
            round(elapsed_ms, 3),
            success
        ])

batch_duration = time.perf_counter() - batch_start
throughput = total_requests / batch_duration

print(f"Сбор завершён. Общее время: {batch_duration:.3f} сек. Throughput: {throughput:.2f} req/s")
client.close()
