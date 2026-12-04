# Practical Task 7 — Batch Prediction Pipeline

**Student:** Yerkezhan Kydyrbek, 23B030302

A batch prediction pipeline that works like a small real ML system: new data comes into a database, a scheduled job takes the rows that don't have predictions yet, runs a trained model on them and writes the results back into the database.

## Dataset and model

- **Dataset:** California Housing (1990 US census, built into scikit-learn via `fetch_california_housing`). 20 640 block groups, 8 numeric features
- **Task:** regression. Predict the median house value of a block group (target is in units of $100,000, so `2.5` = $250,000)
- **Model:** `HistGradientBoostingRegressor` (300 iterations, learning_rate = 0.1, random_state = 42)
- **Split:** 80% train / 20% test (random_state = 42). The test part is never used in training. It plays the role of **new incoming data**: it goes into `input_data` without labels
- **Result on test set:** MAE = 0.30 (~$30,000), RMSE = 0.45, R² = 0.84

| Feature | Meaning |
|---|---|
| MedInc | median income in block group (in $10,000) |
| HouseAge | median house age |
| AveRooms | average rooms per household |
| AveBedrms | average bedrooms per household |
| Population | block group population |
| AveOccup | average household members |
| Latitude, Longitude | location of the block group |

## How the pipeline works

```mermaid
flowchart LR
    A[add_new_data.py<br/>new rows arrive] --> B[(input_data)]
    S[scheduler.py<br/>every 5 min] --> C[batch_predict.py]
    B --> C
    M[model.joblib] --> C
    C --> D[(predictions)]
```

1. New rows are written into `input_data` (in this project, `add_new_data.py` simulates that)
2. Every 5 minutes the scheduler starts `batch_predict.py`
3. The script selects only the rows that are **not yet in `predictions`** (`LEFT JOIN ... WHERE p.id IS NULL`), so running it many times never makes duplicates
4. It loads the model, predicts the whole batch at once and saves `id`, `prediction`, `prediction_timestamp`
5. Every run is logged to the console and to `logs/pipeline.log`

## Database (SQLite, `housing.db`)

**input_data**

| column | type |
|---|---|
| id | INTEGER PRIMARY KEY AUTOINCREMENT |
| MedInc, HouseAge, AveRooms, AveBedrms, Population, AveOccup, Latitude, Longitude | REAL (each feature in its own column) |

**predictions**

| column | type |
|---|---|
| id | INTEGER PRIMARY KEY, references `input_data(id)` |
| prediction | REAL (predicted house value in $100,000) |
| prediction_timestamp | TEXT (`YYYY-MM-DD HH:MM:SS`) |

## Project structure

```
pw7-batch-prediction/
├── db.py              # db connection, table schema, logging setup
├── data.py            # loads California Housing, train/test split
├── train.py           # trains the model and saves model.joblib
├── init_db.py         # creates tables and inserts the first 200 rows
├── add_new_data.py    # simulates new incoming data
├── batch_predict.py   # batch prediction script
├── scheduler.py       # runs the job every N minutes (APScheduler)
├── crontab.txt        # alternative: run the job with cron
├── show_results.py    # prints what is in the database
├── model.joblib       # trained model
├── requirements.txt
└── logs/              # pipeline.log is written here
```

## How to run

### 0. Install

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 1. Train the model

```bash
python train.py
```

```
Train size: 16512, test size: 4128
Test metrics (target is in $100,000):
  MAE  = 0.3015  (~$30,154)
  RMSE = 0.4541
  R2   = 0.8427
Model saved to model.joblib
```

The first run downloads the dataset (it is cached in `~/scikit_learn_data`).

### 2. Create the database

```bash
python init_db.py
```

```
Inserted 200 rows into input_data
Database ready: housing.db
```

`python init_db.py --reset` deletes the tables and starts from scratch.

### 3. Run the batch prediction once

```bash
python batch_predict.py
```

```
2026-12-04 21:56:04 | INFO | batch_predict | Batch job started
2026-12-04 21:56:04 | INFO | batch_predict | Read 200 new rows from input_data (ids 1..200)
2026-12-04 21:56:05 | INFO | batch_predict | Saved 200 predictions (mean predicted value = $203,179) in 0.83 s
```

Running it again right away does nothing, because all rows already have predictions:

```
2026-12-04 21:56:05 | INFO | batch_predict | Batch job started
2026-12-04 21:56:05 | INFO | batch_predict | No new rows to predict, finished
```

### 4. Run on a schedule

**Option A — Python scheduler (APScheduler), works on any OS:**

```bash
python scheduler.py                    # every 5 minutes
python scheduler.py --minutes 10       # every 10 minutes
python scheduler.py --new-rows 20      # also add 20 simulated rows before each run
```

The first run starts right away, then it repeats on the interval. Stop with `Ctrl+C`.

Here is a short demo with a 15-second interval (`--minutes 0.25 --new-rows 20`). Before it, 30 rows were added with `python add_new_data.py --rows 30`, which is why the first run picked up 50:

```
2026-12-04 21:56:13 | INFO | pipeline | Scheduler started: batch prediction every 0.25 min (Ctrl+C to stop)
2026-12-04 21:56:13 | INFO | add_new_data | Added 20 new rows to input_data
2026-12-04 21:56:13 | INFO | batch_predict | Batch job started
2026-12-04 21:56:13 | INFO | batch_predict | Read 50 new rows from input_data (ids 201..250)
2026-12-04 21:56:13 | INFO | batch_predict | Saved 50 predictions (mean predicted value = $221,009) in 0.11 s
2026-12-04 21:56:28 | INFO | add_new_data | Added 20 new rows to input_data
2026-12-04 21:56:28 | INFO | batch_predict | Batch job started
2026-12-04 21:56:28 | INFO | batch_predict | Read 20 new rows from input_data (ids 251..270)
2026-12-04 21:56:28 | INFO | batch_predict | Saved 20 predictions (mean predicted value = $196,759) in 0.02 s
2026-12-04 21:56:43 | INFO | add_new_data | Added 20 new rows to input_data
2026-12-04 21:56:43 | INFO | batch_predict | Batch job started
2026-12-04 21:56:43 | INFO | batch_predict | Read 20 new rows from input_data (ids 271..290)
2026-12-04 21:56:43 | INFO | batch_predict | Saved 20 predictions (mean predicted value = $220,370) in 0.02 s
2026-12-04 21:57:02 | INFO | pipeline | Scheduler stopped
```

**Option B — cron (Linux / macOS):**

```bash
crontab -e
```

and add the line from `crontab.txt`:

```
*/5 * * * * cd /path/to/pw7-batch-prediction && /path/to/python batch_predict.py >> logs/cron.log 2>&1
```

### 5. Check the results

```bash
python show_results.py
```

```
input_data rows : 310
predictions rows: 310
waiting for prediction: 0

Runs (grouped by prediction_timestamp):
prediction_timestamp  rows_predicted  avg_prediction
 2026-12-04 21:56:05             200           2.032
 2026-12-04 21:56:13              50           2.210
 2026-12-04 21:56:28              20           1.968
 2026-12-04 21:56:43              20           2.204
 2026-12-04 21:56:58              20           1.901

Latest 5 predictions (prediction is in $100,000):
 id  MedInc  HouseAge  AveRooms  Latitude  Longitude  prediction prediction_timestamp
310  3.4856      28.0  4.502947     33.86    -117.87      1.6291  2026-12-04 21:56:58
309  7.7751      13.0  7.901763     35.39    -118.94      2.2854  2026-12-04 21:56:58
308  1.8125      25.0  3.782443     36.76    -120.38      0.6803  2026-12-04 21:56:58
307  2.2552      14.0  2.429293     34.07    -118.28      2.5772  2026-12-04 21:56:58
306  7.4787      33.0  6.791014     37.50    -122.28      4.7533  2026-12-04 21:56:58
```

You can also open `housing.db` in DB Browser for SQLite or query it directly:

```sql
SELECT * FROM predictions ORDER BY prediction_timestamp DESC LIMIT 10;
```

## Notes

- If `model.joblib` is missing (or was saved with a different scikit-learn version), just run `python train.py` again. It takes a few seconds
- Paths can be changed with the env variables `DB_PATH` and `MODEL_PATH`
- If one scheduled run fails, the error goes to the log and the scheduler keeps running. `max_instances=1` makes sure two batches never run at the same time
