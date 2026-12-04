"""Prints the current state of the database: row counts and latest predictions."""

import pandas as pd

from db import get_connection

conn = get_connection()

n_input = conn.execute("SELECT COUNT(*) FROM input_data").fetchone()[0]
n_pred = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
print(f"input_data rows : {n_input}")
print(f"predictions rows: {n_pred}")
print(f"waiting for prediction: {n_input - n_pred}\n")

print("Runs (grouped by prediction_timestamp):")
print(pd.read_sql_query(
    """
    SELECT prediction_timestamp, COUNT(*) AS rows_predicted,
           ROUND(AVG(prediction), 3) AS avg_prediction
    FROM predictions
    GROUP BY prediction_timestamp
    ORDER BY prediction_timestamp
    """,
    conn,
).to_string(index=False))

print("\nLatest 5 predictions (prediction is in $100,000):")
print(pd.read_sql_query(
    """
    SELECT p.id, i.MedInc, i.HouseAge, i.AveRooms, i.Latitude, i.Longitude,
           p.prediction, p.prediction_timestamp
    FROM predictions AS p
    JOIN input_data AS i ON i.id = p.id
    ORDER BY p.id DESC
    LIMIT 5
    """,
    conn,
).to_string(index=False))

conn.close()
