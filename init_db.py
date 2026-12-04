"""Creates the database tables and loads the first batch of input data.

Usage:
    python init_db.py              # create tables + insert 200 rows
    python init_db.py --rows 500   # insert 500 rows
    python init_db.py --reset      # drop old tables and start from scratch
"""

import argparse

from data import load_new_data_pool
from db import DB_PATH, create_tables, get_connection, insert_input_rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rows", type=int, default=200, help="how many rows to insert")
    parser.add_argument("--reset", action="store_true", help="drop existing tables first")
    args = parser.parse_args()

    conn = get_connection()
    if args.reset:
        conn.execute("DROP TABLE IF EXISTS predictions")
        conn.execute("DROP TABLE IF EXISTS input_data")
        conn.commit()
        print("Old tables dropped")

    create_tables(conn)

    existing = conn.execute("SELECT COUNT(*) FROM input_data").fetchone()[0]
    if existing > 0:
        print(f"input_data already has {existing} rows, nothing inserted "
              f"(use --reset to start over or add_new_data.py to add more)")
    else:
        pool = load_new_data_pool()
        inserted = insert_input_rows(conn, pool.head(args.rows))
        print(f"Inserted {inserted} rows into input_data")

    print(f"Database ready: {DB_PATH.name}")
    conn.close()


if __name__ == "__main__":
    main()
