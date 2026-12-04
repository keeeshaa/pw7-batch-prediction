"""Simulates new data arriving into the system.

In a real system some other service would write new rows into input_data.
Here we just take the next rows from the test part of the dataset.

Usage:
    python add_new_data.py            # add 20 new rows
    python add_new_data.py --rows 50
"""

import argparse
import logging

from data import RANDOM_STATE, load_new_data_pool
from db import get_connection, insert_input_rows

logger = logging.getLogger("add_new_data")


def add_rows(n_rows: int) -> int:
    pool = load_new_data_pool()
    conn = get_connection()
    try:
        offset = conn.execute("SELECT COUNT(*) FROM input_data").fetchone()[0]
        batch = pool.iloc[offset:offset + n_rows]
        if len(batch) < n_rows:
            # pool is finished -> take random rows instead
            batch = pool.sample(n_rows, random_state=RANDOM_STATE + offset)
        inserted = insert_input_rows(conn, batch)
    finally:
        conn.close()
    logger.info("Added %d new rows to input_data", inserted)
    return inserted


if __name__ == "__main__":
    from db import setup_logging

    setup_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=20)
    args = parser.parse_args()
    add_rows(args.rows)
