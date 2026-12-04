"""Runs the batch prediction job automatically on a schedule (APScheduler).

Usage:
    python scheduler.py                      # every 5 minutes
    python scheduler.py --minutes 10         # every 10 minutes
    python scheduler.py --new-rows 20        # also simulate 20 new rows before each run
    python scheduler.py --minutes 0.5        # every 30 seconds (for quick demo)

Stop with Ctrl+C.
"""

import argparse
from datetime import datetime

from apscheduler.schedulers.blocking import BlockingScheduler

from add_new_data import add_rows
from batch_predict import run_batch
from db import setup_logging

logger = setup_logging()


def job(new_rows: int):
    try:
        if new_rows > 0:
            add_rows(new_rows)
        run_batch()
    except Exception:
        # one failed run should not stop the scheduler
        logger.exception("Scheduled run failed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minutes", type=float, default=5, help="interval between runs")
    parser.add_argument("--new-rows", type=int, default=0,
                        help="simulate N new input rows before every run")
    args = parser.parse_args()

    scheduler = BlockingScheduler()
    scheduler.add_job(
        job,
        trigger="interval",
        minutes=args.minutes,
        args=[args.new_rows],
        next_run_time=datetime.now(),  # first run right away
        max_instances=1,               # never run two batches at the same time
        coalesce=True,
    )
    logger.info("Scheduler started: batch prediction every %s min (Ctrl+C to stop)", args.minutes)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped")


if __name__ == "__main__":
    main()
