import argparse
import json
import sqlite3
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

API_DAILY_LIMIT = 100
SAFE_LIMIT = int(API_DAILY_LIMIT * 0.8)  # 80 запросов
REQUESTS_PER_DAY = SAFE_LIMIT
REQUESTS_PER_HOUR = REQUESTS_PER_DAY // 24

FB_FILE = "fb_spend.json"
NET_FILE = "network_conv.json"

def init_db():
    conn = sqlite3.connect("stats.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS daily_stats (
            date TEXT,
            campaign_id TEXT,
            spend REAL,
            conversions INTEGER,
            cpa REAL,
            PRIMARY KEY(date, campaign_id)
        )
    """)
    conn.commit()
    conn.close()
def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def parse_date(date_str):
    return datetime.fromisoformat(date_str).date()

def calculate_cpa(spend, conversions):
    return spend / conversions if conversions > 0 else None

def upsert_daily_stats(results):
    conn = sqlite3.connect("stats.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS daily_stats (
            date TEXT,
            campaign_id TEXT,
            spend REAL,
            conversions INTEGER,
            cpa REAL,
            PRIMARY KEY(date, campaign_id)
        )
    """)
    for row in results:
        cur.execute("""
            INSERT INTO daily_stats (date, campaign_id, spend, conversions, cpa)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(date, campaign_id) DO UPDATE SET
                spend=excluded.spend,
                conversions=excluded.conversions,
                cpa=excluded.cpa
        """, row)
    conn.commit()
    conn.close()

def already_loaded(date, campaign_id):
    conn = sqlite3.connect("stats.db")
    cur = conn.cursor()
    cur.execute("SELECT spend, conversions FROM daily_stats WHERE date=? AND campaign_id=?", (date, campaign_id))
    row = cur.fetchone()
    conn.close()
    if not row:
        return False
    spend, conversions = row
    return not (spend == 0 or conversions == 0)

def fetch_and_update(start_date, end_date):
    data1 = load_json(FB_FILE)
    data2 = load_json(NET_FILE)
    all_data = data1 + data2

    aggregated = {}
    for row in all_data:
        date = parse_date(row["date"])
        if not (start_date <= date <= end_date):
            continue
        key = (date.isoformat(), row["campaign_id"])
        if already_loaded(*key):
            continue
        if key not in aggregated:
            aggregated[key] = {"spend": 0, "conversions": 0}
        aggregated[key]["spend"] += row.get("spend", 0)
        aggregated[key]["conversions"] += row.get("conversions", 0)

    results = []
    for (date, campaign_id), vals in aggregated.items():
        spend = vals["spend"]
        conversions = vals["conversions"]
        cpa = calculate_cpa(spend, conversions)
        results.append((date, campaign_id, spend, conversions, cpa))

    upsert_daily_stats(results)
    print(f"Обновлено {len(results)} записів")

def schedule_updates(start_date, end_date):
    scheduler = BackgroundScheduler()
    scheduler.add_job(fetch_and_update, "interval", hours=1,
                      args=[start_date, end_date],
                      max_instances=1)
    scheduler.start()
    print("Планувальник запущено. Оновлення кожну годину.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--schedule", action="store_true")
    args = parser.parse_args()

    init_db()

    start_date = parse_date(args.start_date)
    end_date = parse_date(args.end_date)

    if args.schedule:
        schedule_updates(start_date, end_date)
    else:
        fetch_and_update(start_date, end_date)