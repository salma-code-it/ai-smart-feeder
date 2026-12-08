import csv
import os
from datetime import datetime


class FeedingLogger:

    def __init__(self, log_file="data/feeding_history.csv"):
        self.log_file = log_file
        folder = os.path.dirname(self.log_file)
        if folder:
            os.makedirs(folder, exist_ok=True)
        self._ensure_header()

    def _ensure_header(self):
        if not os.path.exists(self.log_file) or os.path.getsize(self.log_file) == 0:
            with open(self.log_file, mode="w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "timestamp",
                    "event",
                    "animal",
                    "distance_cm",
                    "gate_status",
                    "details",
                ])

    def log_event(self, event, animal="none", distance_cm=None, gate_status="closed", details=""):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dist_val = f"{distance_cm:.1f}" if distance_cm is not None else "N/A"
        try:
            with open(self.log_file, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, event, animal, dist_val, gate_status, details])
        except Exception as e:
            print(f"[LOGGER ERROR] Impossible d'ecrire dans le CSV : {e}")