"""Batch prediction script.

1. connects to the database
2. reads input rows that don't have a prediction yet
3. loads the trained model
4. generates predictions
5. writes results into the predictions table

Usage:
    python batch_predict.py
"""

import logging
import sys
import time
from datetime import datetime

import joblib
import pandas as pd

from db import FEATURES, MODEL_PATH, create_tables, get_connection

logger = logging.getLogger("batch_predict")

# only rows without prediction -> running the script again never duplicates results
SELECT_NEW_ROWS = f"""
SELECT i.id, {", ".join(f"i.{col}" for col in FEATURES)}
FROM input_data AS i
LEFT JOIN predictions AS p ON p.id = i.id
WHERE p.id IS NULL
ORDER BY i.id
"""


def load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH.name} not found, run `python train.py` first")
    return joblib.load(MODEL_PATH)


def run_batch() -> int:
    start = time.perf_counter()
    logger.info("Batch job started")

    conn = get_connection()
    try:
        create_tables(conn)  # safe if tables already exist

        df = pd.read_sql_query(SELECT_NEW_ROWS, conn)
        if df.empty:
            logger.info("No new rows to predict, finished")
            return 0
        logger.info("Read %d new rows from input_data (ids %d..%d)",
                    len(df), df["id"].min(), df["id"].max())

        model = load_model()
        preds = model.predict(df[FEATURES])

        timestamp = datetime.now().isoformat(sep=" ", timespec="seconds")
        results = [
            (int(row_id), round(float(pred), 4), timestamp)
            for row_id, pred in zip(df["id"], preds)
        ]
        conn.executemany(
            "INSERT INTO predictions (id, prediction, prediction_timestamp) VALUES (?, ?, ?)",
            results,
        )
        conn.commit()
    finally:
        conn.close()

    elapsed = time.perf_counter() - start
    logger.info("Saved %d predictions (mean predicted value = $%s) in %.2f s",
                len(results), f"{preds.mean() * 100_000:,.0f}", elapsed)
    return len(results)


if __name__ == "__main__":
    from db import setup_logging

    setup_logging()
    try:
        run_batch()
    except Exception:
        logger.exception("Batch job failed")
        sys.exit(1)
