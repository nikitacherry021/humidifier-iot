"""История показаний влажности в CSV.

Формат строки: ISO-время,влажность
Файл: storage/history.csv (в Git не попадает, см. .gitignore).
"""
import csv
import os
from datetime import datetime, timezone

DEFAULT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "storage",
    "history.csv",
)


class HistoryLog:
    def __init__(self, path: str = DEFAULT_PATH):
        self.path = path

    def append(self, humidity: float) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        is_new = not os.path.exists(self.path)
        with open(self.path, "a", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            if is_new:
                writer.writerow(["timestamp", "humidity"])
            ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
            writer.writerow([ts, humidity])

    def tail(self, limit: int = 100) -> list[dict]:
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        rows = rows[-limit:]
        return [
            {"timestamp": r["timestamp"], "humidity": float(r["humidity"])}
            for r in rows
        ]
