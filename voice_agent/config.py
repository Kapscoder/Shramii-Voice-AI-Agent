from pathlib import Path
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import os

ROOT = Path(__file__).resolve().parents[1]
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

SLOTS = ("09:00", "11:00", "14:00", "16:00")
TECHS = ("T01", "T02", "T03")
def tomorrow():
    return (datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)).isoformat()
def store_mode():
    return os.getenv("STORE_MODE", "local").strip().lower()
