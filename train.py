"""Trains a regression model on California Housing and saves it to model.joblib."""

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from data import RANDOM_STATE, load_split
from db import MODEL_PATH


def main():
    X_train, X_test, y_train, y_test = load_split()
    print(f"Train size: {len(X_train)}, test size: {len(X_test)}")

    model = HistGradientBoostingRegressor(
        max_iter=300,
        learning_rate=0.1,
        random_state=RANDOM_STATE,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    print("Test metrics (target is in $100,000):")
    print(f"  MAE  = {mae:.4f}  (~${mae * 100_000:,.0f})")
    print(f"  RMSE = {rmse:.4f}")
    print(f"  R2   = {r2:.4f}")

    joblib.dump(model, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH.name}")


if __name__ == "__main__":
    main()
