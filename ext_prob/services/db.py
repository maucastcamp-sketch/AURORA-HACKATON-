from sqlalchemy import create_engine, text
from pathlib import Path
import os

DB_PATH = Path(__file__).resolve().parents[2] / "data" / "logs.sqlite"
DB_URL = f"sqlite:///{DB_PATH}"
engine = create_engine(DB_URL, echo=False, future=True)

def init_db():
    with engine.begin() as conn:
        conn.execute(text("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            lat REAL, lon REAL,
            lead INTEGER,
            dataset TEXT, variable TEXT,
            threshold REAL, threshold_units TEXT,
            ensemble_n INTEGER,
            mean REAL, std REAL, p_gt REAL, score REAL
        )
        """))

def log_prediction(**kwargs):
    cols = ",".join(kwargs.keys())
    params = ",".join([f":{k}" for k in kwargs.keys()])
    with engine.begin() as conn:
        conn.execute(text(f"INSERT INTO predictions ({cols}) VALUES ({params})"), kwargs)

def supabase_client():
    url = os.getenv("SUPABASE_URL"); key = os.getenv("SUPABASE_ANON_KEY")
    if not url or not key: return None
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception:
        return None

def supabase_log(table:str, data:dict):
    sb = supabase_client()
    if not sb: return
    try:
        sb.table(table).insert(data).execute()
    except Exception:
        pass
