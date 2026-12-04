"""Database helpers: connection, table schema and logging setup.

All other scripts import from here, so the DB path and the list of
feature columns are defined only once.
"""

import logging
import os
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "housing.db"))
MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE_DIR / "model.joblib"))
LOG_PATH = BASE_DIR / "logs" / "pipeline.log"

# California Housing features (same names as in sklearn)
FEATURES = [
    "MedInc",      # median income in block group (in $10,000)
    "HouseAge",    # median house age in block group
    "AveRooms",    # average number of rooms per household
    "AveBedrms",   # average number of bedrooms per household
    "Population",  # block group population
    "AveOccup",    # average number of household members
    "Latitude",
    "Longitude",
]

CREATE_INPUT_TABLE = f"""
CREATE TABLE IF NOT EXISTS input_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    {", ".join(f"{col} REAL NOT NULL" for col in FEATURES)}
)
"""

CREATE_PREDICTIONS_TABLE = """
CREATE TABLE IF NOT EXISTS predictions (
    id INTEGER PRIMARY KEY REFERENCES input_data(id),
    prediction REAL NOT NULL,
    prediction_timestamp TEXT NOT NULL
)
"""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    conn.execute(CREATE_INPUT_TABLE)
    conn.execute(CREATE_PREDICTIONS_TABLE)
    conn.commit()


def insert_input_rows(conn: sqlite3.Connection, df) -> int:
    """Insert feature rows (a DataFrame with FEATURES columns) into input_data."""
    placeholders = ", ".join("?" for _ in FEATURES)
    sql = f"INSERT INTO input_data ({', '.join(FEATURES)}) VALUES ({placeholders})"
    rows = df[FEATURES].astype(float).values.tolist()
    conn.executemany(sql, rows)
    conn.commit()
    return len(rows)


def setup_logging() -> logging.Logger:
    """Log to the console and to logs/pipeline.log."""
    LOG_PATH.parent.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_PATH, encoding="utf-8"),
        ],
    )
    # apscheduler is quite noisy on INFO level
    logging.getLogger("apscheduler").setLevel(logging.WARNING)
    return logging.getLogger("pipeline")
